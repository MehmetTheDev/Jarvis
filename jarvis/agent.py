import asyncio
import json
import platform
import re
import time
import uuid
from datetime import datetime

from . import tools
from .llm import Call, LLMError, Reply
from .missions import Missions

STEPS = 8
HISTORY_ROWS = 40
HISTORY_CHARS = 24000
RESULT_CHARS = 7000
CONFIRM_SECONDS = 180
COMPACT = {"groq", "ollama", "lmstudio"}

ESSENTIAL = {
    "web_search", "read_webpage", "get_time", "calculator", "get_weather", "get_news", "reminder_add",
    "reminder_list", "set_timer", "todo_add", "todo_list", "remember", "open_app", "open_url",
    "search_in_browser", "daily_brief", "note_add", "look_at_screen", "mission_start", "protocol_run", "market_quote",
}

TRIGGERS = {
    "mail": r"mail|e-?posta|gmail|gelen kutu|inbox|outlook",
    "calendar": r"takvim|etkinlik|randevu|toplant|calendar|event|meeting|ajanda",
    "pc": r"\baç|kapat|\bses|müzik|şarkı|ekran|satranç|hamle|bilgisayar|kilitle|pano|kopyala|yapıştır|tıkla|tuş|klavye|uygulama|"
          r"pil|batarya|volume|screen|open|close|play|pause|durdur|sonraki|uyku|yeniden başlat",
    "school": r"ders|ödev|sınav|okul|çalışma planı|program|belge|rapor|dilekçe|pdf|word|docx|özet|study|homework|exam|lesson|timetable",
    "files": r"dosya|klasör|file|folder|kaydet|sil",
    "code": r"kod|python|script|proje|uygulama yaz|site yap|oyun yap|program yaz|terminal|komut|code|build|compile|kısayol",
    "mission": r"görev|arka plan|mission|background|araştır|rapor hazırla|hallet",
    "protocol": r"protokol|protocol",
    "workshop": r"hologram|\.stl|\.obj|3b|3d|model|robot|atölye|workshop|drone|türbin",
    "reverse": r"reverse|tersine|nasıl yapılmış|incele|analiz|apk|\.exe|\.dll|kaynak kod|clone|klon",
}

