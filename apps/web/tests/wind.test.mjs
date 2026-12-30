// Synthetic fixtures only. Run with Node 24 or newer.
import { test } from "node:test";
import assert from "node:assert/strict";
import { cell, decodeField, drawWind, flatDirection, tangent } from "../src/maps/wind.ts";

const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-10, a + " vs " + b);

test("synthetic signed component blocks, seam, upper edges and polar exclusion", () => {
  const values = new Float64Array([1, 2, 4, -90, 0, 90, -45, 45, 135, 225, 315,
    1, 2, 3, 4, 5, 6, 7, 8, -8, -7, -6, -5, -4, -3, -2, -1]);
  const field = decodeField(values);
  for (const lon of [-180, 180, 540, -540]) {
    const i = cell(field, { lon, lat: 0 });
    assert.equal(field.east[i], 7);
    assert.equal(field.north[i], -2);
  }
  assert.equal(cell(field, { lat: -75, lon: 315 }), 0);
  assert.equal(cell(field, { lat: 75.01, lon: 0 }), -1);
  assert.equal(cell(field, { lat: NaN, lon: 0 }), -1);
  assert.throws(() => decodeField(values.slice(0, -1)));
});

test("synthetic tangent agrees with geographic coordinate increments on both hemispheres", () => {
  const rad = Math.PI / 180;
  const xyz = (x, y) => [Math.cos(y) * Math.cos(x), Math.cos(y) * Math.sin(x), Math.sin(y)];
  for (const lat of [-75, -45, 0, 45, 75]) for (const lon of [-180, -30, 0, 90, 180]) {
    for (const [east, north] of [[1, 0], [0, 1], [-3, 4], [3, -4]]) {
      const flow = tangent({ lat, lon }, east, north);
      const planar = flatDirection({ lat, lon }, east, north);
      const x = lon * rad, y = lat * rad, h = 1e-6;
      near(planar.x * Math.cos(y), east);
      near(planar.y, -north);
      const a = xyz(x - planar.x * h, y + planar.y * h);
      const b = xyz(x + planar.x * h, y - planar.y * h);
      [flow.x, flow.y, flow.z].forEach((v, i) => assert.ok(Math.abs(v - (b[i] - a[i]) / (2*h)) < 1e-8));
      near(Math.hypot(flow.x, flow.y, flow.z), Math.hypot(east, north));
    }
  }
});

test("synthetic glyph follows the flow, deduplicates cells and suppresses missing or calm wind", () => {
  const vertices = [];
  globalThis.Path2D = class {
    moveTo(x, y) { vertices.push([x, y]); }
    lineTo(x, y) { vertices.push([x, y]); }
  };
  const ctx = { save() {}, restore() {}, stroke() {} };
  const count = (u, v) => {
    vertices.length = 0;
    const field = decodeField(new Float64Array([1, 1, 1, -90, 90, -180, 180, u, v]));
    return drawWind(ctx, 200, 200, field, 37, () => ({ lat: 0, lon: 0 }), flatDirection);
  };
  try {
    assert.equal(count(.09, 0), 0);
    assert.equal(count(0, NaN), 0);
    assert.equal(count(0, 3), 1);
    assert.ok(vertices[1][1] < vertices[0][1]);
    assert.equal(count(15, 0), 1);
    near(vertices[1][0] - vertices[0][0], 28);
    assert.equal(count(-25, 0), 1);
    near(vertices[0][0] - vertices[1][0], 28);
  } finally { delete globalThis.Path2D; }
});
