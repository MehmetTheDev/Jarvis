const TAU = Math.PI * 2;

class Builder {
  constructor() {
    this.points = [];
    this.edges = [];
  }

  point(x, y, z) {
    this.points.push([x, y, z]);
    return this.points.length - 1;
  }

  line(a, b) {
    this.edges.push([this.point(...a), this.point(...b)]);
  }

  path(points, closed = false) {
    const ids = points.map((p) => this.point(...p));
    for (let i = 1; i < ids.length; i++) this.edges.push([ids[i - 1], ids[i]]);
    if (closed) this.edges.push([ids[ids.length - 1], ids[0]]);
    return ids;
  }

  ring(center, radius, axis = "y", count = 28, squash = 1) {
    const points = [];
    for (let i = 0; i < count; i++) {
      const a = (i / count) * TAU;
      const u = Math.cos(a) * radius;
      const v = Math.sin(a) * radius * squash;
      const offset = axis === "x" ? [0, u, v] : axis === "y" ? [u, 0, v] : [u, v, 0];
      points.push([center[0] + offset[0], center[1] + offset[1], center[2] + offset[2]]);
    }
    return this.path(points, true);
  }

  tube(from, to, radius, axis, count = 14, end = radius) {
    const a = this.ring(from, radius, axis, count);
    const b = this.ring(to, end, axis, count);
    a.forEach((id, i) => this.edges.push([id, b[i]]));
  }

  box(center, size) {
    const [x, y, z] = center;
    const [w, h, d] = size.map((v) => v / 2);
    const top = this.path([[x - w, y + h, z - d], [x + w, y + h, z - d], [x + w, y + h, z + d], [x - w, y + h, z + d]], true);
    const low = this.path([[x - w, y - h, z - d], [x + w, y - h, z - d], [x + w, y - h, z + d], [x - w, y - h, z + d]], true);
    top.forEach((id, i) => this.edges.push([id, low[i]]));
  }

  loft(sections, closed = true, step = 1) {
    let previous = null;
    for (const section of sections) {
      const ids = this.path(section, closed);
      if (previous) ids.forEach((id, i) => { if (i % step === 0) this.edges.push([previous[i], id]); });
      previous = ids;
    }
  }

  done(name) {
    return { name, points: this.points, edges: this.edges };
  }
}

function drone() {
  const b = new Builder();
  const hex = (y, r) => Array.from({ length: 8 }, (_, i) => [Math.cos((i / 8 + 1 / 16) * TAU) * r, y, Math.sin((i / 8 + 1 / 16) * TAU) * r * 0.8]);
  b.loft([hex(-0.1, 0.16), hex(-0.04, 0.3), hex(0.05, 0.3), hex(0.13, 0.17)]);
  for (const [sx, sz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
    const x = sx * 0.74, z = sz * 0.62;
    b.path([[sx * 0.24, 0.04, sz * 0.16], [x, 0.08, z]]);
    b.path([[sx * 0.16, 0.0, sz * 0.23], [x, 0.03, z]]);
    b.tube([x, -0.02, z], [x, 0.13, z], 0.055, "y", 12);
    b.ring([x, 0.15, z], 0.36, "y", 36);
    b.ring([x, 0.12, z], 0.38, "y", 36);
    for (let i = 0; i < 3; i++) {
      const a = (i / 3) * TAU + sx + sz;
      b.path([[x, 0.15, z], [x + Math.cos(a) * 0.34, 0.15, z + Math.sin(a) * 0.34], [x + Math.cos(a + 0.16) * 0.34, 0.14, z + Math.sin(a + 0.16) * 0.34], [x, 0.15, z]]);
    }
    b.path([[sx * 0.2, -0.08, sz * 0.14], [sx * 0.3, -0.32, sz * 0.24]]);
  }
  for (const z of [-0.24, 0.24]) b.path([[-0.42, -0.32, z], [0.42, -0.32, z]]);
  b.ring([0.2, -0.17, 0], 0.07, "x", 14);
  b.box([0.14, -0.17, 0], [0.1, 0.12, 0.14]);
  return b.done("drone");
}

function turbine() {
  const b = new Builder();
  const profile = [[-0.95, 0.46], [-0.86, 0.52], [-0.6, 0.53], [-0.3, 0.44], [0, 0.38], [0.35, 0.37], [0.62, 0.32], [0.95, 0.2]];
  b.loft(profile.map(([x, r]) => Array.from({ length: 24 }, (_, i) => [x, Math.cos((i / 24) * TAU) * r, Math.sin((i / 24) * TAU) * r])), true, 2);
  for (const [x, r, blades, twist] of [[-0.8, 0.46, 22, 0.24], [-0.4, 0.4, 18, 0.3], [0.05, 0.33, 16, -0.3], [0.42, 0.3, 14, 0.34]]) {
    b.ring([x, 0, 0], 0.11, "x", 16);
    for (let i = 0; i < blades; i++) {
      const a = (i / blades) * TAU;
      b.path([[x - 0.03, Math.cos(a) * 0.11, Math.sin(a) * 0.11], [x + 0.05, Math.cos(a + twist) * r, Math.sin(a + twist) * r]]);
    }
  }
  b.tube([-0.7, 0, 0], [0.7, 0, 0], 0.06, "x", 10);
  b.loft([[-1.0, 0.01], [-0.92, 0.07], [-0.8, 0.11]].map(([x, r]) => Array.from({ length: 14 }, (_, i) => [x, Math.cos((i / 14) * TAU) * r, Math.sin((i / 14) * TAU) * r])));
  return b.done("turbine");
}

export const ARM = { upper: 0.62, fore: 0.56, hand: 0.26, shoulder: -0.42 };

function rotate2(x, y, a) {
  return [x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a)];
}

