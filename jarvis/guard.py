import hmac
import socket
import time
from urllib.parse import urlparse

from fastapi.responses import HTMLResponse, JSONResponse

from . import net

LOOPBACK = {"127.0.0.1", "::1", "localhost"}
_hosts = {"at": 0.0, "names": set()}

LOCKED = """<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Jarvis</title><body style="margin:0;height:100vh;display:grid;place-items:center;background:#03090d;color:#8fd8e8;font:16px system-ui;text-align:center">
<div><div style="letter-spacing:.5em;font-size:22px;font-weight:300;color:#e6fbff">JARVIS</div>
<p style="opacity:.8;line-height:1.6;padding:0 24px">Bağlanmak için bilgisayardaki Jarvis ekranında<br>telefon simgesine bas ve QR kodu okut.</p></div>"""


def known_hosts() -> set:
    if time.time() - _hosts["at"] > 30:
        name = socket.gethostname().lower()
        _hosts["names"] = {"127.0.0.1", "localhost", "[::1]", net.lan_address(), name, f"{name}.local"}
        _hosts["at"] = time.time()
    return _hosts["names"]


def bare_host(header: str) -> str:
    header = (header or "").strip().lower()
    if header.startswith("["):
        return header.split("]")[0] + "]"
    return header.rsplit(":", 1)[0]


def local(request) -> bool:
    return bool(request.client and request.client.host in LOOPBACK)


def matches(cfg, supplied: str) -> bool:
    return bool(supplied) and hmac.compare_digest(supplied, cfg.access_token())


def install(app, cfg, extra_hosts=()):
    @app.middleware("http")
    async def protect(request, call_next):
        host = request.headers.get("host", "")
        if bare_host(host) not in known_hosts() | set(extra_hosts):
            return JSONResponse({"error": "host"}, status_code=421)
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            if request.headers.get("x-jarvis") != "1":
                return JSONResponse({"error": "forbidden"}, status_code=403)
            origin = request.headers.get("origin")
            if origin and urlparse(origin).netloc.lower() != host.lower():
                return JSONResponse({"error": "origin"}, status_code=403)
        issued = None
        if not local(request):
            cookie = request.cookies.get("jarvis", "")
            header = request.headers.get("x-jarvis-token", "")
            link = request.query_params.get("t", "") if request.url.path == "/" else ""
            if matches(cfg, link):
                issued = link
            elif not (matches(cfg, cookie) or matches(cfg, header)):
                if request.url.path == "/":
                    return HTMLResponse(LOCKED, status_code=401)
                return JSONResponse({"error": "unauthorized"}, status_code=401)
        response = await call_next(request)
        if issued:
            response.set_cookie("jarvis", issued, max_age=31_536_000, httponly=True, samesite="strict",
                                secure=request.url.scheme == "https")
        response.headers.setdefault("x-content-type-options", "nosniff")
        response.headers.setdefault("referrer-policy", "no-referrer")
        return response

