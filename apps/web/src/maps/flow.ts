import type { Location } from "../types";
import { cell, type WindField } from "./wind.ts";

export type Isobar = { level: number; points: [number, number][] };
type Screen = { x: number; y: number };
export type Project = (lon: number, lat: number) => Screen | undefined;

export function currentField(data: Int16Array): WindField {
  const size = 316 * 720;
  if (data.length !== 2 * size) throw new Error("Invalid current field");
  const component = (k: number) => Float64Array.from({ length: size }, (_, i) =>
    data[2*i+k] === -32768 ? NaN : data[2*i+k] / 10000);
  return { lat: Float64Array.from({ length: 317 }, (_, i) => -73 + i / 2),
    lon: Float64Array.from({ length: 721 }, (_, i) => -180 + i / 2),
    east: component(0), north: component(1), ocean: true };
}

// Advance on a sphere with a midpoint step. Time is display time, not an observed trajectory.
export function advect(field: WindField, at: Location, dt: number): Location | undefined {
  const move = (point: Location, time: number) => {
    const i = cell(field, point);
    if (i < 0) return;
    const u = field.east[i], v = field.north[i];
    if (!Number.isFinite(u + v) || Math.hypot(u, v) < (field.ocean ? .005 : .1)) return;
    const factor = time * 180 / (Math.PI * 6371000);
    return { lon: ((at.lon + factor * u / Math.cos(point.lat * Math.PI / 180) + 540) % 360) - 180,
      lat: at.lat + factor * v };
  };
  const middle = move(at, dt / 2);
  const next = middle && move(middle, dt);
  if (!next) return;
  const i = cell(field, next);
  if (i < 0 || !Number.isFinite(field.east[i] + field.north[i])) return;
  return next;
}

type Particle = { at: Location; age: number; screen: Screen };
export function animate(canvas: HTMLCanvasElement, field: WindField | undefined, spacing: number,
                        project: Project, locate: (x: number, y: number) => Location | undefined) {
  const ctx = canvas.getContext("2d");
  const width = canvas.clientWidth, height = canvas.clientHeight;
  const scale = Math.min(1.75, window.devicePixelRatio || 1);
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  canvas.dataset.strokes = "0";
  if (!ctx || !field || !width || !height) return;
  ctx.scale(scale, scale);
  ctx.lineCap = "round";
  let particles: Particle[] = [];
  let previous = 0, handle = 0;
  const area = canvas.closest('[data-view="globe"][data-region="world"]')
    ? Math.min(width, height) ** 2 * .64 : width * height;
  const count = Math.min(4100, Math.round(area / (spacing * 5)));
  const tick = (now: number) => {
    handle = requestAnimationFrame(tick);
    if (document.hidden || now - previous < 30) return;
    const elapsed = Math.min(60, now - previous) / 1000;
    previous = now;
    ctx!.globalCompositeOperation = "destination-out";
    ctx!.fillStyle = "rgba(0,0,0,.075)";
    ctx!.fillRect(0, 0, width, height);
    ctx!.globalCompositeOperation = "source-over";
    const path = new Path2D();
    let strokes = 0;
    for (let i = 0; i < count; i++) {
      const p = particles[i];
      if (!p || p.age <= 0) {
        const x = Math.random() * width, y = Math.random() * height;
        const at = locate(x, y);
        if (at) particles[i] = { at, screen: { x, y }, age: .4 + Math.random() * 2.8 };
        continue;
      }
      p.age -= elapsed;
      // Substeps limit motion across narrow mask gaps in fast currents.
      const steps = field.ocean ? 7 : 2;
      for (let j = 0; j < steps; j++) {
        const next = advect(field, p.at, elapsed * (field.ocean ? 1300000 : 140000) / steps);
        if (!next) { p.age = 0; break; }
        p.at = next;
      }
      if (p.age <= 0) continue;
      const end = project(p.at.lon, p.at.lat);
      if (!end || end.x < 0 || end.x >= width || end.y < 0 || end.y >= height ||
          Math.hypot(end.x - p.screen.x, end.y - p.screen.y) > 40) {
        p.age = 0; continue;
      }
      path.moveTo(p.screen.x, p.screen.y);
      path.lineTo(end.x, end.y);
      p.screen = end;
      strokes++;
    }
    ctx!.strokeStyle = "rgba(1,21,42,.35)";
    ctx!.lineWidth = 2.5;
    ctx!.stroke(path);
    ctx!.strokeStyle = field.ocean ? "#c8ffffee" : "#fcffffea";
    ctx!.lineWidth = field.ocean ? 1.5 : 1.35;
    ctx!.stroke(path);
    canvas.dataset.strokes = String(strokes);
  };
  handle = requestAnimationFrame(tick);
  return () => {
    cancelAnimationFrame(handle);
    particles = [];
    ctx.clearRect(0, 0, width, height);
    canvas.dataset.strokes = "0";
  };
}

export function drawPressure(ctx: CanvasRenderingContext2D, lines: Isobar[], project: Project,
                             width: number, height: number) {
  const labels: (Screen & { level: number })[] = [];
  const paths = [new Path2D(), new Path2D()];
  for (const { points, level } of lines) {
    const path = paths[level % 8 ? 0 : 1];
    let last: Screen | undefined;
    let length = 0;
    for (const [lon, lat] of points) {
      const p = project(lon, lat);
      if (!p) { last = undefined; length = 0; continue; }
      if (!last || Math.abs(last.x - p.x) > width / 2) path.moveTo(p.x, p.y);
      else {
        path.lineTo(p.x, p.y);
        length += Math.hypot(p.x - last.x, p.y - last.y);
        if (length > 100 && p.x > 36 && p.x < width - 58 && p.y > 55 && p.y < height - 48 &&
            !labels.some(q => Math.hypot(q.x - p.x, q.y - p.y) < 82)) {
          labels.push({ ...p, level });
          length = -185;
        }
      }
      last = p;
    }
  }
  ctx.save();
  ctx.lineJoin = "round";
  paths.forEach((path, i) => {
    ctx.strokeStyle = "#13253fba"; ctx.lineWidth = i + 2.2; ctx.stroke(path);
    ctx.strokeStyle = "#ffeab3"; ctx.lineWidth = i * .55 + 1; ctx.stroke(path);
  });
  ctx.font = "600 11px system-ui";
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  for (const { x, y, level } of labels) {
    ctx.fillStyle = "#132337ee";
    ctx.beginPath(); ctx.roundRect(x-17, y-8, 34, 16, 5); ctx.fill();
    ctx.fillStyle = "#ffebaa";
    ctx.fillText(String(level), x, y);
  }
  ctx.restore();
  return labels.length;
}
