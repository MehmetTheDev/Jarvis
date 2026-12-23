import { api, subscribe } from "./api.js";
import { applyTranslations, language, setLanguage, t } from "./i18n.js";
import { Orb } from "./orb.js";
import { AudioHub, Listener, Microphone, browserRecognition } from "./voice.js";
import { LiveSession } from "./live.js";
import { Workshop } from "./workshop.js";

const $ = (id) => document.getElementById(id);
const phone = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) || !["127.0.0.1", "localhost"].includes(location.hostname);
const clientId = `${phone ? "phone" : "desktop"}-${Math.random().toString(36).slice(2, 10)}`;

function mine(event) {
  return event.source ? event.source === clientId : !phone;
}

function claimSpeaker() {
  api.post("/api/speaker", { source: clientId }).catch(() => {});
}
const TIER_COLORS = { free: "#46f0a0", paid: "#ffc857", local: "#8fb8ff" };

const state = {
  info: null,
  config: {},
  providers: [],
  connected: false,
  busy: false,
  listening: false,
  speaking: false,
  error: false,
  muted: false,
  turn: "",
  streamed: "",
  captionTimer: 0,
  tools: new Map(),
  confirms: [],
  confirming: null,
  images: [],
  activeProvider: null,
};

const hub = new AudioHub();
const mic = new Microphone(hub);
let orb = null;
let workshop = null;
let live = null;
let liveStarting = false;

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key === "html") node.innerHTML = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child !== null && child !== undefined && child !== false) node.append(child);
  }
  return node;
}

function icon(name, extra = "") {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("class", `ico ${extra}`.trim());
  const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  use.setAttribute("href", `#i-${name}`);
  svg.append(use);
  return svg;
}

