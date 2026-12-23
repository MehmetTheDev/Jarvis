import shutil
import time
from datetime import datetime

from . import integer, listing, text, tool
from .common import clip, inside_workspace, locate
from .. import paths

TEXT_LIMIT = 2_000_000


def size(value: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024:
            return f"{value:.0f} {unit}"
        value /= 1024
    return f"{value:.1f} TB"


@tool(
    "list_files",
    "Klasördeki dosyaları listeler. Göreli yollar Jarvis çalışma klasörüne (~/Jarvis) göredir; ~ ev klasörüdür.",
    group="files",
    summary=lambda a: a.get("path") or "~/Jarvis",
    path=text("Klasör"),
    pattern=text("Filtre, örn. *.pdf"),
)
def list_files(ctx, path="", pattern="*"):
    folder = locate(path) if path else paths.workspace()
    if not folder.is_dir():
        return {"error": f"Klasör yok: {folder}"}
    items = []
    for item in sorted(folder.glob(pattern or "*"), key=lambda p: (not p.is_dir(), p.name.lower()))[:200]:
        try:
            stat = item.stat()
        except OSError:
            continue
        items.append({
            "name": item.name + ("/" if item.is_dir() else ""),
            "size": None if item.is_dir() else size(stat.st_size),
            "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
        })
    return {"folder": str(folder), "items": items}


@tool(
    "find_files",
    "Ev klasöründe adına göre dosya arar.",
    group="files",
    summary=lambda a: a.get("name", ""),
    name=text("Dosya adında geçen kelime", True),
    folder=text("Aranacak klasör (varsayılan ev klasörü)"),
)
def find_files(ctx, name, folder=""):
    root = locate(folder or "~")
    wanted = name.lower()
    found, started = [], time.time()
    skip = {"node_modules", ".git", "AppData", "Library", ".cache", "__pycache__", ".venv", "venv"}
    stack = [root]
    while stack and len(found) < 40 and time.time() - started < 8:
        current = stack.pop()
        try:
            entries = list(current.iterdir())
        except OSError:
            continue
        for entry in entries:
            if entry.name.startswith(".") or entry.name in skip:
                continue
            if wanted in entry.name.lower():
                found.append(str(entry))
            if entry.is_dir() and not entry.is_symlink():
                stack.append(entry)
    return {"root": str(root), "matches": found}


@tool(
    "read_file",
    "Metin/kod dosyasını okur.",
    group="files",
    summary=lambda a: a.get("path", ""),
    path=text("Dosya yolu", True),
    max_chars=integer("En fazla karakter (varsayılan 15000)"),
)
def read_file(ctx, path, max_chars=15000):
    target = locate(path)
    if not target.is_file():
        return {"error": f"Dosya yok: {target}"}
    if target.stat().st_size > TEXT_LIMIT:
        return {"error": "Dosya çok büyük; read_document ya da reverse_engineer kullan"}
    raw = target.read_bytes()
    if b"\x00" in raw[:4096]:
        return {"error": "İkili dosya; reverse_engineer ile incelenebilir"}
    return {"path": str(target), "text": clip(raw.decode("utf-8", "replace"), max(500, min(int(max_chars or 15000), 80000)))}


@tool(
    "write_file",
    "Dosyaya yazar ya da yeni dosya oluşturur. Jarvis çalışma klasörü dışına yazmak onay ister.",
    group="files",
    summary=lambda a: a.get("path", ""),
    path=text("Dosya yolu (göreli: ~/Jarvis içinde)", True),
    content=text("İçerik", True),
)
async def write_file(ctx, path, content):
    target = locate(path)
    if not inside_workspace(target) and not await ctx.confirm("write_file", f"{target}\n\n{clip(content, 600)}"):
        return {"error": "Kullanıcı onaylamadı"}
    target.parent.mkdir(parents=True, exist_ok=True)
    existed = target.exists()
    target.write_text(content, encoding="utf-8")
    return {"saved": str(target), "overwritten": existed}


@tool(
    "create_project",
    "Birden çok dosyalı bir proje oluşturur (kod, web sitesi, oyun...). Jarvis/Projeler altına yazılır.",
    group="code",
    summary=lambda a: f"{a.get('name', '')} ({len(a.get('files') or [])} dosya)",
    name=text("Proje adı", True),
    files=listing(
        "Dosyalar",
        items={"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]},
        required=True,
    ),
)
def create_project(ctx, name, files):
    from .common import filename

    root = paths.workspace("Projeler", filename(name, "proje"))
    written = []
    for item in files:
        target = (root / str(item["path"]).lstrip("/\\")).resolve()
        if root.resolve() not in target.parents:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(item["content"], encoding="utf-8")
        written.append(str(target.relative_to(root)))
    return {"folder": str(root), "files": written}


@tool(
    "delete_file",
    "Dosya ya da klasörü siler.",
    level="critical",
    group="files",
    summary=lambda a: a.get("path", ""),
    path=text("Silinecek yol", True),
)
def delete_file(ctx, path):
    target = locate(path)
    if not target.exists():
        return {"error": f"Bulunamadı: {target}"}
    if target == locate("~") or len(target.parts) <= 2:
        return {"error": "Bu konum silinemez"}
    if target.is_dir():
        shutil.rmtree(target)
    else:
        target.unlink()
    return {"deleted": str(target)}
