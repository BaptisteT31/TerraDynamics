// Cartographic strokes use CSS pixels, independent of data resolution and device scale.
export function strokeCoast(ctx: CanvasRenderingContext2D, path: Path2D, scale = 1) {
  ctx.save();
  ctx.lineJoin = ctx.lineCap = "round";
  ctx.strokeStyle = "rgba(241,251,255,.62)";
  ctx.lineWidth = 2.45 / scale;
  ctx.stroke(path);
  ctx.strokeStyle = "rgba(9,34,52,.95)";
  ctx.lineWidth = 1.1 / scale;
  ctx.stroke(path);
  ctx.restore();
}

export function strokeGrid(ctx: CanvasRenderingContext2D, path: Path2D, scale = 1) {
  ctx.save();
  ctx.setLineDash([3 / scale, 4 / scale]);
  ctx.strokeStyle = "#132c4e85";
  ctx.lineWidth = 1.7 / scale;
  ctx.stroke(path);
  ctx.strokeStyle = "#ecfcffac";
  ctx.lineWidth = .85 / scale;
  ctx.stroke(path);
  ctx.restore();
}

export function drawPin(ctx: CanvasRenderingContext2D, x: number, y: number) {
  ctx.save();
  ctx.beginPath();
  ctx.arc(x, y, 7.5, 0, Math.PI * 2);
  ctx.fillStyle = "#0b293e";
  ctx.shadowColor = "#011328a1";
  ctx.shadowBlur = 6;
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.strokeStyle = "#fff";
  ctx.lineWidth = 1.8;
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(x, y, 3.5, 0, Math.PI * 2);
  ctx.fillStyle = "#7affe4";
  ctx.fill();
  ctx.restore();
}

export const gridLines: [number, number][][] = [
  ...Array.from({ length: 12 }, (_, x) => Array.from({ length: 181 },
    (_, y): [number, number] => [30 * x - 180, y - 90])),
  ...Array.from({ length: 5 }, (_, y) => Array.from({ length: 361 },
    (_, x): [number, number] => [x - 180, 30 * y - 60])),
];
