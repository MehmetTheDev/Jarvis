import os
import platform
import shutil
import subprocess
import threading
import time
import webbrowser
from pathlib import Path
from urllib.parse import quote_plus

from . import text, tool
from .common import locate
from .. import shell

SYSTEM = platform.system()

WEBSITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "takvim": "https://calendar.google.com",
    "calendar": "https://calendar.google.com",
    "drive": "https://drive.google.com",
    "haritalar": "https://maps.google.com",
    "maps": "https://maps.google.com",
    "whatsapp web": "https://web.whatsapp.com",
    "instagram": "https://www.instagram.com",
    "twitter": "https://x.com",
    "x": "https://x.com",
    "github": "https://github.com",
    "chatgpt": "https://chatgpt.com",
    "claude": "https://claude.ai",
    "netflix": "https://www.netflix.com",
    "twitch": "https://www.twitch.tv",
    "eba": "https://www.eba.gov.tr",
    "e-okul": "https://e-okul.meb.gov.tr",
    "e-devlet": "https://www.turkiye.gov.tr",
}

SEARCHES = {
    "google": "https://www.google.com/search?q={}",
    "youtube": "https://www.youtube.com/results?search_query={}",
    "spotify": "https://open.spotify.com/search/{}",
    "wikipedia": "https://tr.wikipedia.org/w/index.php?search={}",
    "github": "https://github.com/search?q={}",
    "maps": "https://www.google.com/maps/search/{}",
    "haritalar": "https://www.google.com/maps/search/{}",
    "amazon": "https://www.amazon.com.tr/s?k={}",
    "trendyol": "https://www.trendyol.com/sr?q={}",
    "hepsiburada": "https://www.hepsiburada.com/ara?q={}",
    "translate": "https://translate.google.com/?sl=auto&tl=tr&text={}",
    "ceviri": "https://translate.google.com/?sl=auto&tl=tr&text={}",
}

ALIASES = {
    "Windows": {
        "not defteri": "notepad", "notepad": "notepad", "hesap makinesi": "calc", "calculator": "calc",
        "paint": "mspaint", "dosya gezgini": "explorer", "explorer": "explorer", "görev yöneticisi": "taskmgr",
        "task manager": "taskmgr", "ayarlar": "ms-settings:", "settings": "ms-settings:", "cmd": "cmd",
        "terminal": "wt", "powershell": "powershell", "chrome": "chrome", "edge": "msedge", "firefox": "firefox",
        "word": "winword", "excel": "excel", "powerpoint": "powerpnt", "spotify": "spotify:", "discord": "discord:",
        "steam": "steam:", "vs code": "code", "vscode": "code", "kamera": "microsoft.windows.camera:",
        "camera": "microsoft.windows.camera:", "saat": "ms-clock:", "mağaza": "ms-windows-store:",
        "whatsapp": "whatsapp:", "telegram": "tg:", "ekran alıntısı": "ms-screenclip:",
    },
    "Darwin": {
        "not defteri": "TextEdit", "notepad": "TextEdit", "hesap makinesi": "Calculator", "calculator": "Calculator",
        "finder": "Finder", "dosya gezgini": "Finder", "ayarlar": "System Settings", "settings": "System Settings",
        "terminal": "Terminal", "chrome": "Google Chrome", "safari": "Safari", "firefox": "Firefox",
        "spotify": "Spotify", "discord": "Discord", "vs code": "Visual Studio Code", "vscode": "Visual Studio Code",
        "whatsapp": "WhatsApp", "müzik": "Music", "takvim": "Calendar", "notlar": "Notes",
    },
    "Linux": {
        "not defteri": "gedit", "notepad": "gedit", "hesap makinesi": "gnome-calculator", "calculator": "gnome-calculator",
        "dosya gezgini": "nautilus", "terminal": "gnome-terminal", "chrome": "google-chrome", "firefox": "firefox",
        "vs code": "code", "vscode": "code", "spotify": "spotify", "discord": "discord", "ayarlar": "gnome-control-center",
    },
}


def allow_focus():
    if SYSTEM != "Windows":
        return
    try:
        import ctypes
        ctypes.windll.user32.AllowSetForegroundWindow(-1)
    except (AttributeError, OSError):
        pass


def window_titles():
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def collect(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length:
                buffer = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buffer, length + 1)
                found.append((hwnd, buffer.value))
        return True

    user32.EnumWindows(collect, 0)
    return found


def raise_window(hwnd):
    import ctypes

    user32 = ctypes.windll.user32
    user32.keybd_event(0x12, 0, 0, 0)
    user32.keybd_event(0x12, 0, 2, 0)
    user32.ShowWindow(hwnd, 9 if user32.IsIconic(hwnd) else 5)
    user32.BringWindowToTop(hwnd)
    return bool(user32.SetForegroundWindow(hwnd))


def bring_front(*names, seconds: float = 8):
    if SYSTEM != "Windows":
        return
    wanted = [n.lower().removesuffix(".exe").strip(": ") for n in names if n and len(n.strip(": ")) > 1]
    if not wanted:
        return

    def worker():
        try:
            before = {hwnd for hwnd, _ in window_titles()}
        except Exception:
            return
        deadline = time.time() + seconds
        while time.time() < deadline:
            time.sleep(0.4)
            try:
                windows = window_titles()
            except Exception:
                return
            fresh = [(h, t) for h, t in windows if h not in before]
            for pool in (fresh, windows):
                for hwnd, title in pool:
                    lowered = title.lower()
                    if any(name in lowered for name in wanted) and "jarvis" not in lowered:
                        try:
                            raise_window(hwnd)
                        except Exception:
                            pass
                        return

    threading.Thread(target=worker, name="jarvis-focus", daemon=True).start()


