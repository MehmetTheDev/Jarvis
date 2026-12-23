import json

from jarvis.config import Config


def test_secrets_hidden_from_public_view(cfg):
    cfg.set_secret("groq", " gsk_test ")
    view = cfg.public()
    assert "secrets" not in view
    assert view["keys"]["groq"] is True
    assert "access_token" not in view["keys"]
    assert "gsk_test" not in json.dumps(view)


def test_secret_falls_back_to_environment(cfg, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "env-key")
    assert cfg.secret("gemini") == "env-key"
    cfg.set_secret("gemini", "stored")
    assert cfg.secret("gemini") == "stored"


def test_update_only_accepts_editable_keys_and_merges(cfg):
    accepted = cfg.update({"voice": {"engine": "fish"}, "secrets": {"groq": "x"}, "port": 1})
    assert set(accepted) == {"voice"}
    assert cfg.get("voice.engine") == "fish"
    assert cfg.get("voice.edge.voice") == "tr-TR-AhmetNeural"
    assert cfg.secret("groq") == ""
    assert cfg.get("port") == 8765


def test_persists_to_disk(tmp_path):
    first = Config(tmp_path / "c.json")
    first.set("city", "İstanbul")
    token = first.access_token()
    second = Config(tmp_path / "c.json")
    assert second.get("city") == "İstanbul"
    assert second.access_token() == token
    assert second.rotate_access_token() != token


def test_unknown_secret_rejected(cfg):
    try:
        cfg.set_secret("password", "x")
    except KeyError:
        return
    raise AssertionError("expected KeyError")
