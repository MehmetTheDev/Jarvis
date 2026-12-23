const TAU = Math.PI * 2;
const SEGMENTS = 12;
const PALETTE = {
  idle: [94, 231, 255],
  listening: [72, 255, 160],
  thinking: [255, 196, 64],
  speaking: [120, 236, 255],
  error: [255, 96, 96],
};

const mix = (a, b, t) => a + (b - a) * t;
const ease = (value, target, rate, dt) => value + (target - value) * (1 - Math.exp(-rate * dt));
const rgba = (c, a) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
const blend = (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];

export class Orb {
  constructor(canvas, options = {}) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.style = options.style || "core";
    this.state = "idle";
    this.source = null;
    this.boot = null;
    this.time = 0;
    this.last = performance.now();
    this.color = [...PALETTE.idle];
    this.collapse = 0;
    this.energy = 0;
    this.spin = 0;
    this.spinSpeed = 0.08;
    this.bands = new Float32Array(SEGMENTS);
    this.green = new Float32Array(SEGMENTS);
    this.points = this.sphere(520);
    this.reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
    this.resize = this.resize.bind(this);
    this.frame = this.frame.bind(this);
    new ResizeObserver(this.resize).observe(canvas);
    this.resize();
    requestAnimationFrame(this.frame);
  }

  sphere(count) {
    const points = [];
    const golden = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < count; i++) {
      const y = 1 - (i / (count - 1)) * 2;
      const radius = Math.sqrt(1 - y * y);
      const theta = golden * i;
      points.push([Math.cos(theta) * radius, y, Math.sin(theta) * radius, Math.random()]);
    }
    return points;
  }

  resize() {
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const box = this.canvas.getBoundingClientRect();
    this.width = Math.max(1, box.width);
    this.height = Math.max(1, box.height);
    this.canvas.width = Math.round(this.width * ratio);
    this.canvas.height = Math.round(this.height * ratio);
    this.ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  }

  setState(state) {
    this.state = PALETTE[state] ? state : "idle";
  }

  setStyle(style) {
    this.style = style === "particles" ? "particles" : "core";
  }

  setSource(source) {
    this.source = source;
  }

  setBoot(progress) {
    this.boot = progress;
  }

  sample(dt) {
    const reading = this.source ? this.source() : null;
    const level = reading ? reading.level : 0;
    const listening = this.state === "listening";
    const speaking = this.state === "speaking";
    for (let i = 0; i < SEGMENTS; i++) {
      const target = reading && reading.bands ? reading.bands[i] || 0 : 0;
      this.bands[i] = ease(this.bands[i], target, target > this.bands[i] ? 22 : 7, dt);
      const greenTarget = listening ? Math.min(1, 0.25 + target * 1.6) : 0;
      this.green[i] = ease(this.green[i], greenTarget, 9, dt);
    }
    const goal = speaking || listening ? level : 0;
    this.energy = ease(this.energy, goal, goal > this.energy ? 18 : 6, dt);
  }

  frame(now) {
    const dt = Math.min(0.05, (now - this.last) / 1000);
    this.last = now;
    this.time += dt;
    this.sample(dt);
    const target = PALETTE[this.state];
    const base = this.state === "listening" ? PALETTE.idle : target;
    this.color = blend(this.color, base, 1 - Math.exp(-6 * dt));
    this.collapse = ease(this.collapse, this.state === "thinking" ? 1 : 0, 4.5, dt);
    const speed = this.state === "thinking" ? 1.6 : this.state === "speaking" ? 0.22 + this.energy * 0.6 : 0.08;
    this.spinSpeed = ease(this.spinSpeed, speed, 3, dt);
    this.spin += this.spinSpeed * dt * (this.reduced ? 0.3 : 1);
    const ctx = this.ctx;
    ctx.clearRect(0, 0, this.width, this.height);
    if (this.style === "particles") {
      this.drawParticles();
    } else {
      this.drawCore();
    }
    requestAnimationFrame(this.frame);
  }

  geometry() {
    const size = Math.min(this.width, this.height);
    return { cx: this.width / 2, cy: this.height / 2, unit: size * 0.46 };
  }

  segmentColor(i) {
    return this.green[i] > 0.01 ? blend(this.color, PALETTE.listening, this.green[i]) : this.color;
  }

  drawCore() {
    const ctx = this.ctx;
    const { cx, cy, unit } = this.geometry();
    const boot = this.boot === null ? 1 : Math.max(0, Math.min(1, this.boot));
    const breath = 0.5 + 0.5 * Math.sin(this.time * 1.6);
    const pulse = this.energy;
    const shrink = 1 - this.collapse * 0.24;
    const c = this.color;

    const halo = ctx.createRadialGradient(cx, cy, unit * 0.1, cx, cy, unit * 1.35);
    halo.addColorStop(0, rgba(c, 0.16 + pulse * 0.2));
    halo.addColorStop(0.45, rgba(c, 0.05 + pulse * 0.05));
    halo.addColorStop(1, rgba(c, 0));
    ctx.fillStyle = halo;
    ctx.fillRect(cx - unit * 1.4, cy - unit * 1.4, unit * 2.8, unit * 2.8);

    const dots = 132;
    const dotRadius = unit * (1 + pulse * 0.025);
    for (let i = 0; i < dots; i++) {
      if (i / dots > boot) break;
      const angle = (i / dots) * TAU - Math.PI / 2 - this.spin * 0.25;
      const band = Math.floor(((angle + Math.PI / 2 + TAU * 4) % TAU) / TAU * SEGMENTS) % SEGMENTS;
      const tone = this.segmentColor(band);
      const lift = this.bands[band] * unit * 0.05;
      ctx.fillStyle = rgba(tone, 0.55 + this.green[band] * 0.35);
      ctx.beginPath();
      ctx.arc(cx + Math.cos(angle) * (dotRadius + lift), cy + Math.sin(angle) * (dotRadius + lift), Math.max(0.8, unit * 0.0065), 0, TAU);
      ctx.fill();
    }

    ctx.strokeStyle = rgba(c, 0.22);
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(cx, cy, unit * 0.93 * mix(1, shrink, 0.5), 0, TAU * boot);
    ctx.stroke();

    const inner = unit * 0.5 * shrink;
    const outer = unit * 0.8 * mix(1, shrink, 0.9);
    ctx.lineJoin = "round";
    for (let i = 0; i < SEGMENTS; i++) {
      if (i / SEGMENTS >= boot * 1.0001) break;
      const center = (i / SEGMENTS) * TAU - Math.PI / 2 + this.spin;
      const tilt = 0.16 + this.collapse * 0.3;
      const reach = this.bands[i] * unit * 0.09 + pulse * unit * 0.025;
      const half = (TAU / SEGMENTS) * 0.33;
      const r0 = inner + unit * 0.02 + reach * 0.3;
      const r1 = outer + reach;
      const corners = [
        [center - half * 0.82 + tilt * 0.4, r0],
        [center + half * 0.82 + tilt * 0.4, r0],
        [center + half * 1.04, r1],
        [center - half * 1.04, r1],
      ].map(([a, r]) => [cx + Math.cos(a) * r, cy + Math.sin(a) * r]);
      const tone = this.segmentColor(i);
      ctx.beginPath();
      corners.forEach(([x, y], k) => (k ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
      ctx.closePath();
      const fill = ctx.createLinearGradient(corners[0][0], corners[0][1], corners[2][0], corners[2][1]);
      fill.addColorStop(0, rgba(tone, 0.32 + this.bands[i] * 0.3));
      fill.addColorStop(1, rgba(tone, 0.12 + this.bands[i] * 0.2));
      ctx.fillStyle = fill;
      ctx.fill();
      ctx.shadowColor = rgba(tone, 0.9);
      ctx.shadowBlur = unit * (0.04 + this.bands[i] * 0.08);
      ctx.strokeStyle = rgba(tone, 0.85 + this.bands[i] * 0.15);
      ctx.lineWidth = Math.max(1.2, unit * 0.011);
      ctx.stroke();
      ctx.shadowBlur = 0;
    }

    const ringRadius = inner * (1 + pulse * 0.04);
    ctx.shadowColor = rgba(c, 1);
    ctx.shadowBlur = unit * 0.09;
    ctx.strokeStyle = rgba(blend(c, [255, 255, 255], 0.25), 0.95);
    ctx.lineWidth = Math.max(2, unit * 0.022);
    ctx.beginPath();
    ctx.arc(cx, cy, ringRadius, 0, TAU * boot);
    ctx.stroke();
    ctx.shadowBlur = 0;

    ctx.strokeStyle = rgba(c, 0.4);
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(cx, cy, ringRadius * 0.92, 0, TAU);
    ctx.stroke();

    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(-this.spin * 1.7);
    ctx.setLineDash([unit * 0.055, unit * 0.035]);
    ctx.strokeStyle = rgba(c, 0.55);
    ctx.lineWidth = Math.max(1, unit * 0.007);
    ctx.beginPath();
    ctx.arc(0, 0, ringRadius * 0.79, 0, TAU);
    ctx.stroke();
    ctx.restore();

    const glowRadius = unit * (0.36 + pulse * 0.12 + breath * 0.015) * (1 - this.collapse * 0.35);
    const core = ctx.createRadialGradient(cx, cy, 0, cx, cy, glowRadius);
    const white = blend(c, [255, 255, 255], 0.85);
    core.addColorStop(0, rgba([255, 255, 255], 0.95 * boot));
    core.addColorStop(0.28, rgba(white, (0.9 + pulse * 0.1) * boot));
    core.addColorStop(0.6, rgba(c, 0.45 * boot));
    core.addColorStop(1, rgba(c, 0));
    ctx.fillStyle = core;
    ctx.beginPath();
    ctx.arc(cx, cy, glowRadius, 0, TAU);
    ctx.fill();

    if (this.collapse > 0.05) {
      ctx.strokeStyle = rgba(c, this.collapse * 0.7);
      ctx.lineWidth = Math.max(1.4, unit * 0.01);
      for (let k = 0; k < 3; k++) {
        const start = this.time * (2.4 + k * 0.9) + k * 2.1;
        ctx.beginPath();
        ctx.arc(cx, cy, unit * (0.62 - k * 0.04) * shrink, start, start + 0.9 - k * 0.2);
        ctx.stroke();
      }
    }
  }

  drawParticles() {
    const ctx = this.ctx;
    const { cx, cy, unit } = this.geometry();
    const boot = this.boot === null ? 1 : Math.max(0, Math.min(1, this.boot));
    const c = this.color;
    const radius = unit * 0.78 * (1 - this.collapse * 0.3) * (1 + this.energy * 0.08);
    const yaw = this.spin * 2.2;
    const pitch = 0.35 + Math.sin(this.time * 0.3) * 0.15;
    const cy0 = Math.cos(yaw), sy0 = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);

    const halo = ctx.createRadialGradient(cx, cy, 0, cx, cy, unit * 1.2);
    halo.addColorStop(0, rgba(c, 0.18 + this.energy * 0.2));
    halo.addColorStop(1, rgba(c, 0));
    ctx.fillStyle = halo;
    ctx.fillRect(cx - unit * 1.3, cy - unit * 1.3, unit * 2.6, unit * 2.6);

    const limit = Math.floor(this.points.length * boot);
    for (let i = 0; i < limit; i++) {
      const [px, py, pz, seed] = this.points[i];
      const x1 = px * cy0 + pz * sy0;
      const z1 = -px * sy0 + pz * cy0;
      const y1 = py * cp - z1 * sp;
      const z2 = py * sp + z1 * cp;
      const angle = Math.atan2(y1, x1);
      const band = Math.floor(((angle + TAU) % TAU) / TAU * SEGMENTS) % SEGMENTS;
      const wobble = 1 + this.bands[band] * 0.22 + Math.sin(this.time * 3 + seed * 20) * 0.012 * (1 + this.energy * 4);
      const depth = (z2 + 1.4) / 2.4;
      const tone = this.segmentColor(band);
      ctx.fillStyle = rgba(tone, 0.15 + depth * 0.75);
      ctx.beginPath();
      ctx.arc(cx + x1 * radius * wobble, cy + y1 * radius * wobble, Math.max(0.6, unit * 0.007 * (0.5 + depth)), 0, TAU);
      ctx.fill();
    }

    const core = ctx.createRadialGradient(cx, cy, 0, cx, cy, unit * (0.3 + this.energy * 0.15) * (1 - this.collapse * 0.4));
    core.addColorStop(0, rgba([255, 255, 255], 0.9 * boot));
    core.addColorStop(0.4, rgba(c, 0.5 * boot));
    core.addColorStop(1, rgba(c, 0));
    ctx.fillStyle = core;
    ctx.beginPath();
    ctx.arc(cx, cy, unit * 0.5, 0, TAU);
    ctx.fill();
  }
}
