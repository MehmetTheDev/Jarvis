import json
import os
import secrets
import threading
from copy import deepcopy
from pathlib import Path

from . import paths

DEFAULTS = {
    "language": "tr",
    "user_name": "",
    "city": "",
    "provider": "",
    "models": {},
    "endpoints": {
        "ollama": "http://localhost:11434/v1",
        "lmstudio": "http://localhost:1234/v1",
    },
    "voice": {
        "engine": "edge",
        "speak_replies": True,
        "edge": {"voice": "tr-TR-AhmetNeural"},
        "elevenlabs": {"voice": "JBFqnCBsd6RMkjVDRZzb", "model": "eleven_multilingual_v2"},
        "fish": {"voice": "", "model": "s1"},
        "gemini": {"voice": "Charon", "model": "gemini-2.5-flash-preview-tts"},
    },
    "hearing": {"engine": "browser", "wake_word": "jarvis", "always_listen": False},
    "live": {"enabled": False, "model": "auto", "voice": "Charon"},
    "orb": "core",
    "view": "workshop",
    "sentinel": True,
    "ui": "python",
    "trust_mode": False,
    "tool_mode": "auto",
    "lan": True,
    "port": 8765,
    "news": {"region": "tr"},
    "weather_page": True,
    "mail": {"address": "", "imap_host": "", "imap_port": 993, "smtp_host": "", "smtp_port": 465},
    "google": {"client_id": ""},
    "onboarded": False,
    "secrets": {},
}

ENV_KEYS = {
    "gemini": "GEMINI_API_KEY",
    "groq": "GROQ_API_KEY",
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "xai": "XAI_API_KEY",
    "routellm": "ROUTELLM_API_KEY",
    "elevenlabs": "ELEVENLABS_API_KEY",
    "fish": "FISH_AUDIO_API_KEY",
}

SECRETS = set(ENV_KEYS) | {"mail_password", "google_client_secret", "google_refresh_token", "access_token"}
HIDDEN_SECRETS = {"access_token", "google_refresh_token"}

EDITABLE = {
    "language", "user_name", "city", "provider", "models", "endpoints", "voice", "hearing", "live",
    "orb", "view", "sentinel", "ui", "trust_mode", "tool_mode", "lan", "news", "weather_page", "mail", "google", "onboarded",
}


def merge(base: dict, patch: dict) -> dict:
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merge(base[key], value)
        else:
            base[key] = value
    return base


class Config:
    def __init__(self, path=None):
        self.path = Path(path or paths.CONFIG)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.data = deepcopy(DEFAULTS)
        if self.path.exists():
            try:
                merge(self.data, json.loads(self.path.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                pass

    def save(self):
        with self.lock:
            temp = self.path.with_suffix(".tmp")
            temp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
            try:
                os.chmod(temp, 0o600)
            except OSError:
                pass
            os.replace(temp, self.path)

    def get(self, dotted: str, default=None):
        with self.lock:
            node = self.data
            for part in dotted.split("."):
                if not isinstance(node, dict) or part not in node:
                    return default
                node = node[part]
            return deepcopy(node) if isinstance(node, (dict, list)) else node

    def set(self, dotted: str, value):
        with self.lock:
            parts = dotted.split(".")
            node = self.data
            for part in parts[:-1]:
                node = node.setdefault(part, {})
            node[parts[-1]] = value
            self.save()

    def update(self, patch: dict) -> dict:
        accepted = {key: value for key, value in (patch or {}).items() if key in EDITABLE}
        with self.lock:
            merge(self.data, deepcopy(accepted))
            self.save()
        return accepted

    def secret(self, name: str) -> str:
        with self.lock:
            stored = self.data.get("secrets", {}).get(name, "")
        if stored:
            return stored
        env = ENV_KEYS.get(name)
        return os.environ.get(env, "").strip() if env else ""

    def set_secret(self, name: str, value: str):
        if name not in SECRETS:
            raise KeyError(name)
        with self.lock:
            store = self.data.setdefault("secrets", {})
            value = (value or "").strip()
            if value:
                store[name] = value
            else:
                store.pop(name, None)
            self.save()

    def access_token(self) -> str:
        token = self.secret("access_token")
        if not token:
            token = secrets.token_urlsafe(24)
            self.set_secret("access_token", token)
        return token

    def rotate_access_token(self) -> str:
        self.set_secret("access_token", "")
        return self.access_token()

    def public(self) -> dict:
        with self.lock:
            view = deepcopy(self.data)
        view.pop("secrets", None)
        view["keys"] = {name: bool(self.secret(name)) for name in sorted(SECRETS - HIDDEN_SECRETS)}
        return view
