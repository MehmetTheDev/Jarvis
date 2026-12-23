from pathlib import Path

from .. import hologram, paths
from . import text, tool

BUILT_IN = {
    "arm": ("robot", "kol", "arm"), "drone": ("drone", "quad"), "turbine": ("türbin", "turbine", "reaktör", "reactor", "jet"),
}
ROOTS = ("Desktop", "Downloads", "Documents", "OneDrive/Desktop", "OneDrive/Documents", "OneDrive/Masaüstü")


def locate(name: str):
    direct = Path(name).expanduser()
    if direct.is_absolute():
        return direct if direct.is_file() else None
    wanted = direct.stem.lower()
    found = []
    for root in (paths.WORKSPACE, *(Path.home() / part for part in ROOTS)):
        if not root.is_dir():
            continue
        for pattern in ("*.stl", "*.obj", "*/*.stl", "*/*.obj"):
            found += [item for item in root.glob(pattern) if wanted in item.stem.lower()]
    return max(found, key=lambda item: item.stat().st_mtime) if found else None


@tool(
    "show_hologram",
    "Atölye ekranında 3B hologram gösterir. Hazır modeller: robot kol (arm), drone, türbin (turbine). "
    "Bilgisayardaki bir .stl ya da .obj dosyasının adını verirsen onu açar; ölçü ve 3B baskı için tahmini filament döner.",
    group="workshop",
    summary=lambda a: a.get("model", ""),
    model=text("arm | drone | turbine ya da .stl/.obj dosya adı", True),
)
def show_hologram(ctx, model):
    lowered = model.lower().strip()
    is_file = lowered.endswith((".stl", ".obj"))
    built = None if is_file else next((name for name, words in BUILT_IN.items() if any(word in lowered for word in words)), None)
    if built:
        ctx.bus.emit({"type": "hologram", "model": built})
        return {"shown": built}
    path = locate(model)
    if not path:
        return {"error": f"'{model}' adında bir model bulunamadı", "built_in": list(BUILT_IN)}
    try:
        shape = hologram.build(path.name, path.read_bytes())
    except hologram.ModelError as exc:
        return {"error": str(exc)}
    ctx.bus.emit({"type": "hologram", "shape": shape})
    return {key: shape[key] for key in ("name", "size_mm", "triangles", "volume_cm3", "grams_estimate")} | {
        "file": str(path), "note": "Gram tahmini PLA ve yaklaşık yüzde 20 dolulukla; kesin değeri dilimleyici verir."}


@tool("plugin_list", "Kullanıcının ~/.jarvis/plugins klasörüne koyduğu eklentileri ve yüklenemeyenlerin hatasını listeler.", group="plugin")
def plugin_list(ctx):
    from .. import plugins

    return {"folder": str(plugins.FOLDER), "loaded": plugins.LOADED, "errors": plugins.ERRORS}
