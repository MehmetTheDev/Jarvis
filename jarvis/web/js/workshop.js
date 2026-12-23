import { api } from "./api.js";
import { language, t } from "./i18n.js";
import { Projector } from "./holo.js";

const $ = (id) => document.getElementById(id);
const PANELS = ["systems", "missions", "intel", "holo"];
const HISTORY = 60;
const HORIZON = 0.6;
const MODELS = ["arm", "drone", "turbine"];

const make = (tag, className = "", content = "") => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (content !== "") node.textContent = content;
  return node;
};

const size = (bytes) => (bytes > 1048576 ? `${(bytes / 1048576).toFixed(1)} MB/s` : `${Math.round(bytes / 1024)} KB/s`);

export class Workshop {
  constructor(options) {
    this.options = options;
    this.active = false;
    this.solo = new URLSearchParams(location.search).get("panel");
    if (!PANELS.includes(this.solo)) this.solo = null;
    this.history = { cpu: [], ram: [], down: [], up: [] };
    this.missions = new Map();
    this.protocols = {};
    this.selected = 0;
    this.focused = null;
    this.timers = [];
    this.assembly = 1;
    this.time = 0;
    this.last = 0;
    this.motes = Array.from({ length: 46 }, () => [Math.random(), Math.random(), Math.random()]);
    this.build();
  }

  build() {
    this.root = $("workshop");
    this.scene = $("scene");
    this.panels = {};
    PANELS.forEach((name, index) => {
      const panel = make("section", `glass glass-${index + 1}`);
      panel.dataset.panel = name;
      const head = make("header", "glass-head");
      const title = make("h3");
      title.dataset.i18n = `ws.${name}`;
      title.textContent = t(`ws.${name}`);
      const tag = make("span", "glass-tag", `0${index + 1}`);
      head.append(tag, title);
      const detach = make("button", "glass-btn", "⧉");
      detach.dataset.i18nTitle = "ws.detach";
      detach.title = t("ws.detach");
      detach.addEventListener("click", () => window.open(`/?panel=${name}`, `jarvis-${name}`, "popup,width=900,height=700"));
      const zoom = make("button", "glass-btn", "⤢");
      zoom.dataset.i18nTitle = "ws.focus";
      zoom.title = t("ws.focus");
      zoom.addEventListener("click", () => this.focus(this.focused === name ? null : name));
      head.append(detach, zoom);
      head.addEventListener("dblclick", () => this.focus(this.focused === name ? null : name));
      const body = make("div", "glass-body");
      panel.append(head, body);
      this.root.append(panel);
      this.panels[name] = { panel, body };
    });
    this.buildSystems(this.panels.systems.body);
    this.buildMissions(this.panels.missions.body);
    this.buildIntel(this.panels.intel.body);
    this.buildHolo(this.panels.holo.body);
  }

  buildSystems(body) {
    this.meters = {};
    const grid = make("div", "meters");
    for (const [key, label] of [["cpu", "CPU"], ["ram", "RAM"], ["disk", "DISK"], ["battery", "PWR"]]) {
      const cell = make("div", "meter");
      const dial = make("canvas");
      const value = make("b", "", "—");
      cell.append(dial, value, make("span", "", label));
      grid.append(cell);
      this.meters[key] = { cell, dial, value };
    }
    this.graph = make("canvas", "graph");
    this.netLabel = make("div", "mono-line", "—");
    this.processes = make("ul", "bars");
    const comms = make("button", "comms");
    comms.addEventListener("click", () => this.options.openChat());
    this.comms = comms;
    const heading = (key) => {
      const node = make("h4", "", t(key));
      node.dataset.i18n = key;
      return node;
    };
    body.append(grid, this.graph, this.netLabel, heading("ws.heaviest"), this.processes, heading("ws.comms"), comms);
  }

