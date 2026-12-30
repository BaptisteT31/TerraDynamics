import { Cartesian2, Cartesian3, Ellipsoid, Math as Angle, Matrix4, SceneMode } from "cesium";
import type { Viewer } from "cesium";
import type { MapProps } from "../types";
import { drawPin, gridLines, strokeCoast, strokeGrid } from "./ink";
import { drawWind, tangent } from "./wind";
import { animate, drawPressure } from "./flow";

const earth = Ellipsoid.WGS84;
const R = earth.maximumRadius;
const degree = Math.PI / 180;
type Lines = Float64Array[];
type Options = Pick<MapProps, "graticule" | "outlines" | "selected" | "wind" | "spacing" | "particles" | "pressure">;

// Store both Earth-fixed coordinates and Columbus-view plane coordinates once.
export function prepareLines(lines: [number, number][][]): Lines {
  const pos = new Cartesian3();
  return lines.map(line => {
    const points = new Float64Array(line.length * 5);
    line.forEach(([lon, lat], index) => {
      Cartesian3.fromDegrees(lon, lat, 0, earth, pos);
      const i = index * 5;
      points[i] = pos.x; points[i + 1] = pos.y; points[i + 2] = pos.z;
      points[i + 3] = lon * R * degree; points[i + 4] = lat * R * degree;
    });
    return points;
  });
}

const grid = prepareLines(gridLines);