function toast(message, kind = "") {
  const node = el("div", { class: `toast ${kind}` }, message);
  $("toasts").append(node);
  requestAnimationFrame(() => node.classList.add("show"));
  setTimeout(() => {
    node.classList.remove("show");
    setTimeout(() => node.remove(), 400);
  }, kind === "error" ? 7000 : 4200);
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function render(text) {
  const blocks = [];
  let html = escapeHtml(text).replace(/```(\w*)\n?([\s\S]*?)```/g, (_, lang, code) => {
    blocks.push(`<pre><code>${code.replace(/\n$/, "")}</code></pre>`);
    return `\u0000${blocks.length - 1}\u0000`;
  });
  html = html
    .replace(/`([^`\n]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*\n]+)\*\*/g, "<b>$1</b>")
    .replace(/(^|[\s(])\*([^*\n]+)\*/g, "$1<i>$2</i>")
    .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    .replace(/(^|\s)(https?:\/\/[^\s<]+)/g, '$1<a href="$2" target="_blank" rel="noopener">$2</a>')
    .replace(/^#{1,3} (.+)$/gm, "<b>$1</b>")
    .replace(/^\s*[-•] (.+)$/gm, "• $1")
    .replace(/\n/g, "<br>");
  return html.replace(/\u0000(\d+)\u0000/g, (_, i) => blocks[Number(i)]);
}

function orbState() {
  if (state.error) return "error";
  if (state.speaking) return "speaking";
  if (state.busy) return "thinking";
  if (state.listening) return "listening";
  return "idle";
}

function refreshState() {
  const current = orbState();
  orb && orb.setState(current);
  const source = live ? () => live.reading() : current === "listening" ? () => mic.reading() : current === "speaking" ? () => hub.reading() : null;
  orb && orb.setSource(current === "idle" || current === "error" ? null : source);
  $("stateLabel").textContent = t(`state.${current}`);
  $("stateLabel").dataset.state = current;
  document.body.dataset.state = current;
  $("micBtn").classList.toggle("live", state.listening || Boolean(live));
  $("micBtn").classList.toggle("realtime", Boolean(live));
  $("stopBtn").hidden = Boolean(live) || !(state.busy || state.speaking);
  $("micBtn").hidden = !live && (state.busy || state.speaking);
}

function caption(text, kind = "") {
  clearTimeout(state.captionTimer);
  const node = $("caption");
  node.className = `caption ${kind}`;
  node.innerHTML = kind === "user" ? escapeHtml(text) : render(text);
  node.scrollTop = node.scrollHeight;
}

function fadeCaption(delay = 12000) {
  clearTimeout(state.captionTimer);
  state.captionTimer = setTimeout(() => $("caption").classList.add("faded"), delay);
}

function renderRecent() {
  const items = [...$("chatLog").querySelectorAll(".bubble")].slice(-4);
  const box = $("hudRecent");
  box.replaceChildren(...(items.length
    ? items.map((node) => el("p", { class: node.classList.contains("user") ? "me" : "" }, node.textContent))
    : [el("p", {}, t("hud.no_chat"))]));
  if (workshop) workshop.onRecent(items.map((node) => [node.classList.contains("user") ? "user" : "assistant", node.textContent]));
}

function bubble(role, text, extra = "") {
  const log = $("chatLog");
  const node = el("div", { class: `bubble ${role} ${extra}`.trim(), html: role === "user" ? escapeHtml(text) : render(text) });
  log.append(node);
  log.scrollTop = log.scrollHeight;
  renderRecent();
  return node;
}

function toolLabel(name) {
  const key = `tool.${name}`;
  const label = t(key);
  return label === key ? name.replace(/_/g, " ") : label;
}

function renderActivity() {
  const box = $("activity");
  box.replaceChildren(
    ...[...state.tools.values()].slice(-4).map((item) =>
      el("span", { class: `chip ${item.status}`, title: item.summary || "" }, el("i"), toolLabel(item.name))
    )
  );
}

function providerById(id) {
  return state.providers.find((item) => item.id === id);
}

function updateModelChip() {
  const pid = state.config.provider;
  const info = providerById(pid);
  $("modelDot").style.background = info ? TIER_COLORS[info.tier] : "#456";
  $("modelLabel").textContent = info ? info.label : t("model.none");
  $("modelSub").textContent = info ? (state.config.models || {})[pid] || "" : t("model.pick");
}

async function loadState() {
  const info = await api.get("/api/state");
  state.info = info;
  state.config = info.config;
  state.providers = info.providers;
  state.busy = info.busy;
  if (state.config.language && state.config.language !== language()) setLanguage(state.config.language);
  orb && orb.setStyle(state.config.orb);
  updateModelChip();
  updatePhones(info.phones);
  if ($("hudClock")) updateHud();
  if (workshop) workshop.enable(state.config.view !== "classic");
  return info;
}

function updateHud() {
  const now = new Date();
  const locale = language() === "en" ? "en-GB" : "tr-TR";
  $("hudClock").textContent = now.toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit" });
  $("topClock").textContent = $("hudClock").textContent;
  $("hudDate").textContent = now.toLocaleDateString(locale, { weekday: "long", day: "numeric", month: "long" }).toUpperCase();
  const info = providerById(state.config.provider);
  $("hudCore").textContent = info ? info.label.split(" ")[0].toUpperCase() : "OFFLINE";
  $("hudVoice").textContent = (state.config.live || {}).enabled ? "LIVE" : ((state.config.voice || {}).engine || "edge").toUpperCase();
  $("hudLink").textContent = state.connected ? "SECURE" : "LOST";
}

function animateBars() {
  const bars = document.querySelectorAll(".hud-bars span");
  const reading = live ? live.reading() : state.listening ? mic.reading() : state.speaking ? hub.reading() : null;
  bars.forEach((bar, index) => {
    const value = reading && reading.bands ? reading.bands[index] : state.busy ? 0.3 + 0.3 * Math.sin(performance.now() / 160 + index) : 0.12 + 0.06 * Math.sin(performance.now() / 700 + index);
    bar.style.height = `${Math.max(8, Math.min(100, value * 100))}%`;
  });
  requestAnimationFrame(animateBars);
}

function updatePhones(count) {
  const badge = $("phoneCount");
  badge.hidden = !count;
  badge.textContent = count;
  $("hudDevices").textContent = String(1 + (count || 0));
}

function setLink(online) {
  state.connected = online;
  $("linkState").classList.toggle("off", !online);
  $("linkText").textContent = online ? "" : t("link.offline");
  updateHud();
}

async function patch(update, quiet = true) {
  const result = await api.post("/api/config", update);
  state.config = result.config;
  if (!quiet) toast(t("settings.saved"));
  return result;
}

async function speak(text) {
  if (state.muted || !text) return;
  if (state.config.voice && state.config.voice.speak_replies === false) return;
  const wasListening = state.listening;
  if (wasListening) stopListening();
  state.speaking = true;
  refreshState();
  try {
    if ((state.config.voice || {}).engine === "browser") throw new Error("browser");
    const blob = await api.blob("/api/speak", { text });
    if (!state.speaking) return;
    await hub.play(blob);
  } catch (error) {
    if (state.speaking && error.name !== "AbortError") {
      if (error.message !== "browser" && error.code !== "browser") {
        console.warn(error);
        if (!state.voiceWarned) toast(t("voice.fallback"), "warn");
        state.voiceWarned = true;
      }
      await hub.speakLocally(text, language());
    }
  } finally {
    state.speaking = false;
    refreshState();
    if (wasListening && state.config.hearing && state.config.hearing.always_listen) startListening();
  }
}

function silence() {
  state.speaking = false;
  hub.cancel();
  refreshState();
}

function handle(event) {
  switch (event.type) {
    case "hello":
      state.busy = event.busy;
      refreshState();
      break;
    case "presence":
      updatePhones(event.phones);
      break;
    case "state":
      if (live) break;
      state.busy = event.value === "thinking";
      if (state.busy) {
        state.error = false;
        state.tools.clear();
        renderActivity();
      }
      refreshState();
      break;
    case "user":
      caption(event.text, "user");
      bubble("user", event.text + (event.images ? ` 🖼×${event.images}` : ""));
      state.streamed = "";
      break;
    case "delta":
      if (state.turn !== event.turn) {
        state.turn = event.turn;
        state.streamed = "";
      }
      state.streamed += event.text;
      caption(state.streamed, "assistant streaming");
      break;
    case "delta_reset":
      state.streamed = "";
      break;
    case "tool":
      if (event.mission) break;
      state.tools.set(event.id, { ...(state.tools.get(event.id) || {}), ...event });
      renderActivity();
      if (event.status === "done" && /^(reminder|todo|timetable|set_timer|pomodoro|study_plan)/.test(event.name)) loadToday();
      break;
    case "assistant": {
      state.streamed = "";
      caption(event.text, "assistant");
      bubble("assistant", event.text);
      fadeCaption();
      if (mine(event)) speak(event.text);
      break;
    }
    case "error":
      state.error = true;
      caption(event.text, "error");
      bubble("assistant", event.text, "error");
      refreshState();
      setTimeout(() => {
        state.error = false;
        refreshState();
      }, 2600);
      if (event.code === "provider" || event.code === "auth") openModelMenu();
      break;
    case "info":
      if (event.text === "phone-reset") {
        if (phone) location.reload();
      } else {
        caption(event.text, "assistant");
        fadeCaption(4000);
      }
      break;
    case "model":
      state.config.provider = event.provider;
      state.config.models = { ...(state.config.models || {}), [event.provider]: event.model };
      updateModelChip();
      break;
    case "confirm":
      state.confirms.push(event);
      nextConfirm();
      break;
    case "confirm_done":
      state.confirms = state.confirms.filter((item) => item.id !== event.id);
      if (state.confirming && state.confirming.id === event.id) closeConfirm();
      break;
    case "reminder":
      toast(`⏰ ${event.text}`, "reminder");
      caption(`⏰ ${event.text}`, "assistant");
      if (mine(event)) speak(`${t("reminder.say")} ${event.text.replace(/^⏱\s*/, "")}`);
      if ("Notification" in window && Notification.permission === "granted" && document.hidden) {
        new Notification("Jarvis", { body: event.text, icon: "/static/assets/jarvis.png" });
      }
      loadToday();
      break;
    case "notice":
      toast(event.text, "warn");
      if (mine(event) && !state.busy && !state.speaking && !live) {
        caption(event.text, "assistant");
        fadeCaption();
        speak(event.text);
      }
      break;
    case "mission":
      workshop && workshop.onMission(event.mission);
      break;
    case "mission_stream":
      workshop && workshop.onStream(event);
      break;
    case "mission_done":
      toast(`${event.status === "done" ? "✓" : "✕"} ${event.title}`, event.status === "done" ? "reminder" : "error");
      bubble("assistant", event.text);
      if (!state.busy && !live) {
        caption(event.text, "assistant");
        fadeCaption();
        if (mine(event) && !state.speaking) speak(event.text);
      }
      break;
    case "hologram":
      if (workshop) workshop.showModel(event.shape ? "file" : event.model, event.shape || null);
      break;
    case "protocol":
      toast(`▶ ${event.name}`);
      break;
    case "google":
      toast(event.linked ? t("google.linked") : t("google.unlinked"));
      break;
    case "cleared":
      $("chatLog").replaceChildren();
      renderRecent();
      break;
  }
}

function wakeUp(message) {
  if (!/^((hey|hadi|selam|ok)[\s,]+)?(jarvis[\s,]+)?(uyan|uyanık mısın|wake up|are you up)([\s,]+(jarvis|baba|dostum))?[\s.!?]*$/i.test(message)) return false;
  $("prompt").value = "";
  if (!workshop.active) patch({ view: "workshop" }).then(() => { workshop.enable(true); workshop.assemble(); });
  else workshop.assemble();
  hub.unlock();
  const reply = workshop.report();
  bubble("user", message);
  bubble("assistant", reply);
  caption(reply, "assistant");
  fadeCaption();
  speak(reply);
  return true;
}

async function send(text) {
  const message = (text || "").trim();
  if (!message && !state.images.length) return;
  if (!live && message && !phone && wakeUp(message)) return;
  if (!state.config.provider) {
    openModelMenu();
    toast(t("model.pick_first"), "warn");
    return;
  }
  hub.unlock();
  if (live && message) {
    if (live.sendText(message)) {
      caption(message, "user");
      $("prompt").value = "";
    }
    return;
  }
  silence();
  try {
    await api.post("/api/chat", { text: message, images: state.images, source: clientId });
    state.images = [];
    renderAttachments();
    $("prompt").value = "";
  } catch (error) {
    toast(error.status === 409 ? t("chat.busy") : error.message, "error");
  }
}

function wakeMatch(text) {
  const word = ((state.config.hearing || {}).wake_word || "jarvis").toLowerCase();
  const variants = [word, "jarvis", "carvis", "cervis", "jarviz", "çarviz", "jarvıs"];
  const lowered = text.toLowerCase();
  for (const variant of variants) {
    const index = lowered.indexOf(variant);
    if (index >= 0) return text.slice(index + variant.length).replace(/^[\s,.!?]+/, "").trim() || "";
  }
  return null;
}

const listener = new Listener(mic, {
  engine: () => (state.config.hearing || {}).engine || "browser",
  lang: () => language(),
  continuous: () => Boolean((state.config.hearing || {}).always_listen),
  onInterim: (text) => caption(text, "user interim"),
  onFinal: (text) => {
    if (!text) return;
    if ((state.config.hearing || {}).always_listen) {
      const command = wakeMatch(text);
      if (command === null) return;
      if (!command) {
        caption(t("wake.ready"), "assistant");
        return;
      }
      send(command);
      return;
    }
    stopListening();
    send(text);
  },
  onEnd: () => {
    if (!listener.active) {
      state.listening = false;
      refreshState();
    }
  },
  onError: (code) => {
    const hearingEngine = (state.config.hearing || {}).engine || "browser";
    const keys = state.config.keys || {};
    const fallback = ["gemini", "groq", "openai"].find((name) => keys[name]);
    if (code === "network" && hearingEngine === "browser" && fallback) {
      if (state.switchingHearing) return;
      state.switchingHearing = true;
      listener.stop();
      state.listening = false;
      refreshState();
      patch({ hearing: { engine: fallback } }).then(() => {
        toast(t("mic.switched").replace("{engine}", { gemini: "Gemini", groq: "Groq Whisper", openai: "OpenAI Whisper" }[fallback]));
        state.switchingHearing = false;
        startListening();
      }).catch(() => (state.switchingHearing = false));
      return;
    }
    const messages = { denied: t("mic.denied"), network: t("mic.network"), insecure: t("mic.insecure") };
    toast(messages[code] || `${t("mic.error")}: ${code}`, "error");
  },
  upload: async (blob) => (await api.upload(`/api/hear?lang=${language()}`, blob)).text,
});

async function startListening() {
  hub.unlock();
  if (state.busy) return;
  silence();
  try {
    await listener.start();
    state.listening = true;
    caption(t("mic.prompt"), "user interim");
  } catch (error) {
    state.listening = false;
    const name = error && error.name;
    toast(name === "NotAllowedError" ? t("mic.denied") : error.message === "insecure" ? t("mic.insecure") : `${t("mic.error")}: ${error.message}`, "error");
  }
  refreshState();
}

function stopListening() {
  listener.stop();
  if (!(state.config.hearing || {}).always_listen) mic.close();
  state.listening = false;
  refreshState();
}

function liveEnabled() {
  return Boolean((state.config.live || {}).enabled);
}

function liveState(next) {
  state.listening = next === "listening";
  state.speaking = next === "speaking";
  state.busy = next === "thinking" || next === "connecting";
  if (next === "connecting") caption(t("live.connecting"), "user interim");
  refreshState();
}

async function startLive() {
  if (live || liveStarting) return;
  claimSpeaker();
  liveStarting = true;
  try {
    await openLive();
  } finally {
    liveStarting = false;
    refreshState();
  }
}

async function openLive() {
  hub.unlock();
  hub.ensure();
  silence();
  if (state.listening) stopListening();
  let config;
  try {
    config = await api.get("/api/live/setup");
  } catch (error) {
    toast(error.message, "error");
    return;
  }
  const session = new LiveSession(hub, mic, {
    state: liveState,
    user: (text) => caption(text, "user"),
    reply: (text) => caption(text),
    turn: (turn) => {
      if (turn.user) bubble("user", turn.user);
      if (turn.assistant) bubble("assistant", turn.assistant);
      renderRecent();
      fadeCaption();
      api.post("/api/live/log", turn).catch(() => {});
    },
    tool: async (call) => (await api.post("/api/live/tool", call)).response,
    error: (message) => toast(message, "error"),
    muted: () => state.muted,
    closed: () => {
      if (live !== session) return;
      live = null;
      if (!(state.config.hearing || {}).always_listen) mic.close();
      state.listening = state.speaking = state.busy = false;
      refreshState();
    },
  });
  live = session;
  try {
    await session.start(config);
    if (live === session) toast(t("live.on"));
  } catch (error) {
    const name = error && error.name;
    toast(name === "NotAllowedError" ? t("mic.denied") : error.message === "insecure" ? t("mic.insecure") : `${t("live.failed")}: ${error.message}`, "error");
    session.stop();
  }
}

function stopLive() {
  if (live) live.stop();
}

function toggleMic() {
  if (live) return stopLive();
  if (liveStarting) return;
  if (liveEnabled()) return startLive();
  state.listening ? stopListening() : startListening();
}

async function stopAll() {
  if (live) return stopLive();
  silence();
  if (state.listening) stopListening();
  if (state.busy) await api.post("/api/stop").catch(() => {});
}

function nextConfirm() {
  if (state.confirming || !state.confirms.length) return;
  const item = state.confirms[0];
  state.confirming = item;
  $("confirmTitle").textContent = toolLabel(item.tool);
  $("confirmLead").textContent = item.level === "critical" ? t("confirm.critical") : t("confirm.lead");
  $("confirmDetail").textContent = item.detail || "";
  $("confirmDialog").classList.toggle("danger", item.level === "critical");
  $("confirmDialog").showModal();
  if (!live && mine(item)) speak(t("confirm.say"));
}

function closeConfirm() {
  state.confirming = null;
  if ($("confirmDialog").open) $("confirmDialog").close();
  setTimeout(nextConfirm, 120);
}

async function answerConfirm(approved) {
  const item = state.confirming;
  if (!item) return;
  state.confirms = state.confirms.filter((entry) => entry.id !== item.id);
  closeConfirm();
  await api.post("/api/confirm", { id: item.id, approved }).catch(() => {});
}

function openModelMenu() {
  const menu = $("modelMenu");
  buildModelMenu();
  menu.hidden = false;
  $("modelChip").setAttribute("aria-expanded", "true");
}

function closeModelMenu() {
  $("modelMenu").hidden = true;
  $("modelChip").setAttribute("aria-expanded", "false");
}

function usable(provider) {
  return provider.ready && (provider.tier !== "local" || Boolean(provider.model));
}

function buildModelMenu() {
  const menu = $("modelMenu");
  const current = state.config.provider;
  const tiers = state.info ? state.info.tiers : ["free", "paid", "local"];
  const groups = tiers.map((tier) =>
    el("div", { class: "menu-group" },
      el("div", { class: "menu-title", style: `--tier:${TIER_COLORS[tier]}` }, t(`tier.${tier}`)),
      ...state.providers.filter((p) => p.tier === tier).map((p) =>
        el("button", {
          class: `menu-item ${p.id === current ? "active" : ""}`,
          onclick: () => (usable(p) ? selectProvider(p.id) : openConnect(p.id)),
        },
          el("span", { class: "menu-name" }, p.label),
          el("span", { class: `menu-meta ${usable(p) ? "ok" : ""}` }, usable(p) ? (p.model || t("model.ready")) : p.needs_key ? t("model.add_key") : t("model.connect"))
        )
      )
    )
  );
  const models = el("div", { class: "menu-models" });
  menu.replaceChildren(el("div", { class: "menu-grid" }, ...groups), models);
  if (current && providerById(current) && usable(providerById(current))) fillModels(models, current);
}

async function fillModels(box, pid) {
  const info = providerById(pid);
  const select = el("select", { class: "select", "aria-label": t("model.choose") }, el("option", { text: t("common.loading") }));
  const refresh = el("button", { class: "icon-btn ghost", title: t("model.refresh"), onclick: () => load(true) }, icon("refresh"));
  const rekey = el("button", { class: "text-btn", onclick: () => openConnect(pid) }, info.needs_key ? t("model.change_key") : t("model.change_endpoint"));
  box.replaceChildren(el("div", { class: "menu-title" }, `${info.label} · ${t("model.choose")}`), el("div", { class: "row" }, select, refresh), rekey);
  const load = async (fresh = false) => {
    try {
      const result = await api.get(`/api/models?provider=${pid}&fresh=${fresh}`);
      select.replaceChildren(...result.models.map((id) => el("option", { value: id, text: id, selected: id === result.selected })));
      if (!result.models.length) select.replaceChildren(el("option", { text: t("model.empty") }));
    } catch (error) {
      select.replaceChildren(el("option", { text: error.message }));
    }
  };
  select.addEventListener("change", async () => {
    await api.post("/api/model", { provider: pid, model: select.value });
    state.config.models = { ...(state.config.models || {}), [pid]: select.value };
    updateModelChip();
    toast(`${t("model.switched")}: ${select.value}`);
  });
  load();
}

async function selectProvider(pid) {
  try {
    await api.post("/api/provider", { provider: pid });
    await loadState();
    buildModelMenu();
    toast(`${t("model.switched")}: ${providerById(pid).label}`);
  } catch (error) {
    toast(error.message, "error");
  }
}

function buildTierGrid() {
  const grid = $("tierGrid");
  grid.replaceChildren(
    ...state.info.tiers.map((tier) =>
      el("div", { class: "tier-card", style: `--tier:${TIER_COLORS[tier]}` },
        el("div", { class: "tier-name" }, t(`tier.${tier}`)),
        el("div", { class: "tier-hint" }, t(`tier.${tier}_hint`)),
        ...state.providers.filter((p) => p.tier === tier).map((p) =>
          el("button", { class: `provider ${p.ready ? "ready" : ""}`, onclick: () => openConnect(p.id) },
            el("span", {}, p.label),
            usable(p) ? icon("check", "small ok") : el("span", { class: "provider-note" }, t(`provider.${p.id}`))
          )
        )
      )
    )
  );
}

function openConnect(pid) {
  closeModelMenu();
  const info = providerById(pid);
  state.activeProvider = pid;
  $("onboarding").hidden = false;
  $("tierGrid").hidden = true;
  $("onboardSkip").hidden = true;
  $("connectForm").hidden = false;
  $("connectName").textContent = info.label;
  $("connectTier").textContent = t(`tier.${info.tier}`);
  $("connectTier").style.setProperty("--tier", TIER_COLORS[info.tier]);
  $("connectHelp").textContent = t(`help.${pid}`);
  $("connectLink").href = info.keys;
  $("connectLink").textContent = info.needs_key ? t("onboard.get_key") : t("onboard.download");
  $("keyField").hidden = !info.needs_key;
  $("endpointField").hidden = info.tier !== "local";
  $("connectEndpoint").value = info.endpoint;
  $("connectKey").value = "";
  $("connectKey").placeholder = info.ready ? t("onboard.key_saved") : "";
  $("connectStatus").textContent = "";
  $("connectStatus").className = "status-line";
  setTimeout(() => (info.needs_key ? $("connectKey") : $("connectEndpoint")).focus(), 60);
}

function closeOnboarding() {
  $("onboarding").hidden = true;
  $("connectForm").hidden = true;
  $("tierGrid").hidden = false;
}

async function submitConnect(event) {
  event.preventDefault();
  const pid = state.activeProvider;
  const info = providerById(pid);
  const status = $("connectStatus");
  status.className = "status-line busy";
  status.textContent = t("onboard.checking");
  $("connectGo").disabled = true;
  try {
    const result = await api.post("/api/provider", {
      provider: pid,
      key: info.needs_key ? $("connectKey").value.trim() : "",
      endpoint: info.tier === "local" ? $("connectEndpoint").value.trim() : "",
    });
    status.className = "status-line ok";
    status.textContent = `${t("onboard.connected")} · ${result.model}`;
    await loadState();
    setTimeout(() => {
      closeOnboarding();
      toast(`${info.label} · ${result.model}`);
      if (!state.greeted) greet();
    }, 650);
  } catch (error) {
    status.className = "status-line bad";
    const hints = { auth: t("onboard.bad_key"), offline: t("onboard.offline"), empty: t("onboard.no_models") };
    status.textContent = hints[error.code] ? `${hints[error.code]} (${error.message})` : error.message;
  } finally {
    $("connectGo").disabled = false;
  }
}

function greet() {
  state.greeted = true;
  const hour = new Date().getHours();
  const part = hour < 6 ? "night" : hour < 12 ? "morning" : hour < 18 ? "day" : "evening";
  caption(t(`greet.${part}`), "assistant");
  fadeCaption(7000);
}

function renderAttachments() {
  const box = $("attachments");
  box.hidden = !state.images.length;
  box.replaceChildren(
    ...state.images.map((image, index) =>
      el("div", { class: "thumb" },
        el("img", { src: `data:${image.mime};base64,${image.data}`, alt: "" }),
        el("button", { onclick: () => { state.images.splice(index, 1); renderAttachments(); } }, icon("close", "small"))
      )
    )
  );
}

function shrinkImage(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = reject;
    reader.onload = () => {
      const image = new Image();
      image.onerror = reject;
      image.onload = () => {
        const scale = Math.min(1, 1600 / Math.max(image.width, image.height));
        const canvas = document.createElement("canvas");
        canvas.width = Math.round(image.width * scale);
        canvas.height = Math.round(image.height * scale);
        canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
        resolve({ mime: "image/jpeg", data: canvas.toDataURL("image/jpeg", 0.85).split(",")[1] });
      };
      image.src = reader.result;
    };
    reader.readAsDataURL(file);
  });
}

