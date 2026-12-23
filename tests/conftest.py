import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SANDBOX = Path(tempfile.mkdtemp(prefix="jarvis-test-"))
os.environ["JARVIS_HOME"] = str(SANDBOX / "home")
os.environ["JARVIS_WORKSPACE"] = str(SANDBOX / "workspace")
for name in ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "XAI_API_KEY", "ROUTELLM_API_KEY"):
    os.environ.pop(name, None)

import pytest

from jarvis.bus import Bus
from jarvis.config import Config
from jarvis.store import Store


@pytest.fixture
def cfg(tmp_path):
    return Config(tmp_path / "config.json")


@pytest.fixture
def store(tmp_path):
    value = Store(tmp_path / "jarvis.db")
    yield value
    value.close()


class Ctx:
    def __init__(self, cfg, store, approve=True):
        self.cfg = cfg
        self.store = store
        self.bus = Bus()
        self.approve = approve
        self.asked = []

    async def confirm(self, title, detail="", level="ask"):
        self.asked.append(title)
        return self.approve

    async def see(self, image, mime, question):
        return "ekran"


@pytest.fixture
def ctx(cfg, store):
    return Ctx(cfg, store)
