import asyncio
import json
import re
import time
import uuid
from dataclasses import dataclass, field

import httpx

CATALOG = {
    "gemini": {
        "label": "Google Gemini",
        "tier": "free",
        "protocol": "openai",
        "url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "fallback": "gemini-2.5-flash",
        "keys": "https://aistudio.google.com/apikey",
        "prefer": [r"^gemini-\d+(\.\d+)?-flash$", r"^gemini-flash-latest$", r"^gemini-\d+(\.\d+)?-pro$", r"flash"],
    },
    "groq": {
        "label": "Groq",
        "tier": "free",
        "protocol": "openai",
        "url": "https://api.groq.com/openai/v1",
        "fallback": "openai/gpt-oss-120b",
        "keys": "https://console.groq.com/keys",
        "prefer": [r"gpt-oss-120b", r"llama-4-maverick", r"kimi-k2", r"llama-3\.3-70b", r"qwen3-32b", r"llama-4-scout", r"gpt-oss-20b"],
    },
    "openai": {
        "label": "OpenAI (ChatGPT)",
        "tier": "paid",
        "protocol": "openai",
        "url": "https://api.openai.com/v1",
        "fallback": "gpt-4.1-mini",
        "keys": "https://platform.openai.com/api-keys",
        "prefer": [r"^gpt-5(\.\d+)?-mini$", r"^gpt-4\.1-mini$", r"^gpt-4o-mini$", r"^gpt-5(\.\d+)?$", r"^gpt-"],
    },
    "anthropic": {
        "label": "Anthropic Claude",
        "tier": "paid",
        "protocol": "anthropic",
        "url": "https://api.anthropic.com/v1",
        "fallback": "claude-sonnet-4-5",
        "keys": "https://console.anthropic.com/settings/keys",
        "prefer": [r"sonnet", r"haiku", r"opus"],
    },
    "xai": {
        "label": "xAI Grok",
        "tier": "paid",
        "protocol": "openai",
        "url": "https://api.x.ai/v1",
        "fallback": "grok-4",
        "keys": "https://console.x.ai",
        "prefer": [r"^grok-\d+(\.\d+)?-fast", r"^grok-\d+(\.\d+)?$", r"grok"],
    },
    "routellm": {
        "label": "RouteLLM (Abacus.AI)",
        "tier": "paid",
        "protocol": "openai",
        "url": "https://routellm.abacus.ai/v1",
        "fallback": "route-llm",
        "keys": "https://abacus.ai/app/route-llm-apis",
        "prefer": [r"^route-llm$"],
    },
    "ollama": {
        "label": "Ollama",
        "tier": "local",
        "protocol": "openai",
        "url": "http://localhost:11434/v1",
        "fallback": "",
        "keys": "https://ollama.com/download",
        "prefer": [r"qwen3", r"qwen2\.5", r"llama3", r"gemma3", r"mistral", r"phi"],
    },
    "lmstudio": {
        "label": "LM Studio",
        "tier": "local",
        "protocol": "openai",
        "url": "http://localhost:1234/v1",
        "fallback": "",
        "keys": "https://lmstudio.ai",
        "prefer": [r"qwen", r"llama", r"gemma", r"mistral", r"phi"],
    },
}

TIERS = ("free", "paid", "local")

NOT_CHAT = re.compile(
    r"whisper|tts|embed|guard|moderation|transcribe|dall-e|imagen|veo|realtime|aqa|learnlm|native-audio|"
    r"computer-use|robotics|gpt-image|sora|babbage|davinci|-image|rerank|orpheus|playai|safeguard|"
    r"search-preview|audio|codex|deep-research|compound",
    re.I,
)
UNSTABLE = re.compile(r"preview|exp|-\d{4,}$|\d{2}-\d{2}$")


class LLMError(Exception):
    def __init__(self, code: str, message: str, status: int = 0):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


@dataclass
class Call:
    id: str
    name: str
    arguments: dict


@dataclass
class Reply:
    text: str = ""
    calls: list = field(default_factory=list)
    provider: str = ""
    model: str = ""


def natural(value: str):
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", value)]


