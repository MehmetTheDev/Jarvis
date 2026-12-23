import json

from . import tools

MODELS = ["gemini-3.8-live", "gemini-3.1-flash-live-preview", "gemini-2.5-flash-native-audio-preview-12-2025"]
VOICES = ["Charon", "Orus", "Fenrir", "Puck", "Iapetus", "Algenib", "Kore", "Aoede", "Leda", "Zephyr"]
SYNC = ("2.5", "3.1")
KEEP = {"type", "description", "properties", "required", "items", "enum"}
SKIP = {"enable_tools"}

STYLE = {
    "tr": (
        "\n\nŞu an sesli canlı konuşmadasın. Kısa, doğal ve konuşur gibi cevap ver; liste, tablo, markdown, emoji kullanma. "
        "Sayıları ve kısaltmaları okunacağı gibi söyle. Bir araç çalışırken kısaca 'Hemen bakıyorum efendim' gibi bir şey diyebilirsin."
    ),
    "en": (
        "\n\nYou are in a live voice conversation. Answer briefly and naturally, as speech; no lists, tables, markdown or emoji. "
        "Say numbers and abbreviations the way they are read aloud. While a tool runs you may say something short like 'One moment, sir'."
    ),
}


def candidates(chosen: str) -> list:
    chosen = (chosen or "auto").strip().removeprefix("models/")
    if chosen == "auto":
        return list(MODELS)
    return [chosen] + [m for m in MODELS if m != chosen]


def schema(node):
    if not isinstance(node, dict):
        return node
    out = {}
    for key, value in node.items():
        if key not in KEEP:
            continue
        if key == "type":
            out[key] = str(value).upper()
        elif key == "properties":
            out[key] = {name: schema(child) for name, child in value.items()}
        elif key == "items":
            out[key] = schema(value)
        else:
            out[key] = value
    return out


def declarations() -> list:
    found = []
    for item in tools.schemas():
        if item["name"] in SKIP:
            continue
        entry = {"name": item["name"], "description": item["description"][:900]}
        if item["parameters"].get("properties"):
            entry["parameters"] = schema(item["parameters"])
        found.append(entry)
    return found


def recent(agent, limit: int = 10) -> str:
    lines = []
    for message in agent.history()[-limit:]:
        content = message.get("content")
        if message.get("role") not in ("user", "assistant") or not isinstance(content, str) or not content.strip():
            continue
        who = "Kullanıcı" if message["role"] == "user" else "Jarvis"
        lines.append(f"{who}: {content.strip()[:400]}")
    return "\n".join(lines)


def setup(cfg, agent) -> dict:
    lang = agent.lang()
    options = cfg.get("live") or {}
    instruction = agent.prompt()["content"] + STYLE[lang]
    past = recent(agent)
    if past:
        instruction += ("\n\nSon konuşmalar:\n" if lang == "tr" else "\n\nRecent conversation:\n") + past
    return {
        "key": cfg.secret("gemini"),
        "models": candidates(options.get("model")),
        "sync": list(SYNC),
        "voice": options.get("voice") or "Charon",
        "lang": lang,
        "system": instruction,
        "tools": declarations(),
    }


def result_payload(raw: str):
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        return {"result": raw}
    return value if isinstance(value, dict) else {"result": value}
