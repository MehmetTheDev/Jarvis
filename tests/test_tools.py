import json
import sqlite3
import time
import zipfile
from datetime import datetime

import pytest

from jarvis import tools
from jarvis.tools.planner import advance


async def call(ctx, tool_name, /, **arguments):
    return json.loads(await tools.run(tool_name, arguments, ctx))


def test_registry_is_consistent():
    registry = tools.load()
    assert len(registry) > 60
    for item in registry.values():
        assert item.level in ("safe", "ask", "critical")
        assert item.description
        for key in item.parameters.get("required", []):
            assert key in item.parameters["properties"]
    for name in ("mail_send", "run_command", "delete_file", "power", "calendar_delete"):
        assert registry[name].level == "critical"


async def test_calculator(ctx):
    assert (await call(ctx, "calculator", expression="2^10 + sqrt(16) * 3"))["result"] == 1036
    assert "error" in await call(ctx, "calculator", expression="__import__('os')")


async def test_missing_and_unknown_arguments(ctx):
    assert "Eksik" in (await call(ctx, "calculator"))["error"]
    assert "error" in await call(ctx, "no_such_tool")
    assert (await call(ctx, "calculator", expression="1+1", junk=1))["result"] == 2


async def test_reminders(ctx):
    added = await call(ctx, "reminder_add", text="Su iç", in_minutes=10, repeat="daily")
    listed = await call(ctx, "reminder_list")
    assert listed["reminders"][0]["id"] == added["id"]
    assert "error" in await call(ctx, "reminder_add", text="x", when="2001-01-01T10:00")
    assert "error" in await call(ctx, "reminder_add", text="x", in_minutes=5, repeat="hourly")
    assert (await call(ctx, "reminder_delete", id=added["id"]))["deleted"]
    assert (await call(ctx, "reminder_list"))["reminders"] == []


def test_repeat_rules():
    friday = datetime(2026, 12, 25, 9, 0).timestamp()
    assert datetime.fromtimestamp(advance(friday, "weekdays")).weekday() == 0
    jan31 = datetime(2027, 1, 31, 8, 0).timestamp()
    assert datetime.fromtimestamp(advance(jan31, "monthly")).day == 28
    assert advance(friday, "") == 0.0


async def test_pomodoro_and_timer(ctx):
    result = await call(ctx, "pomodoro", rounds=2, focus=25, rest=5)
    assert result["reminders"] == 3
    timer = await call(ctx, "set_timer", minutes=1, label="çay")
    assert "çay" in timer["text"]


async def test_todos_notes_memory_expenses(ctx):
    todo = await call(ctx, "todo_add", text="Fizik ödevi", due="2026-12-24")
    await call(ctx, "todo_done", id=todo["id"])
    assert (await call(ctx, "todo_list"))["todos"] == []
    assert (await call(ctx, "todo_list", include_done=True))["todos"][0]["done"] is True
    await call(ctx, "note_add", title="Fikir", body="Ağ atıcı kapsülü")
    assert (await call(ctx, "note_search", query="kapsül"))["notes"]
    await call(ctx, "remember", fact="Okulu Kadıköy'de")
    await call(ctx, "remember", fact="Okulu Kadıköy'de")
    assert len((await call(ctx, "recall"))["facts"]) == 1
    assert (await call(ctx, "forget", match="Kadıköy"))["removed"] == 1
    await call(ctx, "expense_add", amount=120, category="Yemek")
    await call(ctx, "expense_add", amount=30.5, category="yemek")
    summary = await call(ctx, "expense_summary", period="today")
    assert summary["total"] == 150.5 and summary["by_category"][0]["category"] == "yemek"


async def test_timetable_and_study_plan(ctx):
    lessons = [
        {"day": "Pazartesi", "start": "8:30", "end": "09:10", "subject": "Matematik"},
        {"day": "salı", "start": "09:20", "end": "10:00", "subject": "Fizik", "place": "Lab"},
    ]
    assert (await call(ctx, "timetable_set", lessons=lessons, replace=True))["saved"] == 2
    table = (await call(ctx, "timetable_show"))["timetable"]
    assert table["Pazartesi"] == ["08:30-09:10 Matematik"]
    assert "error" in await call(ctx, "timetable_set", lessons=[{"day": "Funday", "start": "1:00", "end": "2:00", "subject": "x"}])
    plan = await call(ctx, "study_plan", subjects=["Türev", "İntegral"], days=3, daily_minutes=100, session_minutes=40, start_date="2027-01-04", reminders=True)
    assert len(plan["plan"]) == 3
    assert plan["reminders"] == 6
    content = open(plan["calendar_file"], encoding="utf-8").read()
    assert content.count("BEGIN:VEVENT") == 6 and "DTSTART:20270104T190000" in content


