import importlib
import platform
import shutil
import sys

from . import __version__, net, paths
from .config import Config
from .llm import CATALOG

REQUIRED = ["fastapi", "uvicorn", "httpx", "segno", "cryptography", "bs4", "docx", "pypdf", "psutil", "edge_tts"]
OPTIONAL = {"ddgs": "daha iyi web araması", "mss": "hızlı ekran görüntüsü", "pyautogui": "klavye/fare kontrolü",
            "pefile": "exe/dll analizi", "PIL": "görüntü küçültme"}


def mark(ok: bool) -> str:
    return "✓" if ok else "✗"


def report() -> int:
    problems = 0
    print(f"Jarvis {__version__} · Python {platform.python_version()} · {platform.system()} {platform.release()}")
    if sys.version_info < (3, 10):
        print("✗ Python 3.10 veya üstü gerekli")
        problems += 1
    for name in REQUIRED:
        try:
            importlib.import_module(name)
            print(f"✓ {name}")
        except ImportError:
            print(f"✗ {name} eksik → pip install -r requirements.txt")
            problems += 1
    for name, purpose in OPTIONAL.items():
        try:
            importlib.import_module(name)
            print(f"✓ {name}")
        except Exception:
            print(f"· {name} yok ({purpose}) → pip install -r requirements-extra.txt")
    from .desktop import browsers
    found = browsers()
    print(f"{mark(bool(found))} uygulama penceresi için tarayıcı: {found[0] if found else 'Chrome/Edge bulunamadı, varsayılan tarayıcı açılır'}")
    cfg = Config()
    print(f"· veri klasörü: {paths.HOME}")
    print(f"· çalışma klasörü: {paths.WORKSPACE}")
    print(f"· LAN adresi: {net.lan_address()}")
    ready = [CATALOG[p]["label"] for p in CATALOG if CATALOG[p]["tier"] != "local" and cfg.secret(p)]
    print(f"{mark(bool(ready) or bool(cfg.get('provider')))} yapay zekâ: {', '.join(ready) or 'anahtar yok (uygulamadan eklenir)'}")
    for tool, purpose in (("ollama", "yerel model"), ("xdg-open", "Linux'ta dosya açma")):
        if shutil.which(tool):
            print(f"✓ {tool} ({purpose})")
    print("Sorun yok." if not problems else f"{problems} sorun var.")
    return 1 if problems else 0