export function arm(pose) {
  const b = new Builder();
  const yaw = pose.base;
  const spin = (p) => {
    const c = Math.cos(yaw), s = Math.sin(yaw);
    return [p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c];
  };
  b.tube([0, -0.86, 0], [0, -0.78, 0], 0.44, "y", 28, 0.4);
  b.ring([0, -0.78, 0], 0.3, "y", 28);
  const start = b.points.length;
  b.tube([0, -0.78, 0], [0, -0.6, 0], 0.22, "y", 18, 0.18);
  for (const z of [-0.13, 0.13]) b.path([[-0.13, -0.6, z], [-0.1, ARM.shoulder + 0.08, z], [0.1, ARM.shoulder + 0.08, z], [0.13, -0.6, z]], true);
  const joint = (x, y, r) => {
    b.ring([x, y, -0.15], r, "z", 20);
    b.ring([x, y, 0.15], r, "z", 20);
    b.ring([x, y, 0.15], r * 0.45, "z", 12);
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * TAU;
      b.line([x + Math.cos(a) * r, y + Math.sin(a) * r, -0.15], [x + Math.cos(a) * r, y + Math.sin(a) * r, 0.15]);
    }
  };
  const limb = (x, y, angle, length, near, far, depth) => {
    const place = (u, v, z) => {
      const [px, py] = rotate2(u, v, angle);
      return [x + px, y + py, z];
    };
    for (const z of [-depth, depth]) {
      b.path([place(0.04, near, z), place(length - 0.04, far, z), place(length - 0.04, -far, z), place(0.04, -near, z)], true);
      for (let i = 1; i < 5; i++) {
        const u = (i / 5) * length, r = near + (far - near) * (i / 5);
        const w = ((i + 1) / 5) * length, q = near + (far - near) * ((i + 1) / 5);
        b.line(place(u, r, z), place(w - 0.03, -q, z));
      }
    }
    b.line(place(0.05, near, -depth), place(0.05, near, depth));
    b.line(place(length - 0.05, far, -depth), place(length - 0.05, far, depth));
    b.path([place(0.1, near + 0.04, 0), place(length * 0.6, far + 0.05, 0)]);
    const [ex, ey] = rotate2(length, 0, angle);
    return [x + ex, y + ey];
  };
  joint(0, ARM.shoulder, 0.13);
  const elbow = limb(0, ARM.shoulder, pose.shoulder, ARM.upper, 0.1, 0.075, 0.1);
  joint(elbow[0], elbow[1], 0.1);
  const lower = pose.shoulder + pose.elbow;
  const wrist = limb(elbow[0], elbow[1], lower, ARM.fore, 0.075, 0.05, 0.075);
  joint(wrist[0], wrist[1], 0.07);
  const tip = lower + pose.wrist;
  const palm = limb(wrist[0], wrist[1], tip, 0.12, 0.05, 0.07, 0.05);
  for (const side of [-1, 1]) {
    const open = 0.05 + pose.grip * 0.09;
    const points = [[0, side * 0.05], [0.07, side * (open + 0.03)], [0.15, side * open], [0.19, side * (open - 0.035)]];
    for (const z of [-0.03, 0.03]) b.path(points.map(([u, v]) => {
      const [px, py] = rotate2(u, v, tip);
      return [palm[0] + px, palm[1] + py, z];
    }));
  }
  for (let i = start; i < b.points.length; i++) b.points[i] = spin(b.points[i]);
  return b.done("arm");
}