function toggleDrawer(force) {
  const drawer = $("drawer");
  const open = force === undefined ? !drawer.classList.contains("open") : force;
  drawer.classList.toggle("open", open);
  drawer.setAttribute("aria-hidden", String(!open));
  document.body.classList.toggle("drawer-open", open);
  if (open) loadToday();
}

function selectTab(name) {
  document.querySelectorAll("#drawer .tab[data-tab]").forEach((tab) => tab.classList.toggle("active", tab.dataset.tab === name));
  $("chatTab").hidden = name !== "chat";
  $("todayTab").hidden = name !== "today";
  if (name === "today") loadToday();
}

function when(seconds) {
  const date = new Date(seconds * 1000);
  const locale = language() === "en" ? "en-GB" : "tr-TR";
  const time = date.toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit" });
  if (date.toDateString() === new Date().toDateString()) return time;
  return `${date.toLocaleDateString(locale, { day: "2-digit", month: "2-digit" })} ${time}`;
}

function list(node, items, build, empty) {
  node.replaceChildren(...(items.length ? items.map(build) : [el("li", { class: "empty" }, empty)]));
}

async function loadToday() {
  try {
    const today = await api.get("/api/today");
    list($("lessonList"), today.lessons, (l) => el("li", {}, el("span", { class: "time" }, `${l.start}–${l.finish}`), el("span", {}, l.subject + (l.place ? ` · ${l.place}` : ""))), t("today.no_lessons"));
    const due = today.todos.slice(0, 6);
    list($("hudTodos"), due, (item) => el("li", {}, el("button", {
      class: item.done ? "done" : "",
      onclick: async () => { await api.post("/api/todo", { action: item.done ? "undo" : "done", id: item.id }); loadToday(); },
    }, item.text)), t("today.no_todos"));
    if (workshop) workshop.onToday(today);
    $("hudLessonsBox").hidden = !today.lessons.length;
    list($("hudLessons"), today.lessons.slice(0, 8), (l) => el("li", {}, el("span", { class: "stamp" }, l.start), l.subject), "");
    const next = today.reminders[0];
    $("hudNext").textContent = next ? `${when(next.at)} · ${next.text}` : "—";
    list($("reminderList"), today.reminders, (r) =>
      el("li", {},
        el("span", { class: "time" }, when(r.at)),
        el("span", { class: "grow" }, r.text + (r.repeat ? ` ↻` : "")),
        el("button", { class: "icon-btn ghost tiny", title: t("common.delete"), onclick: async () => { await api.post("/api/reminder/delete", { id: r.id }); loadToday(); } }, icon("trash", "small"))
      ), t("today.no_reminders"));
    list($("todoList"), today.todos, (item) =>
      el("li", { class: item.done ? "done" : "" },
        el("button", { class: "check", onclick: async () => { await api.post("/api/todo", { action: item.done ? "undo" : "done", id: item.id }); loadToday(); } }, item.done ? icon("check", "small") : ""),
        el("span", { class: "grow" }, item.text),
        el("button", { class: "icon-btn ghost tiny", title: t("common.delete"), onclick: async () => { await api.post("/api/todo", { action: "delete", id: item.id }); loadToday(); } }, icon("trash", "small"))
      ), t("today.no_todos"));
  } catch (error) {
    console.error(error);
  }
}