def detached(command, shell=False):
    flags = 0
    if SYSTEM == "Windows":
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(
        command,
        shell=shell,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=flags,
        start_new_session=SYSTEM != "Windows",
    )


def launch_url(url: str):
    if SYSTEM == "Windows":
        allow_focus()
        os.startfile(url)
    elif SYSTEM == "Darwin":
        detached(["open", url])
    elif shutil.which("xdg-open"):
        detached(["xdg-open", url])
    else:
        webbrowser.open(url)


def start_menu_match(name: str):
    roots = [Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
             Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
             Path.home() / "Desktop"]
    wanted = name.lower()
    best = None
    for root in roots:
        if not root.exists():
            continue
        for item in root.rglob("*.lnk"):
            stem = item.stem.lower()
            if stem == wanted:
                return item
            if wanted in stem and (best is None or len(stem) < len(best.stem)):
                best = item
    return best


def launch_app(name: str) -> str:
    wanted = name.strip()
    target = ALIASES.get(SYSTEM, {}).get(wanted.lower(), wanted)
    if SYSTEM == "Windows":
        if target.endswith(":"):
            os.startfile(target)
            return target
        if shutil.which(target):
            detached([shutil.which(target)])
            return target
        shortcut = start_menu_match(wanted)
        if shortcut:
            os.startfile(str(shortcut))
            return shortcut.stem
        detached(f'start "" "{target}"', shell=True)
        return target
    if SYSTEM == "Darwin":
        result = shell.run(["open", "-a", target])
        if result.returncode:
            raise RuntimeError(f"'{wanted}' bulunamadı")
        return target
    command = shutil.which(target) or shutil.which(target.lower().replace(" ", "-"))
    if command:
        detached([command])
        return target
    if shutil.which("gtk-launch"):
        detached(["gtk-launch", target.lower()])
        return target
    raise RuntimeError(f"'{wanted}' bulunamadı")


@tool(
    "open_app",
    "Bilgisayarda bir uygulamayı ya da bilinen bir siteyi (youtube, gmail, eba...) açar.",
    group="pc",
    summary=lambda a: a.get("name", ""),
    name=text("Uygulama veya site adı", True),
)
def open_app(ctx, name):
    site = WEBSITES.get(name.strip().lower())
    if site:
        launch_url(site)
        return {"opened": name, "url": site}
    allow_focus()
    opened = launch_app(name)
    bring_front(name, str(opened), Path(str(opened)).stem)
    return {"opened": opened}


@tool(
    "close_app",
    "Çalışan bir uygulamayı kapatır.",
    level="ask",
    group="pc",
    summary=lambda a: a.get("name", ""),
    name=text("Uygulama/süreç adı (chrome, spotify, notepad...)", True),
)
def close_app(ctx, name):
    import psutil

    wanted = ALIASES.get(SYSTEM, {}).get(name.strip().lower(), name.strip()).lower().rstrip(":")
    wanted = wanted.removesuffix(".exe")
    closed = []
    for process in psutil.process_iter(["name", "pid"]):
        label = (process.info["name"] or "").lower().removesuffix(".exe")
        if label and (label == wanted or (len(wanted) > 3 and wanted in label)) and process.pid != os.getpid():
            try:
                process.terminate()
                closed.append(process.info["name"])
            except psutil.Error:
                pass
    if not closed:
        return {"error": f"'{name}' adında çalışan uygulama yok"}
    return {"closed": sorted(set(closed))}


@tool(
    "open_url",
    "Varsayılan tarayıcıda bir adresi açar.",
    group="pc",
    summary=lambda a: a.get("url", ""),
    url=text("Adres", True),
)
def open_url(ctx, url):
    url = url.strip()
    if not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
    launch_url(url)
    return {"opened": url}


@tool(
    "search_in_browser",
    "Tarayıcıda bir sitede arama sayfası açar: google, youtube, spotify, wikipedia, github, maps, trendyol, ceviri...",
    group="pc",
    summary=lambda a: f"{a.get('site', 'google')}: {a.get('query', '')}",
    query=text("Aranacak şey", True),
    site=text("Site (varsayılan google)"),
)
def search_in_browser(ctx, query, site="google"):
    pattern = SEARCHES.get((site or "google").strip().lower(), SEARCHES["google"])
    url = pattern.format(quote_plus(query))
    launch_url(url)
    return {"opened": url}


@tool(
    "open_path",
    "Bir dosya ya da klasörü bilgisayarın kendi uygulamasıyla açar. Göreli yollar Jarvis çalışma klasörüne göredir.",
    group="pc",
    summary=lambda a: a.get("path", ""),
    path=text("Dosya veya klasör yolu", True),
)
def open_path(ctx, path):
    target = locate(path)
    if not target.exists():
        return {"error": f"Bulunamadı: {target}"}
    launch_url(str(target))
    return {"opened": str(target)}
