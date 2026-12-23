import asyncio
import contextlib
import json
import platform
import secrets
import time
from datetime import datetime

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, desktop, guard, hologram, live, net, paths, plugins
from .agent import Agent
from .bus import Bus
from .config import SECRETS, Config
from .llm import CATALOG, TIERS, Brain, Call
from .scheduler import Scheduler
from .sentinel import Sentinel
from .store import Store
from .telemetry import Telemetry
from .tools import calendar as google
from .tools import markets
from .tools.missions import protocols
from .tools.planner import clock
from .voice import Voice, VoiceError

AUDIO_LIMIT = 15 * 1024 * 1024
IMAGE_LIMIT = 4
DONE_PAGE = """<!doctype html><meta charset="utf-8"><title>Jarvis</title>
<body style="margin:0;height:100vh;display:grid;place-items:center;background:#03090d;color:#cdf6ff;font:16px system-ui;text-align:center">
<div><div style="letter-spacing:.5em;font-weight:300">JARVIS</div><p>{message}</p><p style="opacity:.6">Bu sekmeyi kapatabilirsin.</p></div>"""


class Core:
    def __init__(self, cfg=None, store=None):
        paths.ensure()
        plugins.load()
        self.cfg = cfg or Config()
        self.store = store or Store()
        self.bus = Bus()
        self.brain = Brain(self.cfg)
        self.voice = Voice(self.cfg, self.brain.http)
        self.agent = Agent(self.cfg, self.store, self.bus, self.brain)
        self.scheduler = Scheduler(self.store, self.bus)
        self.telemetry = Telemetry()
        self.sentinel = Sentinel(self.cfg, self.bus, self.telemetry)
        self.ports = {"http": self.cfg.get("port") or 8765, "https": None}
        self.oauth = ""
        self.servers = []

    def phone_url(self) -> str:
        if not self.ports["https"]:
            return ""
        return f"https://{net.lan_address()}:{self.ports['https']}/?t={self.cfg.access_token()}"


def fail(message: str, status: int = 400, **extra) -> JSONResponse:
    return JSONResponse({"error": message, **extra}, status_code=status)


def stream(event: dict) -> str:
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


