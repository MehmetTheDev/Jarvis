import calendar
import time
from datetime import datetime, timedelta

from . import flag, integer, number, text, tool

REPEATS = ("daily", "weekdays", "weekly", "monthly")


def epoch(when=None, minutes=None) -> float:
    if minutes not in (None, ""):
        return time.time() + float(minutes) * 60
    if not when:
        raise ValueError("Zaman gerekli: 'when' ya da 'in_minutes'")
    moment = datetime.fromisoformat(str(when).strip().replace("Z", "+00:00"))
    return (moment if moment.tzinfo else moment.astimezone()).timestamp()


def advance(due: float, repeat: str) -> float:
    moment = datetime.fromtimestamp(due)
    if repeat == "daily":
        moment += timedelta(days=1)
    elif repeat == "weekdays":
        moment += timedelta(days=1)
        while moment.weekday() >= 5:
            moment += timedelta(days=1)
    elif repeat == "weekly":
        moment += timedelta(days=7)
    elif repeat == "monthly":
        year, month = (moment.year + 1, 1) if moment.month == 12 else (moment.year, moment.month + 1)
        moment = moment.replace(year=year, month=month, day=min(moment.day, calendar.monthrange(year, month)[1]))
    else:
        return 0.0
    return moment.timestamp()


def clock(stamp: float) -> str:
    return datetime.fromtimestamp(stamp).strftime("%Y-%m-%d %H:%M")


def schedule(store, label: str, due: float, repeat: str = "") -> dict:
    ident = store.run("INSERT INTO reminders(text, due, repeat, active, created) VALUES (?,?,?,1,?)", (label, due, repeat, time.time()))
    return {"id": ident, "text": label, "due": clock(due), "repeat": repeat or None}


@tool(
    "reminder_add",
    "Hatırlatıcı kurar. Zamanı yerel saatle ISO olarak (when) ya da şimdiden kaç dakika sonra (in_minutes) ver. "
    "repeat: daily, weekdays, weekly, monthly.",
    summary=lambda a: f"{a.get('text', '')} · {a.get('when') or str(a.get('in_minutes', '')) + ' dk'}",
    text=text("Hatırlatılacak şey", True),
    when=text("Örn. 2026-12-22T09:30"),
    in_minutes=number("Kaç dakika sonra"),
    repeat=text("daily | weekdays | weekly | monthly"),
)
def reminder_add(ctx, text, when=None, in_minutes=None, repeat=""):
    repeat = (repeat or "").strip().lower()
    if repeat and repeat not in REPEATS:
        return {"error": "Geçersiz tekrar"}
    due = epoch(when, in_minutes)
    if due < time.time() - 30:
        return {"error": "Bu zaman geçmişte kaldı"}
    return schedule(ctx.store, text, due, repeat)


@tool("reminder_list", "Bekleyen hatırlatıcıları listeler.")
def reminder_list(ctx):
    rows = ctx.store.rows("SELECT id, text, due, repeat FROM reminders WHERE active=1 ORDER BY due")
    return {"reminders": [{"id": r["id"], "text": r["text"], "due": clock(r["due"]), "repeat": r["repeat"] or None} for r in rows]}


@tool(
    "reminder_delete",
    "Hatırlatıcıyı iptal eder.",
    summary=lambda a: f"#{a.get('id')}",
    id=integer("Hatırlatıcı id", True),
)
def reminder_delete(ctx, id):
    changed = ctx.store.run("UPDATE reminders SET active=0 WHERE id=?", (int(id),))
    return {"deleted": bool(changed)}


@tool(
    "set_timer",
    "Zamanlayıcı kurar (örn. makarna için 10 dakika).",
    summary=lambda a: f"{a.get('minutes')} dk",
    minutes=number("Dakika", True),
    label=text("Ne için"),
)
def set_timer(ctx, minutes, label=""):
    minutes = float(minutes)
    if minutes <= 0:
        return {"error": "Süre pozitif olmalı"}
    shown = label or f"{minutes:g} dakikalık zamanlayıcı bitti"
    return schedule(ctx.store, f"⏱ {shown}", time.time() + minutes * 60)


