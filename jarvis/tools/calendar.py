import time
from datetime import datetime, timedelta
from urllib.parse import quote, urlencode

import httpx

from . import flag, integer, text, tool

SCOPE = "https://www.googleapis.com/auth/calendar.events"
AUTHORIZE = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
EVENTS = "https://www.googleapis.com/calendar/v3/calendars/primary/events"

_session = {"token": "", "until": 0.0}


def linked(cfg) -> bool:
    return bool(cfg.get("google.client_id") and cfg.secret("google_client_secret") and cfg.secret("google_refresh_token"))


def consent_url(cfg, redirect: str, state: str) -> str:
    return AUTHORIZE + "?" + urlencode({
        "client_id": cfg.get("google.client_id"),
        "redirect_uri": redirect,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    })


async def redeem(cfg, code: str, redirect: str):
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(TOKEN, data={
            "code": code,
            "client_id": cfg.get("google.client_id"),
            "client_secret": cfg.secret("google_client_secret"),
            "redirect_uri": redirect,
            "grant_type": "authorization_code",
        })
    data = response.json()
    if response.status_code != 200:
        raise RuntimeError(data.get("error_description") or data.get("error") or "Google yetkilendirmesi başarısız")
    if data.get("refresh_token"):
        cfg.set_secret("google_refresh_token", data["refresh_token"])
    _session.update(token=data.get("access_token", ""), until=time.time() + int(data.get("expires_in", 3600)))


def unlink(cfg):
    cfg.set_secret("google_refresh_token", "")
    _session.update(token="", until=0.0)


async def bearer(cfg) -> str:
    if _session["token"] and _session["until"] > time.time() + 60:
        return _session["token"]
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(TOKEN, data={
            "client_id": cfg.get("google.client_id"),
            "client_secret": cfg.secret("google_client_secret"),
            "refresh_token": cfg.secret("google_refresh_token"),
            "grant_type": "refresh_token",
        })
    data = response.json()
    if response.status_code != 200:
        raise RuntimeError(data.get("error_description") or "Google oturumu yenilenemedi, ayarlardan yeniden bağlan")
    _session.update(token=data["access_token"], until=time.time() + int(data.get("expires_in", 3600)))
    return _session["token"]


async def call(cfg, method: str, suffix: str = "", **kwargs):
    headers = {"authorization": f"Bearer {await bearer(cfg)}"}
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.request(method, EVENTS + suffix, headers=headers, **kwargs)
    if response.status_code == 204:
        return {}
    data = response.json()
    if response.status_code >= 400:
        raise RuntimeError((data.get("error") or {}).get("message") or f"HTTP {response.status_code}")
    return data


def moment(value: str) -> datetime:
    parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.astimezone()


def template(title, begin, finish, details, place, whole_day) -> str:
    if whole_day:
        span = f"{begin:%Y%m%d}/{finish + timedelta(days=1):%Y%m%d}"
    else:
        span = f"{begin.astimezone():%Y%m%dT%H%M%S}/{finish.astimezone():%Y%m%dT%H%M%S}"
    return (
        "https://calendar.google.com/calendar/render?action=TEMPLATE"
        f"&text={quote(title)}&dates={span}&details={quote(details or '')}&location={quote(place or '')}"
    )


def shape(item: dict) -> dict:
    start, end = item.get("start") or {}, item.get("end") or {}
    return {
        "id": item.get("id"),
        "title": item.get("summary") or "(başlıksız)",
        "start": start.get("dateTime") or start.get("date"),
        "end": end.get("dateTime") or end.get("date"),
        "location": item.get("location", ""),
    }


async def upcoming(cfg, days: int = 7, limit: int = 25) -> list:
    now = datetime.now().astimezone()
    data = await call(cfg, "GET", params={
        "timeMin": now.isoformat(),
        "timeMax": (now + timedelta(days=max(1, days))).isoformat(),
        "singleEvents": "true",
        "orderBy": "startTime",
        "maxResults": limit,
    })
    return [shape(item) for item in data.get("items", [])]


@tool(
    "calendar_list",
    "Google Takvim'deki yaklaşan etkinlikleri listeler.",
    group="calendar",
    summary=lambda a: f"{a.get('days') or 7} gün",
    days=integer("Kaç gün ileriye bakılsın (varsayılan 7)"),
)
async def calendar_list(ctx, days=7):
    if not linked(ctx.cfg):
        return {"error": "Google Takvim bağlı değil. Ayarlar > Hesaplar bölümünden bağlanabilir."}
    return {"events": await upcoming(ctx.cfg, int(days or 7))}


async def add_event(cfg, title, start, end=None, description="", location="", all_day=False) -> dict:
    begin = moment(start)
    finish = moment(end) if end else begin + timedelta(hours=1)
    if finish <= begin:
        finish = begin + timedelta(hours=1)
    if linked(cfg):
        if all_day:
            span = {"start": {"date": f"{begin:%Y-%m-%d}"}, "end": {"date": f"{finish + timedelta(days=1):%Y-%m-%d}"}}
        else:
            span = {"start": {"dateTime": begin.isoformat()}, "end": {"dateTime": finish.isoformat()}}
        created = await call(cfg, "POST", json={"summary": title, "description": description or "", "location": location or "", **span})
        return {"added": True, "id": created.get("id"), "link": created.get("htmlLink")}
    return {"added": False, "link": template(title, begin, finish, description, location, all_day)}


@tool(
    "calendar_add",
    "Takvime etkinlik ekler. Tarihleri yerel saatle ISO biçiminde ver (2026-12-24T15:00). "
    "Google bağlı değilse tarayıcıda doldurulmuş bir 'takvime ekle' sayfası açılır.",
    group="calendar",
    summary=lambda a: f"{a.get('title', '')} · {a.get('start', '')}",
    title=text("Etkinlik başlığı", True),
    start=text("Başlangıç (ISO)", True),
    end=text("Bitiş (ISO, boşsa 1 saat)"),
    description=text("Açıklama"),
    location=text("Yer"),
    all_day=flag("Tüm gün mü"),
)
async def calendar_add(ctx, title, start, end=None, description="", location="", all_day=False):
    result = await add_event(ctx.cfg, title, start, end, description, location, all_day)
    if not result["added"]:
        from .apps import launch_url
        launch_url(result["link"])
        result["note"] = "Google Takvim bağlı değil; tarayıcıda hazır etkinlik sayfası açıldı, Kaydet'e basılmalı."
    return result


@tool(
    "calendar_delete",
    "Google Takvim'den etkinlik siler (id calendar_list'ten gelir).",
    level="critical",
    group="calendar",
    summary=lambda a: a.get("event_id", ""),
    event_id=text("Etkinlik id", True),
)
async def calendar_delete(ctx, event_id):
    if not linked(ctx.cfg):
        return {"error": "Google Takvim bağlı değil"}
    await call(ctx.cfg, "DELETE", f"/{quote(event_id)}")
    return {"deleted": True}
