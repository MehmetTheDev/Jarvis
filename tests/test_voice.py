import base64
import json

import httpx
import pytest

from jarvis.voice import Voice, VoiceError, speakable


def voice_with(cfg, handler):
    return Voice(cfg, httpx.AsyncClient(transport=httpx.MockTransport(handler)))


def test_speakable_strips_markup():
    text = "**Merhaba** efendim! 🎉\n- madde\n`kod` [link](https://x.y) https://a.b/c"
    assert speakable(text) == "Merhaba efendim! madde kod link"


async def test_elevenlabs_request(cfg):
    cfg.set_secret("elevenlabs", "el")
    cfg.update({"voice": {"engine": "elevenlabs", "elevenlabs": {"voice": "abc"}}})

    def handler(request):
        assert request.url.path == "/v1/text-to-speech/abc"
        assert request.headers["xi-api-key"] == "el"
        assert json.loads(request.content)["model_id"] == "eleven_multilingual_v2"
        return httpx.Response(200, content=b"mp3")

    assert await voice_with(cfg, handler).speak("Selam") == (b"mp3", "audio/mpeg")


async def test_fish_request(cfg):
    cfg.set_secret("fish", "fk")
    cfg.update({"voice": {"engine": "fish", "fish": {"voice": "ref1"}}})

    def handler(request):
        assert request.headers["model"] == "s1" and request.headers["authorization"] == "Bearer fk"
        assert json.loads(request.content)["reference_id"] == "ref1"
        return httpx.Response(200, content=b"fish")

    assert (await voice_with(cfg, handler).speak("Selam"))[0] == b"fish"


async def test_gemini_tts_falls_back_and_wraps_pcm(cfg):
    cfg.set_secret("gemini", "g")
    cfg.update({"voice": {"engine": "gemini", "gemini": {"model": "old-tts"}}})
    pcm = base64.b64encode(b"\x00\x01" * 100).decode()

    def handler(request):
        if "old-tts" in request.url.path:
            return httpx.Response(404, json={"error": {"message": "not found"}})
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;rate=24000", "data": pcm}}]}}]})

    audio, mime = await voice_with(cfg, handler).speak("Selam")
    assert mime == "audio/wav" and audio.startswith(b"RIFF")


async def test_missing_key_and_browser(cfg):
    cfg.update({"voice": {"engine": "elevenlabs"}})
    with pytest.raises(VoiceError) as caught:
        await Voice(cfg).speak("x")
    assert caught.value.code == "auth"
    with pytest.raises(VoiceError):
        await Voice(cfg).speak("x", "browser")


async def test_whisper_transcription(cfg):
    cfg.set_secret("groq", "gq")
    cfg.update({"hearing": {"engine": "groq"}})

    def handler(request):
        assert request.url.path.endswith("/audio/transcriptions")
        return httpx.Response(200, json={"text": " merhaba jarvis "})

    assert await voice_with(cfg, handler).hear(b"webm", "audio/webm;codecs=opus", "tr") == "merhaba jarvis"