export function solve(x, y, z) {
  const base = Math.atan2(-z, x);
  const reach = Math.hypot(x, z);
  const height = y - ARM.shoulder;
  const far = ARM.upper + ARM.fore - 0.02;
  const distance = Math.min(far, Math.max(0.22, Math.hypot(reach, height)));
  const aim = Math.atan2(height, reach);
  const bend = Math.acos(Math.max(-1, Math.min(1, (ARM.upper ** 2 + ARM.fore ** 2 - distance ** 2) / (2 * ARM.upper * ARM.fore))));
  const lift = Math.acos(Math.max(-1, Math.min(1, (ARM.upper ** 2 + distance ** 2 - ARM.fore ** 2) / (2 * ARM.upper * distance))));
  const shoulder = Math.max(0, Math.min(Math.PI, aim + lift));
  const elbow = bend - Math.PI;
  return { base, shoulder, elbow, wrist: Math.max(-1.5, Math.min(1.5, -shoulder - elbow - 0.35)) };
}

export function servos(pose) {
  const degree = (value) => Math.round(Math.max(0, Math.min(180, (value * 180) / Math.PI)));
  return [degree(pose.base + Math.PI / 2), degree(pose.shoulder), degree(pose.elbow + Math.PI), degree(pose.wrist + Math.PI / 2), Math.round(20 + pose.grip * 90)];
}

const LIBRARY = { drone, turbine };
const CACHE = {};

export function model(name) {
  if (!CACHE[name]) CACHE[name] = LIBRARY[name] ? LIBRARY[name]() : null;
  return CACHE[name];
}

export function draw(ctx, shape, view) {
  const { x, y, scale, yaw = 0, pitch = 0.3, color = [94, 231, 255], alpha = 1, reveal = 1, width = 1 } = view;
  const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  const count = shape.points.length;
  const px = new Float32Array(count), py = new Float32Array(count), pz = new Float32Array(count);
  for (let i = 0; i < count; i++) {
    const p = shape.points[i];
    const rx = p[0] * cy + p[2] * sy;
    const rz = -p[0] * sy + p[2] * cy;
    const ry = p[1] * cp - rz * sp;
    const depth = p[1] * sp + rz * cp;
    const zoom = 3.4 / (3.4 - depth);
    px[i] = x + rx * scale * zoom;
    py[i] = y - ry * scale * zoom;
    pz[i] = depth;
  }
  const layers = [[], [], []];
  const limit = Math.floor(shape.edges.length * Math.max(0, Math.min(1, reveal)));
  for (let i = 0; i < limit; i++) {
    const [a, b] = shape.edges[i];
    const depth = (pz[a] + pz[b]) / 2;
    layers[depth < -0.25 ? 0 : depth < 0.25 ? 1 : 2].push(a, b);
  }
  ctx.lineCap = "round";
  layers.forEach((ids, level) => {
    if (!ids.length) return;
    ctx.beginPath();
    for (let i = 0; i < ids.length; i += 2) {
      ctx.moveTo(px[ids[i]], py[ids[i]]);
      ctx.lineTo(px[ids[i + 1]], py[ids[i + 1]]);
    }
    ctx.strokeStyle = `rgba(${color[0]},${color[1]},${color[2]},${alpha * [0.22, 0.45, 0.85][level]})`;
    ctx.lineWidth = width * [0.7, 0.9, 1.15][level];
    ctx.stroke();
  });
}