async function loadHistory() {
  try {
    const { messages } = await api.get("/api/history");
    $("chatLog").replaceChildren();
    messages.forEach((m) => bubble(m.role, m.text));
    renderRecent();
  } catch (error) {
    console.error(error);
  }
}

function field(label, control, hint = "") {
  return el("label", { class: "field" }, el("span", { class: "field-label" }, label), control, hint ? el("small", { class: "muted" }, hint) : null);
}

function input(value, onChange, attrs = {}) {
  const node = el("input", { type: "text", value: value ?? "", spellcheck: "false", ...attrs });
  node.addEventListener("change", () => onChange(node.type === "number" ? Number(node.value) : node.value.trim()));
  return node;
}

function select(options, value, onChange) {
  const node = el("select", { class: "select" }, ...options.map(([id, label]) => el("option", { value: id, text: label, selected: id === value })));
  node.addEventListener("change", () => onChange(node.value));
  return node;
}

function toggle(label, checked, onChange, hint = "") {
  const box = el("input", { type: "checkbox", checked });
  box.addEventListener("change", () => onChange(box.checked));
  return el("label", { class: "toggle" }, box, el("span", { class: "switch" }), el("span", { class: "toggle-text" }, label, hint ? el("small", { class: "muted" }, hint) : null));
}

