import os
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
WEB = PACKAGE / "web"
HOME = Path(os.environ.get("JARVIS_HOME") or Path.home() / ".jarvis").expanduser()
WORKSPACE = Path(os.environ.get("JARVIS_WORKSPACE") or Path.home() / "Jarvis").expanduser()
CONFIG = HOME / "config.json"
DATABASE = HOME / "jarvis.db"
CERTS = HOME / "certs"
BROWSER_PROFILE = HOME / "window"
CAPTURES = HOME / "captures"


def ensure():
    for folder in (HOME, CERTS, CAPTURES):
        folder.mkdir(parents=True, exist_ok=True)
    return HOME


def workspace(*parts) -> Path:
    target = WORKSPACE.joinpath(*parts)
    target.mkdir(parents=True, exist_ok=True)
    return target
