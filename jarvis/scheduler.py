import asyncio
import platform
import shutil
import subprocess
import time

from .tools.planner import advance


def notify(title: str, body: str):
    system = platform.system()
    try:
        if system == "Darwin":
            safe = body.replace('"', "'")
            subprocess.Popen(["osascript", "-e", f'display notification "{safe}" with title "{title}" sound name "Glass"'])
        elif system == "Linux" and shutil.which("notify-send"):
            subprocess.Popen(["notify-send", "-a", "Jarvis", title, body])
        elif system == "Windows":
            safe = body.replace("'", "''")
            script = (
                "[Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime]>$null;"
                "$x=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(1);"
                f"$x.GetElementsByTagName('text')[0].AppendChild($x.CreateTextNode('{safe}'))>$null;"
                "$t=[Windows.UI.Notifications.ToastNotification]::new($x);"
                "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Jarvis').Show($t)"
            )
            subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError:
        pass


class Scheduler:
    def __init__(self, store, bus, interval: float = 3.0):
        self.store = store
        self.bus = bus
        self.interval = interval
        self.task = None

    def due(self, now: float = None) -> list:
        now = now or time.time()
        fired = []
        for row in self.store.rows("SELECT id, text, due, repeat FROM reminders WHERE active=1 AND due<=? ORDER BY due", (now,)):
            following = advance(row["due"], row["repeat"]) if row["repeat"] else 0.0
            while following and following <= now:
                following = advance(following, row["repeat"])
            if following:
                self.store.run("UPDATE reminders SET due=? WHERE id=?", (following, row["id"]))
            else:
                self.store.run("UPDATE reminders SET active=0 WHERE id=?", (row["id"],))
            fired.append(row)
        return fired

    def deliver(self, row: dict):
        self.bus.emit({"type": "reminder", "id": row["id"], "text": row["text"], "late": time.time() - row["due"] > 120, "source": self.bus.speaker})
        if not self.bus.count():
            notify("Jarvis", row["text"])

    async def loop(self):
        while True:
            try:
                for row in self.due():
                    self.deliver(row)
            except Exception:
                pass
            await asyncio.sleep(self.interval)

    def start(self):
        if not self.task:
            self.task = asyncio.create_task(self.loop())

    def stop(self):
        if self.task:
            self.task.cancel()
            self.task = None
