import os
import subprocess
import sys
import tempfile

from . import integer, text, tool
from .common import clip, filename, locate
from .. import paths, shell


def outcome(result) -> dict:
    return {"exit_code": result.returncode, "stdout": clip(result.stdout, 5000), "stderr": clip(result.stderr, 3000)}


@tool(
    "run_python",
    "Python kodu çalıştırıp çıktısını döndürür: hesaplama, veri işleme, yazdığın kodu deneme. En fazla 60 sn.",
    level="ask",
    group="code",
    summary=lambda a: clip(a.get("code", ""), 900),
    code=text("Python kodu", True),
    timeout=integer("Saniye (varsayılan 30)"),
)
def run_python(ctx, code, timeout=30):
    folder = paths.workspace()
    handle, script = tempfile.mkstemp(suffix=".py", prefix="jarvis-", dir=str(folder))
    with os.fdopen(handle, "w", encoding="utf-8") as stream:
        stream.write(code)
    try:
        result = subprocess.run(
            [sys.executable, "-I", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(1, min(int(timeout or 30), 60)),
            cwd=str(folder),
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
    except subprocess.TimeoutExpired:
        return {"error": "Zaman aşımı"}
    finally:
        os.unlink(script)
    return outcome(result)


@tool(
    "run_command",
    "Terminal komutu çalıştırır (pip, git, derleme, test...). Her seferinde kullanıcı onayı ister.",
    level="critical",
    group="code",
    summary=lambda a: a.get("command", "") + (f"\n📁 {a['cwd']}" if a.get("cwd") else ""),
    command=text("Komut", True),
    cwd=text("Klasör (boşsa ~/Jarvis)"),
    timeout=integer("Saniye (varsayılan 120)"),
)
def run_command(ctx, command, cwd="", timeout=120):
    folder = locate(cwd) if cwd else paths.workspace()
    if not folder.is_dir():
        return {"error": f"Klasör yok: {folder}"}
    try:
        result = shell.run(
            command,
            shell=True,
            timeout=max(1, min(int(timeout or 120), 600)),
            cwd=str(folder),
        )
    except subprocess.TimeoutExpired:
        return {"error": "Zaman aşımı"}
    return outcome(result)


@tool(
    "create_desktop_shortcut",
    "Masaüstüne çift tıklayınca bir komutu/programı çalıştıran kısayol koyar (örn. yazdığın bir uygulama için).",
    level="ask",
    group="code",
    summary=lambda a: f"{a.get('name', '')} → {a.get('command', '')}",
    name=text("Kısayol adı", True),
    command=text("Komut, örn. python main.py", True),
    cwd=text("Komutun çalışacağı klasör"),
)
def create_desktop_shortcut(ctx, name, command, cwd=""):
    from ..desktop import command_shortcut

    folder = locate(cwd) if cwd else paths.workspace()
    return {"shortcut": str(command_shortcut(filename(name, "Kisayol"), command, folder))}
