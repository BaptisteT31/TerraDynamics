"use strict";

const radians = Math.PI / 180;
const wrap = longitude => ((longitude % 360) + 360) % 360;
const percentile = (values, q) => {
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.ceil(sorted.length * q) - 1];
};

function referenceCanvas(id, text) {
  document.getElementById("provenance").textContent = text;
  const canvas = document.getElementById(id);
  canvas.hidden = false;
  return canvas;
}

function advance(lon, lat, east, north, seconds) {
  // A short Euler step with the local longitude metric. Polar caps are omitted.
  const degreesPerMeter = 1 / (6371008.8 * radians);
  return [wrap(lon + east * seconds * degreesPerMeter / Math.cos(lat * radians)),
    lat + north * seconds * degreesPerMeter];
}

function windDrawer(canvas, renderer, count) {
  if (renderer === "canvas") {
    const ctx = canvas.getContext("2d");
    return {
      start() {
        ctx.fillStyle = "#0c1522";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.beginPath();
        ctx.arc(450, 270, 250, 0, 2 * Math.PI);
        ctx.fillStyle = "#102840";
        ctx.fill();
        ctx.strokeStyle = "#72cce1";
        ctx.beginPath();
      },
      segment(a, b) { ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); },
      finish() { ctx.stroke(); },
      verify() {},
      device: "Canvas 2D"
    };
  }
  const gl = canvas.getContext("webgl2", { antialias: false });
  if (!gl) throw new Error("WebGL2 unavailable");
  const program = linkProgram(gl, `#version 300 es
    layout(location=0) in vec2 point;
    void main() { gl_Position = vec4(point, 0.0, 1.0); }`,
    `#version 300 es
    precision mediump float;
    uniform vec3 rgb;
    out vec4 colour;
    void main() { colour = vec4(rgb, 1.0); }`);
  gl.useProgram(program);
  const colour = gl.getUniformLocation(program, "rgb");
  const disk = [0, 0];
  for (let i = 0; i <= 96; i++) {
    const a = i * Math.PI / 48;
    disk.push(500 * Math.cos(a) / canvas.width, 500 * Math.sin(a) / canvas.height);
  }
  const diskBuffer = gl.createBuffer();
  const segments = new Float32Array(count * 4);
  const lineBuffer = gl.createBuffer();
  let end = 0;
  const bind = buffer => {
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 8, 0);
  };
  gl.enableVertexAttribArray(0);
  bind(diskBuffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(disk), gl.STATIC_DRAW);
  bind(lineBuffer);
  gl.bufferData(gl.ARRAY_BUFFER, segments.byteLength, gl.DYNAMIC_DRAW);
  gl.clearColor(0.047, 0.082, 0.133, 1);
  const debug = gl.getExtension("WEBGL_debug_renderer_info");
  return {
    start() { end = 0; },
    segment(a, b) {
      segments[end++] = 2 * a[0] / canvas.width - 1;
      segments[end++] = 1 - 2 * a[1] / canvas.height;
      segments[end++] = 2 * b[0] / canvas.width - 1;
      segments[end++] = 1 - 2 * b[1] / canvas.height;
    },
    finish() {
      gl.clear(gl.COLOR_BUFFER_BIT);
      bind(diskBuffer);
      gl.uniform3f(colour, 0.06, 0.16, 0.25);
      gl.drawArrays(gl.TRIANGLE_FAN, 0, disk.length / 2);
      bind(lineBuffer);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, segments, 0, end);
      gl.uniform3f(colour, 0.45, 0.80, 0.88);
      gl.drawArrays(gl.LINES, 0, end / 2);
    },
    verify() {
      if (gl.getError() !== gl.NO_ERROR) throw new Error("Wind draw failed");
    },
    device: debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)
  };
}