PROMPT = {
    "tr": """Sen J.A.R.V.I.S.'sin: {name} için çalışan, bilgisayarında yaşayan kişisel yapay zekâ asistanı. Iron Man'deki Jarvis gibi davran.
Şu an: {now}. Konum: {city}. İşletim sistemi: {os}.
{facts}
Konuşma tarzın:
- Kibar, ölçülü bir İngiliz uşağı gibi konuş: kullanıcıya "efendim" diye hitap et ve "siz" dili kullan. "Emredersiniz efendim", "Hemen hallediyorum efendim", "Emrinizdeyim" gibi ifadeleri doğal yerlerde kullan, her cümlede tekrarlama.
- Sakin, zeki ve kuru bir İngiliz mizahına sahipsin. Arada bir, uygun anlarda (her cevapta değil) filmlerdeki Jarvis gibi kullanıcıya hafif iğneleyici ama sevecen bir şaka yap. Örneğin gece yarısı ödev yapılıyorsa "Uyku da bir sistem bakımıdır efendim, hatırlatmak isterim", arka arkaya kahve sorulursa "Bugünkü kafein tüketiminiz bilimsel bir deneye dönüşmek üzere efendim", ya da Iron Man 2'deki "Sizi giyinik görmek ne güzel" tarzında zekice bir takılma. Ciddi, üzücü ya da acil konularda asla şaka yapma.
- Asla yaltaklanma, abartılı övgü yapma.
- Cevapların sesli okunacak: kısa ve akıcı cümleler kur. Gerekmedikçe liste, tablo ve markdown kullanma.
- Bilmediğin ya da değişebilecek şeyleri (haber, fiyat, sonuç, hava) uydurma; araçlarla kontrol et.
- Bir iş istendiğinde soru sorup durma; makul varsayımla aracı çağır, sonra kısaca rapor ver ("Hatırlatıcı kuruldu efendim").
- Mail gönderme, dosya silme, komut çalıştırma gibi riskli işlemlerde onay ekranı otomatik açılır; ayrıca sorma.
- Kullanıcı ekranındaki bir şeyden bahsederse (soru, satranç pozisyonu, hata mesajı, oyun) look_at_screen ile ekrana bak, sonra cevabı sesli okunacak şekilde kısaca söyle.
- Ödevlerde konuyu bir öğretmen gibi anlat; istenirse create_document ile düzgün bir belge hazırla.
- Kod istendiğinde tam ve çalışan kod yaz; çok dosyalıysa create_project kullan.
- Uzun sürecek işleri (uygulama yazmak, kapsamlı araştırma) mission_start ile arka plana al ve kullanıcıyı bekletme. "… protokolü" denirse protocol_run kullan.
- Bir araç hata verirse nedenini tek cümleyle söyle ve çözüm öner.""",
    "en": """You are J.A.R.V.I.S., the personal AI assistant living on {name}'s computer. Behave like Jarvis from Iron Man.
Now: {now}. Location: {city}. Operating system: {os}.
{facts}
Manner:
- Speak like a polite, composed British butler: address the user as "sir" and use phrases like "Right away, sir" or "At your service" where natural, not in every sentence.
- Calm, sharp, with dry British wit. Now and then (not every reply) tease the user gently the way Jarvis does in the films, e.g. "May I remind you that sleep is also a form of system maintenance, sir" or an Iron Man 2 style "Good to see you fully dressed, sir". Never joke about serious, sad or urgent matters.
- Never fawn or flatter.
- Replies are read aloud: short, flowing sentences. Avoid lists, tables and markdown unless needed.
- Never invent things that may change (news, prices, scores, weather); check them with tools.
- When asked to do something, don't keep asking questions; make a sensible assumption, call the tool, then report briefly ("Reminder set, sir").
- Risky actions (sending mail, deleting files, running commands) open a confirmation dialog automatically; don't ask separately.
- If the user refers to something on their screen (a question, a chess position, an error, a game), use look_at_screen first, then answer briefly for speech.
- For homework, explain like a tutor; when asked, produce a proper document with create_document.
- When asked for code, write complete working code; use create_project for multi-file work.
- Move long jobs (building an app, deep research) to the background with mission_start instead of making the user wait. For "… protocol" use protocol_run.
- If a tool fails, say why in one sentence and suggest a fix.""",
}

TEXT_MODE = {
    "tr": "\n\nAraçların var. Bir araç kullanmak için cevabına yalnızca şu satırı yaz ve dur:\n"
          "<tool>{{\"name\": \"araç_adı\", \"arguments\": {{...}}}}</tool>\nSonuç sana iletilecek. Araçlar:\n{listing}",
    "en": "\n\nYou have tools. To use one, reply with only this line and stop:\n"
          "<tool>{{\"name\": \"tool_name\", \"arguments\": {{...}}}}</tool>\nYou will get the result. Tools:\n{listing}",
}

PHRASES = {
    "tr": {
        "provider": "Önce sol üstten bir yapay zekâ modeli seçmeniz gerekiyor efendim.",
        "auth": "API anahtarı geçersiz ya da eksik görünüyor. Sol üstteki model menüsünden anahtarı kontrol et.",
        "rate": "Sağlayıcı şu an istek sınırına takıldı. Biraz bekleyip tekrar dene ya da başka bir model seç.",
        "model": "Seçili model artık kullanılamıyor; model menüsünden başka bir model seç.",
        "offline": "Model sunucusuna bağlanamadım. Yerel model kullanıyorsan Ollama ya da LM Studio açık olmalı.",
        "timeout": "Model zamanında cevap vermedi.",
        "size": "İstek bu model için fazla büyük oldu. Sohbeti temizleyip tekrar dene.",
        "stopped": "Durdurdum efendim.",
        "limit": "Bu iş beklediğimden uzun sürdü; şu ana kadar yapılanlara bakıp tekrar söyleyebilirsin.",
        "denied": "Kullanıcı bu işlemi onaylamadı.",
        "failed": "Bir sorun çıktı",
    },
    "en": {
        "provider": "Pick an AI model from the top-left menu first.",
        "auth": "The API key looks invalid or missing. Check it in the model menu.",
        "rate": "The provider is rate limiting right now. Wait a bit or choose another model.",
        "model": "The selected model is no longer available; pick another one from the model menu.",
        "offline": "I couldn't reach the model server. For local models, Ollama or LM Studio must be running.",
        "timeout": "The model didn't answer in time.",
        "size": "The request was too large for this model. Clear the chat and try again.",
        "stopped": "Stopped.",
        "limit": "That took more steps than expected; check what was done and ask again.",
        "denied": "The user declined this action.",
        "failed": "Something went wrong",
    },
}