def choose(ids, patterns, skip=()) -> str:
    pool = [item for item in ids if item not in skip]
    for pattern in patterns:
        found = sorted((item for item in pool if re.search(pattern, item, re.I)), key=natural, reverse=True)
        if found:
            stable = [item for item in found if not UNSTABLE.search(item)]
            return (stable or found)[0]
    return pool[0] if pool else ""


def as_arguments(raw) -> dict:
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        value = json.loads(raw)
    except ValueError:
        match = re.search(r"\{.*\}", str(raw), re.S)
        if not match:
            return {}
        try:
            value = json.loads(match.group(0))
        except ValueError:
            return {}
    return value if isinstance(value, dict) else {}


def plain(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            item.get("text", "") if isinstance(item, dict) else str(item)
            for item in content
            if isinstance(item, str) or item.get("type") in ("text", "output_text")
        )
    return ""


class Hider:
    def __init__(self, sink, tags=(("<think>", "</think>"), ("<tool>", "</tool>"))):
        self.sink = sink
        self.tags = tags
        self.buffer = ""
        self.closing = None

    def feed(self, chunk: str):
        self.buffer += chunk
        while self.buffer:
            if self.closing:
                end = self.buffer.find(self.closing)
                if end < 0:
                    self.buffer = self.buffer[-len(self.closing):]
                    return
                self.buffer = self.buffer[end + len(self.closing):]
                self.closing = None
                continue
            hits = [(self.buffer.find(opening), opening, closing) for opening, closing in self.tags]
            hits = [hit for hit in hits if hit[0] >= 0]
            if hits:
                index, opening, closing = min(hits)
                if index:
                    self.sink(self.buffer[:index])
                self.buffer = self.buffer[index + len(opening):]
                self.closing = closing
                continue
            keep = 0
            for opening, _ in self.tags:
                for size in range(len(opening) - 1, 0, -1):
                    if self.buffer.endswith(opening[:size]):
                        keep = max(keep, size)
                        break
            if len(self.buffer) > keep:
                self.sink(self.buffer[: len(self.buffer) - keep])
                self.buffer = self.buffer[len(self.buffer) - keep:]
            return

    def flush(self):
        if self.buffer and not self.closing:
            self.sink(self.buffer)
        self.buffer = ""


def strip_hidden(text: str) -> str:
    text = re.sub(r"<think>.*?(</think>|$)", "", text or "", flags=re.S | re.I)
    return text.strip()


def openai_tools(schemas):
    result = []
    for schema in schemas:
        function = {"name": schema["name"], "description": schema["description"]}
        if schema["parameters"].get("properties"):
            function["parameters"] = schema["parameters"]
        result.append({"type": "function", "function": function})
    return result


def openai_messages(messages):
    result = []
    for message in messages:
        item = dict(message)
        if item["role"] == "assistant":
            item["content"] = item.get("content") or ""
            if not item.get("tool_calls"):
                item.pop("tool_calls", None)
        if item["role"] == "tool":
            item.pop("name", None)
        result.append(item)
    return result


def anthropic_part(part):
    if isinstance(part, str):
        return {"type": "text", "text": part}
    if part.get("type") == "image_url":
        match = re.match(r"data:(.+?);base64,(.+)", part["image_url"]["url"], re.S)
        if match:
            return {"type": "image", "source": {"type": "base64", "media_type": match.group(1), "data": match.group(2)}}
    return {"type": "text", "text": part.get("text", "")}


def anthropic_messages(messages):
    system = []
    result = []

    def push(role, blocks):
        blocks = [block for block in blocks if block.get("type") != "text" or block.get("text")]
        if not blocks:
            return
        if result and result[-1]["role"] == role:
            result[-1]["content"].extend(blocks)
        else:
            result.append({"role": role, "content": blocks})

    for message in messages:
        role = message["role"]
        if role == "system":
            system.append(plain(message["content"]))
        elif role == "user":
            content = message["content"]
            push("user", [anthropic_part(content)] if isinstance(content, str) else [anthropic_part(p) for p in content])
        elif role == "assistant":
            blocks = [{"type": "text", "text": plain(message.get("content"))}]
            for call in message.get("tool_calls") or []:
                blocks.append({
                    "type": "tool_use",
                    "id": call["id"],
                    "name": call["function"]["name"],
                    "input": as_arguments(call["function"].get("arguments")),
                })
            push("assistant", blocks)
        elif role == "tool":
            push("user", [{"type": "tool_result", "tool_use_id": message["tool_call_id"], "content": plain(message["content"]) or "-"}])
    while result and result[0]["role"] != "user":
        result.pop(0)
    return "\n\n".join(part for part in system if part), result


