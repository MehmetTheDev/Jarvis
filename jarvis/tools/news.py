import asyncio
import re
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime

from . import integer, text, tool
from .common import clip, web

FEEDS = {
    "tr": {
        "gundem": ["https://feeds.bbci.co.uk/turkce/rss.xml", "https://www.ntv.com.tr/gundem.rss", "https://www.trthaber.com/manset_articles.rss"],
        "dunya": ["https://www.ntv.com.tr/dunya.rss", "https://feeds.bbci.co.uk/news/world/rss.xml"],
        "ekonomi": ["https://www.ntv.com.tr/ekonomi.rss", "https://www.trthaber.com/ekonomi_articles.rss"],
        "spor": ["https://www.ntv.com.tr/spor.rss", "https://www.trthaber.com/spor_articles.rss"],
        "teknoloji": ["https://www.webtekno.com/rss.xml", "https://www.ntv.com.tr/teknoloji.rss"],
        "bilim": ["https://www.trthaber.com/bilim-teknoloji_articles.rss", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"],
        "saglik": ["https://www.ntv.com.tr/saglik.rss"],
        "yapay_zeka": ["https://hnrss.org/newest?q=AI+OR+LLM+OR+GPT&points=60"],
    },
    "en": {
        "gundem": ["https://feeds.bbci.co.uk/news/rss.xml"],
        "dunya": ["https://feeds.bbci.co.uk/news/world/rss.xml"],
        "ekonomi": ["https://feeds.bbci.co.uk/news/business/rss.xml"],
        "spor": ["https://feeds.bbci.co.uk/sport/rss.xml"],
        "teknoloji": ["https://feeds.bbci.co.uk/news/technology/rss.xml", "https://www.theverge.com/rss/index.xml"],
        "bilim": ["https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"],
        "saglik": ["https://feeds.bbci.co.uk/news/health/rss.xml"],
        "yapay_zeka": ["https://hnrss.org/newest?q=AI+OR+LLM+OR+GPT&points=60"],
    },
}
ALIASES = {
    "world": "dunya", "economy": "ekonomi", "business": "ekonomi", "finans": "ekonomi", "sports": "spor",
    "tech": "teknoloji", "technology": "teknoloji", "science": "bilim", "health": "saglik", "ai": "yapay_zeka",
    "yapay_zekâ": "yapay_zeka", "general": "gundem", "top": "gundem", "son_dakika": "gundem",
}
ATOM = "{http://www.w3.org/2005/Atom}"


def slug(value: str) -> str:
    value = (value or "gundem").lower().replace("ı", "i").strip().replace(" ", "_")
    value = "".join(c for c in unicodedata.normalize("NFKD", value) if not unicodedata.combining(c))
    return ALIASES.get(value, value)


def untag(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", value or "")).strip()


def stamp(raw: str) -> float:
    try:
        return parsedate_to_datetime(raw).timestamp()
    except (TypeError, ValueError, IndexError):
        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00")).timestamp()
        except ValueError:
            return 0.0


def parse(xml: str, source: str) -> list:
    root = ET.fromstring(xml)
    items = []
    for node in root.iter("item"):
        items.append({
            "title": untag(node.findtext("title", "")),
            "summary": clip(untag(node.findtext("description", "")), 260),
            "url": (node.findtext("link") or "").strip(),
            "published": node.findtext("pubDate", ""),
            "source": source,
        })
    for node in root.iter(f"{ATOM}entry"):
        link = node.find(f"{ATOM}link")
        items.append({
            "title": untag(node.findtext(f"{ATOM}title", "")),
            "summary": clip(untag(node.findtext(f"{ATOM}summary", "")), 260),
            "url": link.get("href", "") if link is not None else "",
            "published": node.findtext(f"{ATOM}updated", ""),
            "source": source,
        })
    return items


async def read_feed(client, url: str) -> list:
    try:
        response = await client.get(url)
        if response.status_code != 200:
            return []
        source = re.sub(r"^www\.|^feeds\.", "", url.split("/")[2])
        return parse(response.text, source)
    except Exception:
        return []


async def headlines(region: str, category: str, limit: int) -> list:
    feeds = FEEDS.get(region, FEEDS["tr"])
    urls = feeds.get(category) or feeds["gundem"]
    async with web(12) as client:
        batches = await asyncio.gather(*(read_feed(client, url) for url in urls))
    merged = sorted((item for batch in batches for item in batch), key=lambda item: stamp(item["published"]), reverse=True)
    seen = set()
    unique = []
    for item in merged:
        marker = re.sub(r"\W+", "", item["title"].lower())[:50]
        if marker and marker not in seen:
            seen.add(marker)
            unique.append(item)
    return unique[:limit]


@tool(
    "get_news",
    "Güncel haber başlıklarını getirir. Kategoriler: gundem, dunya, ekonomi, spor, teknoloji, bilim, saglik, yapay_zeka. "
    "Kullanıcı haberleri okumanı isterse ('haberleri oku', 'neler olmuş') haberleri tek tek, her birini bir iki cümleyle "
    "spiker gibi sesli oku; atlamadan hepsini söyle. Sadece özet isterse kısaca özetle. Liste işareti ve link kullanma.",
    summary=lambda a: a.get("category") or "gundem",
    category=text("Kategori"),
    limit=integer("Haber sayısı (varsayılan 6)"),
    region=text("tr veya en"),
)
async def get_news(ctx, category="gundem", limit=6, region=None):
    key = slug(category)
    region = (region or ctx.cfg.get("news.region") or "tr").lower()
    items = await headlines(region, key, max(1, min(int(limit or 6), 15)))
    if not items:
        return {"error": "Haber kaynaklarına ulaşılamadı", "category": key}
    return {"category": key, "items": items}