async def test_documents(ctx):
    body = "# Giriş\nOsmanlı **kuruluş** dönemi.\n- Birinci madde\n- İkinci madde\n1. Sıralı"
    for kind in ("docx", "html", "md", "txt"):
        saved = (await call(ctx, "create_document", title="Tarih Ödevi", content=body, format=kind, open_after=False))["saved"]
        assert saved.endswith(f".{kind}")
        back = await call(ctx, "read_document", path=saved)
        assert "Birinci madde" in back["text"]
    assert "error" in await call(ctx, "create_document", title="x", content="y", format="exe", open_after=False)


async def test_files_and_project(ctx):
    await call(ctx, "write_file", path="notlar/a.txt", content="merhaba")
    assert (await call(ctx, "read_file", path="notlar/a.txt"))["text"] == "merhaba"
    project = await call(ctx, "create_project", name="Oyun", files=[
        {"path": "main.py", "content": "print('hi')"},
        {"path": "../../kacis.py", "content": "x"},
    ])
    assert project["files"] == ["main.py"]
    listing = await call(ctx, "list_files", path="Projeler/Oyun")
    assert listing["items"][0]["name"] == "main.py"


async def test_write_outside_workspace_requires_confirmation(ctx, tmp_path):
    ctx.approve = False
    result = await call(ctx, "write_file", path=str(tmp_path / "out.txt"), content="x")
    assert "error" in result and ctx.asked == ["write_file"]
    assert not (tmp_path / "out.txt").exists()


async def test_reverse_engineer_files(ctx, tmp_path):
    from jarvis import paths

    root = paths.workspace("re")
    (root / "app.py").write_text("import os\nclass Robot:\n    def walk(self):\n        return 'https://example.com/api'\n\ndef main(a, b):\n    pass\n", encoding="utf-8")
    report = await call(ctx, "reverse_engineer", target=str(root / "app.py"))
    assert report["language"] == "python"
    assert report["outline"]["classes"][0] == {"name": "Robot", "methods": ["walk"]}
    assert "main(a, b)" in report["outline"]["functions"]
    with zipfile.ZipFile(root / "app.apk", "w") as archive:
        archive.writestr("AndroidManifest.xml", "x")
        archive.writestr("classes.dex", "dex\n035")
        archive.writestr("lib/arm64-v8a/libflutter.so", "x")
    apk = await call(ctx, "reverse_engineer", target=str(root / "app.apk"))
    assert apk["zip"]["kind"] == "Android APK" and apk["zip"]["engine"] == "Flutter"
    connection = sqlite3.connect(root / "data.db")
    connection.execute("CREATE TABLE users(id INTEGER, name TEXT)")
    connection.execute("INSERT INTO users VALUES (1, 'a')")
    connection.commit()
    connection.close()
    db = await call(ctx, "reverse_engineer", target=str(root / "data.db"))
    assert db["sqlite"]["tables"][0]["rows"] == 1
    (root / "blob.bin").write_bytes(b"\x00\x01binary here http://evil.example/path \x00" * 5)
    blob = await call(ctx, "reverse_engineer", target=str(root / "blob.bin"))
    assert "http://evil.example/path" in blob["strings"]["urls"]
    folder = await call(ctx, "reverse_engineer", target=str(root))
    assert "python" in [row["language"] for row in folder["languages"]]


async def test_reverse_engineer_blocks_private_urls(ctx):
    result = await call(ctx, "reverse_engineer", target="http://127.0.0.1:8765/")
    assert "error" in result


@pytest.mark.parametrize("expression,expected", [("50% * 200", 100), ("pi*0", 0), ("factorial(5)", 120), ("2,5 * 2", 5)])
async def test_calculator_forms(ctx, expression, expected):
    assert (await call(ctx, "calculator", expression=expression))["result"] == expected


async def test_daily_brief_offline_parts(ctx, monkeypatch):
    import jarvis.tools.news as news

    async def nothing(*args):
        return []

    monkeypatch.setattr(news, "headlines", nothing)
    await call(ctx, "reminder_add", text="Toplantı", when=datetime.now().replace(hour=23, minute=58).isoformat(timespec="minutes"))
    brief = await call(ctx, "daily_brief")
    assert brief["reminders"][0]["text"] == "Toplantı" or time.localtime().tm_hour == 23