function secretField(name, label, hint = "") {
  const set = Boolean((state.config.keys || {})[name]);
  const node = el("input", { type: "password", placeholder: set ? t("settings.key_saved") : t("settings.key_empty"), autocomplete: "off", spellcheck: "false" });
  const save = el("button", { class: "btn ghost small", onclick: async (event) => {
    event.preventDefault();
    try {
      const result = await api.post("/api/secret", { name, value: node.value.trim() });
      node.value = "";
      node.placeholder = result.set ? t("settings.key_saved") : t("settings.key_empty");
      state.config.keys = { ...(state.config.keys || {}), [name]: result.set };
      toast(result.set ? t("settings.saved") : t("settings.key_removed"));
      await loadState();
    } catch (error) {
      toast(error.message, "error");
    }
  } }, t("common.save"));
  return el("div", { class: "field" }, el("span", { class: "field-label" }, label), el("div", { class: "row" }, node, save), hint ? el("small", { class: "muted" }, hint) : null);
}

function voiceConfig(key) {
  return (state.config.voice || {})[key] || {};
}

async function voicePicker(engine, holder) {
  holder.replaceChildren();
  if (engine === "browser") {
    holder.append(el("p", { class: "muted" }, t("voice.browser_note")));
    return;
  }
  const current = voiceConfig(engine).voice || "";
  const update = (value) => patch({ voice: { [engine]: { voice: value } } });
  if (engine === "fish") {
    holder.append(secretField("fish", "Fish Audio API", t("voice.fish_key")));
    holder.append(field(t("voice.fish_voice"), input(current, update, { placeholder: "reference_id" }), t("voice.fish_hint")));
    holder.append(field(t("voice.model"), input(voiceConfig("fish").model || "s1", (v) => patch({ voice: { fish: { model: v || "s1" } } }))));
    return;
  }
  if (engine === "elevenlabs") {
    holder.append(secretField("elevenlabs", "ElevenLabs API", t("voice.eleven_key")));
    holder.append(field(t("voice.model"), input(voiceConfig("elevenlabs").model || "eleven_multilingual_v2", (v) => patch({ voice: { elevenlabs: { model: v } } }))));
  }
  if (engine === "gemini" && !(state.config.keys || {}).gemini) holder.append(secretField("gemini", "Gemini API", t("voice.gemini_key")));
  const picker = el("select", { class: "select" }, el("option", { text: t("common.loading") }));
  holder.append(field(t("voice.voice"), picker));
  try {
    const { voices } = await api.get(`/api/voices?engine=${engine}`);
    picker.replaceChildren(...voices.map((v) => el("option", { value: v.id, text: v.name, selected: v.id === current })));
    if (current && !voices.some((v) => v.id === current)) picker.prepend(el("option", { value: current, text: current, selected: true }));
  } catch (error) {
    picker.replaceChildren(el("option", { value: current, text: current || error.message }));
  }
  picker.addEventListener("change", () => update(picker.value));
}

