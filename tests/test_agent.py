import asyncio

from jarvis.agent import Agent
from jarvis.bus import Bus
from jarvis.llm import Call, LLMError, Reply


class ScriptedBrain:
    def __init__(self, replies, fail_tools=False):
        self.replies = list(replies)
        self.calls = []
        self.fail_tools = fail_tools

    async def reply(self, messages, tools=None, on_text=None, provider=None, model=None):
        self.calls.append({"messages": messages, "tools": tools})
        if self.fail_tools and tools:
            raise LLMError("tools", "tools not supported", 400)
        reply = self.replies.pop(0)
        if on_text and reply.text:
            on_text(reply.text)
        reply.provider, reply.model = "groq", "m"
        return reply


def make(cfg, store, brain):
    cfg.set_secret("groq", "k")
    cfg.update({"provider": "groq", "models": {"groq": "m"}})
    bus = Bus()
    listener = bus.join("desktop")
    return Agent(cfg, store, bus, brain), listener


def drain(listener):
    events = []
    while not listener.queue.empty():
        events.append(listener.queue.get_nowait())
    return events


async def test_tool_loop_persists_history(cfg, store):
    brain = ScriptedBrain([Reply(calls=[Call("c1", "calculator", {"expression": "6*7"})]), Reply(text="Sonuç 42.")])
    agent, listener = make(cfg, store, brain)
    await agent.start("6 çarpı 7?")
    events = drain(listener)
    kinds = [e["type"] for e in events]
    assert kinds[0] == "user" and "assistant" in kinds and kinds[-1] == "state"
    assert next(e for e in events if e["type"] == "assistant")["text"] == "Sonuç 42."
    tool_result = brain.calls[1]["messages"][-1]
    assert tool_result["role"] == "tool" and "42" in tool_result["content"]
    assert [m["role"] for m in agent.history()] == ["user", "assistant", "tool", "assistant"]


async def test_compact_mode_routes_tools(cfg, store):
    brain = ScriptedBrain([Reply(text="ok")])
    agent, _ = make(cfg, store, brain)
    await agent.start("bana mail at")
    names = {t["name"] for t in brain.calls[0]["tools"]}
    assert "mail_send" in names and "enable_tools" in names and "run_command" not in names


async def test_enable_tools_extends_toolset(cfg, store):
    brain = ScriptedBrain([Reply(calls=[Call("e", "enable_tools", {"group": "reverse"})]), Reply(text="hazır")])
    agent, _ = make(cfg, store, brain)
    await agent.start("şunu incele lütfen")
    assert "reverse_engineer" in {t["name"] for t in brain.calls[1]["tools"]}


async def test_critical_tool_waits_for_confirmation(cfg, store):
    brain = ScriptedBrain([Reply(calls=[Call("d", "delete_file", {"path": "yok.txt"})]), Reply(text="iptal edildi")])
    agent, listener = make(cfg, store, brain)
    task = agent.start("dosyayı sil")
    for _ in range(100):
        await asyncio.sleep(0.01)
        confirm = next((e for e in drain(listener) if e["type"] == "confirm"), None)
        if confirm:
            break
    assert confirm and confirm["level"] == "critical"
    assert agent.answer(confirm["id"], False)
    await task
    assert "onaylamadı" in brain.calls[1]["messages"][-1]["content"]


async def test_text_mode_fallback(cfg, store):
    brain = ScriptedBrain([], fail_tools=True)
    brain.replies = [Reply(text='Hesaplıyorum <tool>{"name": "calculator", "arguments": {"expression": "2+2"}}</tool>'), Reply(text="4 ediyor.")]
    agent, listener = make(cfg, store, brain)
    await agent.start("2+2")
    assert "groq" in agent.plain_providers
    assert next(e for e in drain(listener) if e["type"] == "assistant")["text"] == "4 ediyor."
    assert brain.calls[-1]["tools"] is None
    assert "<tool>" in brain.calls[-1]["messages"][0]["content"]


async def test_errors_are_explained(cfg, store):
    class Broken:
        async def reply(self, *args, **kwargs):
            raise LLMError("rate", "429", 429)

    agent, listener = make(cfg, store, Broken())
    await agent.start("selam")
    error = next(e for e in drain(listener) if e["type"] == "error")
    assert error["code"] == "rate" and "sınır" in error["text"]


async def test_stop_cancels(cfg, store):
    class Slow:
        async def reply(self, *args, **kwargs):
            await asyncio.sleep(5)

    agent, listener = make(cfg, store, Slow())
    task = agent.start("yavaş")
    await asyncio.sleep(0.05)
    assert agent.stop()
    await task
    assert any(e["type"] == "info" for e in drain(listener))


async def test_vision_falls_back_to_image_model(cfg, store):
    class Picky:
        async def reply(self, messages, tools=None, on_text=None, provider=None, model=None):
            if model != "meta-llama/llama-4-scout-17b-16e-instruct":
                raise LLMError("request", "content must be a string", 400)
            return Reply(text="Vh7 mat")

        async def models(self, provider):
            return ["openai/gpt-oss-120b", "meta-llama/llama-4-scout-17b-16e-instruct"]

    agent, _ = make(cfg, store, Picky())
    assert await agent.ctx.see("aGk=", "image/jpeg", "mat var mı") == "Vh7 mat"
