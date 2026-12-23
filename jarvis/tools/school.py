import html
import re
import uuid
from datetime import date, datetime, timedelta, timezone

from . import flag, integer, listing, text, tool
from .common import clip, filename, locate
from .. import paths

DAYS = {
    "pazartesi": 0, "monday": 0, "salı": 1, "sali": 1, "tuesday": 1, "çarşamba": 2, "carsamba": 2, "wednesday": 2,
    "perşembe": 3, "persembe": 3, "thursday": 3, "cuma": 4, "friday": 4, "cumartesi": 5, "saturday": 5,
    "pazar": 6, "sunday": 6,
}
DAY_NAMES = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
LESSON = {
    "type": "object",
    "properties": {
        "day": {"type": "string", "description": "Gün adı (Pazartesi...)"},
        "start": {"type": "string", "description": "HH:MM"},
        "end": {"type": "string", "description": "HH:MM"},
        "subject": {"type": "string"},
        "place": {"type": "string"},
    },
    "required": ["day", "start", "end", "subject"],
}
EVENT = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "start": {"type": "string", "description": "ISO yerel zaman"},
        "end": {"type": "string", "description": "ISO yerel zaman"},
        "description": {"type": "string"},
    },
    "required": ["title", "start"],
}


def day_index(value) -> int:
    if isinstance(value, int) or str(value).isdigit():
        return int(value) % 7
    key = str(value).strip().lower()
    if key not in DAYS:
        raise ValueError(f"Gün anlaşılamadı: {value}")
    return DAYS[key]


def hhmm(value: str) -> str:
    match = re.fullmatch(r"(\d{1,2})[:.](\d{2})", str(value).strip())
    if not match or int(match.group(1)) > 23 or int(match.group(2)) > 59:
        raise ValueError(f"Saat HH:MM olmalı: {value}")
    return f"{int(match.group(1)):02d}:{match.group(2)}"


@tool(
    "timetable_set",
    "Haftalık ders programına dersleri kaydeder. replace=true ise eski program silinir.",
    group="school",
    summary=lambda a: f"{len(a.get('lessons') or [])} ders",
    lessons=listing("Dersler", items=LESSON, required=True),
    replace=flag("Eski programı sil"),
)
def timetable_set(ctx, lessons, replace=False):
    rows = []
    for lesson in lessons:
        rows.append((day_index(lesson["day"]), hhmm(lesson["start"]), hhmm(lesson["end"]), lesson["subject"].strip(), (lesson.get("place") or "").strip()))
    if replace:
        ctx.store.run("DELETE FROM timetable")
    for row in rows:
        ctx.store.run("INSERT INTO timetable(day, start, finish, subject, place) VALUES (?,?,?,?,?)", row)
    return {"saved": len(rows)}


@tool(
    "timetable_show",
    "Ders programını gösterir; gün verilirse sadece o gün.",
    group="school",
    day=text("Gün (isteğe bağlı, 'bugün' / 'yarın' da olur)"),
)
def timetable_show(ctx, day=""):
    query, params = "SELECT day, start, finish, subject, place FROM timetable", ()
    if day:
        key = day.strip().lower()
        index = date.today().weekday() if key in ("bugün", "bugun", "today") else (
            (date.today().weekday() + 1) % 7 if key in ("yarın", "yarin", "tomorrow") else day_index(day))
        query, params = query + " WHERE day=?", (index,)
    rows = ctx.store.rows(query + " ORDER BY day, start", params)
    table = {}
    for row in rows:
        table.setdefault(DAY_NAMES[row["day"]], []).append(f"{row['start']}-{row['finish']} {row['subject']}" + (f" ({row['place']})" if row["place"] else ""))
    return {"timetable": table} if table else {"timetable": {}, "note": "Ders programı boş"}


@tool("timetable_clear", "Ders programını tamamen siler.", level="ask", group="school")
def timetable_clear(ctx):
    return {"removed": ctx.store.run("DELETE FROM timetable")}


def ics_stamp(value: str) -> str:
    moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if moment.tzinfo:
        moment = moment.astimezone().replace(tzinfo=None)
    return moment.strftime("%Y%m%dT%H%M%S")


