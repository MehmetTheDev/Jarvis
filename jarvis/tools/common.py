import ipaddress
import re
import socket
from pathlib import Path
from urllib.parse import urlparse

import httpx

from .. import paths

AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36 Jarvis/1.0"


def web(timeout: float = 20.0) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=httpx.Timeout(timeout, connect=10.0),
        follow_redirects=True,
        headers={"user-agent": AGENT, "accept-language": "tr-TR,tr;q=0.9,en;q=0.8"},
    )


def public_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    try:
        infos = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror:
        return False
    for info in infos:
        address = ipaddress.ip_address(info[4][0].split("%")[0])
        if address.is_private or address.is_loopback or address.is_link_local or address.is_reserved or address.is_multicast:
            return False
    return True


async def fetch(url: str, limit: int = 4_000_000) -> httpx.Response:
    if not public_url(url):
        raise ValueError("Yalnızca herkese açık http(s) adresleri okunabilir")
    async with web() as client:
        current = url
        for _ in range(6):
            response = await client.get(current, follow_redirects=False)
            if response.is_redirect:
                current = str(response.next_request.url)
                if not public_url(current):
                    raise ValueError("Yönlendirme yerel bir adrese gidiyor")
                continue
            if len(response.content) > limit:
                raise ValueError("Sayfa çok büyük")
            return response
    raise ValueError("Çok fazla yönlendirme")


def clip(value: str, size: int = 6000) -> str:
    value = re.sub(r"\n{3,}", "\n\n", value or "").strip()
    return value if len(value) <= size else value[:size] + "…"


def filename(value: str, fallback: str = "dosya") -> str:
    value = re.sub(r"[^\w .\-]", "", value or "", flags=re.U).strip(" .")
    return value[:80] or fallback


def locate(path: str) -> Path:
    raw = Path(str(path or ".")).expanduser()
    if raw.is_absolute():
        return raw.resolve()
    return (paths.WORKSPACE / raw).resolve()


def inside_workspace(path: Path) -> bool:
    root = paths.WORKSPACE.resolve()
    return path == root or root in path.parents