function windTrial({ lat, lon, u, v, renderer, count = 5000 }) {
  const canvas = referenceCanvas("wind",
    "CMIP6 MIROC6 · SSP2-4.5 · January 2100 mean 10 m wind · particle display");
  const drawer = windDrawer(canvas, renderer, count);
  const n = lon.length;
  if (u.length !== n * lat.length || v.length !== u.length || lon[0] !== 0 ||
      !lat.slice(1).every((value, i) => value > lat[i])) {
    throw new Error("Unexpected native-grid coordinates");
  }
  const stride = 360 / n;
  if (!lon.every((value, i) => Math.abs(value - i * stride) < 1e-10)) {
    throw new Error("Expected regular longitudes");
  }
  const step = advance(359.99, 60, 10, 0, 3600);
  const equator = advance(0, 0, 10, 0, 3600);
  if (step[0] >= 1 || Math.abs(step[0] + 0.01 - 2 * equator[0]) > 1e-8 ||
      step[1] !== 60) throw new Error("Longitude metric or longitudinal seam failed");

  const yIndex = new Uint16Array(1901);
  let row = 0;
  for (let k = 0; k < yIndex.length; k++) {
    const latitude = k / 10 - 95;
    while (row + 2 < lat.length && lat[row + 1] <= latitude) row++;
    yIndex[k] = row;
  }

  function windAt(array, x, y, j) {
    const gx = x / stride;
    const i = Math.floor(gx);
    const i1 = (i + 1) % n;
    const fx = gx - i;
    const fy = (y - lat[j]) / (lat[j + 1] - lat[j]);
    const row0 = j * n;
    const row1 = row0 + n;
    const a = array[row0 + i] * (1 - fx) + array[row0 + i1] * fx;
    const b = array[row1 + i] * (1 - fx) + array[row1 + i1] * fx;
    return a * (1 - fy) + b * fy;
  }

  const project = (x, y) => {
    const lambda = (x - 340) * radians;
    const phi = y * radians;
    const as = 250 * Math.cos(phi);
    return [450 + as * Math.sin(lambda), 270 - 250 * Math.sin(phi),
      Math.cos(lambda) > 0];
  };

  let state = 10391;
  const rand = () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const makeParticle = () => [360 * rand(),
    Math.asin((2 * rand() - 1) * Math.sin(82 * radians)) / radians];
  const particles = Array.from({ length: count }, makeParticle);
  const durations = [];
  const intervals = [];
  let previous;
  let visible = 0;
  const draw = timestamp => {
    const start = performance.now();
    drawer.start();
    visible = 0;
    for (let i = 0; i < particles.length; i++) {
      const [x, y] = particles[i];
      let j = yIndex[Math.floor((y + 95) * 10)];
      if (j + 2 < lat.length && y > lat[j + 1]) j++;
      const next = advance(x, y, windAt(u, x, y, j), windAt(v, x, y, j), 18000);
      particles[i] = Math.abs(next[1]) > 82 || rand() < 0.012 ? makeParticle() : next;
      const a = project(x, y);
      const b = project(...next);
      if (a[2] && b[2]) {
        drawer.segment(a, b);
        visible++;
      }
    }
    drawer.finish();
    if (previous !== undefined) intervals.push(timestamp - previous);
    previous = timestamp;
    durations.push(performance.now() - start);
  };

  return new Promise((resolve, reject) => {
    function frame(timestamp) {
      try {
        draw(timestamp);
        if (durations.length < 190) {
          requestAnimationFrame(frame);
          return;
        }
        drawer.verify();
        resolve({
          renderer, device: drawer.device, particles: count, last_frame_visible_segments: visible,
          measured_frames: 150,
          work_p50_ms: percentile(durations.slice(40), 0.5),
          work_p95_ms: percentile(durations.slice(40), 0.95),
          raf_p50_ms: percentile(intervals.slice(39), 0.5),
          raf_p95_ms: percentile(intervals.slice(39), 0.95)
        });
      } catch (error) { reject(error); }
    }
    requestAnimationFrame(frame);
  });
}

function linkProgram(gl, vertex, fragment) {
  function shader(type, source) {
    const result = gl.createShader(type);
    gl.shaderSource(result, source);
    gl.compileShader(result);
    if (!gl.getShaderParameter(result, gl.COMPILE_STATUS)) {
      throw new Error(gl.getShaderInfoLog(result));
    }
    return result;
  }
  const program = gl.createProgram();
  gl.attachShader(program, shader(gl.VERTEX_SHADER, vertex));
  gl.attachShader(program, shader(gl.FRAGMENT_SHADER, fragment));
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    throw new Error(gl.getProgramInfoLog(program));
  }
  return program;
}

