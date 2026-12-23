import asyncio
import time
from urllib.parse import quote

from . import listing, tool
from .common import web

OUNCE = 31.1034768
BOARD = [("USD/TRY", "TRY=X"), ("EUR/TRY", "EURTRY=X"), ("GRAM ALTIN", "GOLD"), ("BIST 100", "XU100.IS"), ("BTC/USD", "BTC-USD"), ("S&P 500", "^GSPC")]
NAMES = {
    "dolar": "TRY=X", "usd": "TRY=X", "dollar": "TRY=X", "euro": "EURTRY=X", "avro": "EURTRY=X", "eur": "EURTRY=X",
    "sterlin": "GBPTRY=X", "pound": "GBPTRY=X", "altın": "GOLD", "gram altın": "GOLD", "gold": "GOLD", "ons": "GC=F", "gümüş": "SI=F",
    "silver": "SI=F", "bist": "XU100.IS", "bist 100": "XU100.IS", "borsa": "XU100.IS", "bitcoin": "BTC-USD", "btc": "BTC-USD",
    "ethereum": "ETH-USD", "eth": "ETH-USD", "petrol": "BZ=F", "brent": "BZ=F", "s&p 500": "^GSPC", "nasdaq": "^IXIC",
    "aselsan": "ASELS.IS", "thy": "THYAO.IS", "türk hava yolları": "THYAO.IS", "tüpraş": "TUPRS.IS", "koç holding": "KCHOL.IS",
    "garanti": "GARAN.IS", "akbank": "AKBNK.IS", "ereğli": "EREGL.IS", "sabancı": "SAHOL.IS", "bim": "BIMAS.IS",
    "apple": "AAPL", "nvidia": "NVDA", "tesla": "TSLA", "google": "GOOGL", "microsoft": "MSFT", "amazon": "AMZN",
}
CACHE = {}
FRESH = 240


def resolve(name: str) -> str:
    cleaned = " ".join(name.replace("İ", "i").replace("I", "ı").lower().split())
    return NAMES.get(cleaned) or NAMES.get(cleaned.replace("ı", "i")) or name.strip().upper()


def digest(payload: dict) -> dict:
    result = payload["chart"]["result"][0]
    meta = result["meta"]
    closes = [value for value in result["indicators"]["quote"][0].get("close") or [] if value is not None]
    price = meta.get("regularMarketPrice") or closes[-1]
    previous = closes[-2] if len(closes) > 1 else meta.get("chartPreviousClose") or price
    return {"price": price, "previous": previous, "currency": meta.get("currency") or "", "name": meta.get("shortName") or "",
            "trail": closes[-22:] or [price], "at": meta.get("regularMarketTime") or 0}


async def fetch(client, symbol: str) -> dict:
    cached = CACHE.get(symbol)
    if cached and time.monotonic() - cached[0] < FRESH:
        return cached[1]
    response = await client.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol)}", params={"range": "1mo", "interval": "1d"})
    response.raise_for_status()
    value = digest(response.json())
    CACHE[symbol] = (time.monotonic(), value)
    return value


async def read(client, symbol: str) -> dict:
    if symbol != "GOLD":
        return await fetch(client, symbol)
    ounce, dollar = await asyncio.gather(fetch(client, "GC=F"), fetch(client, "TRY=X"))
    length = min(len(ounce["trail"]), len(dollar["trail"]))
    return {
        "price": ounce["price"] * dollar["price"] / OUNCE, "previous": ounce["previous"] * dollar["previous"] / OUNCE,
        "currency": "TRY", "name": "Gram altın", "at": ounce["at"],
        "trail": [a * b / OUNCE for a, b in zip(ounce["trail"][-length:], dollar["trail"][-length:])],
    }


def shape(label: str, symbol: str, value: dict) -> dict:
    change = (value["price"] / value["previous"] - 1) * 100 if value["previous"] else 0
    digits = 4 if value["price"] < 10 else 2
    return {"label": label, "symbol": symbol, "price": round(value["price"], digits), "currency": value["currency"],
            "change": round(change, 2), "trail": [round(item, 4) for item in value["trail"]], "at": value["at"]}


async def quotes(pairs: list) -> list:
    async with web() as client:
        values = await asyncio.gather(*(read(client, symbol) for _, symbol in pairs), return_exceptions=True)
    return [
        {"label": label, "symbol": symbol, "error": True} if isinstance(value, BaseException) else shape(label, symbol, value)
        for (label, symbol), value in zip(pairs, values)
    ]


@tool(
    "market_quote",
    "Döviz, altın, borsa endeksi, hisse ve kripto fiyatı: dolar, euro, gram altın, BIST 100, Aselsan, Bitcoin… ya da Yahoo sembolü "
    "(THYAO.IS, AAPL). Veri gecikmeli olabilir. Yalnızca bilgi ver, alım satım tavsiyesi verme.",
    summary=lambda a: ", ".join(a.get("assets") or []) or "piyasalar",
    assets=listing("Varlık adları ya da semboller; boşsa genel tablo"),
)
async def market_quote(ctx, assets=None):
    pairs = [(name, resolve(name)) for name in (assets or [])[:8]] or BOARD
    rows = await quotes(pairs)
    for row in rows:
        row.pop("trail", None)
        row.pop("at", None)
    return {"quotes": rows, "note": "Yahoo Finance, gecikmeli olabilir"}