export class Projector {
  constructor(canvas, onPose) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.onPose = onPose;
    this.name = "arm";
    this.shape = null;
    this.yaw = 0.6;
    this.pitch = 0.28;
    this.zoom = 1;
    this.reveal = 0;
    this.drag = null;
    this.target = null;
    this.idle = 0;
    this.pose = { base: 0.3, shoulder: 1.7, elbow: -1.4, wrist: -0.6, grip: 0.5 };
    canvas.addEventListener("pointerdown", (event) => {
      this.drag = [event.clientX, event.clientY];
      canvas.setPointerCapture(event.pointerId);
    });
    canvas.addEventListener("pointermove", (event) => this.move(event));
    canvas.addEventListener("pointerup", () => (this.drag = null));
    canvas.addEventListener("pointercancel", () => (this.drag = null));
    canvas.addEventListener("wheel", (event) => {
      event.preventDefault();
      this.zoom = Math.max(0.5, Math.min(3, this.zoom * (event.deltaY < 0 ? 1.1 : 0.9)));
    }, { passive: false });
  }

  show(name, shape = null) {
    this.name = name;
    this.shape = shape;
    this.reveal = 0;
    this.zoom = 1;
  }

  move(event) {
    if (this.drag) {
      this.yaw += (event.clientX - this.drag[0]) * 0.01;
      this.pitch = Math.max(-1.3, Math.min(1.3, this.pitch + (event.clientY - this.drag[1]) * 0.008));
      this.drag = [event.clientX, event.clientY];
      this.idle = 3;
      return;
    }
    if (this.name !== "arm") return;
    const box = this.canvas.getBoundingClientRect();
    const u = ((event.clientX - box.left) / box.width - 0.5) * 2;
    const v = 0.55 - ((event.clientY - box.top) / box.height) * 1.25;
    this.target = [u * 0.95 * Math.cos(this.yaw), v, u * 0.95 * Math.sin(this.yaw) + 0.25];
    this.idle = 2.5;
  }

  frame(dt, time) {
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight;
    if (!w || !h) return;
    if (this.canvas.width !== Math.round(w * ratio) || this.canvas.height !== Math.round(h * ratio)) {
      this.canvas.width = Math.round(w * ratio);
      this.canvas.height = Math.round(h * ratio);
    }
    const ctx = this.ctx;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, w, h);
    this.reveal = Math.min(1, this.reveal + dt * 0.9);
    this.idle = Math.max(0, this.idle - dt);
    if (!this.drag && !this.idle) this.yaw += dt * 0.28;
    let shape = this.shape || model(this.name);
    if (this.name === "arm" && !this.shape) {
      const goal = this.idle && this.target
        ? this.target
        : [0.62 + 0.2 * Math.sin(time * 0.5), -0.1 + 0.4 * Math.sin(time * 0.8), 0.55 * Math.sin(time * 0.37)];
      const wanted = solve(...goal);
      const rate = 1 - Math.exp(-5 * dt);
      for (const key of ["base", "shoulder", "elbow", "wrist"]) this.pose[key] += (wanted[key] - this.pose[key]) * rate;
      this.pose.grip = 0.5 + 0.5 * Math.sin(time * 1.1);
      shape = arm(this.pose);
      if (this.onPose) this.onPose(servos(this.pose));
    }
    if (!shape) return;
    const base = h * 0.86;
    ctx.strokeStyle = "rgba(94,231,255,.18)";
    ctx.lineWidth = 1;
    for (const r of [0.42, 0.34, 0.2]) {
      ctx.beginPath();
      ctx.ellipse(w / 2, base, Math.min(w * r, h * r * 1.5), Math.min(w * r, h * r * 1.5) * 0.24, 0, 0, TAU);
      ctx.stroke();
    }
    const spread = Math.min(w * 0.44, h * 0.6);
    const beam = ctx.createLinearGradient(0, base, 0, h * 0.1);
    beam.addColorStop(0, "rgba(94,231,255,.13)");
    beam.addColorStop(1, "rgba(94,231,255,0)");
    ctx.fillStyle = beam;
    ctx.beginPath();
    ctx.moveTo(w / 2 - spread * 0.3, base);
    ctx.lineTo(w / 2 - spread, h * 0.04);
    ctx.lineTo(w / 2 + spread, h * 0.04);
    ctx.lineTo(w / 2 + spread * 0.3, base);
    ctx.fill();
    draw(ctx, shape, { x: w / 2, y: h * (this.name === "arm" ? 0.5 : 0.46), scale: Math.min(w * 0.46, h * 0.5) * this.zoom, yaw: this.yaw, pitch: this.pitch, reveal: this.reveal, width: Math.max(1, h / 420) });
  }
}