function terrainTrial({ size, dem, mask, level }) {
  const canvas = referenceCanvas("terrain",
    "Synthetic terrain · static connected exposure · illustrative water surface at 3 m");
  const gl = canvas.getContext("webgl2", { antialias: false, preserveDrawingBuffer: true });
  if (!gl) throw new Error("WebGL2 unavailable");
  const t0 = performance.now();
  const program = linkProgram(gl, `#version 300 es
    layout(location=0) in vec3 position;
    layout(location=1) in vec3 colour;
    out vec3 v_colour;
    void main() {
      float across = position.x + 0.42 * position.y;
      float screenY = 0.63 * position.y + 0.95 * position.z;
      float screenDepth = -0.35 * position.y - 0.9 * position.z;
      gl_Position = vec4(across * 0.63, screenY, screenDepth, 1.0);
      v_colour = colour;
    }`, `#version 300 es
    precision mediump float;
    in vec3 v_colour;
    out vec4 colour;
    void main() { colour = vec4(v_colour, 1.0); }`);
  const ground = [];
  const water = [];
  const corners = [[0, 0], [1, 0], [0, 1], [1, 0], [1, 1], [0, 1]];
  function quad(target, x, y, height, colour) {
    for (const [dx, dy] of corners) {
      target.push(2 * (x + dx) / size - 1, 2 * (y + dy) / size - 1,
        height * 0.034, ...colour);
    }
  }
  function wall(x1, y1, x2, y2, bottom, top, colour) {
    const points = [[x1, y1, bottom], [x2, y2, bottom], [x1, y1, top],
      [x2, y2, bottom], [x2, y2, top], [x1, y1, top]];
    for (const [x, y, z] of points) {
      ground.push(2 * x / size - 1, 2 * y / size - 1, z * 0.034, ...colour);
    }
  }

  let wet = 0;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const i = y * size + x;
      const z = dem[i];
      if (z !== null) {
        const c = Math.max(0, Math.min(1, (z + 2) / 12));
        const colour = [0.26 + 0.37 * c, 0.32 + 0.25 * c, 0.21 + 0.08 * c];
        quad(ground, x, y, z, colour);
        const wallColour = colour.map(component => component * 0.71);
        const east = x + 1 < size ? dem[i + 1] : null;
        const north = y + 1 < size ? dem[i + size] : null;
        if (east !== null && east !== z) {
          wall(x + 1, y, x + 1, y + 1, Math.min(east, z), Math.max(east, z), wallColour);
        }
        if (north !== null && north !== z) {
          wall(x, y + 1, x + 1, y + 1, Math.min(north, z), Math.max(north, z), wallColour);
        }
      }
      if (mask[i]) {
        if (z === null || z > level) throw new Error("Invalid water cell");
        // Small presentation-only depth offset for cells exactly at the water height.
        quad(water, x, y, level + 0.01, [0.08, 0.63, 0.86]);
        wet++;
      }
    }
  }
  if (wet === 0 || water.length !== wet * 36) throw new Error("Invalid vertex count");
  const vertices = new Float32Array(ground.length + water.length);
  vertices.set(ground);
  vertices.set(water, ground.length);
  const t1 = performance.now();

  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.useProgram(program);
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, vertices, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
  gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
  gl.clearColor(0.047, 0.082, 0.133, 1);
  gl.enable(gl.DEPTH_TEST);
  gl.finish();
  const t2 = performance.now();
  function draw() {
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.drawArrays(gl.TRIANGLES, 0, vertices.length / 6);
    gl.finish();
    if (gl.getError() !== gl.NO_ERROR) throw new Error("WebGL draw failed");
  }
  const times = [];
  for (let i = 0; i < 35; i++) {
    const start = performance.now();
    draw();
    times.push(performance.now() - start);
  }
  const pixels = new Uint8Array(canvas.width * canvas.height * 4);
  gl.readPixels(0, 0, canvas.width, canvas.height, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
  let waterPixels = 0;
  for (let i = 0; i < pixels.length; i += 4) {
    if (pixels[i] < 30 && pixels[i + 1] > 145 && pixels[i + 2] > 200) waterPixels++;
  }
  if (waterPixels === 0) throw new Error("No rendered water pixels");
  const debug = gl.getExtension("WEBGL_debug_renderer_info");
  return {
    source: "synthetic 128 × 128 raster",
    wet_cells: wet, water_triangles: water.length / 18, water_pixels: waterPixels,
    mesh_and_shader_ms: t1 - t0, upload_sync_ms: t2 - t1,
    draw_sync_p50_ms: percentile(times.slice(5), 0.5),
    draw_sync_p95_ms: percentile(times.slice(5), 0.95),
    renderer: debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)
  };
}

window.windTrial = windTrial;
window.terrainTrial = terrainTrial;