def classify(status: int, message: str) -> LLMError:
    low = message.lower()
    if status in (401, 403) or ("api key" in low and ("invalid" in low or "not valid" in low)):
        return LLMError("auth", message, status)
    if "decommission" in low or "model_not_found" in low or "does not exist" in low or "no such model" in low or (
        status == 404 and "model" in low
    ) or ("model" in low and "not found" in low):
        return LLMError("model", message, status)
    if status == 429 or "quota" in low or "rate limit" in low:
        return LLMError("rate", message, status)
    if status == 413 or "too large" in low or "context length" in low or "maximum context" in low or "tokens per minute" in low:
        return LLMError("size", message, status)
    if status in (400, 422, 500) and "tool" in low and any(word in low for word in ("support", "not allowed", "invalid", "unknown", "unsupported")):
        return LLMError("tools", message, status)
    if status >= 500:
        return LLMError("server", message, status)
    return LLMError("request", message, status)


def describe(status: int, body: bytes) -> LLMError:
    text = body.decode("utf-8", "replace")
    message = ""
    try:
        payload = json.loads(text)
    except ValueError:
        payload = None
    if isinstance(payload, list) and payload and isinstance(payload[0], dict):
        payload = payload[0]
    if isinstance(payload, dict):
        error = payload.get("error", payload)
        message = error.get("message") or json.dumps(error, ensure_ascii=False) if isinstance(error, dict) else str(error)
    return classify(status, message or text[:300] or f"HTTP {status}")


