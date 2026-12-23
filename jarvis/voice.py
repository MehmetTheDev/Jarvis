import base64
import io
import re
import wave

import httpx

ENGINES = ("edge", "elevenlabs", "fish", "gemini", "browser")
HEARING = ("browser", "groq", "gemini", "openai")
GEMINI_VOICES = [
    "Charon", "Kore", "Puck", "Fenrir", "Orus", "Zephyr", "Aoede", "Leda", "Enceladus", "Iapetus", "Umbriel",
    "Algieba", "Algenib", "Rasalgethi", "Alnilam", "Schedar", "Gacrux", "Achird", "Sadaltager", "Despina",
    "Erinome", "Laomedeia", "Achernar", "Pulcherrima", "Zubenelgenubi", "Vindemiatrix", "Sadachbia", "Sulafat",
    "Callirrhoe", "Autonoe",
]
GEMINI_TTS = ["gemini-2.5-flash-preview-tts", "gemini-2.5-flash-tts", "gemini-2.5-pro-preview-tts"]


class VoiceError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def speakable(value: str) -> str:
    value = re.sub(r"```.*?```", " ", value or "", flags=re.S)
    value = re.sub(r"`([^`]*)`", r"\1", value)
    value = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", value)
    value = re.sub(r"https?://\S+", " ", value)
    value = re.sub(r"^\s*(#+|[-*•]|\d+[.)])\s+", "", value, flags=re.M)
    value = re.sub(r"[*_#>~|]+", " ", value)
    value = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", "", value)
    return re.sub(r"\s+", " ", value).strip()


