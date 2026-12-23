import argparse
import sys
import traceback

from . import __version__, paths


def detached_streams():
    if sys.stdout is not None and sys.stderr is not None:
        return None
    try:
        paths.HOME.mkdir(parents=True, exist_ok=True)
        log = open(paths.HOME / "jarvis.log", "a", encoding="utf-8", buffering=1)
    except OSError:
        import io
        log = io.StringIO()
    if sys.stdout is None:
        sys.stdout = log
    if sys.stderr is None:
        sys.stderr = log
    return log


def alert(message: str):
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, message, "Jarvis", 0x10)
    except Exception:
        pass


def main(argv=None):
    parser = argparse.ArgumentParser(prog="jarvis", description="Jarvis kişisel yapay zekâ asistanı")
    parser.add_argument("command", nargs="?", default="run", choices=["run", "shortcut", "phone", "doctor"])
    parser.add_argument("--no-window", action="store_true", help="Pencere açma, sadece sunucuyu başlat")
    parser.add_argument("--no-lan", action="store_true", help="Telefon bağlantısını kapat")
    parser.add_argument("--port", type=int, help="Masaüstü portu (varsayılan 8765)")
    parser.add_argument("--version", action="version", version=f"Jarvis {__version__}")
    options = parser.parse_args(argv)
    if sys.stdout and hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            pass
    if options.command == "shortcut":
        from .desktop import jarvis_shortcut
        try:
            print(f"Kısayol oluşturuldu: {jarvis_shortcut()}")
        except Exception as exc:
            print(f"Kısayol oluşturulamadı ({exc}). Jarvis'i start.bat / start.sh ile açabilirsin.")
            sys.exit(1)
    elif options.command == "doctor":
        from .doctor import report
        sys.exit(report())
    elif options.command == "phone":
        from . import net
        from .config import Config
        port = (options.port or Config().get("port") or 8765) + 1
        url = f"https://{net.lan_address()}:{port}/?t={Config().access_token()}"
        print(net.qr_text(url))
        print(url)
        print("Not: Jarvis açıkken çalışır; port farklıysa uygulamadaki QR kodu kullan.")
    else:
        from .server import run
        run(window=not options.no_window, lan=False if options.no_lan else None, port=options.port)


def launch():
    log = detached_streams()
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        details = traceback.format_exc()
        print(details, file=sys.stderr)
        if log is not None:
            alert("Jarvis başlatılamadı.\n\n" + details.strip().splitlines()[-1] + f"\n\nAyrıntılar: {paths.HOME / 'jarvis.log'}")
        raise SystemExit(1)


if __name__ == "__main__":
    launch()