class Brain:
    def __init__(self, cfg):
        self.cfg = cfg
        self.http = httpx.AsyncClient(timeout=httpx.Timeout(180.0, connect=15.0), follow_redirects=True)
        self.cache = {}

    async def close(self):
        await self.http.aclose()

    def info(self, provider: str) -> dict:
        if provider not in CATALOG:
            raise LLMError("provider", f"Bilinmeyen sağlayıcı: {provider}")
        return CATALOG[provider]

    def endpoint(self, provider: str) -> str:
        return (self.cfg.get(f"endpoints.{provider}") or self.info(provider)["url"]).rstrip("/")

    def needs_key(self, provider: str) -> bool:
        return self.info(provider)["tier"] != "local"

    def ready(self, provider: str) -> bool:
        return bool(provider in CATALOG and (not self.needs_key(provider) or self.cfg.secret(provider)))

    def headers(self, provider: str, key: str = None) -> dict:
        secret = key if key is not None else self.cfg.secret(provider)
        if self.info(provider)["protocol"] == "anthropic":
            return {"x-api-key": secret, "anthropic-version": "2023-06-01", "content-type": "application/json"}
        return {"authorization": f"Bearer {secret or 'local'}", "content-type": "application/json"}

    def view(self, provider: str) -> dict:
        info = self.info(provider)
        return {
            "id": provider,
            "label": info["label"],
            "tier": info["tier"],
            "needs_key": self.needs_key(provider),
            "keys": info["keys"],
            "ready": self.ready(provider),
            "endpoint": self.endpoint(provider),
            "model": self.cfg.get(f"models.{provider}") or "",
        }

    async def models(self, provider: str, key: str = None, endpoint: str = None, fresh: bool = False) -> list:
        cached = self.cache.get(provider)
        temporary = key is not None or endpoint is not None
        if cached and not fresh and not temporary and time.time() - cached[0] < 900:
            return cached[1]
        info = self.info(provider)
        url = (endpoint or self.endpoint(provider)).rstrip("/") + "/models"
        params = {"limit": 200} if info["protocol"] == "anthropic" else None
        try:
            response = await self.http.get(url, headers=self.headers(provider, key), params=params, timeout=20.0)
        except httpx.ConnectError as exc:
            raise LLMError("offline", f"{url}: {exc}")
        except httpx.HTTPError as exc:
            raise LLMError("network", str(exc) or type(exc).__name__)
        if response.status_code >= 400:
            raise describe(response.status_code, response.content)
        payload = response.json()
        rows = payload.get("data", payload.get("models", [])) if isinstance(payload, dict) else payload
        ids = set()
        for row in rows or []:
            ident = (row.get("id") or row.get("name") or "") if isinstance(row, dict) else str(row)
            ident = ident.replace("models/", "", 1)
            if ident and (info["tier"] == "local" or not NOT_CHAT.search(ident)):
                ids.add(ident)
        ordered = sorted(ids, key=natural, reverse=True)
        best = choose(ordered, info["prefer"])
        if best:
            ordered.remove(best)
            ordered.insert(0, best)
        if not temporary:
            self.cache[provider] = (time.time(), ordered)
        return ordered

    async def model(self, provider: str, skip=()) -> str:
        chosen = self.cfg.get(f"models.{provider}")
        if chosen and chosen not in skip:
            return chosen
        try:
            ids = await self.models(provider, fresh=bool(skip))
        except LLMError:
            ids = []
        return choose(ids, self.info(provider)["prefer"], skip) or self.info(provider)["fallback"]

    async def check(self, provider: str, key: str = None, endpoint: str = None) -> dict:
        if self.needs_key(provider) and not (key or self.cfg.secret(provider)):
            return {"ok": False, "code": "auth", "error": "API anahtarı girilmemiş"}
        try:
            ids = await self.models(provider, key=key or None, endpoint=endpoint)
        except LLMError as exc:
            if exc.code == "model":
                return {"ok": True, "models": []}
            return {"ok": False, "code": exc.code, "error": exc.message}
        if not ids and self.info(provider)["tier"] == "local":
            return {"ok": False, "code": "empty", "error": "Yüklü model yok"}
        return {"ok": True, "models": ids[:80]}

    async def reply(self, messages, tools=None, on_text=None, provider: str = None, model: str = None) -> Reply:
        provider = provider or self.cfg.get("provider")
        if not provider:
            raise LLMError("provider", "Sağlayıcı seçilmedi")
        if not self.ready(provider):
            raise LLMError("auth", "API anahtarı girilmemiş")
        pinned = bool(model)
        current = model or await self.model(provider)
        if not current:
            raise LLMError("model", "Model seçilmedi")
        tried = []
        while True:
            try:
                result = await self.dispatch(provider, current, messages, tools or [], on_text)
                result.provider, result.model = provider, current
                return result
            except LLMError as exc:
                if exc.code != "model" or pinned or len(tried) >= 2:
                    raise
                tried.append(current)
                substitute = await self.model(provider, skip=tried)
                if not substitute or substitute in tried:
                    raise
                current = substitute
                self.cfg.set(f"models.{provider}", substitute)

    async def dispatch(self, provider, model, messages, tools, on_text) -> Reply:
        if self.info(provider)["protocol"] == "anthropic":
            return await self.anthropic(provider, model, messages, tools, on_text)
        return await self.openai(provider, model, messages, tools, on_text)

    async def events(self, url: str, headers: dict, body: dict):
        for attempt in range(2):
            try:
                async with self.http.stream("POST", url, headers=headers, json=body) as response:
                    if response.status_code == 429 and attempt == 0:
                        await response.aread()
                        delay = response.headers.get("retry-after", "4")
                        await asyncio.sleep(min(float(delay) if delay.replace(".", "", 1).isdigit() else 4.0, 12.0))
                        continue
                    if response.status_code >= 400:
                        raise describe(response.status_code, await response.aread())
                    kind = response.headers.get("content-type", "")
                    if "text/event-stream" not in kind:
                        yield None, json.loads(await response.aread() or b"{}")
                        return
                    name = None
                    async for line in response.aiter_lines():
                        if line.startswith("event:"):
                            name = line[6:].strip()
                        elif line.startswith("data:"):
                            data = line[5:].strip()
                            if not data or data == "[DONE]":
                                continue
                            try:
                                yield name, json.loads(data)
                            except ValueError:
                                continue
                    return
            except httpx.ConnectError as exc:
                raise LLMError("offline", f"{url}: {exc}")
            except httpx.TimeoutException:
                raise LLMError("timeout", "Zaman aşımı")
            except httpx.HTTPError as exc:
                raise LLMError("network", str(exc) or type(exc).__name__)
        raise LLMError("rate", "İstek sınırı aşıldı")

    async def openai(self, provider, model, messages, tools, on_text) -> Reply:
        body = {"model": model, "messages": openai_messages(messages), "stream": True}
        if tools:
            body["tools"] = openai_tools(tools)
        hider = Hider(on_text) if on_text else None
        text = []
        slots = {}
        async for _, payload in self.events(self.endpoint(provider) + "/chat/completions", self.headers(provider), body):
            if isinstance(payload, dict) and payload.get("error"):
                raise describe(500, json.dumps(payload).encode())
            for choice in payload.get("choices") or []:
                delta = choice.get("delta") or choice.get("message") or {}
                piece = plain(delta.get("content"))
                if piece:
                    text.append(piece)
                    if hider:
                        hider.feed(piece)
                for position, part in enumerate(delta.get("tool_calls") or []):
                    index = part.get("index")
                    if index is None:
                        index = part.get("id") or position
                    slot = slots.setdefault(index, {"id": "", "name": "", "arguments": ""})
                    slot["id"] = part.get("id") or slot["id"]
                    function = part.get("function") or {}
                    slot["name"] = slot["name"] or function.get("name") or ""
                    arguments = function.get("arguments")
                    if isinstance(arguments, dict):
                        slot["arguments"] = json.dumps(arguments)
                    elif arguments:
                        slot["arguments"] += arguments
        if hider:
            hider.flush()
        calls = [
            Call(slot["id"] or f"call_{uuid.uuid4().hex[:12]}", slot["name"], as_arguments(slot["arguments"]))
            for slot in slots.values()
            if slot["name"]
        ]
        return Reply(text=strip_hidden("".join(text)), calls=calls)

    async def anthropic(self, provider, model, messages, tools, on_text) -> Reply:
        system, converted = anthropic_messages(messages)
        body = {"model": model, "max_tokens": 4096, "messages": converted, "stream": True}
        if system:
            body["system"] = system
        if tools:
            body["tools"] = [
                {"name": t["name"], "description": t["description"], "input_schema": t["parameters"]}
                for t in tools
            ]
        text = []
        blocks = {}
        async for name, payload in self.events(self.endpoint(provider) + "/messages", self.headers(provider), body):
            kind = payload.get("type") or name
            if name is None and "content" in payload:
                for block in payload["content"]:
                    if block.get("type") == "text":
                        text.append(block["text"])
                        if on_text:
                            on_text(block["text"])
                    elif block.get("type") == "tool_use":
                        blocks[len(blocks)] = {"id": block["id"], "name": block["name"], "json": json.dumps(block.get("input") or {})}
                break
            if kind == "error":
                error = payload.get("error") or {}
                raise classify(529 if error.get("type") == "overloaded_error" else 500, error.get("message", "error"))
            if kind == "content_block_start":
                block = payload.get("content_block") or {}
                if block.get("type") == "tool_use":
                    blocks[payload["index"]] = {"id": block["id"], "name": block["name"], "json": ""}
            elif kind == "content_block_delta":
                delta = payload.get("delta") or {}
                if delta.get("type") == "text_delta":
                    text.append(delta["text"])
                    if on_text:
                        on_text(delta["text"])
                elif delta.get("type") == "input_json_delta" and payload["index"] in blocks:
                    blocks[payload["index"]]["json"] += delta.get("partial_json", "")
        calls = [Call(block["id"], block["name"], as_arguments(block["json"] or "{}")) for block in blocks.values()]
        return Reply(text="".join(text).strip(), calls=calls)
