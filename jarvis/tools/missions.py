import json
import time

from . import integer, listing, text, tool

STARTERS = {"tr": {
    "atölye": ["Sistem durumunu oku", "Bugünün yapılacaklarını ve sıradaki hatırlatıcıyı söyle", "Robot kol hologramını göster"],
    "odak": ["Sesi yüzde 20 yap", "Dört turluk bir pomodoro başlat", "Bildirim sayılabilecek uygulamaları kapatmayı öner"],
    "gece": ["Yarının ders programını ve hatırlatıcılarını özetle", "Yarın sabahın hava durumunu söyle", "Müziği durdur"],
}, "en": {
    "workshop": ["Read the system status", "Tell me today's tasks and the next reminder", "Show the robot arm hologram"],
    "focus": ["Set the volume to 20 percent", "Start a four round pomodoro", "Offer to close distracting apps"],
    "night": ["Summarise tomorrow's lessons and reminders", "Tell me tomorrow morning's weather", "Stop the music"],
}}


def key(name: str) -> str:
    cleaned = " ".join(name.replace("İ", "i").replace("I", "ı").lower().split())
    for ending in (" protokolünü", " protokolü", " protokol", " protocol"):
        cleaned = cleaned.removesuffix(ending)
    return cleaned


def protocols(store, lang: str = "tr") -> dict:
    known = {name: list(steps) for name, steps in STARTERS["en" if lang == "en" else "tr"].items()}
    for row in store.rows("SELECT name, steps FROM protocols ORDER BY name"):
        steps = json.loads(row["steps"])
        if steps:
            known[row["name"]] = steps
        else:
            known.pop(row["name"], None)
    return known


@tool(
    "mission_start",
    "Uzun ya da çok adımlı bir işi ARKA PLANDA başlatır; kullanıcı beklemeden konuşmaya devam eder. 'Bana şu uygulamayı yap', "
    "'şunu araştırıp rapor hazırla', 'arka planda hallet' gibi isteklerde kullan. Bitince kendiliğinden haber verilir.",
    group="mission",
    summary=lambda a: a.get("title") or a.get("goal", ""),
    goal=text("Görevin tam tarifi: ne yapılacak, nasıl olmalı, nereye kaydedilecek", True),
    title=text("Kısa başlık"),
)
async def mission_start(ctx, goal, title=""):
    mission = ctx.missions.begin(goal, title or "")
    return {"id": mission["id"], "title": mission["title"], "status": "başladı", "note": "Bitince haber verilecek; sonucu tahmin etme."}


@tool("mission_list", "Arka plan görevlerinin durumunu verir ('görev ne durumda').", group="mission")
def mission_list(ctx):
    return {"missions": [
        {"id": item["id"], "title": item["title"], "status": item["status"], "steps": len(item["steps"]),
         "last": item["steps"][-1]["summary"] if item["steps"] else "", "result": item["result"][:400]}
        for item in ctx.missions.view()
    ]}


@tool("mission_cancel", "Çalışan bir arka plan görevini durdurur.", group="mission", id=integer("Görev id", True))
async def mission_cancel(ctx, id):
    return {"stopped": ctx.missions.cancel(id)}


@tool(
    "protocol_run",
    "Kayıtlı bir protokolü çalıştırır ('atölye protokolü', 'gece protokolünü başlat'). Dönen adımları sırayla ilgili araçlarla uygula, "
    "sonunda tek cümleyle rapor ver.",
    group="protocol",
    summary=lambda a: a.get("name", ""),
    name=text("Protokol adı", True),
)
def protocol_run(ctx, name):
    known = protocols(ctx.store, ctx.cfg.get("language"))
    wanted = key(name)
    match = wanted if wanted in known else next((item for item in known if wanted and (wanted in item or item in wanted)), None)
    if not match:
        return {"error": f"'{name}' adında bir protokol yok", "protocols": sorted(known)}
    ctx.bus.emit({"type": "protocol", "name": match, "steps": known[match]})
    return {"protocol": match, "steps_to_execute_now": known[match]}


@tool("protocol_list", "Protokolleri ve adımlarını listeler.", group="protocol")
def protocol_list(ctx):
    return {"protocols": protocols(ctx.store, ctx.cfg.get("language"))}


@tool(
    "protocol_save",
    "Yeni protokol kaydeder ya da var olanı değiştirir: tek cümleyle çalışacak adımlar ('sinema protokolü: sesi 60 yap, Netflix'i aç').",
    group="protocol",
    summary=lambda a: f"{a.get('name', '')}: " + ", ".join(a.get("steps") or []),
    name=text("Protokol adı", True),
    steps=listing("Sırayla yapılacak adımlar, doğal dille", required=True),
)
def protocol_save(ctx, name, steps):
    steps = [str(step).strip() for step in steps if str(step).strip()][:12]
    if not key(name) or not steps:
        return {"error": "Ad ve en az bir adım gerekli"}
    ctx.store.run("INSERT OR REPLACE INTO protocols(name, steps, created) VALUES (?,?,?)",
                  (key(name), json.dumps(steps, ensure_ascii=False), time.time()))
    return {"saved": key(name), "steps": steps}


@tool("protocol_delete", "Protokolü siler.", group="protocol", summary=lambda a: a.get("name", ""), name=text("Protokol adı", True))
def protocol_delete(ctx, name):
    wanted = key(name)
    if wanted not in protocols(ctx.store, ctx.cfg.get("language")):
        return {"error": f"'{name}' adında bir protokol yok"}
    ctx.store.run("INSERT OR REPLACE INTO protocols(name, steps, created) VALUES (?,?,?)", (wanted, "[]", time.time()))
    return {"deleted": wanted}