def wav(pcm: bytes, rate: int = 24000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(rate)
        stream.writeframes(pcm)
    return buffer.getvalue()


def failure(response: httpx.Response) -> VoiceError:
    try:
        payload = response.json()
        detail = payload.get("detail") or payload.get("error") or payload.get("message") or payload
        if isinstance(detail, dict):
            detail = detail.get("message") or detail.get("status") or str(detail)
    except ValueError:
        detail = response.text[:200]
    return VoiceError("auth" if response.status_code in (401, 403) else "failed", f"HTTP {response.status_code}: {detail}")


def suffix(mime: str) -> str:
    for marker, extension in (("ogg", "ogg"), ("mp4", "mp4"), ("aac", "mp4"), ("wav", "wav"), ("mpeg", "mp3")):
        if marker in (mime or ""):
            return extension
    return "webm"


class Voice:
    def __init__(self, cfg, http: httpx.AsyncClient = None):
        self.cfg = cfg
        self.http = http or httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0))

    def setting(self, engine: str, key: str, default=""):
        return self.cfg.get(f"voice.{engine}.{key}") or default

    async def speak(self, text: str, engine: str = None) -> tuple:
        speech = speakable(text)[:3000]
        if not speech:
            raise VoiceError("empty", "Seslendirilecek metin yok")
        chosen = engine or self.cfg.get("voice.engine") or "edge"
        if chosen == "browser":
            raise VoiceError("browser", "Tarayıcı sesi seçili")
        handler = getattr(self, f"via_{chosen}", None)
        if not handler:
            raise VoiceError("engine", f"Bilinmeyen ses motoru: {chosen}")
        return await handler(speech)

    async def via_edge(self, speech: str) -> tuple:
        try:
            import edge_tts
        except ImportError:
            raise VoiceError("missing", "edge-tts kurulu değil")
        default = "en-GB-RyanNeural" if self.cfg.get("language") == "en" else "tr-TR-AhmetNeural"
        chunks = []
        try:
            async for item in edge_tts.Communicate(speech, self.setting("edge", "voice", default)).stream():
                if item["type"] == "audio":
                    chunks.append(item["data"])
        except Exception as exc:
            raise VoiceError("failed", f"Edge: {exc}")
        if not chunks:
            raise VoiceError("failed", "Edge ses üretmedi")
        return b"".join(chunks), "audio/mpeg"

    async def via_elevenlabs(self, speech: str) -> tuple:
        key = self.cfg.secret("elevenlabs")
        if not key:
            raise VoiceError("auth", "ElevenLabs API anahtarı girilmemiş")
        voice = self.setting("elevenlabs", "voice", "JBFqnCBsd6RMkjVDRZzb")
        response = await self.http.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
            params={"output_format": "mp3_44100_128"},
            headers={"xi-api-key": key, "content-type": "application/json"},
            json={"text": speech, "model_id": self.setting("elevenlabs", "model", "eleven_multilingual_v2")},
        )
        if response.status_code != 200:
            raise failure(response)
        return response.content, "audio/mpeg"

    async def via_fish(self, speech: str) -> tuple:
        key = self.cfg.secret("fish")
        if not key:
            raise VoiceError("auth", "Fish Audio API anahtarı girilmemiş")
        body = {"text": speech, "format": "mp3", "mp3_bitrate": 128, "latency": "balanced", "normalize": True}
        reference = self.setting("fish", "voice")
        if reference:
            body["reference_id"] = reference
        response = await self.http.post(
            "https://api.fish.audio/v1/tts",
            headers={"authorization": f"Bearer {key}", "content-type": "application/json", "model": self.setting("fish", "model", "s1")},
            json=body,
        )
        if response.status_code != 200:
            raise failure(response)
        return response.content, "audio/mpeg"

    async def via_gemini(self, speech: str) -> tuple:
        key = self.cfg.secret("gemini")
        if not key:
            raise VoiceError("auth", "Gemini API anahtarı girilmemiş")
        chosen = self.setting("gemini", "model")
        candidates = ([chosen] if chosen else []) + [model for model in GEMINI_TTS if model != chosen]
        last = None
        for model in candidates:
            response = await self.http.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": key, "content-type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": speech}]}],
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": self.setting("gemini", "voice", "Charon")}}},
                    },
                },
            )
            if response.status_code == 404:
                last = failure(response)
                continue
            if response.status_code != 200:
                raise failure(response)
            parts = ((response.json().get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
            inline = next((part["inlineData"] for part in parts if "inlineData" in part), None)
            if not inline:
                raise VoiceError("failed", "Gemini ses döndürmedi")
            rate = re.search(r"rate=(\d+)", inline.get("mimeType", ""))
            return wav(base64.b64decode(inline["data"]), int(rate.group(1)) if rate else 24000), "audio/wav"
        raise last or VoiceError("failed", "Gemini ses modeli bulunamadı")

    async def voices(self, engine: str) -> list:
        if engine == "gemini":
            return [{"id": name, "name": name} for name in GEMINI_VOICES]
        if engine == "edge":
            try:
                import edge_tts
                listing = await edge_tts.list_voices()
            except Exception as exc:
                raise VoiceError("failed", str(exc))
            return [
                {"id": item["ShortName"], "name": f"{item['ShortName'].split('-', 2)[-1].replace('Neural', '')} · {item['Locale']} · {item['Gender']}"}
                for item in listing
                if item["Locale"].startswith(("tr-", "en-"))
            ]
        if engine == "elevenlabs":
            key = self.cfg.secret("elevenlabs")
            if not key:
                raise VoiceError("auth", "ElevenLabs API anahtarı girilmemiş")
            response = await self.http.get("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": key})
            if response.status_code != 200:
                raise failure(response)
            return [{"id": item["voice_id"], "name": item["name"]} for item in response.json().get("voices", [])]
        return []

    async def hear(self, audio: bytes, mime: str, language: str) -> str:
        chosen = self.cfg.get("hearing.engine") or "browser"
        order = [chosen] if chosen in HEARING[1:] else list(HEARING[1:])
        last = None
        for engine in order:
            if not self.cfg.secret(engine):
                continue
            try:
                return await getattr(self, f"hear_{engine}")(audio, mime, language or "tr")
            except (VoiceError, httpx.HTTPError) as exc:
                last = exc if isinstance(exc, VoiceError) else VoiceError("failed", str(exc))
        raise last or VoiceError("auth", "Sunucu tarafı ses tanıma için Groq, Gemini ya da OpenAI anahtarı gerekli")

    async def whisper(self, url: str, key: str, model: str, audio: bytes, mime: str, language: str) -> str:
        response = await self.http.post(
            url,
            headers={"authorization": f"Bearer {key}"},
            files={"file": (f"ses.{suffix(mime)}", audio, (mime or "audio/webm").split(";")[0])},
            data={"model": model, "language": language, "response_format": "json"},
        )
        if response.status_code != 200:
            raise failure(response)
        return (response.json().get("text") or "").strip()

    async def hear_groq(self, audio, mime, language):
        return await self.whisper("https://api.groq.com/openai/v1/audio/transcriptions", self.cfg.secret("groq"),
                                  "whisper-large-v3-turbo", audio, mime, language)

    async def hear_openai(self, audio, mime, language):
        return await self.whisper("https://api.openai.com/v1/audio/transcriptions", self.cfg.secret("openai"),
                                  "whisper-1", audio, mime, language)

    async def hear_gemini(self, audio, mime, language):
        response = await self.http.post(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
            headers={"x-goog-api-key": self.cfg.secret("gemini"), "content-type": "application/json"},
            json={"contents": [{"parts": [
                {"text": f"Transcribe this audio exactly ({language}). Return only the spoken words."},
                {"inlineData": {"mimeType": (mime or "audio/webm").split(";")[0], "data": base64.b64encode(audio).decode()}},
            ]}]},
        )
        if response.status_code != 200:
            raise failure(response)
        parts = ((response.json().get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
        return "".join(part.get("text", "") for part in parts).strip()
