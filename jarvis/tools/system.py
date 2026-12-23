import base64
import io
import platform
import shutil
import subprocess
import time
from datetime import datetime

from . import flag, integer, listing, text, tool
from .. import paths, shell

SYSTEM = platform.system()
MEDIA_KEYS = {"play": "playpause", "pause": "playpause", "toggle": "playpause", "next": "nexttrack", "previous": "prevtrack", "stop": "stop"}


def gui():
    try:
        import pyautogui
    except Exception as exc:
        raise RuntimeError("Bu özellik için 'pip install pyautogui' gerekli ve masaüstü oturumu açık olmalı") from exc
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.05
    return pyautogui


def run(command: list, check=True) -> str:
    result = shell.run(command, timeout=20)
    if check and result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "komut başarısız").strip()[:300])
    return result.stdout.strip()


def grab():
    try:
        import mss
        import mss.tools
    except ImportError:
        mss = None
    if mss:
        with mss.mss() as shot:
            frame = shot.grab(shot.monitors[0])
            return mss.tools.to_png(frame.rgb, frame.size)
    try:
        from PIL import ImageGrab
    except ImportError as exc:
        raise RuntimeError("Ekran görüntüsü için 'pip install mss' gerekli") from exc
    buffer = io.BytesIO()
    ImageGrab.grab(all_screens=True).save(buffer, "PNG")
    return buffer.getvalue()


def shrink(png: bytes, width: int = 1600) -> tuple:
    try:
        from PIL import Image
    except ImportError:
        return png, "image/png"
    image = Image.open(io.BytesIO(png)).convert("RGB")
    if image.width > width:
        image = image.resize((width, int(image.height * width / image.width)))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=88)
    return buffer.getvalue(), "image/jpeg"


@tool("system_info", "Bilgisayarın durumu: işlemci, bellek, disk, pil, çalışma süresi.", group="pc")
def system_info(ctx):
    import psutil

    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(str(paths.HOME.anchor or "/"))
    battery = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
    return {
        "system": f"{platform.system()} {platform.release()}",
        "cpu_percent": psutil.cpu_percent(interval=0.4),
        "cores": psutil.cpu_count(),
        "memory": f"{memory.used / 2**30:.1f} / {memory.total / 2**30:.1f} GB ({memory.percent}%)",
        "disk": f"{disk.used / 2**30:.0f} / {disk.total / 2**30:.0f} GB ({disk.percent}%)",
        "battery": None if not battery else {"percent": round(battery.percent), "charging": battery.power_plugged},
        "uptime_hours": round((time.time() - psutil.boot_time()) / 3600, 1),
    }