function buildSettings() {
  const c = state.config;
  const panes = Object.fromEntries([...document.querySelectorAll("#settingsDialog .pane")].map((p) => [p.dataset.pane, p]));

  panes.general.replaceChildren(
    field(t("settings.name"), input(c.user_name, (v) => patch({ user_name: v }, false))),
    field(t("settings.city"), input(c.city, (v) => patch({ city: v }, false)), t("settings.city_hint")),
    field(t("settings.language"), select([["tr", "Türkçe"], ["en", "English"]], c.language, async (v) => {
      await patch({ language: v });
      setLanguage(v);
      buildSettings();
      refreshState();
      updateModelChip();
    })),
    phone ? null : field(t("settings.ui"), select([["python", t("settings.ui_python")], ["web", t("settings.ui_web")]], c.ui || "python", (v) => patch({ ui: v }, false)), t("settings.ui_hint")),
    field(t("settings.orb"), select([["core", t("settings.orb_core")], ["particles", t("settings.orb_particles")]], c.orb, (v) => {
      patch({ orb: v });
      orb.setStyle(v);
    })),
    phone ? null : field(t("settings.view"), select([["workshop", t("settings.view_workshop")], ["classic", t("settings.view_classic")]], c.view || "workshop", async (v) => {
      await patch({ view: v });
      workshop.enable(v !== "classic");
    }), t("settings.view_hint")),
    toggle(t("settings.sentinel"), c.sentinel !== false, (v) => patch({ sentinel: v }, false), t("settings.sentinel_hint")),
    toggle(t("settings.weather_page"), c.weather_page !== false, (v) => patch({ weather_page: v }, false)),
    field(t("settings.news"), select([["tr", "Türkiye"], ["en", "World (EN)"]], (c.news || {}).region || "tr", (v) => patch({ news: { region: v } }))),
    toggle(t("settings.trust"), c.trust_mode, (v) => patch({ trust_mode: v }, false), t("settings.trust_hint")),
  );

  const engineBox = el("div");
  const engines = [["edge", t("voice.edge")], ["gemini", "Gemini TTS"], ["elevenlabs", "ElevenLabs"], ["fish", "Fish Audio"], ["browser", t("voice.browser")]];
  const hearing = c.hearing || {};
  const liveConfig = c.live || {};
  const liveModels = [["auto", t("live.auto")], ["gemini-3.8-live", "Gemini 3.8 Live"], ["gemini-3.1-flash-live-preview", "Gemini 3.1 Flash Live"], ["gemini-2.5-flash-native-audio-preview-12-2025", "Gemini 2.5 Flash Native Audio"]];
  const liveVoices = ["Charon", "Orus", "Fenrir", "Puck", "Iapetus", "Algenib", "Kore", "Aoede", "Leda", "Zephyr"].map((v) => [v, v]);
  const liveBox = el("div", { class: "live-box" },
    el("h3", {}, t("live.title")),
    el("p", { class: "muted" }, t("live.hint")),
    toggle(t("live.enable"), liveConfig.enabled, async (v) => {
      await patch({ live: { enabled: v } });
      if (!v && live) stopLive();
    }),
    field(t("live.model"), select(liveModels, liveConfig.model || "auto", (v) => patch({ live: { model: v } })), t("live.model_hint")),
    field(t("live.voice"), select(liveVoices, liveConfig.voice || "Charon", (v) => patch({ live: { voice: v } }))),
    (c.keys || {}).gemini ? null : secretField("gemini", "Gemini API", t("live.key")),
    el("hr"),
  );
  panes.voice.replaceChildren(
    liveBox,
    toggle(t("voice.speak"), (c.voice || {}).speak_replies !== false, (v) => patch({ voice: { speak_replies: v } })),
    field(t("voice.engine"), select(engines, (c.voice || {}).engine || "edge", async (v) => {
      await patch({ voice: { engine: v } });
      voicePicker(v, engineBox);
    })),
    engineBox,
    el("button", { class: "btn ghost", onclick: (e) => { e.preventDefault(); hub.unlock(); speak(t("voice.sample")); } }, t("voice.test")),
    el("hr"),
    field(t("voice.hearing"), select([
      ["browser", t("voice.hear_browser")], ["groq", "Groq Whisper"], ["gemini", "Gemini"], ["openai", "OpenAI Whisper"],
    ], hearing.engine || "browser", (v) => patch({ hearing: { engine: v } })), browserRecognition() ? "" : t("voice.no_browser_stt")),
    toggle(t("voice.always"), hearing.always_listen, async (v) => {
      await patch({ hearing: { always_listen: v } });
      if (v) startListening(); else stopListening();
    }, t("voice.always_hint")),
    field(t("voice.wake"), input(hearing.wake_word || "jarvis", (v) => patch({ hearing: { wake_word: v || "jarvis" } }))),
  );
  voicePicker((c.voice || {}).engine || "edge", engineBox);

  const mail = c.mail || {};
  const googleState = el("div", { class: "status-line " + (state.info.google ? "ok" : "") }, state.info.google ? t("google.on") : t("google.off"));
  panes.accounts.replaceChildren(
    el("h3", {}, t("accounts.mail")),
    el("p", { class: "muted" }, t("accounts.mail_hint")),
    field(t("accounts.address"), input(mail.address, (v) => patch({ mail: { address: v } }, false), { type: "email", placeholder: "ornek@gmail.com" })),
    secretField("mail_password", t("accounts.app_password"), t("accounts.app_password_hint")),
    el("details", {},
      el("summary", {}, t("accounts.servers")),
      field("IMAP", input(mail.imap_host, (v) => patch({ mail: { imap_host: v } }), { placeholder: "imap.gmail.com" })),
      field("SMTP", input(mail.smtp_host, (v) => patch({ mail: { smtp_host: v } }), { placeholder: "smtp.gmail.com" })),
      field("SMTP port", input(mail.smtp_port, (v) => patch({ mail: { smtp_port: Number(v) || 465 } }), { type: "number" })),
    ),
    el("hr"),
    el("h3", {}, "Google Takvim"),
    el("p", { class: "muted", html: t("accounts.google_hint") }),
    field("Client ID", input((c.google || {}).client_id, (v) => patch({ google: { client_id: v } }, false))),
    secretField("google_client_secret", "Client secret"),
    googleState,
    el("div", { class: "row" },
      el("button", { class: "btn primary", onclick: (e) => { e.preventDefault(); phone ? toast(t("google.desktop_only"), "warn") : window.open("/api/google/start", "_blank"); } }, t("google.connect")),
      el("button", { class: "btn ghost", onclick: async (e) => { e.preventDefault(); await api.post("/api/google/unlink"); state.info.google = false; buildSettings(); } }, t("google.unlink")),
    ),
  );

  panes.keys.replaceChildren(
    el("p", { class: "muted" }, t("keys.hint")),
    ...state.providers.filter((p) => p.needs_key).map((p) => secretField(p.id, `${p.label} · ${t(`tier.${p.tier}`)}`)),
    secretField("elevenlabs", "ElevenLabs"),
    secretField("fish", "Fish Audio"),
  );

  panes.advanced.replaceChildren(
    field(t("advanced.tools"), select([["auto", t("advanced.tools_auto")], ["full", t("advanced.tools_full")], ["compact", t("advanced.tools_compact")]], c.tool_mode || "auto", (v) => patch({ tool_mode: v })), t("advanced.tools_hint")),
    field("Ollama", input((c.endpoints || {}).ollama, (v) => patch({ endpoints: { ollama: v } }))),
    field("LM Studio", input((c.endpoints || {}).lmstudio, (v) => patch({ endpoints: { lmstudio: v } }))),
    toggle(t("advanced.lan"), c.lan !== false, (v) => patch({ lan: v }, false), t("advanced.lan_hint")),
    el("div", { class: "row wrap" },
      el("button", { class: "btn ghost", onclick: async (e) => { e.preventDefault(); await api.post("/api/clear"); toast(t("drawer.cleared")); } }, t("drawer.clear")),
      phone ? null : el("button", { class: "btn ghost", onclick: (e) => { e.preventDefault(); createShortcut(); } }, t("top.shortcut")),
      phone ? null : el("button", { class: "btn danger", onclick: async (e) => { e.preventDefault(); await api.post("/api/quit"); document.body.innerHTML = `<div class="bye">${t("advanced.bye")}</div>`; } }, t("advanced.quit")),
    ),
    el("p", { class: "muted small" }, `Jarvis ${state.info.version} · ${t("advanced.license")}`),
  );
}

