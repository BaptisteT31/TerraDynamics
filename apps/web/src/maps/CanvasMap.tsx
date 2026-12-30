import { useEffect, useMemo, useRef, useState } from "react";
import type { PointerEvent } from "react";
import type { Coastline, MapProps } from "../types";
import { COASTLINE_URL, views } from "./views";
import { drawWind, flatDirection } from "./wind";
import { animate, drawPressure } from "./flow";
import { drawPin, gridLines, strokeCoast, strokeGrid } from "./ink";

type View = { left: number; top: number; width: number; height: number };
const INITIAL = { zoom: 1, lat: 0, lon: 0 };
const wrapLongitude = (value: number) => ((value + 180) % 360 + 360) % 360 - 180;

export function CanvasMap({ frameUrl, selected, outlines, onReady, onFailure, onSelect,
                            cameraAction, label, region, wind, spacing, graticule, particles, pressure }: MapProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const trails = useRef<HTMLCanvasElement>(null);
  const viewport = useRef<View | null>(null);
  const [camera, setCamera] = useState(INITIAL);
  const [dragging, setDragging] = useState(false);
  const gesture = useRef<{ id: number; x: number; y: number; lat: number; lon: number; moved: boolean } | undefined>(undefined);
  const appliedAction = useRef(cameraAction.id);
  const [image, setImage] = useState<HTMLImageElement>();
  const [coastline, setCoastline] = useState<Coastline>();

  useEffect(() => {
    const next = new Image();
    next.onload = () => { setImage(next); onReady(); };
    next.onerror = onFailure;
    next.src = frameUrl;
    return () => { next.onload = null; next.onerror = null; };
  }, [frameUrl, onFailure, onReady]);

  useEffect(() => {
    const request = new AbortController();
    fetch(COASTLINE_URL, { signal: request.signal })
      .then(reply => reply.ok ? reply.json() : Promise.reject())
      .then(setCoastline)
      .catch(() => undefined);
    return () => request.abort();
  }, []);

  const gridPath = useMemo(() => {
    const path = new Path2D();
    for (const line of gridLines) {
      path.moveTo(line[0][0] + 180, 90 - line[0][1]);
      for (const [lon, lat] of line) path.lineTo(lon + 180, 90 - lat);
    }
    return path;
  }, []);

  const coastPath = useMemo(() => {
    if (!coastline) return;
    const path = new Path2D();
    for (const shape of coastline.features) {
      let previous: number | undefined;
      for (const [lon, lat] of shape.geometry.coordinates) {
        const x = lon + 180;
        const y = 90 - lat;
        if (previous === undefined || Math.abs(previous - lon) > 180) path.moveTo(x, y);
        else path.lineTo(x, y);
        previous = lon;
      }
    }
    return path;
  }, [coastline]);

  useEffect(() => {
    setCamera(region === "world" ? INITIAL : views[region]);
  }, [region]);

  useEffect(() => {
    if (cameraAction.id === appliedAction.current) return;
    appliedAction.current = cameraAction.id;
    setCamera(view => {
      if (cameraAction.kind === "home") return region === "world" ? INITIAL : views[region];
      if (cameraAction.kind === "focus") return { ...selected, zoom: Math.max(view.zoom, 4) };
      const zoom = Math.min(7.5, Math.max(1, view.zoom * (cameraAction.kind === "in" ? 1.35 : 1 / 1.35)));
      return zoom <= 1 ? INITIAL : { ...view, zoom };
    });
  }, [cameraAction, region, selected]);

  useEffect(() => {
    const element = canvas.current;
    const context = element?.getContext("2d");
    if (!element || !context || !image) return;
    let stop: (() => void) | undefined;
    function draw() {
      stop?.();
      if (!element || !context || !image) return;
      const client = element.getBoundingClientRect();
      if (client.width === 0 || client.height === 0) return;
      const ratio = Math.min(2, Math.max(1.5, window.devicePixelRatio || 1));
      const width = Math.round(client.width * ratio);
      const height = Math.round(client.height * ratio);
      element.width = width;
      element.height = height;
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      context.fillStyle = "#0a131e";
      context.fillRect(0, 0, client.width, client.height);
      const mapWidth = Math.round(Math.min(client.width, client.height * 2) * camera.zoom * ratio) / ratio;
      const mapHeight = mapWidth / 2;
      const left = Math.round((client.width / 2 - (camera.lon + 180) * mapWidth / 360) * ratio) / ratio;
      const desiredTop = client.height / 2 - (90 - camera.lat) * mapHeight / 180;
      const top = mapHeight <= client.height ? (client.height - mapHeight) / 2
        : Math.max(client.height - mapHeight, Math.min(0, desiredTop));
      viewport.current = { left, top, width: mapWidth, height: mapHeight };
      const pinX = (selected.lon + 180) * mapWidth / 360;
      const pinY = top + (90 - selected.lat) * mapHeight / 180;
      context.imageSmoothingEnabled = false;
      const shifts = camera.zoom === 1 ? [0] : [-1, 0, 1];
      let pin: { x: number; y: number } | undefined;
      for (const shift of shifts) {
        const x = left + shift * mapWidth;
        context.drawImage(image, x, top, mapWidth, mapHeight);
        if (graticule || (outlines && coastPath)) {
          const scale = mapWidth / 360;
          context.save();
          context.translate(x, top);
          context.scale(scale, scale);
          if (graticule) strokeGrid(context, gridPath, scale);
          if (outlines && coastPath) strokeCoast(context, coastPath, scale);
          context.restore();
        }
        if (x + pinX >= 0 && x + pinX <= client.width) pin = { x: x + pinX, y: pinY };
      }
      const locate = (x: number, y: number) => {
        if (y < top || y > top + mapHeight ||
            (camera.zoom === 1 && (x < left || x > left + mapWidth))) return;
        return { lon: wrapLongitude((x - left) * 360 / mapWidth - 180), lat: 90 - (y - top) * 180 / mapHeight };
      };
      const project = (lon: number, lat: number) => ({
        x: client.width / 2 + wrapLongitude(lon - camera.lon) * mapWidth / 360,
        y: top + (90 - lat) * mapHeight / 180,
      });
      element.dataset.isobars = String(pressure ? drawPressure(context, pressure, project, client.width, client.height) : 0);
      if (trails.current) stop = animate(trails.current, particles, spacing, project, locate);
      const count = wind ? drawWind(context, client.width, client.height, wind, spacing, locate, flatDirection, pin, selected) : 0;
      element.dataset.arrows = String(count);
      if (pin) drawPin(context, pin.x, pin.y);
    }
    const observer = new ResizeObserver(draw);
    observer.observe(element);
    draw();
    return () => { observer.disconnect(); stop?.(); };
  }, [image, camera, selected, outlines, coastPath, graticule, gridPath, wind, spacing, pressure, particles]);

  function startPointer(event: PointerEvent<HTMLCanvasElement>) {
    if (!event.isPrimary || event.button !== 0) return;
    gesture.current = {
      id: event.pointerId, x: event.clientX, y: event.clientY,
      lat: camera.lat, lon: camera.lon, moved: false,
    };
    event.currentTarget.setPointerCapture(event.pointerId);
  }

  function movePointer(event: PointerEvent<HTMLCanvasElement>) {
    const active = gesture.current;
    const view = viewport.current;
    if (active?.id !== event.pointerId || !view || camera.zoom === 1) return;
    const dx = event.clientX - active.x;
    const dy = event.clientY - active.y;
    if (!active.moved && Math.hypot(dx, dy) < 5) return;
    active.moved = true;
    setDragging(true);
    const latitudeLimit = Math.max(0, 90 - event.currentTarget.clientHeight * 90 / view.height);
    setCamera(current => ({
      zoom: current.zoom,
      lon: wrapLongitude(active.lon - dx * 360 / view.width),
      lat: Math.max(-latitudeLimit, Math.min(latitudeLimit, active.lat + dy * 180 / view.height)),
    }));
  }

  function cancelPointer(event: PointerEvent<HTMLCanvasElement>) {
    if (gesture.current?.id !== event.pointerId) return;
    gesture.current = undefined;
    setDragging(false);
  }

  function finishPointer(event: PointerEvent<HTMLCanvasElement>) {
    if (gesture.current?.id !== event.pointerId) return;
    const moved = gesture.current.moved;
    cancelPointer(event);
    const view = viewport.current;
    if (!view || moved) return;
    const rect = event.currentTarget.getBoundingClientRect();
    const x = event.clientX - rect.left - view.left;
    const y = event.clientY - rect.top - view.top;
    if (y < 0 || y > view.height || (camera.zoom === 1 && (x < 0 || x > view.width))) return;
    const lon = wrapLongitude(x / view.width * 360 - 180);
    onSelect({ lat: 90 - y / view.height * 180, lon });
  }

  return <><canvas className="flat-canvas" ref={canvas} aria-label={label}
    data-pannable={camera.zoom > 1} data-dragging={dragging}
    onPointerDown={startPointer} onPointerMove={movePointer} onPointerUp={finishPointer}
    onPointerCancel={cancelPointer} onLostPointerCapture={cancelPointer} />
    <canvas className="flow-trails" ref={trails} aria-hidden="true" /></>;
}