def ics_escape(value: str) -> str:
    return (value or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def write_ics(events: list, name: str) -> str:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Jarvis//TR", "CALSCALE:GREGORIAN"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for event in events:
        start = datetime.fromisoformat(str(event["start"]))
        end = event.get("end") or (start + timedelta(hours=1)).isoformat()
        lines += [
            "BEGIN:VEVENT",
            f"UID:{uuid.uuid4()}@jarvis",
            f"DTSTAMP:{stamp}",
            f"DTSTART:{ics_stamp(event['start'])}",
            f"DTEND:{ics_stamp(end)}",
            f"SUMMARY:{ics_escape(event['title'])}",
            f"DESCRIPTION:{ics_escape(event.get('description', ''))}",
            "BEGIN:VALARM", "TRIGGER:-PT10M", "ACTION:DISPLAY", f"DESCRIPTION:{ics_escape(event['title'])}", "END:VALARM",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    target = paths.workspace("Takvim") / (filename(name, "plan") + ".ics")
    target.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
    return str(target)


@tool(
    "export_ics",
    "Etkinlikleri her takvim uygulamasının açabildiği .ics dosyasına yazar.",
    group="school",
    summary=lambda a: f"{len(a.get('events') or [])} etkinlik",
    events=listing("Etkinlikler", items=EVENT, required=True),
    name=text("Dosya adı"),
)
def export_ics(ctx, events, name="takvim"):
    return {"saved": write_ics(events, name), "count": len(events)}


@tool(
    "study_plan",
    "Sınava/konulara göre günlük çalışma planı çıkarır; istenirse hatırlatıcı ve .ics takvim dosyası oluşturur.",
    group="school",
    summary=lambda a: ", ".join(a.get("subjects") or []),
    subjects=listing("Dersler/konular", required=True),
    days=integer("Kaç gün (varsayılan 7)"),
    daily_minutes=integer("Günlük toplam dakika (varsayılan 120)"),
    session_minutes=integer("Bir oturum dakika (varsayılan 40)"),
    start_time=text("Başlangıç saati HH:MM (varsayılan 19:00)"),
    start_date=text("Başlangıç günü YYYY-MM-DD (varsayılan yarın)"),
    reminders=flag("Her oturum için hatırlatıcı kur"),
)
def study_plan(ctx, subjects, days=7, daily_minutes=120, session_minutes=40, start_time="19:00", start_date="", reminders=False):
    subjects = [item.strip() for item in subjects if str(item).strip()]
    if not subjects:
        return {"error": "Konu yok"}
    days = max(1, min(int(days or 7), 60))
    session = max(15, min(int(session_minutes or 40), 120))
    count = max(1, int(daily_minutes or 120) // (session + 10) or 1)
    first = date.fromisoformat(start_date) if start_date else date.today() + timedelta(days=1)
    hour, minute = map(int, hhmm(start_time or "19:00").split(":"))
    plan, events, cursor = [], [], 0
    for offset in range(days):
        today = first + timedelta(days=offset)
        moment = datetime(today.year, today.month, today.day, hour, minute)
        slots = []
        for _ in range(count):
            subject = subjects[cursor % len(subjects)]
            cursor += 1
            review = offset >= 2 and offset % 3 == 2
            title = f"{subject}" + (" (tekrar)" if review else "")
            finish = moment + timedelta(minutes=session)
            slots.append(f"{moment:%H:%M}-{finish:%H:%M} {title}")
            events.append({"title": f"Çalışma: {title}", "start": moment.isoformat(), "end": finish.isoformat()})
            moment = finish + timedelta(minutes=10)
        plan.append({"date": f"{today:%d.%m.%Y} {DAY_NAMES[today.weekday()]}", "sessions": slots})
    ics = write_ics(events, f"calisma-plani-{first:%Y%m%d}")
    if reminders:
        from .planner import schedule
        for event in events:
            schedule(ctx.store, event["title"], datetime.fromisoformat(event["start"]).timestamp())
    return {"plan": plan, "calendar_file": ics, "reminders": len(events) if reminders else 0}


def markdown_html(source: str, title: str) -> str:
    out, listing_open = [], False
    for line in source.splitlines():
        stripped = line.strip()
        bullet = re.match(r"^[-*•]\s+(.*)", stripped) or re.match(r"^\d+[.)]\s+(.*)", stripped)
        if bullet and not listing_open:
            out.append("<ul>")
            listing_open = True
        if not bullet and listing_open:
            out.append("</ul>")
            listing_open = False
        body = html.escape(bullet.group(1) if bullet else stripped)
        body = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", body)
        body = re.sub(r"\*(.+?)\*", r"<i>\1</i>", body)
        heading = re.match(r"^(#{1,3})\s+(.*)", stripped)
        if heading:
            level = len(heading.group(1))
            out.append(f"<h{level}>{html.escape(heading.group(2))}</h{level}>")
        elif bullet:
            out.append(f"<li>{body}</li>")
        elif stripped:
            out.append(f"<p>{body}</p>")
    if listing_open:
        out.append("</ul>")
    style = "body{font-family:Georgia,serif;max-width:760px;margin:40px auto;line-height:1.6;padding:0 20px}h1,h2,h3{font-family:Arial,sans-serif}"
    return f"<!doctype html><html lang=\"tr\"><meta charset=\"utf-8\"><title>{html.escape(title)}</title><style>{style}</style><body><h1>{html.escape(title)}</h1>{''.join(out)}</body></html>"


def write_docx(target, title: str, content: str):
    from docx import Document
    from docx.shared import Pt

    document = Document()
    document.styles["Normal"].font.name = "Calibri"
    document.styles["Normal"].font.size = Pt(11)
    document.add_heading(title, 0)
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)", stripped)
        bullet = re.match(r"^[-*•]\s+(.*)", stripped)
        numbered = re.match(r"^\d+[.)]\s+(.*)", stripped)
        if heading:
            document.add_heading(heading.group(2), len(heading.group(1)))
            continue
        paragraph = document.add_paragraph(style="List Bullet" if bullet else "List Number" if numbered else None)
        body = (bullet or numbered).group(1) if (bullet or numbered) else stripped
        for piece in re.split(r"(\*\*.+?\*\*)", body):
            if piece.startswith("**") and piece.endswith("**") and len(piece) > 4:
                paragraph.add_run(piece[2:-2]).bold = True
            elif piece:
                paragraph.add_run(piece)
    document.save(target)


@tool(
    "create_document",
    "Ödev, rapor, özet, dilekçe gibi belgeleri dosya olarak oluşturur (docx, md, html, txt). "
    "İçeriği markdown başlık/madde işaretleriyle yaz. Dosya Jarvis/Belgeler klasörüne kaydedilir.",
    group="school",
    summary=lambda a: f"{a.get('title', '')}.{a.get('format') or 'docx'}",
    title=text("Başlık", True),
    content=text("İçerik (markdown)", True),
    format=text("docx | md | html | txt (varsayılan docx)"),
    open_after=flag("Oluşunca aç"),
)
def create_document(ctx, title, content, format="docx", open_after=True):
    kind = (format or "docx").lower().strip(". ")
    if kind not in ("docx", "md", "html", "txt"):
        return {"error": "Desteklenen biçimler: docx, md, html, txt"}
    target = paths.workspace("Belgeler") / f"{filename(title, 'belge')}.{kind}"
    if kind == "docx":
        write_docx(target, title, content)
    elif kind == "html":
        target.write_text(markdown_html(content, title), encoding="utf-8")
    elif kind == "md":
        target.write_text(f"# {title}\n\n{content}\n", encoding="utf-8")
    else:
        target.write_text(f"{title}\n\n{re.sub(r'[*#]', '', content)}\n", encoding="utf-8")
    if open_after:
        try:
            from .apps import launch_url
            launch_url(str(target))
        except Exception:
            pass
    return {"saved": str(target)}


@tool(
    "read_document",
    "PDF, Word (docx) ya da metin dosyasını okur; ödev föyü, kitap bölümü gibi şeyler için.",
    group="school",
    summary=lambda a: a.get("path", ""),
    path=text("Dosya yolu", True),
    max_chars=integer("En fazla karakter (varsayılan 12000)"),
)
def read_document(ctx, path, max_chars=12000):
    target = locate(path)
    if not target.is_file():
        return {"error": f"Dosya yok: {target}"}
    suffix = target.suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(str(target))
        content = "\n".join((page.extract_text() or "") for page in reader.pages[:60])
        pages = len(reader.pages)
    elif suffix == ".docx":
        from docx import Document
        content = "\n".join(p.text for p in Document(str(target)).paragraphs)
        pages = None
    else:
        content = target.read_text(encoding="utf-8", errors="replace")
        pages = None
    return {"path": str(target), "pages": pages, "text": clip(content, max(1000, min(int(max_chars or 12000), 60000)))}
