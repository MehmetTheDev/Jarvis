import os
import time

import psutil


class Telemetry:
    def __init__(self):
        self.last = None
        self.crowd = {"at": 0.0, "rows": []}
        psutil.cpu_percent(interval=None)

    def network(self) -> dict:
        now = time.monotonic()
        try:
            counters = psutil.net_io_counters()
        except Exception:
            counters = None
        if counters is None:
            return {"down": 0, "up": 0}
        current = (now, counters.bytes_recv, counters.bytes_sent)
        previous, self.last = self.last, current
        if not previous or now - previous[0] < 0.05:
            return {"down": 0, "up": 0}
        span = now - previous[0]
        return {
            "down": max(0, round((current[1] - previous[1]) / span)),
            "up": max(0, round((current[2] - previous[2]) / span)),
        }

    def processes(self) -> list:
        if time.monotonic() - self.crowd["at"] < 8 and self.crowd["rows"]:
            return self.crowd["rows"]
        usage = {}
        for process in psutil.process_iter(["name", "memory_info"]):
            memory = process.info.get("memory_info")
            name = (process.info.get("name") or "").removesuffix(".exe")
            if memory and name:
                usage[name] = usage.get(name, 0) + memory.rss
        rows = sorted(usage.items(), key=lambda pair: -pair[1])[:6]
        self.crowd = {"at": time.monotonic(), "rows": [{"name": name, "mb": round(size / 1048576)} for name, size in rows]}
        return self.crowd["rows"]

    def battery(self):
        try:
            state = psutil.sensors_battery()
        except Exception:
            return None
        return {"percent": round(state.percent), "plugged": bool(state.power_plugged)} if state else None

    def read(self, detailed: bool = True) -> dict:
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage(str(os.path.expanduser("~")))
        return {
            "cpu": round(psutil.cpu_percent(interval=None), 1),
            "cores": psutil.cpu_count() or 1,
            "ram": round(memory.percent, 1),
            "ram_used": round((memory.total - memory.available) / 1073741824, 1),
            "ram_total": round(memory.total / 1073741824, 1),
            "disk": round(disk.percent, 1),
            "disk_free": round(disk.free / 1073741824),
            "battery": self.battery(),
            "uptime": round(time.time() - psutil.boot_time()),
            "net": self.network(),
            "processes": self.processes() if detailed else [],
        }
