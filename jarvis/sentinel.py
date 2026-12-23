import asyncio
import time

MESSAGES = {
    "tr": {
        "battery": "Efendim, pil yüzde {value} seviyesine indi. Şarja takmanızı öneririm.",
        "disk": "Efendim, disk yüzde {value} dolu. Yer açmak isterseniz büyük dosyaları bulabilirim.",
        "memory": "Efendim, bellek bir süredir yüzde {value} dolu. En çok yer kaplayan: {top}.",
        "cpu": "Efendim, işlemci bir süredir yüzde {value} yükte çalışıyor.",
    },
    "en": {
        "battery": "Sir, the battery is down to {value} percent. I suggest plugging in.",
        "disk": "Sir, the disk is {value} percent full. I can look for large files if you wish.",
        "memory": "Sir, memory has been {value} percent full for a while. The heaviest program is {top}.",
        "cpu": "Sir, the processor has been running at {value} percent for a while.",
    },
}

COOLDOWN = {"battery": 1200, "disk": 86400, "memory": 3600, "cpu": 3600}
PATIENCE = {"battery": 1, "disk": 1, "memory": 4, "cpu": 6}


class Sentinel:
    def __init__(self, cfg, bus, telemetry, interval: float = 20.0):
        self.cfg = cfg
        self.bus = bus
        self.telemetry = telemetry
        self.interval = interval
        self.streak = {}
        self.told = {}
        self.task = None

    def judge(self, reading: dict) -> dict:
        battery = reading.get("battery") or {}
        found = {}
        if battery and not battery["plugged"] and battery["percent"] <= 20:
            found["battery"] = battery["percent"]
        if reading["disk"] >= 94:
            found["disk"] = reading["disk"]
        if reading["ram"] >= 93:
            found["memory"] = reading["ram"]
        if reading["cpu"] >= 95:
            found["cpu"] = reading["cpu"]
        return found

    def check(self, reading: dict, now: float = None) -> list:
        now = now or time.time()
        found = self.judge(reading)
        notices = []
        for kind in PATIENCE:
            if kind not in found:
                self.streak[kind] = 0
                continue
            self.streak[kind] = self.streak.get(kind, 0) + 1
            if self.streak[kind] < PATIENCE[kind] or now - self.told.get(kind, 0) < COOLDOWN[kind]:
                continue
            self.told[kind] = now
            top = reading["processes"][0]["name"] if reading.get("processes") else "?"
            lang = "en" if self.cfg.get("language") == "en" else "tr"
            notices.append({"kind": kind, "text": MESSAGES[lang][kind].format(value=round(found[kind]), top=top)})
        return notices

    async def loop(self):
        while True:
            await asyncio.sleep(self.interval)
            if not self.cfg.get("sentinel", True) or not self.bus.count():
                continue
            try:
                reading = await asyncio.to_thread(self.telemetry.read)
                for notice in self.check(reading):
                    self.bus.emit({"type": "notice", "source": self.bus.speaker, **notice})
            except Exception:
                continue

    def start(self):
        if not self.task:
            self.task = asyncio.create_task(self.loop())

    def stop(self):
        if self.task:
            self.task.cancel()
            self.task = None
