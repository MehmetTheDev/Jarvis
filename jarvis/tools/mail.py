import email
import imaplib
import re
import smtplib
import ssl
from contextlib import contextmanager
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr

from bs4 import BeautifulSoup

from . import integer, text, tool
from .common import clip

PRESETS = {
    "gmail.com": ("imap.gmail.com", 993, "smtp.gmail.com", 465),
    "googlemail.com": ("imap.gmail.com", 993, "smtp.gmail.com", 465),
    "outlook.com": ("outlook.office365.com", 993, "smtp-mail.outlook.com", 587),
    "hotmail.com": ("outlook.office365.com", 993, "smtp-mail.outlook.com", 587),
    "live.com": ("outlook.office365.com", 993, "smtp-mail.outlook.com", 587),
    "yahoo.com": ("imap.mail.yahoo.com", 993, "smtp.mail.yahoo.com", 465),
    "icloud.com": ("imap.mail.me.com", 993, "smtp.mail.me.com", 587),
    "me.com": ("imap.mail.me.com", 993, "smtp.mail.me.com", 587),
    "yandex.com": ("imap.yandex.com", 993, "smtp.yandex.com", 465),
    "yandex.com.tr": ("imap.yandex.com", 993, "smtp.yandex.com", 465),
}


def account(cfg) -> dict:
    mail = cfg.get("mail", {}) or {}
    address = (mail.get("address") or "").strip()
    password = cfg.secret("mail_password")
    if not address or not password:
        raise RuntimeError("Mail hesabı ayarlanmamış. Ayarlar > Hesaplar bölümünden adres ve uygulama şifresi girilmeli.")
    preset = PRESETS.get(address.split("@")[-1].lower(), ("", 993, "", 465))
    resolved = {
        "address": address,
        "password": password.replace(" ", "") if "gmail" in preset[0] else password,
        "imap_host": mail.get("imap_host") or preset[0],
        "imap_port": int(mail.get("imap_port") or preset[1]),
        "smtp_host": mail.get("smtp_host") or preset[2],
        "smtp_port": int(mail.get("smtp_port") or preset[3]),
    }
    if not resolved["imap_host"] or not resolved["smtp_host"]:
        raise RuntimeError("Bu mail sağlayıcısı için IMAP/SMTP sunucusu ayarlardan girilmeli.")
    return resolved


@contextmanager
def inbox(conf, folder="INBOX"):
    box = imaplib.IMAP4_SSL(conf["imap_host"], conf["imap_port"], timeout=30)
    try:
        box.login(conf["address"], conf["password"])
        box.select(folder)
        yield box
    finally:
        try:
            box.logout()
        except Exception:
            pass


def header(value) -> str:
    if not value:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return str(value)


def body(message) -> str:
    plain, html = "", ""
    for part in message.walk():
        kind = part.get_content_type()
        if part.get_content_disposition() == "attachment" or kind not in ("text/plain", "text/html"):
            continue
        payload = part.get_payload(decode=True)
        if payload is None:
            continue
        content = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
        if kind == "text/plain" and not plain:
            plain = content
        elif kind == "text/html" and not html:
            html = content
    if plain.strip():
        return plain.strip()
    return BeautifulSoup(html, "html.parser").get_text("\n", strip=True) if html else ""


def attachments(message) -> list:
    return [header(part.get_filename()) for part in message.walk() if part.get_content_disposition() == "attachment"]


def load(box, uid: str):
    status, parts = box.uid("fetch", str(uid).encode(), "(BODY.PEEK[])")
    if status != "OK" or not parts or not isinstance(parts[0], tuple):
        return None
    return email.message_from_bytes(parts[0][1])


def overview(uid, message) -> dict:
    return {
        "uid": uid,
        "from": header(message.get("From")),
        "subject": header(message.get("Subject")),
        "date": message.get("Date", ""),
        "preview": clip(re.sub(r"\s+", " ", body(message)), 240),
    }


def collect(box, criteria: str, limit: int, phrase: str = "") -> tuple:
    if phrase and not phrase.isascii():
        box.literal = phrase.encode("utf-8")
        status, data = box.uid("search", "CHARSET", "UTF-8", "TEXT")
    else:
        status, data = box.uid("search", None, criteria)
    uids = data[0].split() if status == "OK" and data and data[0] else []
    found = []
    for uid in reversed(uids[-limit:]):
        message = load(box, uid.decode())
        if message:
            found.append(overview(uid.decode(), message))
    return len(uids), found


