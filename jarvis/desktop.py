import os
import platform
import shutil
import stat
import subprocess
import sys
import webbrowser
from pathlib import Path

from . import paths, shell

SYSTEM = platform.system()
ASSETS = paths.WEB / "assets"


def browsers() -> list:
    found = []
    if SYSTEM == "Windows":
        for root in filter(None, (os.environ.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData"))):
            found += [
                Path(root) / "Google/Chrome/Application/chrome.exe",
                Path(root) / "Microsoft/Edge/Application/msedge.exe",
                Path(root) / "BraveSoftware/Brave-Browser/Application/brave.exe",
            ]
    elif SYSTEM == "Darwin":
        found += [Path("/Applications") / name for name in (
            "Google Chrome.app/Contents/MacOS/Google Chrome",
            "Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "Brave Browser.app/Contents/MacOS/Brave Browser",
        )]
    else:
        for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"):
            if shutil.which(name):
                found.append(Path(shutil.which(name)))
    return [item for item in found if item.exists()]


def open_window(url: str) -> bool:
    for executable in browsers():
        paths.BROWSER_PROFILE.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.Popen(
                [
                    str(executable),
                    f"--app={url}",
                    "--window-size=1280,860",
                    f"--user-data-dir={paths.BROWSER_PROFILE}",
                    "--autoplay-policy=no-user-gesture-required",
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--disable-features=Translate",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except OSError:
            continue
    return webbrowser.open(url)


def show(url: str, mode: str = "web"):
    if mode == "app":
        return open_window(url)
    return webbrowser.open(url)


def desktop_folder() -> Path:
    probes = []
    if SYSTEM == "Windows":
        probes.append(lambda: shell.powershell("[Environment]::GetFolderPath('Desktop')", timeout=15))
    elif SYSTEM == "Linux" and shutil.which("xdg-user-dir"):
        probes.append(lambda: shell.run(["xdg-user-dir", "DESKTOP"], timeout=15))
    for probe in probes:
        try:
            found = probe().stdout.strip()
        except (OSError, subprocess.SubprocessError):
            continue
        if found and Path(found).is_dir():
            return Path(found)
    if SYSTEM == "Windows":
        for root in filter(None, (os.environ.get("OneDrive"), os.environ.get("OneDriveConsumer"), str(Path.home()))):
            for name in ("Desktop", "Masaüstü"):
                candidate = Path(root) / name
                if candidate.is_dir():
                    return candidate
    folder = Path.home() / "Desktop"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def executable(path: Path):
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def quoted(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def windows_link(link: Path, target: str, arguments: str, folder: str, icon: str = "", hidden: bool = False):
    script = ";".join(filter(None, [
        f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut({quoted(link)})",
        f"$s.TargetPath={quoted(target)}",
        f"$s.Arguments={quoted(arguments)}",
        f"$s.WorkingDirectory={quoted(folder)}",
        f"$s.IconLocation={quoted(icon)}" if icon else "",
        "$s.WindowStyle=7" if hidden else "",
        "$s.Save()",
    ]))
    result = shell.powershell(script, timeout=30)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "Kısayol oluşturulamadı").strip()[:300])


def linux_entry(name: str, command: str, folder: str, icon: str) -> Path:
    body = "\n".join(filter(None, [
        "[Desktop Entry]", "Type=Application", f"Name={name}", f"Exec={command}", f"Path={folder}",
        f"Icon={icon}" if icon else "", "Terminal=false", "Categories=Utility;", "",
    ]))
    written = []
    for place in (desktop_folder(), Path.home() / ".local/share/applications"):
        place.mkdir(parents=True, exist_ok=True)
        entry = place / f"{name}.desktop"
        entry.write_text(body, encoding="utf-8")
        executable(entry)
        written.append(entry)
    return written[0]


def jarvis_shortcut() -> Path:
    desktop = desktop_folder()
    home = str(paths.PACKAGE.parent)
    if SYSTEM == "Windows":
        windowless = Path(sys.executable).with_name("pythonw.exe")
        link = desktop / "Jarvis.lnk"
        windows_link(link, str(windowless if windowless.exists() else sys.executable), "-m jarvis", home, str(ASSETS / "jarvis.ico"))
        return link
    if SYSTEM == "Darwin":
        launcher = desktop / "Jarvis.command"
        launcher.write_text(f'#!/bin/bash\ncd "{home}"\nnohup "{sys.executable}" -m jarvis >/dev/null 2>&1 &\nexit 0\n', encoding="utf-8")
        executable(launcher)
        return launcher
    return linux_entry("Jarvis", f'"{sys.executable}" -m jarvis', home, str(ASSETS / "jarvis.png"))


def command_shortcut(name: str, command: str, folder: Path) -> Path:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    desktop = desktop_folder()
    if SYSTEM == "Windows":
        batch = folder / f"{name}.bat"
        batch.write_text(f'@echo off\r\ncd /d "{folder}"\r\n{command}\r\n', encoding="utf-8")
        link = desktop / f"{name}.lnk"
        windows_link(link, str(batch), "", str(folder))
        return link
    script = folder / f"{name}.sh"
    script.write_text(f'#!/bin/bash\ncd "{folder}"\n{command}\n', encoding="utf-8")
    executable(script)
    if SYSTEM == "Darwin":
        launcher = desktop / f"{name}.command"
        launcher.write_text(f'#!/bin/bash\n"{script}"\n', encoding="utf-8")
        executable(launcher)
        return launcher
    return linux_entry(name, f'"{script}"', str(folder), "")