@tool(
    "set_volume",
    "Ses seviyesini ayarlar ya da sesi kapatır/açar.",
    group="pc",
    summary=lambda a: "sessiz" if a.get("mute") else f"%{a.get('percent')}",
    percent=integer("0-100 arası seviye"),
    mute=flag("true: sessize al, false: sesi aç"),
)
def set_volume(ctx, percent=None, mute=None):
    if SYSTEM == "Darwin":
        if mute is not None:
            run(["osascript", "-e", f"set volume output muted {'true' if mute else 'false'}"])
        if percent is not None:
            run(["osascript", "-e", f"set volume output volume {max(0, min(100, int(percent)))}"])
        return {"ok": True}
    if SYSTEM == "Linux":
        tool_name = "pactl" if shutil.which("pactl") else "amixer"
        if mute is not None:
            run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "1" if mute else "0"] if tool_name == "pactl"
                else ["amixer", "-q", "set", "Master", "mute" if mute else "unmute"])
        if percent is not None:
            value = f"{max(0, min(100, int(percent)))}%"
            run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", value] if tool_name == "pactl"
                else ["amixer", "-q", "set", "Master", value])
        return {"ok": True}
    keys = gui()
    if mute is not None:
        keys.press("volumemute")
        return {"ok": True, "note": "Sessiz düğmesine basıldı"}
    if percent is not None:
        keys.press("volumedown", presses=50)
        keys.press("volumeup", presses=max(0, min(100, int(percent))) // 2)
    return {"ok": True}


@tool(
    "media_control",
    "Müzik/video kontrolü: play, pause, next, previous, stop.",
    group="pc",
    summary=lambda a: a.get("action", ""),
    action=text("play | pause | next | previous | stop", True),
)
def media_control(ctx, action):
    key = MEDIA_KEYS.get(action.strip().lower())
    if not key:
        return {"error": "Geçersiz işlem"}
    if SYSTEM == "Linux" and shutil.which("playerctl"):
        run(["playerctl", {"playpause": "play-pause", "nexttrack": "next", "prevtrack": "previous", "stop": "stop"}[key]])
        return {"ok": True}
    gui().press(key)
    return {"ok": True}


@tool("screenshot", "Ekran görüntüsü alıp Jarvis/Ekran klasörüne kaydeder.", group="pc")
def screenshot(ctx):
    target = paths.workspace("Ekran") / f"ekran-{datetime.now():%Y%m%d-%H%M%S}.png"
    target.write_bytes(grab())
    return {"saved": str(target)}


VISION_BRIEF = (
    "Bu, kullanıcının şu anki bilgisayar ekranının görüntüsü. Soruyu ekrandaki içeriğe dayanarak cevapla. "
    "Ekranda bir soru, test, ödev ya da kod varsa adım adım çöz ve sonucu açıkça yaz. "
    "Bir satranç tahtası varsa önce taşların konumunu kare kare dikkatle oku (sıranın kimde olduğunu ve tahtanın hangi taraftan "
    "gösterildiğini belirle), sonra en iyi hamleyi ya da mat hamlesini standart notasyonla (örn. Vh7#) ver ve neden işe yaradığını kısaca açıkla. "
    "Emin olmadığın bir şeyi okuyamıyorsan bunu söyle.\n\nSoru: "
)


@tool(
    "look_at_screen",
    "Kullanıcının ekranının görüntüsünü alıp görür. 'Ekranıma bak', 'bu soruyu çöz', 'tek hamlede mat var mı', "
    "'bu hata ne demek', 'ekranda ne var' gibi isteklerde HER ZAMAN bunu kullan; ekranı görmeden tahmin yürütme.",
    summary=lambda a: a.get("question", ""),
    question=text("Kullanıcının ekranla ilgili sorusu, olduğu gibi", True),
)
async def look_at_screen(ctx, question):
    import asyncio

    data, mime = shrink(await asyncio.to_thread(grab), 1920)
    answer = await ctx.see(base64.b64encode(data).decode(), mime, VISION_BRIEF + question)
    return {"answer": answer}


@tool("lock_screen", "Bilgisayarı kilitler.", group="pc")
def lock_screen(ctx):
    if SYSTEM == "Windows":
        import ctypes
        ctypes.windll.user32.LockWorkStation()
    elif SYSTEM == "Darwin":
        run(["pmset", "displaysleepnow"])
    else:
        run(["loginctl", "lock-session"], check=False)
    return {"locked": True}


@tool(
    "power",
    "Bilgisayarı kapatır, yeniden başlatır ya da uyku moduna alır.",
    level="critical",
    group="pc",
    summary=lambda a: f"{a.get('action', '')} ({a.get('delay_minutes') or 0} dk sonra)",
    action=text("shutdown | restart | sleep | cancel", True),
    delay_minutes=integer("Kaç dakika sonra (varsayılan 0)"),
)
def power(ctx, action, delay_minutes=0):
    action = action.strip().lower()
    seconds = max(0, int(delay_minutes or 0)) * 60
    if SYSTEM == "Windows":
        commands = {
            "shutdown": ["shutdown", "/s", "/t", str(seconds)],
            "restart": ["shutdown", "/r", "/t", str(seconds)],
            "cancel": ["shutdown", "/a"],
            "sleep": ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"],
        }
    elif SYSTEM == "Darwin":
        commands = {
            "shutdown": ["osascript", "-e", 'tell app "System Events" to shut down'],
            "restart": ["osascript", "-e", 'tell app "System Events" to restart'],
            "sleep": ["pmset", "sleepnow"],
        }
    else:
        minutes = f"+{seconds // 60}" if seconds else "now"
        commands = {
            "shutdown": ["shutdown", "-h", minutes],
            "restart": ["shutdown", "-r", minutes],
            "cancel": ["shutdown", "-c"],
            "sleep": ["systemctl", "suspend"],
        }
    if action not in commands:
        return {"error": "Geçersiz işlem"}
    run(commands[action], check=False)
    return {"ok": True, "action": action}


@tool("clipboard_read", "Panodaki metni okur.", group="pc")
def clipboard_read(ctx):
    if SYSTEM == "Windows":
        value = run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"], check=False)
    elif SYSTEM == "Darwin":
        value = run(["pbpaste"], check=False)
    else:
        value = run(["xclip", "-o", "-selection", "clipboard"], check=False) if shutil.which("xclip") else ""
    return {"text": value[:8000]}


@tool(
    "clipboard_write",
    "Metni panoya kopyalar.",
    group="pc",
    summary=lambda a: a.get("text", "")[:80],
    text=text("Kopyalanacak metin", True),
)
def clipboard_write(ctx, text):
    if SYSTEM == "Windows":
        subprocess.run(["clip"], input=text.encode("utf-16-le"), check=True)
    elif SYSTEM == "Darwin":
        subprocess.run(["pbcopy"], input=text.encode(), check=True)
    elif shutil.which("xclip"):
        subprocess.run(["xclip", "-selection", "clipboard"], input=text.encode(), check=True)
    else:
        return {"error": "Pano erişimi için xclip gerekli"}
    return {"copied": len(text)}


@tool(
    "type_text",
    "Aktif pencereye klavyeden yazı yazar.",
    level="ask",
    group="pc",
    summary=lambda a: a.get("text", "")[:120],
    text=text("Yazılacak metin", True),
)
def type_text(ctx, text):
    keys = gui()
    if text.isascii():
        keys.write(text, interval=0.01)
    else:
        clipboard_write(ctx, text)
        keys.hotkey("command" if SYSTEM == "Darwin" else "ctrl", "v")
    return {"typed": len(text)}


@tool(
    "press_keys",
    "Klavye kısayolu ya da tuş basar. Örn: ['ctrl','s'] veya ['enter'].",
    level="ask",
    group="pc",
    summary=lambda a: "+".join(a.get("keys") or []),
    keys=listing("Tuşlar", required=True),
)
def press_keys(ctx, keys):
    names = [str(key).lower().strip() for key in keys if str(key).strip()]
    if not names:
        return {"error": "Tuş yok"}
    driver = gui()
    if len(names) == 1:
        driver.press(names[0])
    else:
        driver.hotkey(*names)
    return {"pressed": names}


@tool(
    "click",
    "Ekranda verilen koordinata tıklar.",
    level="ask",
    group="pc",
    summary=lambda a: f"{a.get('x')},{a.get('y')}",
    x=integer("X", True),
    y=integer("Y", True),
    double=flag("Çift tıklama"),
)
def click(ctx, x, y, double=False):
    gui().click(int(x), int(y), clicks=2 if double else 1)
    return {"clicked": [int(x), int(y)]}
