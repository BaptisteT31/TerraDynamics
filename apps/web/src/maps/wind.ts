import { useEffect, useState } from "react";
import type { Location } from "../types";

export type WindField = {
  ocean?: boolean;
  lat: Float64Array; lon: Float64Array; east: Float64Array; north: Float64Array;
};

export function decodeField(data: Float64Array): WindField {
  const [version, rows, cols] = data;
  const start = 5 + rows + cols;
  if (version !== 1 || !Number.isInteger(rows) || !Number.isInteger(cols) ||
      rows < 1 || cols < 1 || data.length !== start + 2 * rows * cols) {
    throw new Error("Invalid wind grid");
  }
  return { lat: data.subarray(3, 4 + rows), lon: data.subarray(4 + rows, start),
    east: data.subarray(start, start + rows * cols), north: data.subarray(start + rows * cols) };
}

export function useWind(url?: string, revision?: string) {
  const [state, set] = useState<{ url: string; revision: string; field?: WindField }>();
  useEffect(() => {
    if (!url || !revision) return;
    const controller = new AbortController();
    fetch(url, { signal: controller.signal }).then(async res => {
      if (!res.ok || res.headers.get("X-Product-Revision") !== revision) throw new Error("Wind unavailable");
      const field = decodeField(new Float64Array(await res.arrayBuffer()));
      if (!controller.signal.aborted) set({ url, revision, field });
    }).catch(() => { if (!controller.signal.aborted) set({ url, revision }); });
    return () => controller.abort();
  }, [url, revision]);
  return url && state?.url === url && state.revision === revision ? state : undefined;
}

function index(bounds: Float64Array, value: number) {
  let lo = 0, hi = bounds.length - 1;
  while (hi - lo > 1) {
    const mid = (hi + lo) >>> 1;
    if (bounds[mid] > value) hi = mid;
    else lo = mid;
  }
  return lo;
}

export function cell(field: WindField, { lon, lat }: Location) {
  if (!Number.isFinite(lon) || !Number.isFinite(lat) ||
      (!field.ocean && Math.abs(lat) > 75) || lat < field.lat[0] || lat > field.lat.at(-1)!) return -1;
  const west = field.lon[0];
  const wrapped = west + ((lon - west) % 360 + 360) % 360;
  return index(field.lat, lat) * (field.lon.length - 1) + index(field.lon, wrapped);
}

type Screen = { x: number; y: number };
type Direction = (at: Location, u: number, v: number) => Screen | undefined;

export function flatDirection({ lat }: Location, u: number, v: number) {
  return { x: u / Math.cos(lat * Math.PI / 180), y: -v };
}

// Local east and north basis in Earth-fixed Cartesian coordinates.
export function tangent({ lat, lon }: Location, u: number, v: number) {
  const x = lon * Math.PI / 180, y = lat * Math.PI / 180;
  return {
    x: -u * Math.sin(x) - v * Math.sin(y) * Math.cos(x),
    y: u * Math.cos(x) - v * Math.sin(y) * Math.sin(x),
    z: v * Math.cos(y),
  };
}

// Sample a staggered screen lattice, retaining at most one glyph for each native cell.
export function drawWind(ctx: CanvasRenderingContext2D, width: number, height: number,
                         field: WindField, spacing: number,
                         locate: (x: number, y: number) => Location | undefined,
                         direction: Direction, pin?: Screen, selected?: Location) {
  const visited = new Set<number>();
  const arrows = new Path2D(), accent = new Path2D();
  const pitch = spacing * .866;
  const length = Math.min(28, spacing * .78);
  function glyph(path: Path2D, at: Location, x: number, y: number, highlight = false) {
    const i = cell(field, at);
    if (i < 0 || visited.has(i)) return;
    const u = field.east[i], v = field.north[i], speed = Math.hypot(u, v);
    if (!Number.isFinite(speed) || speed < (field.ocean ? .005 : .1)) return;
    const d = direction(at, u / speed, v / speed);
    if (!d) return;
    const norm = Math.hypot(d.x, d.y);
    if (!Number.isFinite(norm) || norm < 1e-6) return;
    const dx = d.x / norm, dy = d.y / norm;
    const r = length * (.43 + .57 * Math.min(speed / (field.ocean ? .6 : 15), 1)) / 2;
    const wing = Math.min(5.5, r * .8);
    const offset = highlight ? r + 10 : 0;
    const tx = x + (r + offset) * dx, ty = y + (r + offset) * dy;
    path.moveTo(x + (offset - r) * dx, y + (offset - r) * dy);
    path.lineTo(tx, ty);
    path.moveTo(tx - wing * (dx - .64 * dy), ty - wing * (dy + .64 * dx));
    path.lineTo(tx, ty);
    path.lineTo(tx - wing * (dx + .64 * dy), ty - wing * (dy - .64 * dx));
    visited.add(i);
  }

  if (pin && selected && pin.x >= 0 && pin.x <= width && pin.y >= 0 && pin.y <= height &&
      locate(pin.x, pin.y)) glyph(accent, selected, pin.x, pin.y, true);
  const clearance = visited.size ? 42 : 22;
  const x0 = width / 2, y0 = height / 2;
  for (let row = -Math.floor(y0 / pitch); row <= y0 / pitch; row++) {
    const y = y0 + row * pitch;
    for (let col = -Math.ceil(x0 / spacing); col <= x0 / spacing; col++) {
      const x = x0 + (col + (row & 1) * .5) * spacing;
      if (x < 9 || x > width - 9 || y < 9 || y > height - 9 ||
          (pin && Math.hypot(pin.x - x, pin.y - y) < clearance)) continue;
      const at = locate(x, y);
      if (!at) continue;
      glyph(arrows, at, x, y);
    }
  }
  ctx.save();
  ctx.lineJoin = ctx.lineCap = "round";
  function paint(path: Path2D, color: string, width: number) {
    ctx.strokeStyle = "rgba(4, 25, 45, .87)";
    ctx.lineWidth = width + 2;
    ctx.stroke(path);
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.stroke(path);
  }
  paint(arrows, "#f4ffff", spacing < 30 ? 1.4 : 1.75);
  paint(accent, "#7affe4", 2.8);
  ctx.restore();
  return visited.size;
}
