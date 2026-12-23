import ast
import asyncio
import math
import operator
import re
from datetime import datetime
from urllib.parse import parse_qs, quote, unquote, urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from bs4 import BeautifulSoup

from . import integer, number, text, tool
from .common import clip, fetch, web


def search_library(query: str, limit: int) -> list:
    try:
        from ddgs import DDGS
    except ImportError:
        return []
    try:
        rows = DDGS().text(query, max_results=limit, region="tr-tr", safesearch="moderate")
    except Exception:
        return []
    return [{"title": r.get("title", ""), "url": r.get("href", ""), "snippet": r.get("body", "")} for r in rows or []]


async def search_html(query: str, limit: int) -> list:
    async with web() as client:
        response = await client.post("https://html.duckduckgo.com/html/", data={"q": query, "kl": "tr-tr"})
    if response.status_code != 200:
        return []
    soup = BeautifulSoup(response.text, "html.parser")
    results = []
    for block in soup.select("div.result"):
        link = block.select_one("a.result__a")
        if not link:
            continue
        href = link.get("href", "")
        if "uddg=" in href:
            href = unquote(parse_qs(urlparse(href).query).get("uddg", [href])[0])
        snippet = block.select_one(".result__snippet")
        results.append({
            "title": link.get_text(" ", strip=True),
            "url": href,
            "snippet": snippet.get_text(" ", strip=True) if snippet else "",
        })
        if len(results) >= limit:
            break
    return results


@tool(
    "web_search",
    "İnternette arar. Güncel bilgi, fiyat, sonuç, kişi, olay gibi emin olmadığın her şey için kullan.",
    summary=lambda a: a.get("query", ""),
    query=text("Arama sorgusu", True),
    limit=integer("Sonuç sayısı, 1-10"),
)
async def web_search(ctx, query, limit=6):
    limit = max(1, min(int(limit or 6), 10))
    results = await asyncio.to_thread(search_library, query, limit)
    if not results:
        try:
            results = await search_html(query, limit)
        except Exception:
            results = []
    if not results:
        return {"error": "Arama sonucu alınamadı", "query": query}
    return {"query": query, "results": results}


def readable(html: str):
    soup = BeautifulSoup(html, "html.parser")
    for node in soup(["script", "style", "noscript", "svg", "nav", "footer", "form", "iframe", "aside"]):
        node.decompose()
    title = soup.title.get_text(strip=True) if soup.title else ""
    main = soup.find("article") or soup.find("main") or soup.body or soup
    return title, main.get_text("\n", strip=True)


@tool(
    "read_webpage",
    "Bir web sayfasının metnini okur: makale, dokümantasyon, haber, tarif.",
    summary=lambda a: a.get("url", ""),
    url=text("http(s) adresi", True),
    limit=integer("En fazla karakter (varsayılan 6000)"),
)
async def read_webpage(ctx, url, limit=6000):
    response = await fetch(url)
    if response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}", "url": url}
    kind = response.headers.get("content-type", "")
    if "html" in kind:
        title, body = readable(response.text)
    elif any(word in kind for word in ("text", "json", "xml")):
        title, body = "", response.text
    else:
        return {"error": f"Bu içerik türü okunamıyor: {kind}"}
    return {"url": str(response.url), "title": title, "text": clip(body, max(500, min(int(limit or 6000), 20000)))}