@tool(
    "pomodoro",
    "Odaklanma oturumu kurar: çalışma ve mola hatırlatıcıları.",
    summary=lambda a: f"{a.get('rounds') or 4} tur",
    rounds=integer("Tur sayısı (varsayılan 4)"),
    focus=integer("Çalışma dakikası (25)"),
    rest=integer("Mola dakikası (5)"),
    topic=text("Neye çalışılacak"),
)
def pomodoro(ctx, rounds=4, focus=25, rest=5, topic=""):
    rounds, focus, rest = max(1, min(int(rounds or 4), 8)), max(5, int(focus or 25)), max(1, int(rest or 5))
    start = time.time()
    plan = []
    subject = f" ({topic})" if topic else ""
    for index in range(rounds):
        work_end = start + focus * 60
        last = index == rounds - 1
        plan.append(schedule(ctx.store, f"🍅 {index + 1}. tur bitti{subject}" + ("" if last else f", {rest} dk mola"), work_end))
        if not last:
            plan.append(schedule(ctx.store, f"Mola bitti, {index + 2}. tura başla{subject}", work_end + rest * 60))
        start = work_end + rest * 60
    return {"rounds": rounds, "ends": plan[-1]["due"], "reminders": len(plan)}


@tool(
    "todo_add",
    "Yapılacaklar listesine ekler.",
    summary=lambda a: a.get("text", ""),
    text=text("Görev", True),
    due=text("Son tarih (isteğe bağlı, YYYY-MM-DD)"),
)
def todo_add(ctx, text, due=""):
    ident = ctx.store.run("INSERT INTO todos(text, due, done, created) VALUES (?,?,0,?)", (text, due or "", time.time()))
    return {"id": ident, "text": text, "due": due or None}


@tool(
    "todo_list",
    "Yapılacakları listeler.",
    include_done=flag("Bitenler de gelsin mi"),
)
def todo_list(ctx, include_done=False):
    query = "SELECT id, text, due, done FROM todos" + ("" if include_done else " WHERE done=0") + " ORDER BY done, COALESCE(NULLIF(due,''),'9999'), id"
    return {"todos": [{**row, "done": bool(row["done"])} for row in ctx.store.rows(query)]}


@tool(
    "todo_done",
    "Görevi tamamlandı olarak işaretler.",
    summary=lambda a: f"#{a.get('id')}",
    id=integer("Görev id", True),
)
def todo_done(ctx, id):
    return {"done": bool(ctx.store.run("UPDATE todos SET done=1 WHERE id=?", (int(id),)))}


@tool(
    "todo_delete",
    "Görevi listeden siler.",
    summary=lambda a: f"#{a.get('id')}",
    id=integer("Görev id", True),
)
def todo_delete(ctx, id):
    return {"deleted": bool(ctx.store.run("DELETE FROM todos WHERE id=?", (int(id),)))}


@tool(
    "note_add",
    "Not kaydeder.",
    summary=lambda a: a.get("title", ""),
    title=text("Başlık", True),
    body=text("İçerik", True),
)
def note_add(ctx, title, body):
    return {"id": ctx.store.run("INSERT INTO notes(title, body, created) VALUES (?,?,?)", (title, body, time.time())), "title": title}


@tool(
    "note_search",
    "Notlarda arar; boş sorgu son notları getirir.",
    summary=lambda a: a.get("query", ""),
    query=text("Aranacak kelime"),
)
def note_search(ctx, query=""):
    like = f"%{query}%"
    rows = ctx.store.rows(
        "SELECT id, title, body, created FROM notes WHERE title LIKE ? OR body LIKE ? ORDER BY id DESC LIMIT 15", (like, like)
    )
    return {"notes": [{**row, "created": clock(row["created"])} for row in rows]}


@tool(
    "remember",
    "Kullanıcı hakkında kalıcı bir bilgiyi hafızaya yazar (adı, okulu, sevdiği şeyler, alışkanlıkları). "
    "Kullanıcı 'unutma', 'aklında tut' dediğinde ya da önemli bir bilgi verdiğinde kullan.",
    summary=lambda a: a.get("fact", ""),
    fact=text("Kısa ve net bilgi", True),
)
def remember(ctx, fact):
    ctx.store.run("INSERT OR IGNORE INTO facts(fact, created) VALUES (?,?)", (fact.strip(), time.time()))
    return {"remembered": fact}


