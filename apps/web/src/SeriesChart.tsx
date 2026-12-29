import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";

const axisWidth = 68;
const rightPadding = 8;

export function SeriesChart({ values, comparison, bounds, seriesColor, active, dates, names, units, format, label, onSelect }: {
  values: (number | null)[];
  bounds?: [number, number][];
  seriesColor?: string;
  comparison?: (number | null)[];
  active: number;
  dates: string[];
  names: string[];
  units: string;
  format: (value: number | null | undefined) => string;
  label: string;
  onSelect: (index: number) => void;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [hover, setHover] = useState<number>();
  const inspected = Math.min(hover ?? active, values.length - 1);
  const readout = (index: number) => [
    dates[index],
    ...names.map((name, series) => {
      const value = (series === 0 ? values : comparison)?.[index];
      return name + " " + format(value) + (value == null ? "" : " " + units);
    }),
  ].join(" · ");

  function pointerIndex(event: PointerEvent<HTMLCanvasElement>) {
    const bounds = event.currentTarget.getBoundingClientRect();
    const fraction = (event.clientX - bounds.left - axisWidth) /
      Math.max(1, bounds.width - axisWidth - rightPadding);
    return Math.round(Math.max(0, Math.min(1, fraction)) * (values.length - 1));
  }

  function handleKey(event: KeyboardEvent<HTMLCanvasElement>) {
    const offsets: Record<string, number> = {
      ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1,
      Home: -values.length, End: values.length,
    };
    const offset = offsets[event.key];
    if (typeof offset !== "number") return;
    event.preventDefault();
    setHover(undefined);
    onSelect(Math.max(0, Math.min(values.length - 1, active + offset)));
  }

  useEffect(() => {
    const canvas = ref.current;
    const context = canvas?.getContext("2d");
    if (!canvas || !context) return;
    const present = [...values, ...(comparison ?? []), ...(bounds?.flat() ?? [])]
      .filter((value): value is number => value !== null);
    function draw() {
      if (!canvas || !context) return;
      const { width, height } = canvas.getBoundingClientRect();
      if (!width || !height) return;
      const ratio = Math.min(2, window.devicePixelRatio || 1);
      canvas.width = width * ratio;
      canvas.height = height * ratio;
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      const x = (n: number) => axisWidth + n * Math.max(1, width - axisWidth - rightPadding) /
        Math.max(1, values.length - 1);
      const low = Math.min(...present);
      const high = Math.max(...present);
      const min = low === high ? low - 0.1 : low;
      const max = low === high ? high + 0.1 : high;
      const y = (value: number) => height - 12 - (value - min) * (height - 24) / (max - min);
      context.font = "11px system-ui";
      context.textAlign = "right";
      context.textBaseline = "middle";
      context.fillStyle = "#a9bacb";
      context.strokeStyle = "#8195b245";
      for (let i = 0; present.length && i <= 2; i++) {
        const tick = min + i * (max - min) / 2;
        const axis = y(tick);
        context.fillText(format(tick), axisWidth - 8, axis, axisWidth - 12);
        context.beginPath();
        context.moveTo(axisWidth, axis);
        context.lineTo(width - rightPadding, axis);
        context.stroke();
      }
      if (bounds) {
        context.beginPath();
        bounds.forEach(([, high], i) => context.lineTo(x(i), y(high)));
        for (let i = bounds.length - 1; i >= 0; i--) context.lineTo(x(i), y(bounds[i][0]));
        context.closePath();
        context.fillStyle = seriesColor ? seriesColor + "32" : "#69d5d24f";
        context.fill();
      }
      context.strokeStyle = "#8195b2a0";
      context.beginPath();
      context.moveTo(x(inspected), 8);
      context.lineTo(x(inspected), height - 8);
      context.stroke();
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
      line(values, seriesColor ?? "#d9d2a0", []);
      function dot(value: number | null | undefined, color: string) {
        if (!context || value == null) return;
        context.fillStyle = color;
        context.beginPath();
        context.arc(x(inspected), y(value), 4, 0, 2 * Math.PI);
        context.fill();
      }
      dot(values[inspected], seriesColor ?? "#f4db9b");
      dot(comparison?.[inspected], "#79d6d1");
    }
    const observer = new ResizeObserver(draw);
    observer.observe(canvas);
    draw();
    return () => observer.disconnect();
  }, [values, comparison, bounds, seriesColor, inspected, format]);
  return <>
    <canvas className="series-chart" ref={ref} role="slider" tabIndex={0} aria-label={label}
      aria-valuemin={1} aria-valuemax={values.length} aria-valuenow={active + 1}
      aria-valuetext={readout(active)}
      onKeyDown={handleKey}
      onPointerMove={event => {
        if (event.pointerType === "mouse") setHover(pointerIndex(event));
      }}
      onPointerLeave={() => setHover(undefined)}
      onClick={() => setHover(undefined)}
      onPointerUp={event => {
        if (event.button === 0) onSelect(pointerIndex(event));
      }} />
    <div className="series-readout">{readout(inspected)}</div>
  </>;
}