def create_app(core: Core = None) -> FastAPI:
    core = core or Core()
    cfg, store, bus, brain, voice, agent = core.cfg, core.store, core.bus, core.brain, core.voice, core.agent
    app = FastAPI(title="Jarvis", version=__version__, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.core = core
    guard.install(app, cfg)
    app.mount("/static", StaticFiles(directory=str(paths.WEB)), name="static")

    @app.get("/", response_class=HTMLResponse)
    async def index():
        page = (paths.WEB / "index.html").read_text(encoding="utf-8").replace("{{version}}", __version__)
        return HTMLResponse(page, headers={"cache-control": "no-store"})

    @app.get("/manifest.webmanifest")
    async def manifest():
        return JSONResponse({
            "name": "Jarvis", "short_name": "Jarvis", "start_url": "/", "display": "standalone",
            "background_color": "#03090d", "theme_color": "#03090d",
            "icons": [{"src": "/static/assets/jarvis.png", "sizes": "256x256", "type": "image/png"}],
        }, media_type="application/manifest+json")

    @app.get("/favicon.ico")
    async def favicon():
        return FileResponse(paths.WEB / "assets" / "jarvis.ico")

    @app.get("/api/health")
    async def health():
        return {"app": "jarvis", "version": __version__}

    @app.get("/api/state")
    async def state(request: Request):
        return {
            "version": __version__,
            "local": guard.local(request),
            "config": cfg.public(),
            "providers": [brain.view(pid) for pid in CATALOG],
            "tiers": TIERS,
            "busy": agent.busy(),
            "google": google.linked(cfg),
            "phones": bus.count("phone"),
            "lan": bool(core.ports["https"]),
        }

    @app.get("/api/models")
    async def models(provider: str, fresh: bool = False):
        if provider not in CATALOG:
            return fail("provider")
        try:
            listed = await brain.models(provider, fresh=fresh)
        except Exception as exc:
            return fail(getattr(exc, "message", str(exc)), 502, code=getattr(exc, "code", ""))
        return {"provider": provider, "models": listed[:120], "selected": cfg.get(f"models.{provider}") or (listed[0] if listed else "")}

    @app.post("/api/provider")
    async def provider(payload: dict):
        pid = payload.get("provider", "")
        if pid not in CATALOG:
            return fail("provider")
        key = (payload.get("key") or "").strip()
        endpoint = (payload.get("endpoint") or "").strip().rstrip("/")
        result = await brain.check(pid, key or None, endpoint or None)
        if not result["ok"]:
            return fail(result["error"], 400, code=result.get("code"))
        if key:
            cfg.set_secret(pid, key)
        if endpoint:
            cfg.set(f"endpoints.{pid}", endpoint)
        chosen = payload.get("model") or cfg.get(f"models.{pid}") or (result["models"][0] if result["models"] else CATALOG[pid]["fallback"])
        cfg.set(f"models.{pid}", chosen)
        cfg.update({"provider": pid, "onboarded": True})
        brain.cache.pop(pid, None)
        bus.emit({"type": "model", "provider": pid, "model": chosen})
        return {"ok": True, "provider": pid, "model": chosen, "models": result["models"][:120]}

    @app.post("/api/model")
    async def choose_model(payload: dict):
        pid, model = payload.get("provider", ""), (payload.get("model") or "").strip()
        if pid not in CATALOG or not model:
            return fail("model")
        if not brain.ready(pid):
            return fail("key", code="auth")
        cfg.set(f"models.{pid}", model)
        cfg.update({"provider": pid})
        bus.emit({"type": "model", "provider": pid, "model": model})
        return {"ok": True}

    @app.post("/api/secret")
    async def secret(payload: dict):
        name = payload.get("name", "")
        if name not in SECRETS or name in ("access_token", "google_refresh_token"):
            return fail("secret")
        cfg.set_secret(name, payload.get("value", ""))
        return {"ok": True, "set": bool(cfg.secret(name))}

    @app.post("/api/config")
    async def configure(payload: dict):
        accepted = cfg.update(payload)
        return {"ok": True, "accepted": sorted(accepted), "config": cfg.public()}

    @app.get("/api/events")
    async def events(request: Request, kind: str = "desktop"):
        listener = bus.join("phone" if kind == "phone" else "desktop")
        bus.emit({"type": "presence", "phones": bus.count("phone")})

        async def pump():
            try:
                yield stream({"type": "hello", "id": listener.id, "busy": agent.busy()})
                while True:
                    try:
                        event = await asyncio.wait_for(listener.queue.get(), 20)
                        yield stream(event)
                    except asyncio.TimeoutError:
                        yield ": ping\n\n"
                    if await request.is_disconnected():
                        break
            finally:
                bus.leave(listener)
                bus.emit({"type": "presence", "phones": bus.count("phone")})

        return StreamingResponse(pump(), media_type="text/event-stream",
                                 headers={"cache-control": "no-store", "x-accel-buffering": "no"})

    @app.post("/api/chat")
    async def chat(payload: dict):
        text = (payload.get("text") or "").strip()
        images = [item for item in (payload.get("images") or []) if isinstance(item, dict) and item.get("data")][:IMAGE_LIMIT]
        if not text and not images:
            return fail("empty")
        if agent.busy():
            return fail("busy", 409)
        agent.start(text or "Bu görseli incele.", payload.get("source", ""), images)
        return {"ok": True}

    @app.get("/api/live/setup")
    async def live_setup():
        if not cfg.secret("gemini"):
            return fail("Canlı ses modu için Ayarlar → API anahtarları bölümüne Gemini anahtarı girin.", 400, code="key")
        return {**live.setup(cfg, agent), "voices": live.VOICES}

    @app.post("/api/live/tool")
    async def live_tool(payload: dict):
        name = str(payload.get("name") or "")
        arguments = payload.get("args") if isinstance(payload.get("args"), dict) else {}
        call = Call(str(payload.get("id") or name), name, arguments)
        raw = await agent.execute(call, [])
        return {"response": live.result_payload(raw)}

    @app.post("/api/speaker")
    async def speaker(payload: dict):
        bus.speaker = str(payload.get("source") or "")[:64]
        return {"ok": True}

    @app.post("/api/live/log")
    async def live_log(payload: dict):
        turns = []
        for role in ("user", "assistant"):
            text = (payload.get(role) or "").strip()
            if text:
                turns.append({"role": role, "content": text[:4000]})
        if turns:
            agent.remember(turns)
        return {"ok": True}

    @app.post("/api/stop")
    async def stop():
        return {"stopped": agent.stop()}

    @app.post("/api/confirm")
    async def confirm(payload: dict):
        return {"ok": agent.answer(payload.get("id", ""), bool(payload.get("approved")))}

    @app.post("/api/speak")
    async def speak(payload: dict):
        try:
            audio, mime = await voice.speak(payload.get("text", ""), payload.get("engine"))
        except VoiceError as exc:
            return fail(exc.message, 400 if exc.code in ("browser", "empty", "auth", "engine") else 502, code=exc.code)
        except Exception as exc:
            return fail(str(exc), 502, code="failed")
        return Response(audio, media_type=mime, headers={"cache-control": "no-store"})

    @app.post("/api/hear")
    async def hear(request: Request, lang: str = "tr"):
        audio = await request.body()
        if not audio or len(audio) > AUDIO_LIMIT:
            return fail("audio")
        try:
            text = await voice.hear(audio, request.headers.get("content-type", "audio/webm"), lang)
        except VoiceError as exc:
            return fail(exc.message, 400, code=exc.code)
        return {"text": text}

    @app.get("/api/voices")
    async def voices(engine: str):
        try:
            return {"voices": await voice.voices(engine)}
        except VoiceError as exc:
            return fail(exc.message, 400, code=exc.code)

    @app.get("/api/phone")
    async def phone(request: Request):
        if not guard.local(request):
            return fail("local", 403)
        url = core.phone_url()
        return {"enabled": bool(url), "url": url, "qr": net.qr_svg(url) if url else "", "phones": bus.count("phone")}

    @app.post("/api/phone/rotate")
    async def rotate(request: Request):
        if not guard.local(request):
            return fail("local", 403)
        cfg.rotate_access_token()
        bus.emit({"type": "info", "text": "phone-reset"})
        return await phone(request)

    @app.post("/api/shortcut")
    async def shortcut(request: Request):
        if not guard.local(request):
            return fail("local", 403)
        try:
            link = await asyncio.to_thread(desktop.jarvis_shortcut)
        except Exception as exc:
            return fail(str(exc), 500)
        return {"ok": True, "path": str(link)}

    @app.post("/api/quit")
    async def quit_app(request: Request):
        if not guard.local(request):
            return fail("local", 403)
        for server in core.servers:
            server.should_exit = True
        return {"ok": True}

    @app.get("/api/history")
    async def history():
        rows = store.rows("SELECT payload, created FROM messages ORDER BY id DESC LIMIT 60")
        items = []
        for row in reversed(rows):
            message = json.loads(row["payload"])
            if message["role"] in ("user", "assistant") and isinstance(message.get("content"), str) and message["content"].strip():
                items.append({"role": message["role"], "text": message["content"], "at": row["created"]})
        return {"messages": items[-40:]}

    @app.post("/api/clear")
    async def clear():
        agent.forget()
        bus.emit({"type": "cleared"})
        return {"ok": True}

    @app.get("/api/today")
    async def today():
        now = datetime.now()
        return {
            "reminders": [
                {"id": r["id"], "text": r["text"], "due": clock(r["due"]), "repeat": r["repeat"], "at": r["due"]}
                for r in store.rows("SELECT id, text, due, repeat FROM reminders WHERE active=1 ORDER BY due LIMIT 30")
            ],
            "todos": store.rows("SELECT id, text, due, done FROM todos WHERE done=0 OR created>? ORDER BY done, id DESC LIMIT 40",
                                (time.time() - 86400,)),
            "lessons": store.rows("SELECT start, finish, subject, place FROM timetable WHERE day=? ORDER BY start", (now.weekday(),)),
            "notes": store.rows("SELECT id, title, body FROM notes ORDER BY id DESC LIMIT 10"),
        }

    @app.post("/api/todo")
    async def todo(payload: dict):
        action = payload.get("action")
        if action == "add" and (payload.get("text") or "").strip():
            store.run("INSERT INTO todos(text, due, done, created) VALUES (?,?,0,?)", (payload["text"].strip(), "", time.time()))
        elif action in ("done", "undo"):
            store.run("UPDATE todos SET done=? WHERE id=?", (1 if action == "done" else 0, int(payload.get("id", 0))))
        elif action == "delete":
            store.run("DELETE FROM todos WHERE id=?", (int(payload.get("id", 0)),))
        else:
            return fail("action")
        return {"ok": True}

    @app.get("/api/telemetry")
    async def telemetry():
        return await asyncio.to_thread(core.telemetry.read)

    @app.get("/api/markets")
    async def market_board():
        return {"quotes": await markets.quotes(markets.BOARD)}

    @app.get("/api/missions")
    async def missions():
        return {"missions": agent.missions.view(), "protocols": protocols(store, cfg.get("language"))}

    @app.post("/api/mission")
    async def mission(payload: dict):
        if payload.get("action") == "cancel":
            return {"ok": agent.missions.cancel(int(payload.get("id", 0)))}
        goal = (payload.get("goal") or "").strip()
        if not goal:
            return fail("empty")
        if not cfg.get("provider"):
            return fail("provider", code="provider")
        return {"ok": True, "mission": agent.missions.begin(goal, payload.get("title") or "")}

    @app.post("/api/hologram")
    async def load_model(request: Request, name: str = "model.stl"):
        size = int(request.headers.get("content-length") or 0)
        if size > hologram.LIMIT:
            return fail("Dosya çok büyük (en fazla 60 MB)", 413)
        try:
            return await asyncio.to_thread(hologram.build, name, await request.body())
        except hologram.ModelError as exc:
            return fail(str(exc))

    @app.post("/api/reminder/delete")
    async def drop_reminder(payload: dict):
        store.run("UPDATE reminders SET active=0 WHERE id=?", (int(payload.get("id", 0)),))
        return {"ok": True}

    @app.get("/api/google/start")
    async def google_start(request: Request):
        if not guard.local(request):
            return fail("local", 403)
        if not (cfg.get("google.client_id") and cfg.secret("google_client_secret")):
            return fail("Önce Google OAuth istemci kimliği ve gizli anahtarı girilmeli", code="setup")
        core.oauth = secrets.token_urlsafe(16)
        redirect = f"http://127.0.0.1:{core.ports['http']}/api/google/callback"
        return RedirectResponse(google.consent_url(cfg, redirect, core.oauth))

    @app.get("/api/google/callback", response_class=HTMLResponse)
    async def google_callback(request: Request, code: str = "", state: str = "", error: str = ""):
        if not guard.local(request) or not core.oauth or not secrets.compare_digest(state, core.oauth):
            return HTMLResponse(DONE_PAGE.format(message="Geçersiz istek."), status_code=400)
        core.oauth = ""
        if error or not code:
            return HTMLResponse(DONE_PAGE.format(message=f"Google bağlantısı iptal edildi ({error})."))
        try:
            await google.redeem(cfg, code, f"http://127.0.0.1:{core.ports['http']}/api/google/callback")
        except Exception as exc:
            return HTMLResponse(DONE_PAGE.format(message=f"Bağlanamadı: {exc}"), status_code=400)
        bus.emit({"type": "google", "linked": True})
        return HTMLResponse(DONE_PAGE.format(message="Google Takvim bağlandı ✓"))

    @app.post("/api/google/unlink")
    async def google_unlink():
        google.unlink(cfg)
        bus.emit({"type": "google", "linked": False})
        return {"ok": True}

    return app


class Server(uvicorn.Server):
    def install_signal_handlers(self):
        pass

    @contextlib.contextmanager
    def capture_signals(self):
        yield


def build(app, host: str, port: int, certs=None) -> Server:
    options = {"host": host, "port": port, "log_level": "warning", "lifespan": "off", "access_log": False, "use_colors": False,
               "timeout_graceful_shutdown": 1}
    if certs:
        options.update(ssl_certfile=str(certs[0]), ssl_keyfile=str(certs[1]))
    return Server(uvicorn.Config(app, **options))


def running(port: int) -> bool:
    import httpx

    try:
        response = httpx.get(f"http://127.0.0.1:{port}/api/health", timeout=1.5)
        return response.status_code == 200 and response.json().get("app") == "jarvis"
    except Exception:
        return False


async def serve(window: bool = True, lan: bool = None, port: int = None, announce=print, ready=None):
    core = Core()
    wanted = port or core.cfg.get("port") or 8765
    if running(wanted):
        announce(f"Jarvis zaten açık: http://127.0.0.1:{wanted}/")
        if ready:
            ready(core, f"http://127.0.0.1:{wanted}/", False)
        elif window:
            desktop.show(f"http://127.0.0.1:{wanted}/", "web")
        return
    core.ports["http"] = net.first_free("127.0.0.1", wanted)
    app = create_app(core)
    core.servers.append(build(app, "127.0.0.1", core.ports["http"]))
    if core.cfg.get("lan") if lan is None else lan:
        try:
            certs = net.certificate(net.lan_address())
            core.ports["https"] = net.first_free("0.0.0.0", core.ports["http"] + 1, avoid={core.ports["http"]})
            core.servers.append(build(app, "0.0.0.0", core.ports["https"], certs))
        except Exception as exc:
            announce(f"Telefon bağlantısı başlatılamadı: {exc}")
            core.ports["https"] = None
    core.scheduler.start()
    core.sentinel.start()
    url = f"http://127.0.0.1:{core.ports['http']}/"
    announce(f"Jarvis hazır: {url}")
    if core.ports["https"]:
        announce(f"Telefon: https://{net.lan_address()}:{core.ports['https']}/ (QR kod uygulamada)")
    loop = asyncio.get_running_loop()
    if ready:
        loop.call_later(0.3, ready, core, url, True)
    elif window:
        loop.call_later(0.6, desktop.show, url, "web")
    try:
        await asyncio.gather(*(server.serve() for server in core.servers))
    finally:
        core.scheduler.stop()
        core.sentinel.stop()
        core.agent.missions.cancel_all()
        for task in list(core.agent.tasks):
            task.cancel()
        await core.brain.close()
        core.store.close()


def run_native(lan: bool = None, port: int = None) -> bool:
    try:
        import webview
    except Exception:
        return False
    import threading

    started = threading.Event()
    holder = {}

    def ready(core, url, owned):
        holder.update(core=core, url=url, owned=owned)
        started.set()

    def worker():
        try:
            asyncio.run(serve(False, lan, port, ready=ready))
        finally:
            started.set()

    thread = threading.Thread(target=worker, name="jarvis-server", daemon=True)
    thread.start()
    started.wait(60)
    if "url" not in holder:
        return True
    try:
        webview.create_window("Jarvis", holder["url"], width=1280, height=860, min_size=(420, 620), background_color="#03090D")
        options = {"private_mode": False, "storage_path": str(paths.HOME / "webview")}
        if platform.system() == "Linux":
            options["icon"] = str(paths.WEB / "assets" / "jarvis.png")
        webview.start(**options)
    except Exception as exc:
        print(f"Python penceresi açılamadı ({exc}); tarayıcıda açılıyor.")
        desktop.show(holder["url"], "web")
        thread.join()
        return True
    if holder.get("owned"):
        for server in holder["core"].servers:
            server.should_exit = True
        thread.join(5)
    return True


def run(window: bool = True, lan: bool = None, port: int = None):
    try:
        if window and Config().get("ui", "python") == "python" and run_native(lan, port):
            return
        asyncio.run(serve(window, lan, port))
    except KeyboardInterrupt:
        pass
