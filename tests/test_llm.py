import json

import httpx
import pytest

from jarvis.llm import Brain, Hider, LLMError, anthropic_messages, choose, classify


def sse(*events):
    return "".join(f"data: {json.dumps(e)}\n\n" for e in events) + "data: [DONE]\n\n"


def brain_with(cfg, handler):
    brain = Brain(cfg)
    brain.http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return brain


async def test_openai_stream_with_text_and_tool_calls(cfg):
    cfg.set_secret("groq", "k")
    cfg.update({"provider": "groq", "models": {"groq": "m1"}})

    def handler(request):
        body = json.loads(request.content)
        assert body["stream"] is True and body["tools"][0]["function"]["name"] == "get_time"
        assert "parameters" not in body["tools"][0]["function"]
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, text=sse(
            {"choices": [{"delta": {"content": "<think>hmm</think>Bak"}}]},
            {"choices": [{"delta": {"content": "ıyorum"}}]},
            {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "a", "function": {"name": "get_time", "arguments": "{\"time"}}]}}]},
            {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": "zone\": \"UTC\"}"}}]}}]},
        ))

    pieces = []
    brain = brain_with(cfg, handler)
    reply = await brain.reply([{"role": "user", "content": "saat"}], [{"name": "get_time", "description": "x", "parameters": {"type": "object", "properties": {}}}], pieces.append)
    assert reply.text == "Bakıyorum"
    assert "".join(pieces) == "Bakıyorum"
    assert reply.calls[0].name == "get_time" and reply.calls[0].arguments == {"timezone": "UTC"}


async def test_model_fallback_when_decommissioned(cfg):
    cfg.set_secret("groq", "k")
    cfg.update({"provider": "groq", "models": {"groq": "llama-3.3-70b-versatile"}})
    seen = []

    def handler(request):
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": "openai/gpt-oss-120b"}, {"id": "whisper-large-v3"}, {"id": "llama-3.3-70b-versatile"}]})
        model = json.loads(request.content)["model"]
        seen.append(model)
        if model == "llama-3.3-70b-versatile":
            return httpx.Response(404, json={"error": {"message": "The model `llama-3.3-70b-versatile` has been decommissioned"}})
        return httpx.Response(200, json={"choices": [{"message": {"content": "tamam"}}]})

    reply = await brain_with(cfg, handler).reply([{"role": "user", "content": "x"}])
    assert reply.text == "tamam" and reply.model == "openai/gpt-oss-120b"
    assert cfg.get("models.groq") == "openai/gpt-oss-120b"
    assert seen == ["llama-3.3-70b-versatile", "openai/gpt-oss-120b"]


async def test_anthropic_stream(cfg):
    cfg.set_secret("anthropic", "k")
    cfg.update({"provider": "anthropic", "models": {"anthropic": "claude-x"}})
    events = [
        ("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "Merhaba"}}),
        ("content_block_start", {"type": "content_block_start", "index": 1, "content_block": {"type": "tool_use", "id": "t1", "name": "calculator"}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 1, "delta": {"type": "input_json_delta", "partial_json": "{\"expression\": \"1+1\"}"}}),
    ]
    body = "".join(f"event: {name}\ndata: {json.dumps(data)}\n\n" for name, data in events)

    def handler(request):
        assert request.headers["x-api-key"] == "k"
        payload = json.loads(request.content)
        assert payload["system"] == "sys"
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, text=body)

    messages = [{"role": "system", "content": "sys"}, {"role": "user", "content": "1+1"}]
    reply = await brain_with(cfg, handler).reply(messages, [{"name": "calculator", "description": "c", "parameters": {"type": "object", "properties": {}}}])
    assert reply.text == "Merhaba" and reply.calls[0].arguments == {"expression": "1+1"}


async def test_check_reports_bad_key(cfg):
    def handler(request):
        return httpx.Response(401, json={"error": {"message": "Invalid API Key"}})

    result = await brain_with(cfg, handler).check("groq", key="bad")
    assert result == {"ok": False, "code": "auth", "error": "Invalid API Key"}


async def test_not_ready_without_key(cfg):
    cfg.update({"provider": "openai"})
    with pytest.raises(LLMError) as caught:
        await Brain(cfg).reply([{"role": "user", "content": "x"}])
    assert caught.value.code == "auth"


def test_classify_and_choose():
    assert classify(429, "slow down").code == "rate"
    assert classify(400, "tools are not supported for this model").code == "tools"
    assert classify(413, "Request too large: tokens per minute").code == "size"
    assert choose(["gemini-2.5-flash-preview-05-20", "gemini-2.5-flash", "gemini-2.5-pro"], [r"^gemini-\d+(\.\d+)?-flash$"]) == "gemini-2.5-flash"


def test_hider_strips_tags_across_chunks():
    out = []
    hider = Hider(out.append)
    for piece in ["Mer", "haba <th", "ink>gizli</thi", "nk> dünya <tool>{}</tool>!"]:
        hider.feed(piece)
    hider.flush()
    assert "".join(out) == "Merhaba  dünya !"


def test_anthropic_conversion_merges_tool_results():
    system, converted = anthropic_messages([
        {"role": "system", "content": "s"},
        {"role": "user", "content": "q"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "1", "function": {"name": "a", "arguments": "{}"}}, {"id": "2", "function": {"name": "b", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "1", "content": "r1"},
        {"role": "tool", "tool_call_id": "2", "content": "r2"},
    ])
    assert system == "s"
    assert [m["role"] for m in converted] == ["user", "assistant", "user"]
    assert len(converted[2]["content"]) == 2