@tool(
    "mail_unread",
    "Gelen kutusundaki okunmamış mailleri listeler.",
    group="mail",
    limit=integer("En fazla kaç mail (varsayılan 5)"),
)
def mail_unread(ctx, limit=5):
    conf = account(ctx.cfg)
    with inbox(conf) as box:
        total, found = collect(box, "UNSEEN", max(1, min(int(limit or 5), 20)))
    return {"unread": total, "messages": found}


@tool(
    "mail_search",
    "Maillerde gönderen veya konu/metin ile arar.",
    group="mail",
    summary=lambda a: a.get("query", ""),
    query=text("Aranacak kelime, kişi veya adres", True),
    limit=integer("En fazla sonuç (varsayılan 5)"),
)
def mail_search(ctx, query, limit=5):
    conf = account(ctx.cfg)
    safe = query.replace('"', "")
    criteria = f'OR OR FROM "{safe}" SUBJECT "{safe}" BODY "{safe}"'
    with inbox(conf) as box:
        total, found = collect(box, criteria, max(1, min(int(limit or 5), 20)), safe)
    return {"matches": total, "messages": found}


@tool(
    "mail_read",
    "Bir mailin tamamını okur (uid mail_unread veya mail_search sonucundan gelir).",
    group="mail",
    uid=text("Mail uid", True),
)
def mail_read(ctx, uid):
    conf = account(ctx.cfg)
    with inbox(conf) as box:
        message = load(box, uid)
    if not message:
        return {"error": "Mail bulunamadı"}
    return {
        "uid": uid,
        "from": header(message.get("From")),
        "to": header(message.get("To")),
        "subject": header(message.get("Subject")),
        "date": message.get("Date", ""),
        "attachments": attachments(message),
        "body": clip(body(message), 6000),
    }


def deliver(conf, message: EmailMessage):
    context = ssl.create_default_context()
    if conf["smtp_port"] == 465:
        server = smtplib.SMTP_SSL(conf["smtp_host"], conf["smtp_port"], context=context, timeout=30)
    else:
        server = smtplib.SMTP(conf["smtp_host"], conf["smtp_port"], timeout=30)
        server.starttls(context=context)
    try:
        server.login(conf["address"], conf["password"])
        server.send_message(message)
    finally:
        try:
            server.quit()
        except Exception:
            pass


def compose(conf, to, subject, content) -> EmailMessage:
    message = EmailMessage()
    message["From"] = conf["address"]
    message["To"] = to
    message["Subject"] = subject
    message["Date"] = formatdate(localtime=True)
    message["Message-ID"] = make_msgid()
    message.set_content(content)
    return message


@tool(
    "mail_send",
    "Mail gönderir. Göndermeden önce kullanıcıya onay ekranı açılır; içeriği kullanıcının istediği gibi yaz.",
    level="critical",
    group="mail",
    summary=lambda a: f"Kime: {a.get('to', '')}\nKonu: {a.get('subject', '')}\n\n{clip(a.get('body', ''), 900)}",
    to=text("Alıcı adres(ler)i, virgülle", True),
    subject=text("Konu", True),
    body=text("Mail metni", True),
)
def mail_send(ctx, to, subject, body):
    recipients = [addr.strip() for addr in re.split(r"[,;]", to) if addr.strip()]
    if not recipients or not all(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", addr) for addr in recipients):
        return {"error": "Geçersiz alıcı adresi"}
    conf = account(ctx.cfg)
    deliver(conf, compose(conf, ", ".join(recipients), subject, body))
    return {"sent": True, "to": recipients, "subject": subject}


@tool(
    "mail_reply",
    "Bir maile yanıt gönderir. Göndermeden önce kullanıcıya onay ekranı açılır.",
    level="critical",
    group="mail",
    summary=lambda a: f"Yanıt (#{a.get('uid', '')})\n\n{clip(a.get('body', ''), 900)}",
    uid=text("Yanıtlanacak mailin uid'si", True),
    body=text("Yanıt metni", True),
)
def mail_reply(ctx, uid, body):
    conf = account(ctx.cfg)
    with inbox(conf) as box:
        original = load(box, uid)
    if not original:
        return {"error": "Mail bulunamadı"}
    target = parseaddr(original.get("Reply-To") or original.get("From"))[1]
    subject = header(original.get("Subject"))
    message = compose(conf, target, subject if subject.lower().startswith("re:") else f"Re: {subject}", body)
    if original.get("Message-ID"):
        message["In-Reply-To"] = original["Message-ID"]
        message["References"] = original["Message-ID"]
    deliver(conf, message)
    return {"sent": True, "to": target, "subject": message["Subject"]}