export function renderOverlay(viewer: Viewer, canvas: HTMLCanvasElement, coast: Lines | undefined,
                              { selected, wind, spacing, outlines, graticule, particles, pressure }: Options,
                              trails: HTMLCanvasElement) {
  const ctx = canvas.getContext("2d");
  const width = canvas.clientWidth, height = canvas.clientHeight;
  if (!ctx || !width || !height) return;
  const ratio = Math.min(2, Math.max(1.5, window.devicePixelRatio || 1));
  if (canvas.width !== Math.round(width * ratio) || canvas.height !== Math.round(height * ratio)) {
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
  }
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.clearRect(0, 0, width, height);
  const plane = viewer.scene.mode === SceneMode.COLUMBUS_VIEW;
  const camera = viewer.camera;
  const m = Matrix4.multiply(camera.frustum.projectionMatrix, camera.viewMatrix, new Matrix4());
  const eye = Cartesian3.multiplyComponents(camera.positionWC, earth.oneOverRadiiSquared, new Cartesian3());
  let sx = 0, sy = 0;

  // A surface point is visible when its outward ellipsoid normal faces the camera.
  function project(x: number, y: number, z: number, limb = false) {
    if (!plane && !limb && x * eye.x + y * eye.y + z * eye.z < 1) return false;
    const w = m[3] * x + m[7] * y + m[11] * z + m[15];
    if (w <= 0) return false;
    sx = (1 + (m[0] * x + m[4] * y + m[8] * z + m[12]) / w) * width / 2;
    sy = (1 - (m[1] * x + m[5] * y + m[9] * z + m[13]) / w) * height / 2;
    return true;
  }

  function trace(lines: Lines) {
    const path = new Path2D();
    for (const p of lines) {
      let drawing = false;
      for (let i = 0; i < p.length; i += 5) {
        const visible = plane ? project(0, p[i+3], p[i+4]) : project(p[i], p[i+1], p[i+2]);
        if (!visible) { drawing = false; continue; }
        if (!drawing || (plane && Math.abs(p[i+3] - p[i-2]) > Math.PI * R)) path.moveTo(sx, sy);
        else path.lineTo(sx, sy);
        drawing = true;
      }
    }
    return path;
  }

  // Construct the apparent horizon as a tangent circle in scaled ellipsoid space.
  if (!plane && camera.positionCartographic.height > 100_000) {
    const origin = earth.transformPositionToScaledSpace(camera.positionWC);
    const d = Cartesian3.magnitude(origin);
    const axis = Cartesian3.normalize(origin, new Cartesian3());
    const a = Cartesian3.cross(axis, Cartesian3.mostOrthogonalAxis(axis, new Cartesian3()), new Cartesian3());
    Cartesian3.normalize(a, a);
    const b = Cartesian3.cross(axis, a, new Cartesian3());
    const radius = Math.sqrt(1 - 1 / (d * d));
    const rim = new Path2D();
    let continuous = true;
    for (let i = 0; i <= 256; i++) {
      const t = i * Math.PI / 128, u = radius * Math.cos(t), v = radius * Math.sin(t);
      if (!project((axis.x / d + a.x * u + b.x * v) * earth.radii.x,
                   (axis.y / d + a.y * u + b.y * v) * earth.radii.y,
                   (axis.z / d + a.z * u + b.z * v) * earth.radii.z, true)) {
        continuous = false; break;
      }
      rim.lineTo(sx, sy);
    }
    if (continuous) {
      ctx.save();
      const outside = new Path2D(rim);
      outside.rect(0, 0, width, height);
      ctx.clip(outside, "evenodd");
      ctx.shadowColor = "#409ee8";
      ctx.shadowBlur = 22 * ratio;
      ctx.lineWidth = 9;
      ctx.strokeStyle = "#67cdff35";
      ctx.stroke(rim);
      ctx.shadowBlur = 5 * ratio;
      ctx.lineWidth = 2.8;
      ctx.strokeStyle = "#a0e3ffbf";
      ctx.stroke(rim);
      ctx.restore();
    }
  }

  if (graticule) strokeGrid(ctx, trace(grid));
  if (outlines && coast) strokeCoast(ctx, trace(coast));
  const point = Cartesian3.fromDegrees(selected.lon, selected.lat);
  const showPin = plane ? project(0, selected.lon * R * degree, selected.lat * R * degree)
    : project(point.x, point.y, point.z);
  const pin = showPin ? { x: sx, y: sy } : undefined;
  const screen = new Cartesian2();
  const hit = new Cartesian3();
  const position = new Cartesian3();
  const toScreen = (lon: number, lat: number) => {
    Cartesian3.fromDegrees(lon, lat, 0, earth, position);
    const visible = plane ? project(0, lon * degree * R, lat * degree * R)
      : project(position.x, position.y, position.z);
    return visible ? { x: sx, y: sy } : undefined;
  };
  canvas.dataset.isobars = String(pressure ? drawPressure(ctx, pressure, toScreen, width, height) : 0);
  const locate = (x: number, y: number) => {
    screen.x = x; screen.y = y;
    if (!camera.pickEllipsoid(screen, earth, hit)) return;
    if (!plane) {
      const normal = earth.geodeticSurfaceNormal(hit, new Cartesian3());
      const ray = Cartesian3.subtract(camera.positionWC, hit, new Cartesian3());
      if (Cartesian3.dot(normal, Cartesian3.normalize(ray, ray)) < .33) return;
    }
    const geo = earth.cartesianToCartographic(hit);
    return { lon: Angle.toDegrees(geo.longitude), lat: Angle.toDegrees(geo.latitude) };
  };
  const count = wind ? drawWind(ctx, width, height, wind, spacing, locate, ({ lat, lon }, u, v) => {
    const x = lon * degree, y = lat * degree;
    Cartesian3.fromDegrees(lon, lat, 0, earth, hit);
    // Project the local east/north tangent, including camera rotation and perspective.
    if (plane) project(0, R * x, R * y);
    else project(hit.x, hit.y, hit.z);
    const px = sx, py = sy;
    const step = 100;
    const flow = tangent({ lat, lon }, u, v);
    const visible = plane
      ? project(0, R * x + step * u / Math.cos(y), R * y + step * v)
      : project(hit.x + step * flow.x, hit.y + step * flow.y, hit.z + step * flow.z);
    if (visible) return { x: sx - px, y: sy - py };
  }, pin, selected) : 0;
  canvas.dataset.arrows = String(count);
  if (pin) drawPin(ctx, pin.x, pin.y);
  return animate(trails, particles, spacing, toScreen, locate);
}
