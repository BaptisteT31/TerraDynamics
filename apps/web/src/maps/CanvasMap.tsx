import { useEffect, useMemo, useRef, useState } from "react";
import type { PointerEvent } from "react";
import type { Coastline, MapProps } from "../types";
import { COASTLINE_URL, views } from "./views";

type View = { left: number; top: number; width: number; height: number };
const INITIAL = { zoom: 1, lat: 0, lon: 0 };
const wrapLongitude = (value: number) => ((value + 180) % 360 + 360) % 360 - 180;

export function CanvasMap({ frameUrl, selected, outlines, onReady, onFailure, onSelect,
                            cameraAction, label, region }: MapProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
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
      const zoom = Math.min(7.5, Math.max(1, view.zoom * (cameraAction.kind === "in" ? 1.35 : 1 / 1.35)));
      return zoom <= 1 ? INITIAL : { ...view, zoom };
    });
  }, [cameraAction, region]);

  useEffect(() => {
    const element = canvas.current;
    const context = element?.getContext("2d");
    if (!element || !context || !image) return;
    function draw() {
      if (!element || !context || !image) return;
      const client = element.getBoundingClientRect();
      if (client.width === 0 || client.height === 0) return;
      const ratio = Math.min(2, window.devicePixelRatio || 1);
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
      for (const shift of camera.zoom === 1 ? [0] : [-1, 0, 1]) {
        const x = left + shift * mapWidth;
        context.drawImage(image, x, top, mapWidth, mapHeight);
        if (outlines && coastPath) {
          const scale = mapWidth / 360;
          context.save();
          context.translate(x, top);
          context.scale(scale, scale);
          context.lineJoin = "round";
          context.lineCap = "round";
          context.strokeStyle = "#eff6fc80";
          context.lineWidth = 2.6 / scale;
          context.stroke(coastPath);
          context.strokeStyle = "#122335";
          context.lineWidth = 1.05 / scale;
          context.stroke(coastPath);
          context.restore();
        }
        context.beginPath();
        context.arc(x + pinX, pinY, 5, 0, Math.PI * 2);
        context.fillStyle = "#fcfbef";
        context.fill();
        context.strokeStyle = "#102332";
        context.lineWidth = 2;
        context.stroke();
      }
    }
    const observer = new ResizeObserver(draw);
    observer.observe(element);
    draw();
    return () => observer.disconnect();
  }, [image, camera, selected, outlines, coastPath]);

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

  return <canvas className="flat-canvas" ref={canvas} aria-label={label}
    data-pannable={camera.zoom > 1} data-dragging={dragging}
    onPointerDown={startPointer} onPointerMove={movePointer} onPointerUp={finishPointer}
    onPointerCancel={cancelPointer} onLostPointerCapture={cancelPointer} />;
}
