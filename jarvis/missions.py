import asyncio
import json
import time
import uuid

from . import tools
from .llm import LLMError

STEPS = 30
PARALLEL = 2
KEPT = 12
OWN = {"mission_start", "mission_list", "mission_cancel", "protocol_run"}

BRIEF = {
    "tr": "\n\nŞu an arka planda bağımsız bir görev yürütüyorsun; kullanıcı bu sırada başka bir şeyle ilgileniyor. Soru sorma, makul "
          "varsayımlarla ilerle. Önce kısa bir plan yap, sonra araçlarla adım adım uygula, sonucu kontrol et. Bitince ne yaptığını ve "
          "dosyaların nerede olduğunu en fazla üç cümleyle, sesli okunacak şekilde söyle.",
    "en": "\n\nYou are running an independent background mission while the user does something else. Do not ask questions; proceed on "
          "sensible assumptions. Make a short plan, carry it out step by step with tools, verify the result. When finished, say what you "
          "did and where the files are in at most three spoken sentences.",
}


class Missions:
    def __init__(self, agent):
        self.agent = agent
        self.store = agent.store
        self.bus = agent.bus
        self.live = {}
        self.board = {}
        self.slots = asyncio.Semaphore(PARALLEL)
        self.store.run("UPDATE missions SET status='stopped' WHERE status IN ('running','waiting')")
        for row in reversed(self.store.rows("SELECT * FROM missions ORDER BY id DESC LIMIT ?", (KEPT,))):
            self.board[row["id"]] = {**row, "steps": json.loads(row["steps"] or "[]"), "stream": ""}

    def view(self) -> list:
        return [dict(item) for item in sorted(self.board.values(), key=lambda item: -item["id"])[:KEPT]]

    def publish(self, mission: dict):
        self.bus.emit({"type": "mission", "mission": {**mission, "steps": mission["steps"][-14:]}})

    def save(self, mission: dict):
        self.store.run(
            "UPDATE missions SET status=?, steps=?, result=?, finished=? WHERE id=?",
            (mission["status"], json.dumps(mission["steps"], ensure_ascii=False), mission["result"], mission["finished"], mission["id"]),
        )

    def begin(self, goal: str, title: str = "") -> dict:
        goal = goal.strip()
        title = (title or goal).strip()[:80]
        created = time.time()
        ident = self.store.run(
            "INSERT INTO missions(title, goal, status, steps, result, created, finished) VALUES (?,?,?,?,?,?,0)",
            (title, goal, "waiting", "[]", "", created),
        )
        mission = {"id": ident, "title": title, "goal": goal, "status": "waiting", "steps": [], "result": "",
                   "created": created, "finished": 0, "stream": ""}
        self.board[ident] = mission
        for old in sorted(self.board)[:-KEPT]:
            if old not in self.live:
                self.board.pop(old)
        self.live[ident] = asyncio.create_task(self.drive(mission))
        self.publish(mission)
        return mission

    def cancel(self, ident: int) -> bool:
        task = self.live.get(int(ident))
        if not task or task.done():
            return False
        task.cancel()
        return True

    def cancel_all(self):
        for task in self.live.values():
            task.cancel()

    async def drive(self, mission: dict):
        try:
            async with self.slots:
                mission["status"] = "running"
                self.publish(mission)
                mission["result"] = await self.work(mission)
                mission["status"] = "done"
        except asyncio.CancelledError:
            mission["status"] = "stopped"
        except Exception as exc:
            mission["status"] = "failed"
            mission["result"] = self.agent.explain(exc)
        finally:
            mission["finished"] = time.time()
            mission["stream"] = ""
            for step in mission["steps"]:
                if step["status"] == "running":
                    step["status"] = "error"
            self.live.pop(mission["id"], None)
            self.save(mission)
            self.publish(mission)
            if mission["status"] in ("done", "failed"):
                self.agent.remember([{"role": "assistant", "content": f"[{mission['title']}] {mission['result']}"}])
                self.bus.emit({"type": "mission_done", "id": mission["id"], "title": mission["title"], "status": mission["status"],
                               "text": mission["result"], "source": self.bus.speaker})

    def streamer(self, mission: dict):
        sent = {"at": 0.0}

        def receive(piece: str):
            mission["stream"] = (mission["stream"] + piece)[-900:]
            if time.monotonic() - sent["at"] > 0.25:
                sent["at"] = time.monotonic()
                self.bus.emit({"type": "mission_stream", "id": mission["id"], "text": mission["stream"]})

        return receive

    async def work(self, mission: dict) -> str:
        agent = self.agent
        prompt = agent.prompt()
        prompt["content"] += BRIEF[agent.lang()]
        messages = [prompt, {"role": "user", "content": mission["goal"]}]
        toolset = [item for item in agent.toolset(mission["goal"]) if item["name"] not in OWN]
        receive = self.streamer(mission)
        for _ in range(STEPS):
            reply = await self.reply(messages, toolset, receive)
            if not reply.calls:
                return reply.text or "👍"
            messages.append({
                "role": "assistant",
                "content": reply.text,
                "tool_calls": [
                    {"id": call.id or uuid.uuid4().hex[:12], "type": "function",
                     "function": {"name": call.name, "arguments": json.dumps(call.arguments, ensure_ascii=False)}}
                    for call in reply.calls
                ],
            })
            for call, sent in zip(reply.calls, messages[-1]["tool_calls"]):
                step = {"name": call.name, "summary": tools.summarize(call.name, call.arguments)[:140], "status": "running"}
                mission["steps"].append(step)
                self.publish(mission)
                if call.name in OWN:
                    outcome = json.dumps({"error": "not available inside a mission"})
                else:
                    outcome = await agent.execute(call, toolset, mission["id"])
                step["status"] = "error" if outcome.lstrip().startswith('{"error"') else "done"
                self.publish(mission)
                messages.append({"role": "tool", "tool_call_id": sent["id"], "name": call.name, "content": outcome})
            self.trim(messages)
        return agent.phrase("limit")

    async def reply(self, messages: list, toolset: list, receive):
        for attempt in range(4):
            try:
                return await self.agent.think(messages, toolset, receive)
            except LLMError as exc:
                if exc.code != "rate" or attempt == 3:
                    raise
                await asyncio.sleep(12 * (attempt + 1))

    @staticmethod
    def trim(messages: list, limit: int = 60000):
        total = sum(len(str(message.get("content") or "")) for message in messages)
        for message in messages[2:-6]:
            if total <= limit:
                return
            if message["role"] == "tool" and len(message["content"]) > 400:
                total -= len(message["content"]) - 400
                message["content"] = message["content"][:400] + "…"
