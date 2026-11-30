import { useEffect, useRef, useState } from "react";
import type { MouseEvent } from "react";
import { API } from "../types";
import type { Coastline, MapProps } from "../types";

type View = { left: number; top: number; width: number; height: number };
const INITIAL = { zoom: 1, lat: 0, lon: 0 };

export function CanvasMap({ frameUrl, selected, outlines, onReady, onFailure, onSelect,
                            cameraAction, label }: MapProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const viewport = useRef<View | null>(null);
  const [camera, setCamera] = useState(INITIAL);
  const appliedAction = useRef(0);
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
    fetch(API + "/coastline", { signal: request.signal })
      .then(reply => reply.ok ? reply.json() : Promise.reject())
      .then(setCoastline)
      .catch(() => undefined);
    return () => request.abort();
  }, []);

  useEffect(() => {
    if (cameraAction.id === appliedAction.current) return;
    appliedAction.current = cameraAction.id;
    setCamera(view => {
      if (cameraAction.kind === "home") return INITIAL;
      const zoom = Math.min(7.5, Math.max(1, view.zoom * (cameraAction.kind === "in" ? 1.35 : 1 / 1.35)));
      return zoom <= 1 ? INITIAL : { zoom, lat: selected.lat, lon: selected.lon };
    });
  }, [cameraAction, selected]);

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
      const mapWidth = Math.min(client.width, client.height * 2) * camera.zoom;
      const mapHeight = mapWidth / 2;
      const left = client.width / 2 - (camera.lon + 180) * mapWidth / 360;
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
        if (outlines && coastline) {
          context.beginPath();
          for (const shape of coastline.features) {
            let previous: number | undefined;
            for (const [lon, lat] of shape.geometry.coordinates) {
              const px = x + (lon + 180) * mapWidth / 360;
              const py = top + (90 - lat) * mapHeight / 180;
              if (previous === undefined || Math.abs(previous - lon) > 180) context.moveTo(px, py);
              else context.lineTo(px, py);
              previous = lon;
            }
          }
          context.strokeStyle = "#111b2dbb";
          context.lineWidth = 0.9;
          context.stroke();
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
  }, [image, camera, selected, outlines, coastline]);

  function pick(event: MouseEvent<HTMLCanvasElement>) {
    const view = viewport.current;
    if (!view) return;
    const rect = event.currentTarget.getBoundingClientRect();
    const x = event.clientX - rect.left - view.left;
    const y = event.clientY - rect.top - view.top;
    if (y < 0 || y > view.height || (camera.zoom === 1 && (x < 0 || x > view.width))) return;
    const lon = ((x / view.width * 360 % 360) + 360) % 360 - 180;
    onSelect({ lat: 90 - y / view.height * 180, lon });
  }

  return <canvas className="flat-canvas" ref={canvas} aria-label={label} onClick={pick} />;
}