@tool(
    "wikipedia",
    "Vikipedi'den bir konunun özetini getirir.",
    summary=lambda a: a.get("topic", ""),
    topic=text("Konu", True),
    lang=text("Dil kodu: tr, en, de..."),
)
async def wikipedia(ctx, topic, lang="tr"):
    lang = re.sub(r"[^a-z\-]", "", (lang or "tr").lower()) or "tr"
    async with web() as client:
        found = (await client.get(
            f"https://{lang}.wikipedia.org/w/api.php",
            params={"action": "opensearch", "search": topic, "limit": 1, "format": "json"},
        )).json()
        titles = found[1] if len(found) > 1 else []
        if not titles:
            return {"error": "Sonuç bulunamadı", "topic": topic}
        page = (await client.get(f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{quote(titles[0])}")).json()
    return {
        "title": page.get("title", titles[0]),
        "summary": clip(page.get("extract", ""), 2500),
        "url": page.get("content_urls", {}).get("desktop", {}).get("page", ""),
    }


@tool(
    "convert_currency",
    "Para birimi çevirir (USD, EUR, TRY, GBP...). Güncel kur kullanır.",
    summary=lambda a: f"{a.get('amount')} {a.get('source', '').upper()} → {a.get('target', '').upper()}",
    amount=number("Miktar", True),
    source=text("Kaynak para birimi kodu", True),
    target=text("Hedef para birimi kodu", True),
)
async def convert_currency(ctx, amount, source, target):
    source, target = source.upper().strip(), target.upper().strip()
    async with web() as client:
        response = await client.get("https://open.er-api.com/v6/latest/" + quote(source))
    data = response.json() if response.status_code == 200 else {}
    rate = (data.get("rates") or {}).get(target)
    if rate is None:
        return {"error": "Kur bulunamadı", "from": source, "to": target}
    return {
        "amount": amount,
        "from": source,
        "to": target,
        "rate": rate,
        "result": round(float(amount) * rate, 4),
        "updated": data.get("time_last_update_utc", ""),
    }


OPERATORS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}
FUNCTIONS = {
    name: getattr(math, name)
    for name in ("sqrt", "sin", "cos", "tan", "asin", "acos", "atan", "log", "log10", "log2", "exp",
                 "floor", "ceil", "radians", "degrees", "fabs", "gcd", "hypot", "comb", "perm")
}
FUNCTIONS.update({"abs": abs, "round": round, "min": min, "max": max})
CONSTANTS = {"pi": math.pi, "e": math.e, "tau": math.tau, "π": math.pi}


def factorial(value):
    if not float(value).is_integer() or not 0 <= value <= 500:
        raise ValueError("Faktöriyel 0-500 arası tam sayı olmalı")
    return math.factorial(int(value))


FUNCTIONS["factorial"] = factorial


def evaluate(node):
    if isinstance(node, ast.Expression):
        return evaluate(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.Name) and node.id in CONSTANTS:
        return CONSTANTS[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        left, right = evaluate(node.left), evaluate(node.right)
        if isinstance(node.op, ast.Pow) and (abs(right) > 1000 or abs(left) > 1e100):
            raise ValueError("Üs çok büyük")
        return OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](evaluate(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS and not node.keywords:
        return FUNCTIONS[node.func.id](*[evaluate(arg) for arg in node.args])
    raise ValueError("Desteklenmeyen ifade")


def normalize(expression: str) -> str:
    cleaned = expression.strip().replace("^", "**").replace("×", "*").replace("÷", "/").replace("√", "sqrt")
    cleaned = re.sub(r"(\d),(\d)", r"\1.\2", cleaned)
    return re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", cleaned)


@tool(
    "calculator",
    "Matematik ifadesini kesin hesaplar: + - * / ** % sqrt sin cos log factorial pi. Kafadan hesaplama yapma, bunu kullan.",
    summary=lambda a: a.get("expression", ""),
    expression=text("Örn. (12,5*8)/3 + sqrt(144)", True),
)
def calculator(ctx, expression):
    value = evaluate(ast.parse(normalize(expression), mode="eval"))
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
        value = int(value)
    elif isinstance(value, float):
        value = round(value, 10)
    return {"expression": expression, "result": value}


WEEKDAYS = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]


@tool(
    "get_time",
    "Şu anki tarih ve saati verir; istenirse başka bir şehrin saat diliminde.",
    timezone=text("IANA saat dilimi, örn. Europe/Istanbul, Asia/Tokyo"),
)
def get_time(ctx, timezone=None):
    try:
        now = datetime.now(ZoneInfo(timezone)) if timezone else datetime.now().astimezone()
    except ZoneInfoNotFoundError:
        return {"error": f"Bilinmeyen saat dilimi: {timezone}"}
    return {"iso": now.isoformat(timespec="seconds"), "weekday": WEEKDAYS[now.weekday()], "timezone": str(now.tzinfo)}
