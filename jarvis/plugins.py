import importlib.util
import sys

from . import paths, tools

FOLDER = paths.HOME / "plugins"
LOADED = {}
ERRORS = {}
EXAMPLE = '''import random

from jarvis.tools import integer, tool


@tool("roll_dice", "Zar atar.", sides=integer("Yüz sayısı (varsayılan 6)"))
def roll_dice(ctx, sides=6):
    return {"result": random.randint(1, max(2, int(sides or 6)))}
'''


def prepare():
    FOLDER.mkdir(parents=True, exist_ok=True)
    sample = FOLDER / "example.py.txt"
    if not sample.exists():
        sample.write_text(EXAMPLE, encoding="utf-8")


def load() -> dict:
    tools.load()
    prepare()
    for path in sorted(FOLDER.glob("*.py")):
        if path.stem in LOADED or path.name.startswith("_"):
            continue
        before = dict(tools.REGISTRY)
        name = f"jarvis_plugin_{path.stem}"
        try:
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
            clash = [key for key, item in before.items() if tools.REGISTRY.get(key) is not item]
            if clash:
                raise ValueError("Bu ad zaten kullanılıyor: " + ", ".join(clash))
        except Exception as exc:
            tools.REGISTRY.clear()
            tools.REGISTRY.update(before)
            sys.modules.pop(name, None)
            ERRORS[path.name] = f"{type(exc).__name__}: {exc}"
            continue
        ERRORS.pop(path.name, None)
        added = sorted(set(tools.REGISTRY) - set(before))
        for key in added:
            tools.REGISTRY[key].group = "plugin"
        LOADED[path.stem] = added
    return LOADED