function openSettings() {
  closeModelMenu();
  buildSettings();
  $("settingsDialog").showModal();
}

function selectPane(name) {
  document.querySelectorAll("#settingsDialog .tab").forEach((tab) => tab.classList.toggle("active", tab.dataset.pane === name));
  document.querySelectorAll("#settingsDialog .pane").forEach((pane) => (pane.hidden = pane.dataset.pane !== name));
}

async function openPhone() {
  try {
    const info = await api.get("/api/phone");
    if (!info.enabled) {
      toast(t("phone.disabled"), "warn");
      return;
    }
    $("phoneQr").innerHTML = info.qr;
    $("phoneUrl").textContent = info.url;
    $("phoneDialog").showModal();
  } catch (error) {
    toast(error.message, "error");
  }
}

async function createShortcut() {
  try {
    const result = await api.post("/api/shortcut");
    toast(`${t("shortcut.done")}: ${result.path}`);
  } catch (error) {
    toast(`${t("shortcut.failed")}: ${error.message}`, "error");
  }
}

function bind() {
  $("composer").addEventListener("submit", (event) => {
    event.preventDefault();
    send($("prompt").value);
  });
  $("micBtn").addEventListener("click", toggleMic);
  window.addEventListener("focus", claimSpeaker);
  $("stopBtn").addEventListener("click", stopAll);
  $("muteBtn").addEventListener("click", () => {
    state.muted = !state.muted;
    if (state.muted) silence();
    $("muteBtn").querySelector("use").setAttribute("href", state.muted ? "#i-muted" : "#i-speaker");
    $("muteBtn").classList.toggle("off", state.muted);
    try { localStorage.setItem("jarvis-muted", state.muted ? "1" : ""); } catch (error) {}
  });
  $("attachBtn").addEventListener("click", () => $("imageInput").click());
  $("screenBtn").addEventListener("click", () => {
    const extra = $("prompt").value.trim();
    send(extra ? `${t("screen.prefix")} ${extra}` : t("screen.default"));
  });
  $("imageInput").addEventListener("change", async (event) => {
    for (const file of [...event.target.files].slice(0, 4 - state.images.length)) {
      try { state.images.push(await shrinkImage(file)); } catch (error) { toast(t("image.failed"), "error"); }
    }
    event.target.value = "";
    renderAttachments();
    $("prompt").focus();
  });
  $("modelChip").addEventListener("click", (event) => {
    event.stopPropagation();
    $("modelMenu").hidden ? openModelMenu() : closeModelMenu();
  });
  document.addEventListener("click", (event) => {
    if (!$("modelMenu").hidden && !event.target.closest(".model-wrap")) closeModelMenu();
  });
  $("phoneBtn").addEventListener("click", openPhone);
  $("hudRecent").addEventListener("click", () => { selectTab("chat"); toggleDrawer(true); });
  $("shortcutBtn").addEventListener("click", createShortcut);
  $("viewBtn").addEventListener("click", async () => {
    const next = workshop.active ? "classic" : "workshop";
    await patch({ view: next });
    workshop.enable(next === "workshop");
    if (workshop.active) workshop.assemble();
    else if (next === "workshop") toast(t("ws.too_small"), "warn");
  });
  window.addEventListener("resize", () => workshop.enable(state.config.view !== "classic"));
  let dragging = null;
  window.addEventListener("dragover", (event) => {
    event.preventDefault();
    if (!dragging && workshop.active) {
      dragging = el("div", { class: "drop-hint" }, t("ws.drop"));
      document.body.append(dragging);
    }
  });
  const dropped = () => {
    if (dragging) dragging.remove();
    dragging = null;
  };
  window.addEventListener("dragleave", (event) => { if (!event.relatedTarget) dropped(); });
  window.addEventListener("drop", (event) => {
    event.preventDefault();
    dropped();
    const file = event.dataTransfer.files[0];
    if (file && workshop.active) workshop.loadFile(file);
  });
  $("panelBtn").addEventListener("click", () => toggleDrawer());
  $("drawerClose").addEventListener("click", () => toggleDrawer(false));
  $("settingsBtn").addEventListener("click", openSettings);
  document.querySelectorAll("#drawer .tab[data-tab]").forEach((tab) => tab.addEventListener("click", () => selectTab(tab.dataset.tab)));
  document.querySelectorAll("#settingsDialog .tab").forEach((tab) => tab.addEventListener("click", () => selectPane(tab.dataset.pane)));
  document.querySelectorAll("dialog [data-close]").forEach((button) => button.addEventListener("click", () => button.closest("dialog").close()));
  $("clearBtn").addEventListener("click", async () => {
    await api.post("/api/clear");
    toast(t("drawer.cleared"));
  });
  $("todoForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const text = $("todoInput").value.trim();
    if (!text) return;
    await api.post("/api/todo", { action: "add", text });
    $("todoInput").value = "";
    loadToday();
  });
  $("connectForm").addEventListener("submit", submitConnect);
  $("connectBack").addEventListener("click", () => {
    $("connectForm").hidden = true;
    $("tierGrid").hidden = false;
    $("onboardSkip").hidden = false;
    if (state.config.onboarded) closeOnboarding();
    else buildTierGrid();
  });
  $("onboardSkip").addEventListener("click", async () => {
    closeOnboarding();
    await patch({ onboarded: true });
  });
  $("confirmYes").addEventListener("click", () => answerConfirm(true));
  $("confirmNo").addEventListener("click", () => answerConfirm(false));
  $("confirmDialog").addEventListener("cancel", (event) => {
    event.preventDefault();
    answerConfirm(false);
  });
  $("phoneCopy").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText($("phoneUrl").textContent);
      toast(t("phone.copied"));
    } catch (error) {
      toast(error.message, "error");
    }
  });
  $("phoneRotate").addEventListener("click", async () => {
    const info = await api.post("/api/phone/rotate");
    $("phoneQr").innerHTML = info.qr;
    $("phoneUrl").textContent = info.url;
    toast(t("phone.rotated"));
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !document.querySelector("dialog[open]")) {
      if (!$("modelMenu").hidden) closeModelMenu();
      else if (workshop.focused) workshop.focus(null);
      else if (state.busy || state.speaking || state.listening) stopAll();
      else if ($("drawer").classList.contains("open")) toggleDrawer(false);
    }
    if (event.code === "Space" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      toggleMic();
    }
  });
  document.addEventListener("pointerdown", () => hub.unlock(), { once: true, capture: true });
}

