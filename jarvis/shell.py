import locale
import platform
import subprocess

WINDOWS = platform.system() == "Windows"


def codepages():
    pages = ["utf-8"]
    if WINDOWS:
        try:
            import ctypes
            pages.append(f"cp{ctypes.windll.kernel32.GetOEMCP()}")
            pages.append(f"cp{ctypes.windll.kernel32.GetACP()}")
        except (AttributeError, OSError):
            pass
    pages.append(locale.getpreferredencoding(False) or "utf-8")
    return pages


def decode(data) -> str:
    if data is None:
        return ""
    if isinstance(data, str):
        return data
    for page in codepages():
        try:
            return data.decode(page)
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("utf-8", errors="replace")


def run(command, **options) -> subprocess.CompletedProcess:
    options.pop("text", None)
    options.pop("encoding", None)
    options.pop("errors", None)
    options.setdefault("capture_output", True)
    if WINDOWS:
        options.setdefault("creationflags", getattr(subprocess, "CREATE_NO_WINDOW", 0))
    result = subprocess.run(command, **options)
    result.stdout = decode(result.stdout)
    result.stderr = decode(result.stderr)
    return result


def powershell(script: str, **options) -> subprocess.CompletedProcess:
    prefix = "try{[Console]::OutputEncoding=[System.Text.Encoding]::UTF8}catch{};"
    return run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", prefix + script], **options)