@tool("recall", "Hafızadaki kullanıcı bilgilerini listeler.")
def recall(ctx):
    return {"facts": ctx.store.rows("SELECT id, fact FROM facts ORDER BY id")}


@tool(
    "forget",
    "Hafızadan bir bilgiyi siler (id ya da içerdiği kelime ile).",
    summary=lambda a: str(a.get("id") or a.get("match") or ""),
    id=integer("Bilgi id"),
    match=text("Bilginin içinde geçen kelime"),
)
def forget(ctx, id=None, match=""):
    if id:
        removed = ctx.store.run("DELETE FROM facts WHERE id=?", (int(id),))
    elif match:
        removed = ctx.store.run("DELETE FROM facts WHERE fact LIKE ?", (f"%{match}%",))
    else:
        return {"error": "id ya da match gerekli"}
    return {"removed": removed}


@tool(
    "expense_add",
    "Harcama kaydeder.",
    summary=lambda a: f"{a.get('amount')} · {a.get('category', '')}",
    amount=number("Tutar (TL)", True),
    category=text("Kategori (yemek, ulaşım, oyun...)", True),
    note=text("Not"),
)
def expense_add(ctx, amount, category, note=""):
    ident = ctx.store.run(
        "INSERT INTO expenses(amount, category, note, created) VALUES (?,?,?,?)",
        (float(amount), category.strip().lower(), note or "", time.time()),
    )
    return {"id": ident, "amount": float(amount), "category": category}


@tool(
    "expense_summary",
    "Harcamaları özetler.",
    summary=lambda a: a.get("period") or "month",
    period=text("today | week | month | year (varsayılan month)"),
)
def expense_summary(ctx, period="month"):
    now = datetime.now()
    starts = {
        "today": now.replace(hour=0, minute=0, second=0, microsecond=0),
        "week": (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0),
        "month": now.replace(day=1, hour=0, minute=0, second=0, microsecond=0),
        "year": now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0),
    }
    since = starts.get((period or "month").lower(), starts["month"]).timestamp()
    rows = ctx.store.rows(
        "SELECT category, SUM(amount) AS total, COUNT(*) AS count FROM expenses WHERE created>=? GROUP BY category ORDER BY total DESC",
        (since,),
    )
    return {"period": period or "month", "total": round(sum(r["total"] for r in rows), 2), "by_category": rows}


@tool(
    "daily_brief",
    "Günün özeti: tarih, hava, takvim, hatırlatıcılar, görevler, ders programı ve önemli haberler. 'Günaydın' gibi isteklerde kullan.",
)
async def daily_brief(ctx):
    from . import calendar as google
    from .news import headlines
    from .weather import forecast

    now = datetime.now()
    end = now.replace(hour=23, minute=59, second=59).timestamp()
    brief = {
        "now": now.strftime("%A %d.%m.%Y %H:%M"),
        "reminders": [
            {"text": r["text"], "at": clock(r["due"])}
            for r in ctx.store.rows("SELECT text, due FROM reminders WHERE active=1 AND due<=? ORDER BY due", (end,))
        ],
        "todos": [r["text"] for r in ctx.store.rows("SELECT text FROM todos WHERE done=0 ORDER BY id LIMIT 8")],
        "lessons": ctx.store.rows(
            "SELECT start, finish, subject, place FROM timetable WHERE day=? ORDER BY start", (now.weekday(),)
        ),
    }
    city = ctx.cfg.get("city")
    if city:
        try:
            brief["weather"] = await forecast(city, 1)
        except Exception as exc:
            brief["weather"] = {"error": str(exc)}
    if google.linked(ctx.cfg):
        try:
            brief["events"] = await google.upcoming(ctx.cfg, 1, 10)
        except Exception as exc:
            brief["events"] = {"error": str(exc)}
    try:
        brief["news"] = [item["title"] for item in await headlines(ctx.cfg.get("news.region") or "tr", "gundem", 4)]
    except Exception:
        brief["news"] = []
    return brief