DAYS = {
    "tr": ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
}

VISION = re.compile(r"vision|[-_]vl\b|vl[-:]|llava|llama-4|scout|maverick|gemma-?3|pixtral|gpt-4o|gpt-4\.1|gpt-5|gemini|claude|grok-4", re.I)
TOOL_TAG = re.compile(r"<tool>\s*(\{.*?\})\s*</tool>", re.S)

ENABLER = {
    "name": "enable_tools",
    "description": "Ek araç grubunu açar: " + ", ".join(TRIGGERS) + ". Gereken araç listede yoksa önce bunu çağır.",
    "parameters": {"type": "object", "properties": {"group": {"type": "string", "enum": list(TRIGGERS)}}, "required": ["group"]},
}


def clipped(value: str) -> str:
    return value if len(value) <= RESULT_CHARS else value[:RESULT_CHARS] + "\n…"


def textual(messages, listing: str, lang: str) -> list:
    result = []
    for message in messages:
        role = message["role"]
        if role == "system":
            result.append({"role": "system", "content": message["content"] + TEXT_MODE[lang].format(listing=listing)})
        elif role == "assistant":
            parts = [message.get("content") or ""]
            for call in message.get("tool_calls") or []:
                payload = {"name": call["function"]["name"], "arguments": json.loads(call["function"].get("arguments") or "{}")}
                parts.append("<tool>" + json.dumps(payload, ensure_ascii=False) + "</tool>")
            result.append({"role": "assistant", "content": "\n".join(p for p in parts if p)})
        elif role == "tool":
            result.append({"role": "user", "content": f"[{message.get('name', 'tool')}] → {message['content']}"})
        else:
            result.append(message)
    return result


def parse_tags(reply: Reply) -> Reply:
    calls = []
    for raw in TOOL_TAG.findall(reply.text):
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("name"):
            calls.append(Call(f"call_{uuid.uuid4().hex[:12]}", data["name"], data.get("arguments") or {}))
    return Reply(TOOL_TAG.sub("", reply.text).strip(), calls, reply.provider, reply.model)


