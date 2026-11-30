import { useEffect, useRef } from "react";

export function SeriesChart({ values, comparison, active, label }: {
  values: (number | null)[]; comparison?: (number | null)[]; active: number; label: string;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current;
    const context = canvas?.getContext("2d");
    if (!canvas || !context) return;
    const present = [...values, ...(comparison ?? [])].filter((value): value is number => value !== null);
    if (!present.length) return;
    function draw() {
      if (!canvas || !context) return;
      const { width, height } = canvas.getBoundingClientRect();
      if (!width || !height) return;
      const ratio = Math.min(2, window.devicePixelRatio || 1);
      canvas.width = width * ratio;
      canvas.height = height * ratio;
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      const min = Math.min(...present);
      const max = Math.max(...present);
      const range = Math.max(0.01, max - min);
      const x = (n: number) => 6 + n * (width - 12) / Math.max(1, values.length - 1);
      const y = (v: number) => height - 10 - (v - min) * (height - 20) / range;
      context.strokeStyle = "#8195b225";
      for (let i = 0; i <= 2; i++) {
        const axis = 8 + i * (height - 16) / 2;
        context.beginPath();
        context.moveTo(6, axis);
        context.lineTo(width - 6, axis);
        context.stroke();
      }
      function line(data: (number | null)[], color: string, dash: number[]) {
        if (!context) return;
        context.strokeStyle = color;
        context.lineWidth = 2;
        context.setLineDash(dash);
        context.beginPath();
        let previous = false;
        data.forEach((value, i) => {
          if (value !== null) {
            if (previous) context.lineTo(x(i), y(value));
            else context.moveTo(x(i), y(value));
          }
          previous = value !== null;
        });
        context.stroke();
        context.setLineDash([]);
      }
      if (comparison) line(comparison, "#79d6d1", [4, 4]);
      line(values, "#d9d2a0", []);
      const value = values[active];
      if (value !== null && value !== undefined) {
        context.fillStyle = "#f4db9b";
        context.beginPath();
        context.arc(x(active), y(value), 4, 0, 2 * Math.PI);
        context.fill();
      }
    }
    const observer = new ResizeObserver(draw);
    observer.observe(canvas);
    draw();
    return () => observer.disconnect();
  }, [values, comparison, active]);
  return <canvas className="series-chart" ref={ref} role="img" aria-label={label} />;
}
