import asyncio
import struct

import pytest

from jarvis import hologram, plugins, tools
from jarvis.llm import Call, LLMError, Reply
from jarvis.sentinel import Sentinel
from jarvis.telemetry import Telemetry
from jarvis.tools import markets
from jarvis.tools.missions import protocol_delete, protocol_list, protocol_run, protocol_save

from test_agent import ScriptedBrain, drain, make

FACES = [
    ((0, 0, 0), (0, 1, 0), (1, 1, 0)), ((0, 0, 0), (1, 1, 0), (1, 0, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1)), ((0, 0, 1), (1, 1, 1), (0, 1, 1)),
    ((0, 0, 0), (1, 0, 0), (1, 0, 1)), ((0, 0, 0), (1, 0, 1), (0, 0, 1)), ((0, 1, 0), (0, 1, 1), (1, 1, 1)), ((0, 1, 0), (1, 1, 1), (1, 1, 0)),
    ((0, 0, 0), (0, 0, 1), (0, 1, 1)), ((0, 0, 0), (0, 1, 1), (0, 1, 0)), ((1, 0, 0), (1, 1, 0), (1, 1, 1)), ((1, 0, 0), (1, 1, 1), (1, 0, 1)),
]


def cube(side: float) -> bytes:
    body = b"".join(struct.pack("<12fH", 0, 0, 0, *(v * side for p in face for v in p), 0) for face in FACES)
    return b"\0" * 80 + struct.pack("<I", len(FACES)) + body


async def finish(agent):
    await asyncio.gather(*agent.missions.live.values(), return_exceptions=True)


async def test_mission_runs_in_background_and_reports(cfg, store):
    brain = ScriptedBrain([Reply(calls=[Call("c1", "calculator", {"expression": "6*7"})]), Reply(text="Hazır efendim.")])
    agent, listener = make(cfg, store, brain)
    mission = agent.missions.begin("6 ile 7'yi çarp", "Hesap")
    assert not agent.busy()
    await finish(agent)
    assert mission["status"] == "done" and mission["result"] == "Hazır efendim."
    assert mission["steps"][0]["name"] == "calculator" and mission["steps"][0]["status"] == "done"
    events = drain(listener)
    assert [e for e in events if e["type"] == "mission_done"][0]["text"] == "Hazır efendim."
    assert all(e["mission"] == mission["id"] for e in events if e["type"] == "tool")
    offered = {t["name"] for t in brain.calls[0]["tools"]}
    assert "mission_start" not in offered
    assert store.row("SELECT status FROM missions")["status"] == "done"


async def test_mission_failure_and_cancel(cfg, store):
    class Broken(ScriptedBrain):
        async def reply(self, *args, **kwargs):
            raise LLMError("auth", "bad key", 401)

    agent, listener = make(cfg, store, Broken([]))
    mission = agent.missions.begin("x")
    await finish(agent)
    assert mission["status"] == "failed" and mission["result"]

    class Slow(ScriptedBrain):
        async def reply(self, *args, **kwargs):
            await asyncio.sleep(30)

    agent.brain = Slow([])
    mission = agent.missions.begin("y")
    await asyncio.sleep(0.05)
    assert agent.missions.cancel(mission["id"])
    await finish(agent)
    assert mission["status"] == "stopped" and not agent.missions.cancel(mission["id"])


async def test_mission_respects_confirmation(cfg, store):
    brain = ScriptedBrain([Reply(calls=[Call("c1", "run_command", {"command": "echo hi"})]), Reply(text="ok")])
    agent, listener = make(cfg, store, brain)
    mission = agent.missions.begin("komut çalıştır")
    for _ in range(100):
        await asyncio.sleep(0.01)
        if agent.pending:
            break
    agent.answer(next(iter(agent.pending)), False)
    await finish(agent)
    assert mission["steps"][0]["status"] == "error"


def test_protocols(ctx):
    assert "steps_to_execute_now" in protocol_run(ctx, "Gece protokolünü")
    protocol_save(ctx, "Sinema protokolü", ["Sesi 60 yap", " "])
    assert protocol_list(ctx)["protocols"]["sinema"] == ["Sesi 60 yap"]
    assert protocol_run(ctx, "sinema")["protocol"] == "sinema"
    protocol_delete(ctx, "gece")
    assert "error" in protocol_run(ctx, "gece")


def test_sentinel_waits_and_does_not_repeat(cfg):
    sentinel = Sentinel(cfg, None, None)
    calm = {"cpu": 10, "ram": 40, "disk": 50, "battery": None, "processes": [{"name": "chrome", "mb": 1}]}
    assert sentinel.check(calm) == []
    low = {**calm, "battery": {"percent": 14, "plugged": False}}
    assert sentinel.check(low, 100000)[0]["kind"] == "battery"
    assert sentinel.check(low, 100020) == []
    full = {**calm, "ram": 97}
    assert [len(sentinel.check(full, 200000 + i)) for i in range(4)] == [0, 0, 0, 1]


def test_telemetry_reads():
    reading = Telemetry().read()
    assert 0 <= reading["ram"] <= 100 and reading["processes"] and reading["net"]["down"] >= 0


def test_hologram_cube_measures():
    shape = hologram.build("kutu.stl", cube(20))
    assert shape["size_mm"] == [20, 20, 20] and shape["volume_cm3"] == 8.0
    assert len(shape["points"]) == 8 and max(max(map(abs, p)) for p in shape["points"]) <= 1
    text = "v 0 0 0\nv 10 0 0\nv 0 10 0\nv 0 0 10\nf 1 3 2\nf 1 2 4\nf 2 3 4\nf 1 4 3\n"
    assert hologram.build("a.obj", text.encode())["triangles"] == 4


@pytest.mark.parametrize("name,data", [("a.stl", b"bozuk"), ("a.txt", b""), ("a.obj", b"v 1 2 3\nf 1 2 9"), ("a.stl", b"")])
def test_hologram_rejects_bad_files(name, data):
    with pytest.raises(hologram.ModelError):
        hologram.build(name, data)


def test_market_names_and_digest():
    assert markets.resolve("Gram Altın") == "GOLD" and markets.resolve("DOLAR") == "TRY=X" and markets.resolve("asels.is") == "ASELS.IS"
    payload = {"chart": {"result": [{"meta": {"regularMarketPrice": 110, "currency": "TRY"}, "indicators": {"quote": [{"close": [90, None, 100, 110]}]}}]}}
    row = markets.shape("X", "X", markets.digest(payload))
    assert row["change"] == 10.0 and row["trail"] == [90, 100, 110]


def test_plugins_load_and_isolate_errors(tmp_path, monkeypatch):
    monkeypatch.setattr(plugins, "FOLDER", tmp_path)
    monkeypatch.setattr(plugins, "LOADED", {})
    monkeypatch.setattr(plugins, "ERRORS", {})
    (tmp_path / "zar.py").write_text('from jarvis.tools import tool\n\n@tool("roll_test", "Zar")\ndef roll_test(ctx):\n    return 4\n', encoding="utf-8")
    (tmp_path / "bad.py").write_text("raise RuntimeError('olmadı')", encoding="utf-8")
    (tmp_path / "clash.py").write_text('from jarvis.tools import tool\n\n@tool("get_time", "x")\ndef get_time(ctx):\n    return 0\n', encoding="utf-8")
    original = tools.load()["get_time"]
    assert plugins.load() == {"zar": ["roll_test"]}
    assert set(plugins.ERRORS) == {"bad.py", "clash.py"} and tools.REGISTRY["get_time"] is original
    assert tools.REGISTRY.pop("roll_test").group == "plugin"
