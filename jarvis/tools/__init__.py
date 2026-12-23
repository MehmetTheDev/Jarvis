import asyncio
import importlib
import inspect
import json
from dataclasses import dataclass

MODULES = (
    "knowledge", "news", "weather", "mail", "calendar", "apps", "system",
    "planner", "school", "files", "code", "reverse", "missions", "markets", "workshop",
)

REGISTRY = {}


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict
    level: str
    group: str
    summary: object
    func: object


def param(kind: str, description: str, required: bool = False, **extra) -> dict:
    schema = {"type": kind, "description": description, **extra}
    schema["_required"] = required
    return schema


def text(description, required=False, **extra):
    return param("string", description, required, **extra)


def number(description, required=False, **extra):
    return param("number", description, required, **extra)


def integer(description, required=False, **extra):
    return param("integer", description, required, **extra)


def flag(description, required=False, **extra):
    return param("boolean", description, required, **extra)


def listing(description, items=None, required=False, **extra):
    return param("array", description, required, items=items or {"type": "string"}, **extra)


def tool(name: str, description: str, /, level: str = "safe", group: str = "core", summary=None, **params):
    properties = {}
    required = []
    for key, schema in params.items():
        schema = dict(schema)
        if schema.pop("_required"):
            required.append(key)
        properties[key] = schema
    parameters = {"type": "object", "properties": properties}
    if required:
        parameters["required"] = required

    def register(func):
        REGISTRY[name] = Tool(name, description, parameters, level, group, summary, func)
        return func

    return register


def load():
    for module in MODULES:
        importlib.import_module(f"{__name__}.{module}")
    return REGISTRY


def schemas(names=None) -> list:
    load()
    return [
        {"name": item.name, "description": item.description, "parameters": item.parameters}
        for item in REGISTRY.values()
        if names is None or item.name in names
    ]


def groups() -> dict:
    load()
    result = {}
    for item in REGISTRY.values():
        result.setdefault(item.group, set()).add(item.name)
    return result


def summarize(name: str, arguments: dict) -> str:
    item = REGISTRY.get(name)
    if item and item.summary:
        try:
            return item.summary(arguments)
        except Exception:
            pass
    shown = json.dumps(arguments, ensure_ascii=False)
    return shown if len(shown) <= 400 else shown[:400] + "…"


def encode(value) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)


async def run(name: str, arguments: dict, ctx) -> str:
    load()
    item = REGISTRY.get(name)
    if not item:
        return encode({"error": f"Bilinmeyen araç: {name}"})
    accepted = set(item.parameters["properties"])
    arguments = {key: value for key, value in (arguments or {}).items() if key in accepted}
    missing = [key for key in item.parameters.get("required", []) if arguments.get(key) in (None, "")]
    if missing:
        return encode({"error": "Eksik parametre: " + ", ".join(missing)})
    try:
        if inspect.iscoroutinefunction(item.func):
            result = await item.func(ctx, **arguments)
        else:
            result = await asyncio.to_thread(item.func, ctx, **arguments)
    except Exception as exc:
        return encode({"error": f"{type(exc).__name__}: {exc}"})
    return encode(result)