async function boot() {
  if (phone) document.body.classList.add("phone");
  applyTranslations();
  const splashOrb = new Orb($("splashOrb"));
  let progress = 0;
  splashOrb.setBoot(0);
  const ticker = setInterval(() => {
    progress = Math.min(0.92, progress + 0.04 + Math.random() * 0.05);
    splashOrb.setBoot(progress);
    $("splashBar").style.width = `${progress * 100}%`;
  }, 70);
  let info = null;
  const started = performance.now();
  for (let attempt = 0; attempt < 40 && !info; attempt++) {
    try {
      info = await loadState();
    } catch (error) {
      $("splashStatus").textContent = t("boot.waiting");
      await new Promise((resolve) => setTimeout(resolve, 600));
    }
  }
  const wait = Math.max(0, 1500 - (performance.now() - started));
  await new Promise((resolve) => setTimeout(resolve, wait));
  clearInterval(ticker);
  splashOrb.setBoot(1);
  $("splashBar").style.width = "100%";
  $("splashStatus").textContent = info ? t("boot.online") : t("boot.failed");
  if (!info) return;
  applyTranslations();
  try { state.muted = localStorage.getItem("jarvis-muted") === "1"; } catch (error) {}
  if (state.muted) {
    $("muteBtn").querySelector("use").setAttribute("href", "#i-muted");
    $("muteBtn").classList.add("off");
  }
  orb = new Orb($("orb"), { style: state.config.orb });
  workshop = new Workshop({
    phone, toast, toolLabel, send,
    openChat: () => { selectTab("chat"); toggleDrawer(true); },
    finishTodo: async (id) => { await api.post("/api/todo", { action: "done", id }); loadToday(); },
  });
  bind();
  refreshState();
  updateHud();
  setInterval(updateHud, 5000);
  requestAnimationFrame(animateBars);
  subscribe(phone ? "phone" : "desktop", handle, setLink);
  loadHistory();
  loadToday();
  setInterval(loadToday, 60000);
  setTimeout(() => {
    $("splash").classList.add("gone");
    $("app").hidden = false;
    workshop.enable(state.config.view !== "classic");
    workshop.assemble();
    if (workshop.solo) return;
    setTimeout(() => $("splash").remove(), 900);
    if (!state.config.onboarded && !state.config.provider) {
      buildTierGrid();
      $("onboarding").hidden = false;
    } else {
      greet();
    }
    if ((state.config.hearing || {}).always_listen && !phone) startListening();
  }, 450);
  if ("Notification" in window && Notification.permission === "default" && !phone) {
    document.addEventListener("pointerdown", () => Notification.requestPermission().catch(() => {}), { once: true });
  }
}

boot();