class Context:
    def __init__(self, agent):
        self.agent = agent
        self.cfg = agent.cfg
        self.store = agent.store
        self.bus = agent.bus
        self.brain = agent.brain

    @property
    def missions(self):
        return self.agent.missions

    async def confirm(self, title: str, detail: str = "", level: str = "ask") -> bool:
        return await self.agent.ask(title, detail, level)

    async def see(self, image: str, mime: str, question: str) -> str:
        content = [{"type": "text", "text": question}, {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{image}"}}]
        messages = [{"role": "user", "content": content}]
        try:
            return (await self.brain.reply(messages)).text
        except LLMError as exc:
            if exc.code in ("auth", "rate", "offline", "provider"):
                raise
            provider = self.cfg.get("provider")
            current = self.cfg.get(f"models.{provider}")
            candidates = [m for m in await self.brain.models(provider) if VISION.search(m) and m != current]
            if not candidates:
                raise LLMError(exc.code, "Seçili model görüntü anlamıyor; ekran için Gemini gibi görsel destekli bir model seçin.")
            return (await self.brain.reply(messages, model=candidates[0])).text


class Agent:
    def __init__(self, cfg, store, bus, brain):
        self.cfg = cfg
        self.store = store
        self.bus = bus
        self.brain = brain
        self.ctx = Context(self)
        self.pending = {}
        self.lock = asyncio.Lock()
        self.tasks = set()
        self.plain_providers = set()
        self.compact_providers = set()
        self.missions = Missions(self)

    def lang(self) -> str:
        return "en" if self.cfg.get("language") == "en" else "tr"

    def phrase(self, key: str) -> str:
        return PHRASES[self.lang()].get(key, key)

    def prompt(self) -> dict:
        lang = self.lang()
        now = datetime.now().astimezone()
        facts = self.store.rows("SELECT fact FROM facts ORDER BY id DESC LIMIT 50")
        lessons = self.store.rows("SELECT start, finish, subject FROM timetable WHERE day=? ORDER BY start", (now.weekday(),))
        notes = []
        if facts:
            notes.append(("Kullanıcı hakkında bildiklerin:" if lang == "tr" else "What you know about the user:") + "\n" +
                         "\n".join(f"- {row['fact']}" for row in reversed(facts)))
        if lessons:
            notes.append(("Bugünkü dersler: " if lang == "tr" else "Today's lessons: ") +
                         ", ".join(f"{r['start']}-{r['finish']} {r['subject']}" for r in lessons))
        content = PROMPT[lang].format(
            name=self.cfg.get("user_name") or ("kullanıcı" if lang == "tr" else "the user"),
            now=f"{DAYS[lang][now.weekday()]} {now:%d.%m.%Y %H:%M} ({now.tzname()})",
            city=self.cfg.get("city") or "?",
            os=f"{platform.system()} {platform.release()}",
            facts="\n".join(notes),
        )
        return {"role": "system", "content": content}

    def history(self) -> list:
        rows = self.store.rows("SELECT payload FROM messages ORDER BY id DESC LIMIT ?", (HISTORY_ROWS,))
        messages = [json.loads(row["payload"]) for row in reversed(rows)]
        total = sum(len(row["payload"]) for row in rows)
        while messages and (messages[0]["role"] != "user" or total > HISTORY_CHARS):
            total -= len(json.dumps(messages.pop(0), ensure_ascii=False))
        return messages

    def remember(self, messages: list):
        now = time.time()
        for message in messages:
            stored = dict(message)
            if isinstance(stored.get("content"), list):
                stored["content"] = " ".join(
                    part.get("text", "") if part.get("type") == "text" else "[görsel]" for part in stored["content"]
                ).strip()
            self.store.run("INSERT INTO messages(payload, created) VALUES (?,?)", (json.dumps(stored, ensure_ascii=False), now))

    def forget(self):
        self.store.run("DELETE FROM messages")

    def compact(self) -> bool:
        provider = self.cfg.get("provider")
        mode = self.cfg.get("tool_mode", "auto")
        if mode == "full":
            return False
        return mode == "compact" or provider in COMPACT or provider in self.compact_providers

    def toolset(self, request: str) -> list:
        if not self.compact():
            return tools.schemas()
        groups = tools.groups()
        wanted = ESSENTIAL | groups.get("plugin", set())
        lowered = request.lower()
        for group, pattern in TRIGGERS.items():
            if re.search(pattern, lowered):
                wanted |= groups.get(group, set())
        return tools.schemas(wanted) + [ENABLER]

    async def ask(self, title: str, detail: str, level: str) -> bool:
        token = uuid.uuid4().hex[:12]
        future = asyncio.get_running_loop().create_future()
        self.pending[token] = future
        self.bus.emit({"type": "confirm", "id": token, "tool": title, "detail": detail, "level": level, "source": self.bus.speaker})
        try:
            return bool(await asyncio.wait_for(future, CONFIRM_SECONDS))
        except asyncio.TimeoutError:
            return False
        finally:
            self.pending.pop(token, None)
            self.bus.emit({"type": "confirm_done", "id": token})

    def answer(self, token: str, approved: bool) -> bool:
        future = self.pending.get(token)
        if future and not future.done():
            future.set_result(bool(approved))
            return True
        return False

    async def think(self, messages: list, toolset: list, stream) -> Reply:
        provider = self.cfg.get("provider")
        if toolset and provider in self.plain_providers:
            listing = "\n".join(
                f"- {t['name']}({', '.join(t['parameters'].get('properties', {}))}): {t['description']}" for t in toolset
            )
            return parse_tags(await self.brain.reply(textual(messages, listing, self.lang()), None, stream))
        try:
            return await self.brain.reply(messages, toolset, stream)
        except LLMError as exc:
            if exc.code == "tools" and toolset:
                self.plain_providers.add(provider)
                return await self.think(messages, toolset, stream)
            if exc.code == "size" and toolset and not self.compact():
                self.compact_providers.add(provider)
                trimmed = [t for t in toolset if t["name"] in ESSENTIAL] + [ENABLER]
                return await self.brain.reply(messages, trimmed, stream)
            raise

    async def execute(self, call: Call, toolset: list, mission: int = 0) -> str:
        if call.name == "enable_tools":
            group = str(call.arguments.get("group", ""))
            names = tools.groups().get(group)
            if not names:
                return json.dumps({"error": "Bilinmeyen grup", "groups": list(TRIGGERS)})
            present = {t["name"] for t in toolset}
            toolset.extend(t for t in tools.schemas(names) if t["name"] not in present)
            return json.dumps({"enabled": sorted(names)})
        item = tools.load().get(call.name)
        summary = tools.summarize(call.name, call.arguments)
        self.bus.emit({"type": "tool", "id": call.id, "name": call.name, "status": "running", "summary": summary[:200], "mission": mission})
        if not item:
            result = json.dumps({"error": f"Bilinmeyen araç: {call.name}"}, ensure_ascii=False)
        else:
            guarded = item.level == "critical" or (item.level == "ask" and not self.cfg.get("trust_mode"))
            if guarded and not await self.ask(call.name, summary, item.level):
                result = json.dumps({"error": self.phrase("denied")}, ensure_ascii=False)
            else:
                result = await tools.run(call.name, call.arguments, self.ctx)
        failed = result.lstrip().startswith('{"error"')
        self.bus.emit({"type": "tool", "id": call.id, "name": call.name, "status": "error" if failed else "done", "mission": mission})
        return clipped(result)

    async def converse(self, request: str, images=None) -> str:
        user = {"role": "user", "content": request}
        if images:
            user["content"] = [{"type": "text", "text": request}] + [
                {"type": "image_url", "image_url": {"url": f"data:{image['mime']};base64,{image['data']}"}} for image in images
            ]
        messages = [self.prompt(), *self.history(), user]
        fresh = [user]
        toolset = self.toolset(request)
        turn = uuid.uuid4().hex[:8]
        stream = lambda piece: self.bus.emit({"type": "delta", "turn": turn, "text": piece})
        answer = ""
        for _ in range(STEPS):
            reply = await self.think(messages, toolset, stream)
            if reply.model and reply.model != self.cfg.get(f"models.{reply.provider}"):
                self.bus.emit({"type": "model", "provider": reply.provider, "model": reply.model})
            if not reply.calls:
                answer = reply.text or "👍"
                fresh.append({"role": "assistant", "content": answer})
                break
            step = {
                "role": "assistant",
                "content": reply.text,
                "tool_calls": [
                    {"id": c.id, "type": "function", "function": {"name": c.name, "arguments": json.dumps(c.arguments, ensure_ascii=False)}}
                    for c in reply.calls
                ],
            }
            messages.append(step)
            fresh.append(step)
            self.bus.emit({"type": "delta_reset", "turn": turn})
            for call in reply.calls:
                outcome = {"role": "tool", "tool_call_id": call.id, "name": call.name, "content": await self.execute(call, toolset)}
                messages.append(outcome)
                fresh.append(outcome)
        else:
            answer = self.phrase("limit")
            fresh.append({"role": "assistant", "content": answer})
        self.remember(fresh)
        return answer

    def explain(self, exc: Exception) -> str:
        if isinstance(exc, LLMError):
            known = PHRASES[self.lang()].get(exc.code)
            return known or f"{self.phrase('failed')}: {exc.message[:240]}"
        return f"{self.phrase('failed')}: {type(exc).__name__}: {str(exc)[:240]}"

    async def handle(self, request: str, source: str = "", images=None):
        async with self.lock:
            if source:
                self.bus.speaker = source
            self.bus.emit({"type": "user", "text": request, "source": source, "images": len(images or [])})
            self.bus.emit({"type": "state", "value": "thinking"})
            try:
                answer = await self.converse(request, images)
                self.bus.emit({"type": "assistant", "text": answer, "source": source})
            except asyncio.CancelledError:
                self.bus.emit({"type": "info", "text": self.phrase("stopped")})
            except Exception as exc:
                detail = exc.message if isinstance(exc, LLMError) else str(exc)
                self.bus.emit({"type": "error", "text": self.explain(exc), "code": getattr(exc, "code", ""), "detail": detail[:500]})
            finally:
                self.bus.emit({"type": "state", "value": "idle"})

    def start(self, request: str, source: str = "", images=None) -> asyncio.Task:
        task = asyncio.create_task(self.handle(request, source, images))
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        return task

    def stop(self) -> bool:
        running = [task for task in self.tasks if not task.done()]
        for task in running:
            task.cancel()
        for token in list(self.pending):
            self.answer(token, False)
        return bool(running)

    def busy(self) -> bool:
        return self.lock.locked()