  buildMissions(body) {
    this.missionTabs = make("div", "mission-tabs");
    this.missionView = make("div", "mission-view");
    this.protocolBar = make("div", "protocols");
    const form = make("form", "mission-form");
    const input = make("input");
    input.type = "text";
    input.placeholder = t("ws.mission_new");
    input.dataset.i18nPlaceholder = "ws.mission_new";
    form.append(input);
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const goal = input.value.trim();
      if (!goal) return;
      try {
        await api.post("/api/mission", { goal });
        input.value = "";
      } catch (error) {
        this.options.toast(error.code === "provider" ? t("model.pick_first") : error.message, "error");
      }
    });
    body.append(this.missionTabs, this.missionView, this.protocolBar, form);
  }

  buildIntel(body) {
    this.clock = make("div", "big-clock", "--:--");
    this.date = make("div", "mono-line");
    this.next = make("div", "next");
    this.agenda = make("ul", "agenda");
    this.markets = make("div", "markets");
    const heading = make("h4", "", t("ws.markets"));
    heading.dataset.i18n = "ws.markets";
    body.append(this.clock, this.date, this.next, this.agenda, heading, this.markets);
  }

  buildHolo(body) {
    const stage = make("div", "holo-stage");
    const canvas = make("canvas");
    this.holoName = make("div", "holo-name", "");
    stage.append(canvas, this.holoName);
    this.servoBar = make("div", "servos");
    this.servoCells = ["J1", "J2", "J3", "J4", "GRP"].map((label) => {
      const cell = make("div");
      const value = make("b", "", "—");
      cell.append(value, make("span", "", label));
      this.servoBar.append(cell);
      return value;
    });
    this.servoBar.addEventListener("click", async () => {
      const line = `int pose[5] = {${this.pose.join(", ")}};`;
      try {
        await navigator.clipboard.writeText(line);
        this.options.toast(`${t("ws.copied")}: ${line}`);
      } catch (error) {
        this.options.toast(line);
      }
    });
    this.servoBar.dataset.i18nTitle = "ws.servo_copy";
    this.servoBar.title = t("ws.servo_copy");
    this.holoInfo = make("dl", "holo-info");
    const picker = make("div", "holo-picker");
    this.pickers = {};
    for (const name of MODELS) {
      const button = make("button", "", t(`ws.model_${name}`));
      button.dataset.i18n = `ws.model_${name}`;
      button.addEventListener("click", () => this.showModel(name));
      picker.append(button);
      this.pickers[name] = button;
    }
    const upload = make("button", "", "+ STL");
    const file = make("input");
    file.type = "file";
    file.accept = ".stl,.obj";
    file.hidden = true;
    upload.addEventListener("click", () => file.click());
    file.addEventListener("change", () => {
      if (file.files[0]) this.loadFile(file.files[0]);
      file.value = "";
    });
    picker.append(upload, file);
    body.append(stage, this.servoBar, this.holoInfo, picker);
    this.pose = [90, 90, 90, 90, 60];
    this.projector = new Projector(canvas, (pose) => {
      this.pose = pose;
      pose.forEach((value, index) => (this.servoCells[index].textContent = `${value}°`));
    });
    this.showModel("arm");
  }

  heading(name) {
    this.holoName.textContent = name;
  }

  showModel(name, shape = null) {
    this.projector.show(name, shape);
    this.heading((shape ? shape.name : t(`ws.model_${name}`)).toUpperCase());
    for (const [key, button] of Object.entries(this.pickers)) button.classList.toggle("on", !shape && key === name);
    this.servoBar.hidden = Boolean(shape) || name !== "arm";
    this.holoInfo.hidden = !shape;
    this.holoInfo.replaceChildren();
    if (!shape) return;
    const rows = [
      [t("ws.size"), `${shape.size_mm.join(" × ")} mm`],
      [t("ws.volume"), `${shape.volume_cm3} cm³`],
      [t("ws.filament"), `~${shape.grams_estimate} g PLA`],
      [t("ws.triangles"), shape.triangles.toLocaleString()],
    ];
    for (const [label, value] of rows) this.holoInfo.append(make("dt", "", label), make("dd", "", value));
  }

  async loadFile(file) {
    if (!/\.(stl|obj)$/i.test(file.name)) {
      this.options.toast(t("ws.only_stl"), "warn");
      return;
    }
    this.heading(t("common.loading").toUpperCase());
    try {
      const shape = await api.upload(`/api/hologram?name=${encodeURIComponent(file.name)}`, file);
      this.showModel("file", shape);
    } catch (error) {
      this.showModel("arm");
      this.options.toast(error.message, "error");
    }
  }

  focus(name) {
    this.focused = name;
    this.root.classList.toggle("focusing", Boolean(name));
    for (const [key, { panel }] of Object.entries(this.panels)) panel.classList.toggle("focused", key === name);
    if (name === "missions") this.renderMission();
  }

  enable(on) {
    const wanted = Boolean(this.solo) || (on && window.innerWidth >= 1080 && window.innerHeight >= 600 && !this.options.phone);
    if (wanted === this.active) return;
    this.active = wanted;
    document.body.classList.toggle("workshop", wanted);
    document.body.classList.toggle("solo", Boolean(this.solo));
    this.root.hidden = !wanted;
    this.scene.hidden = !wanted || Boolean(this.solo);
    this.timers.forEach(clearInterval);
    this.timers = [];
    if (!wanted) {
      this.focus(null);
      return;
    }
    if (this.solo) this.panels[this.solo].panel.classList.add("alone");
    this.readTelemetry();
    this.readMissions();
    this.readMarkets();
    this.timers = [
      setInterval(() => this.readTelemetry(), 2000),
      setInterval(() => this.readMarkets(), 300000),
      setInterval(() => this.tick(), 1000),
    ];
    this.tick();
    this.last = performance.now();
    requestAnimationFrame((now) => this.frame(now));
  }

  assemble() {
    if (!this.active || this.solo) return;
    this.assembly = 0;
    this.root.classList.remove("arrive");
    void this.root.offsetWidth;
    this.root.classList.add("arrive");
  }

  tick() {
    const now = new Date();
    const locale = language() === "en" ? "en-GB" : "tr-TR";
    this.clock.textContent = now.toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit" });
    this.date.textContent = now.toLocaleDateString(locale, { weekday: "long", day: "numeric", month: "long" }).toLocaleUpperCase(locale);
  }

  async readTelemetry() {
    if (document.hidden) return;
    let data;
    try { data = await api.get("/api/telemetry"); } catch (error) { return; }
    this.telemetry = data;
    const push = (list, value) => { list.push(value); if (list.length > HISTORY) list.shift(); };
    push(this.history.cpu, data.cpu);
    push(this.history.ram, data.ram);
    push(this.history.down, data.net.down);
    push(this.history.up, data.net.up);
    this.dial("cpu", data.cpu, `${Math.round(data.cpu)}%`);
    this.dial("ram", data.ram, `${Math.round(data.ram)}%`);
    this.dial("disk", data.disk, `${Math.round(data.disk)}%`);
    this.dial("battery", data.battery ? data.battery.percent : 100, data.battery ? `${data.battery.percent}%` : "AC", true);
    this.meters.ram.cell.title = `${data.ram_used} / ${data.ram_total} GB`;
    this.meters.disk.cell.title = `${data.disk_free} GB`;
    this.netLabel.textContent = `↓ ${size(data.net.down)}   ↑ ${size(data.net.up)}   ${data.ram_used}/${data.ram_total} GB`;
    const top = data.processes.length ? data.processes[0].mb : 1;
    this.processes.replaceChildren(...data.processes.slice(0, 5).map((item) => {
      const row = make("li");
      const bar = make("i");
      bar.style.width = `${(item.mb / top) * 100}%`;
      row.append(make("span", "", item.name), make("em", "", item.mb >= 1024 ? `${(item.mb / 1024).toFixed(1)} GB` : `${item.mb} MB`), bar);
      return row;
    }));
    this.drawGraph();
  }

  fit(canvas) {
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const w = canvas.clientWidth, h = canvas.clientHeight;
    canvas.width = Math.round(w * ratio);
    canvas.height = Math.round(h * ratio);
    const ctx = canvas.getContext("2d");
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    return [ctx, w, h];
  }

  dial(key, percent, label, reversed = false) {
    const { dial, value } = this.meters[key];
    value.textContent = label;
    const [ctx, w, h] = this.fit(dial);
    const r = Math.min(w, h) / 2 - 4;
    if (r <= 0) return;
    const hot = reversed ? percent <= 20 : percent >= 88;
    const color = hot ? "255,120,90" : "94,231,255";
    const start = Math.PI * 0.75, span = Math.PI * 1.5;
    ctx.lineWidth = 3;
    ctx.strokeStyle = "rgba(94,231,255,.14)";
    ctx.beginPath();
    ctx.arc(w / 2, h / 2, r, start, start + span);
    ctx.stroke();
    ctx.strokeStyle = `rgba(${color},.95)`;
    ctx.shadowColor = `rgba(${color},.9)`;
    ctx.shadowBlur = 8;
    ctx.beginPath();
    ctx.arc(w / 2, h / 2, r, start, start + span * Math.min(1, percent / 100));
    ctx.stroke();
    ctx.shadowBlur = 0;
  }

  drawGraph() {
    const [ctx, w, h] = this.fit(this.graph);
    if (!w || !h) return;
    ctx.strokeStyle = "rgba(94,231,255,.09)";
    ctx.beginPath();
    for (let i = 1; i < 4; i++) { ctx.moveTo(0, (h * i) / 4); ctx.lineTo(w, (h * i) / 4); }
    for (let i = 1; i < 8; i++) { ctx.moveTo((w * i) / 8, 0); ctx.lineTo((w * i) / 8, h); }
    ctx.stroke();
    const peak = Math.max(65536, ...this.history.down, ...this.history.up);
    const trace = (values, top, color, filled) => {
      if (values.length < 2) return;
      ctx.beginPath();
      values.forEach((value, i) => {
        const x = w - ((values.length - 1 - i) * w) / (HISTORY - 1);
        const y = h - 2 - (Math.min(value, top) / top) * (h - 6);
        i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      });
      ctx.strokeStyle = `rgba(${color},.95)`;
      ctx.lineWidth = 1.4;
      ctx.stroke();
      if (!filled) return;
      ctx.lineTo(w, h);
      ctx.lineTo(w - ((values.length - 1) * w) / (HISTORY - 1), h);
      ctx.fillStyle = `rgba(${color},.12)`;
      ctx.fill();
    };
    trace(this.history.cpu, 100, "94,231,255", true);
    trace(this.history.ram, 100, "255,196,96", false);
    trace(this.history.down, peak, "72,255,160", false);
  }

  async readMissions() {
    try {
      const { missions, protocols } = await api.get("/api/missions");
      this.missions = new Map(missions.map((item) => [item.id, item]));
      this.protocols = protocols;
      this.renderMission();
    } catch (error) {
      console.error(error);
    }
  }

  onMission(mission) {
    const known = this.missions.has(mission.id);
    this.missions.set(mission.id, { ...(this.missions.get(mission.id) || {}), ...mission });
    if (!known || mission.status === "running") this.selected = mission.id;
    this.renderMission();
  }

  onStream(event) {
    const mission = this.missions.get(event.id);
    if (!mission) return;
    mission.stream = event.text;
    if (this.selected === event.id && this.streamNode) this.streamNode.textContent = event.text;
  }

  renderMission() {
    const items = [...this.missions.values()].sort((a, b) => b.id - a.id);
    if (!items.some((item) => item.id === this.selected)) this.selected = items.length ? items[0].id : 0;
    this.missionTabs.replaceChildren(...items.slice(0, 5).map((item) => {
      const tab = make("button", `mission-tab ${item.status} ${item.id === this.selected ? "on" : ""}`, `M-${String(item.id).padStart(2, "0")}`);
      tab.title = item.title;
      tab.addEventListener("click", () => { this.selected = item.id; this.renderMission(); });
      return tab;
    }));
    const mission = this.missions.get(this.selected);
    this.streamNode = null;
    if (!mission) {
      this.missionView.replaceChildren(make("p", "empty", t("ws.mission_none")));
    } else {
      const head = make("div", "mission-head");
      head.append(make("b", "", mission.title), make("span", `badge ${mission.status}`, t(`ws.status_${mission.status}`)));
      const steps = make("ol", "steps-list");
      const shown = mission.steps.slice(this.focused === "missions" ? -14 : -6);
      steps.append(...shown.map((step) => {
        const row = make("li", step.status);
        row.append(make("b", "", this.options.toolLabel(step.name)), make("span", "", step.summary));
        return row;
      }));
      this.missionView.replaceChildren(head, steps);
      if (["running", "waiting"].includes(mission.status)) {
        this.streamNode = make("pre", "stream", mission.stream || "");
        const stop = make("button", "stop-mission", t("ws.mission_stop"));
        stop.addEventListener("click", () => api.post("/api/mission", { action: "cancel", id: mission.id }).catch(() => {}));
        this.missionView.append(this.streamNode, stop);
      } else if (mission.result) {
        this.missionView.append(make("p", "outcome", mission.result));
      }
    }
    this.protocolBar.replaceChildren(...Object.entries(this.protocols).slice(0, 6).map(([name, steps]) => {
      const button = make("button", "", name);
      button.title = steps.join(" · ");
      button.addEventListener("click", () => this.options.send(language() === "en" ? `Run the ${name} protocol` : `${name} protokolünü çalıştır`));
      return button;
    }));
  }

  onToday(today) {
    const next = today.reminders[0];
    this.next.textContent = next ? `▸ ${next.due.slice(-5)}  ${next.text}` : `▸ ${t("today.no_reminders")}`;
    const lessons = today.lessons.slice(0, 4).map((item) => ["lesson", `${item.start} ${item.subject}`]);
    const todos = today.todos.filter((item) => !item.done).slice(0, 5).map((item) => ["todo", item.text, item.id]);
    this.agenda.replaceChildren(...[...lessons, ...todos].slice(0, 5).map(([kind, label, id]) => {
      const row = make("li", kind, label);
      if (id) row.addEventListener("click", () => this.options.finishTodo(id));
      return row;
    }));
  }

  onRecent(items) {
    this.comms.replaceChildren(...items.slice(this.focused === "systems" || this.solo ? -4 : -2).map(([role, text]) => make("p", role, text)));
  }

  async readMarkets() {
    if (document.hidden) return;
    try {
      const { quotes } = await api.get("/api/markets");
      const locale = language() === "en" ? "en-GB" : "tr-TR";
      this.markets.replaceChildren(...quotes.map((item) => {
        const row = make("div", `quote ${item.error ? "off" : item.change >= 0 ? "up" : "down"}`);
        row.append(make("span", "", item.symbol === "GOLD" && language() === "en" ? "GOLD/g TRY" : item.label));
        if (item.error) {
          row.append(make("canvas"), make("b", "", "—"), make("em", "", ""));
          return row;
        }
        const spark = make("canvas");
        row.append(spark, make("b", "", item.price.toLocaleString(locale, { maximumFractionDigits: 2 })), make("em", "", `${item.change >= 0 ? "+" : ""}${item.change.toFixed(2)}%`));
        requestAnimationFrame(() => this.spark(spark, item.trail, item.change >= 0));
        return row;
      }));
    } catch (error) {
      console.error(error);
    }
  }

  spark(canvas, values, rising) {
    const [ctx, w, h] = this.fit(canvas);
    if (!w || values.length < 2) return;
    const low = Math.min(...values), high = Math.max(...values), span = high - low || 1;
    ctx.beginPath();
    values.forEach((value, i) => {
      const x = (i / (values.length - 1)) * (w - 2) + 1;
      const y = h - 2 - ((value - low) / span) * (h - 4);
      i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    });
    ctx.strokeStyle = rising ? "#48ffa0" : "#ff8a70";
    ctx.lineWidth = 1.3;
    ctx.stroke();
  }

  report() {
    const data = this.telemetry;
    if (!data) return t("ws.awake");
    return t("ws.awake_full")
      .replace("{cpu}", Math.round(data.cpu))
      .replace("{ram}", Math.round(data.ram))
      .replace("{next}", this.next.textContent.replace("▸", "").trim());
  }

  backdrop(w, h) {
    const ratio = Math.min(window.devicePixelRatio || 1, 1.5);
    const layer = document.createElement("canvas");
    layer.width = Math.round(w * ratio);
    layer.height = Math.round(h * ratio);
    const ctx = layer.getContext("2d");
    ctx.scale(ratio, ratio);
    ctx.fillStyle = "#02070b";
    ctx.fillRect(0, 0, w, h);
    const glow = ctx.createRadialGradient(w / 2, h * 0.42, 0, w / 2, h * 0.42, w * 0.6);
    glow.addColorStop(0, "rgba(16,74,98,.75)");
    glow.addColorStop(0.45, "rgba(7,32,45,.55)");
    glow.addColorStop(1, "rgba(2,7,11,0)");
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, w, h);
    const horizon = h * HORIZON;
    ctx.lineWidth = 1;
    for (let i = -16; i <= 16; i++) {
      const line = ctx.createLinearGradient(0, horizon, 0, h);
      line.addColorStop(0, "rgba(94,231,255,0)");
      line.addColorStop(1, `rgba(94,231,255,${0.13 - Math.abs(i) * 0.005})`);
      ctx.strokeStyle = line;
      ctx.beginPath();
      ctx.moveTo(w / 2 + i * w * 0.03, horizon);
      ctx.lineTo(w / 2 + i * w * 0.115, h);
      ctx.stroke();
    }
    return layer;
  }

  frame(now) {
    if (!this.active) return;
    requestAnimationFrame((next) => this.frame(next));
    if (now - this.last < 30) return;
    const dt = Math.min(0.08, (now - this.last) / 1000);
    this.last = now;
    this.time += dt;
    if (!this.solo || this.solo === "holo") this.projector.frame(dt, this.time);
    if (this.solo) return;
    this.assembly = Math.min(1, this.assembly + dt * 0.55);
    const w = window.innerWidth, h = window.innerHeight;
    const ratio = Math.min(window.devicePixelRatio || 1, 1.5);
    const canvas = this.scene;
    if (this.seen !== `${w}x${h}x${ratio}`) {
      this.seen = `${w}x${h}x${ratio}`;
      canvas.width = Math.round(w * ratio);
      canvas.height = Math.round(h * ratio);
      this.still = this.backdrop(w, h);
    }
    const ctx = canvas.getContext("2d");
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.drawImage(this.still, 0, 0, w, h);
    const horizon = h * HORIZON;
    ctx.strokeStyle = "rgb(94,231,255)";
    ctx.lineWidth = 1;
    for (let i = 0; i < 12; i++) {
      const depth = ((i + (this.time * 0.25) % 1) / 12) ** 2.4;
      ctx.globalAlpha = depth * 0.16 * this.assembly;
      ctx.beginPath();
      ctx.moveTo(0, horizon + depth * (h - horizon));
      ctx.lineTo(w, horizon + depth * (h - horizon));
      ctx.stroke();
    }
    ctx.fillStyle = "rgb(150,240,255)";
    for (const mote of this.motes) {
      const x = ((mote[0] + this.time * 0.004 * (0.4 + mote[2])) % 1) * w;
      const y = (0.04 + mote[1] * 0.8) * h + Math.sin(this.time * 0.5 + mote[2] * 20) * 6;
      ctx.globalAlpha = 0.1 + 0.3 * mote[2] * (0.5 + 0.5 * Math.sin(this.time + mote[0] * 30));
      ctx.fillRect(x, y, 1.6, 1.6);
    }
    ctx.globalAlpha = 1;
    ctx.strokeStyle = "rgba(94,231,255,.32)";
    ctx.beginPath();
    for (let i = 0; i <= 80; i++) {
      const x = w * 0.27 + (i / 80) * w * 0.46;
      ctx.moveTo(x, 62);
      ctx.lineTo(x, i % 10 === 0 ? 70 : 65);
    }
    ctx.stroke();
    const sweep = w * 0.27 + (0.5 + 0.5 * Math.sin(this.time * 0.4)) * w * 0.46;
    ctx.fillStyle = "rgba(180,246,255,.95)";
    ctx.fillRect(sweep - 1, 60, 2, 12);
  }
}
