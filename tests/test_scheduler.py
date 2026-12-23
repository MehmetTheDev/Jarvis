import time

from jarvis.bus import Bus
from jarvis.scheduler import Scheduler


def test_due_reminders_fire_once_and_repeat(store):
    now = time.time()
    store.run("INSERT INTO reminders(text, due, repeat, active, created) VALUES (?,?,?,1,?)", ("tek", now - 5, "", now))
    store.run("INSERT INTO reminders(text, due, repeat, active, created) VALUES (?,?,?,1,?)", ("her gün", now - 3 * 86400, "daily", now))
    bus = Bus()
    listener = bus.join("desktop")
    scheduler = Scheduler(store, bus)
    fired = scheduler.due(now)
    for row in fired:
        scheduler.deliver(row)
    assert sorted(r["text"] for r in fired) == ["her gün", "tek"]
    assert listener.queue.qsize() == 2
    assert scheduler.due(now) == []
    daily = store.row("SELECT due, active FROM reminders WHERE text='her gün'")
    assert daily["active"] == 1 and now < daily["due"] <= now + 86400
    assert store.row("SELECT active FROM reminders WHERE text='tek'")["active"] == 0
