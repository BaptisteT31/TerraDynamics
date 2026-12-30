import assert from "node:assert/strict";
import test from "node:test";
import { advect, currentField } from "../src/maps/flow.ts";

// Synthetic two-cell fields. A metre per second travels one equatorial degree in this interval.
const dt = Math.PI * 6371000 / 180;
const uniform = (u, v) => ({
  lat: Float64Array.of(-90, 90), lon: Float64Array.of(-180, 0, 180),
  east: Float64Array.of(u, u), north: Float64Array.of(v, v),
});

test("synthetic advection wraps both ways and scales longitude with latitude", () => {
  assert.deepEqual(advect(uniform(1, 0), { lon: 179.5, lat: 0 }, dt), { lon: -179.5, lat: 0 });
  assert.deepEqual(advect(uniform(-1, 0), { lon: -179.5, lat: 0 }, dt), { lon: 179.5, lat: 0 });
  const point = advect(uniform(1, 0), { lon: 0, lat: 60 }, dt);
  assert.ok(Math.abs(point.lon - 2) < 1e-10);
  assert.equal(point.lat, 60);
});

test("synthetic particles stop at missing midpoints, endpoints, calm or unsupported latitudes", () => {
  const east = uniform(1, 0);
  east.north[1] = NaN;
  for (const lon of [-.25, -.75, 1]) assert.equal(advect(east, { lon, lat: 0 }, dt), undefined);
  assert.equal(advect(uniform(0, 0), { lon: 10, lat: 0 }, dt), undefined);
  assert.equal(advect(uniform(0, 1), { lon: 10, lat: 75 }, dt), undefined);
});

test("synthetic current vector packing preserves signs, units, domain and missing pairs", () => {
  assert.throws(() => currentField(new Int16Array(1)));
  const input = new Int16Array(316 * 720 * 2).fill(-32768);
  input.set([1750, -200]);
  const ocean = currentField(input);
  assert.equal(ocean.east[0], .175);
  assert.equal(ocean.north[0], -.02);
  assert.equal(ocean.lat.at(-1), 85);
  assert.equal(ocean.lon.at(-1), 180);
  const at = { lon: -179.75, lat: -72.75 };
  assert.ok(advect(ocean, at, 60).lat < at.lat);
  assert.equal(advect(ocean, at, dt), undefined);
  assert.equal(advect(ocean, { lon: 20, lat: 86 }, 60), undefined);
});
