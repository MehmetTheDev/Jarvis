import asyncio
import itertools
import time

_ids = itertools.count(1)


class Listener:
    def __init__(self, kind: str):
        self.id = f"{kind}-{next(_ids)}"
        self.kind = kind
        self.queue = asyncio.Queue(maxsize=500)
        self.since = time.time()

    def push(self, event: dict):
        try:
            self.queue.put_nowait(event)
        except asyncio.QueueFull:
            try:
                self.queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
            self.queue.put_nowait(event)


class Bus:
    def __init__(self):
        self.listeners = {}
        self.speaker = ""

    def join(self, kind: str) -> Listener:
        listener = Listener(kind)
        self.listeners[listener.id] = listener
        return listener

    def leave(self, listener: Listener):
        self.listeners.pop(listener.id, None)

    def count(self, kind: str = None) -> int:
        return sum(1 for item in self.listeners.values() if kind is None or item.kind == kind)

    def emit(self, event: dict, target: str = None):
        for listener in list(self.listeners.values()):
            if target is None or listener.id == target:
                listener.push(event)
