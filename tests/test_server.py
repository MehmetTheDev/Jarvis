import pytest
from fastapi.testclient import TestClient

from jarvis.server import Core, create_app

LOCAL = ("127.0.0.1", 50000)
REMOTE = ("192.168.1.50", 50000)
HEADERS = {"X-Jarvis": "1"}


@pytest.fixture
def core(cfg, store):
    return Core(cfg, store)


@pytest.fixture
def app(core):
    return create_app(core)


def client(app, peer=LOCAL, host="127.0.0.1:8765"):
    return TestClient(app, base_url=f"http://{host}", client=peer)


def test_index_and_state(app):
    web = client(app)
    page = web.get("/")
    assert page.status_code == 200 and "JARVIS" in page.text and "{{version}}" not in page.text
    state = web.get("/api/state").json()
    assert {p["id"] for p in state["providers"]} >= {"gemini", "groq", "openai", "anthropic", "xai", "routellm", "ollama", "lmstudio"}
    assert "secrets" not in state["config"]


def test_unknown_host_rejected(app):
    assert client(app, host="evil.example:8765").get("/api/state").status_code == 421


def test_posts_need_custom_header_and_same_origin(app):
    web = client(app)
    assert web.post("/api/clear").status_code == 403
    assert web.post("/api/clear", headers={**HEADERS, "Origin": "http://evil.example"}).status_code == 403
    assert web.post("/api/clear", headers={**HEADERS, "Origin": "http://127.0.0.1:8765"}).status_code == 200


def test_remote_devices_need_token(app, cfg):
    phone = client(app, REMOTE)
    assert phone.get("/").status_code == 401
    assert phone.get("/api/state").status_code == 401
    assert phone.get(f"/?t={cfg.access_token()}").status_code == 200
    assert phone.cookies.get("jarvis") == cfg.access_token()
    assert phone.get("/api/state").status_code == 200
    stranger = client(app, REMOTE)
    assert stranger.get("/api/state", headers={"X-Jarvis-Token": "wrong"}).status_code == 401


def test_local_only_endpoints(app, cfg):
    phone = client(app, REMOTE)
    phone.get(f"/?t={cfg.access_token()}")
    assert phone.get("/api/phone").status_code == 403
    assert phone.post("/api/quit", headers=HEADERS).status_code == 403
    assert phone.post("/api/shortcut", headers=HEADERS).status_code == 403


def test_phone_info_and_rotation(app, core, cfg):
    core.ports["https"] = 8766
    web = client(app)
    info = web.get("/api/phone").json()
    assert info["enabled"] and "<svg" in info["qr"] and cfg.access_token() in info["url"]
    old = cfg.access_token()
    rotated = web.post("/api/phone/rotate", headers=HEADERS).json()
    assert old not in rotated["url"]


def test_secret_and_config_endpoints(app, cfg):
    web = client(app)
    assert web.post("/api/secret", json={"name": "groq", "value": "k"}, headers=HEADERS).json()["set"]
    assert web.post("/api/secret", json={"name": "access_token", "value": "x"}, headers=HEADERS).status_code == 400
    result = web.post("/api/config", json={"city": "Ankara", "secrets": {"x": 1}}, headers=HEADERS).json()
    assert result["accepted"] == ["city"] and cfg.get("city") == "Ankara"


def test_todo_and_today(app):
    web = client(app)
    web.post("/api/todo", json={"action": "add", "text": "Kitap oku"}, headers=HEADERS)
    today = web.get("/api/today").json()
    assert today["todos"][0]["text"] == "Kitap oku"
    web.post("/api/todo", json={"action": "delete", "id": today["todos"][0]["id"]}, headers=HEADERS)
    assert web.get("/api/today").json()["todos"] == []


def test_chat_requires_text(app):
    assert client(app).post("/api/chat", json={"text": "  "}, headers=HEADERS).status_code == 400


def test_speak_browser_engine_reports_cleanly(app, cfg):
    cfg.update({"voice": {"engine": "browser"}})
    response = client(app).post("/api/speak", json={"text": "merhaba"}, headers=HEADERS)
    assert response.status_code == 400 and response.json()["code"] == "browser"


def test_workshop_endpoints(app, core, monkeypatch):
    from jarvis.tools import markets
    from test_engine import cube

    async def quotes(pairs):
        return [{"label": label} for label, _ in pairs]

    monkeypatch.setattr(markets, "quotes", quotes)
    web = client(app)
    assert "cpu" in web.get("/api/telemetry").json()
    assert len(web.get("/api/markets").json()["quotes"]) == 6
    assert "gece" in web.get("/api/missions").json()["protocols"]
    assert web.post("/api/mission", json={"goal": " "}, headers=HEADERS).status_code == 400
    assert web.post("/api/mission", json={"goal": "x"}, headers=HEADERS).json()["code"] == "provider"
    shape = web.post("/api/hologram?name=a.stl", content=cube(10), headers=HEADERS)
    assert shape.status_code == 200 and shape.json()["volume_cm3"] == 1.0
    assert web.post("/api/hologram?name=a.exe", content=b"x", headers=HEADERS).status_code == 400
    assert client(app, REMOTE).get("/api/telemetry").status_code == 401
