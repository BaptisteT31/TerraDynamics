import { useEffect, useRef } from "react";
import {
  Cartesian3, Color, Credit, CreditDisplay, EllipsoidTerrainProvider, ImageryLayer,
  Math as CesiumMath, Matrix4, SceneMode, ScreenSpaceEventHandler, ScreenSpaceEventType,
  SingleTileImageryProvider, Viewer,
} from "cesium";
import { prepareLines, renderOverlay } from "./globeOverlay";
import "cesium/Build/Cesium/Widgets/widgets.css";
import type { Coastline, MapProps } from "../types";
import { COASTLINE_URL, views } from "./views";
import type { Region } from "./views";

function centerView(viewer: Viewer, region: Region, oblique: boolean, point?: MapProps["selected"]) {
  const { lon, lat } = point ?? views[region];
  const canvas = viewer.scene.canvas;
  const aspect = canvas.clientWidth / Math.max(canvas.clientHeight, 1);
  const height = point ? Math.min(viewer.camera.positionCartographic.height, 4_000_000)
    : region === "world" && !oblique
    ? 6_378_137 * (Math.hypot(1, Math.max(aspect, 1 / aspect) * Math.sqrt(3) / .86) - 1)
    : views[region].height;
  if (oblique && viewer.scene.mode !== SceneMode.COLUMBUS_VIEW) viewer.scene.morphToColumbusView(0);
  if (!oblique && viewer.scene.mode !== SceneMode.SCENE3D) viewer.scene.morphTo3D(0);
  const south = lat < 0;
  const shift = CesiumMath.toDegrees(height * Math.tan(CesiumMath.toRadians(22)) /
    viewer.scene.globe.ellipsoid.maximumRadius);
  viewer.camera.setView({
    destination: Cartesian3.fromDegrees(lon, oblique ? lat + (south ? shift : -shift) : lat, height),
    orientation: { heading: oblique && south ? Math.PI : 0,
                   pitch: CesiumMath.toRadians(oblique ? -68 : -90), roll: 0 },
  });
  viewer.scene.requestRender();
}
CreditDisplay.cesiumCredit = new Credit(
  '<a href="https://cesium.com/platform/cesiumjs/" target="_blank" rel="noopener noreferrer">CesiumJS</a>',
  true,
);

export default function CesiumMap(props: MapProps & { oblique: boolean }) {
  const { frameUrl, onSelect, onReady, onFailure, cameraAction, label, region, oblique } = props;
  const overlay = useRef<HTMLCanvasElement>(null);
  const trails = useRef<HTMLCanvasElement>(null);
  const options = useRef(props);
  options.current = props;
  const dirty = useRef(true);
  const root = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<Viewer | null>(null);
  const imageLayer = useRef<ImageryLayer | null>(null);
  const pick = useRef(onSelect);
  pick.current = onSelect;
  const appliedAction = useRef(cameraAction.id);

  useEffect(() => {
    if (!root.current) return;
    let viewer: Viewer;
    try {
      viewer = new Viewer(root.current, {
        terrainProvider: new EllipsoidTerrainProvider(),
        baseLayer: false,
        baseLayerPicker: false,
        sceneModePicker: false,
        selectionIndicator: false,
        animation: false,
        timeline: false,
        navigationHelpButton: false,
        homeButton: false,
        fullscreenButton: false,
        infoBox: false,
        geocoder: false,
        skyAtmosphere: false,
        skyBox: false,
        requestRenderMode: true,
        maximumRenderTimeChange: Infinity,
        msaaSamples: 4,
        contextOptions: { webgl: { alpha: true } },
      });
    } catch {
      onFailure();
      return;
    }
    viewerRef.current = viewer;
    viewer.scene.backgroundColor = Color.TRANSPARENT;
    viewer.resolutionScale = Math.min(1.75, Math.max(1.25, window.devicePixelRatio || 1));
    viewer.scene.screenSpaceCameraController.minimumZoomDistance = 35_000;
    viewer.scene.globe.baseColor = Color.fromCssColorString("#15283e");
    viewer.scene.globe.showGroundAtmosphere = false;
    viewer.scene.globe.depthTestAgainstTerrain = true;
    viewer.scene.postProcessStages.fxaa.enabled = true;
    const previous = new Matrix4();
    let coast: ReturnType<typeof prepareLines> | undefined;
    let size = "";
    let stopTrails: (() => void) | undefined;
    const removeOverlay = viewer.scene.postRender.addEventListener(() => {
      if (!overlay.current || !trails.current) return;
      const key = overlay.current.clientWidth + "/" + overlay.current.clientHeight + "/" + viewer.scene.mode;
      if (!dirty.current && size === key && Matrix4.equals(previous, viewer.camera.viewMatrix)) return;
      size = key;
      Matrix4.clone(viewer.camera.viewMatrix, previous);
      dirty.current = false;
      stopTrails?.();
      stopTrails = renderOverlay(viewer, overlay.current, coast, options.current, trails.current);
    });

    const events = new ScreenSpaceEventHandler(viewer.scene.canvas);
    events.setInputAction(({ position }: { position: Parameters<typeof viewer.camera.pickEllipsoid>[0] }) => {
      const hit = viewer.camera.pickEllipsoid(position);
      if (!hit) return;
      const location = viewer.scene.globe.ellipsoid.cartesianToCartographic(hit);
      if (location) pick.current({
        lat: CesiumMath.toDegrees(location.latitude),
        lon: CesiumMath.toDegrees(location.longitude),
      });
    }, ScreenSpaceEventType.LEFT_CLICK);
    root.current.setAttribute("data-renderer", "cesium");
    const contextLost = (event: Event) => { event.preventDefault(); onFailure(); };
    viewer.scene.canvas.addEventListener("webglcontextlost", contextLost);
    const removeRenderError = viewer.scene.renderError.addEventListener(() => onFailure());

    const request = new AbortController();
    fetch(COASTLINE_URL, { signal: request.signal }).then(response => {
      if (!response.ok) throw new Error("Coastline unavailable");
      return response.json() as Promise<Coastline>;
    }).then(collection => {
      if (viewer.isDestroyed()) return;
      coast = prepareLines(collection.features.map(feature => feature.geometry.coordinates));
      root.current?.setAttribute("data-coastline", "ready");
      dirty.current = true;
      viewer.scene.requestRender();
    }).catch(() => {
      if (!request.signal.aborted) root.current?.setAttribute("data-coastline", "unavailable");
    });
    return () => {
      request.abort();
      events.destroy();
      removeRenderError();
      removeOverlay();
      stopTrails?.();
      viewer.scene.canvas.removeEventListener("webglcontextlost", contextLost);
      viewer.destroy();
      viewerRef.current = null;
      imageLayer.current = null;
    };
  }, [onFailure]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;
    let active = true;
    let stop: (() => void) | undefined;
    SingleTileImageryProvider.fromUrl(frameUrl).then(provider => {
      if (!active || viewer.isDestroyed()) return;
      const layer = viewer.imageryLayers.addImageryProvider(provider, 0);
      if (imageLayer.current) viewer.imageryLayers.remove(imageLayer.current, true);
      imageLayer.current = layer;
      let started = false;
      stop = viewer.scene.postRender.addEventListener(() => {
        const coastReady = !options.current.outlines || root.current?.hasAttribute("data-coastline");
        if (started && coastReady && viewer.scene.globe.tilesLoaded) {
          stop?.();
          if (active) onReady();
        } else {
          started = true;
          viewer.scene.requestRender();
        }
      });
      viewer.scene.requestRender();
    }).catch(() => { if (active) onFailure(); });
    return () => { active = false; stop?.(); };
  }, [frameUrl, onFailure, onReady]);

  useEffect(() => {
    const viewer = viewerRef.current;
    dirty.current = true;
    viewer?.scene.requestRender();
  }, [props.selected, props.outlines, props.wind, props.spacing, props.graticule, oblique,
      props.particles, props.pressure]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (viewer) centerView(viewer, region, oblique);
  }, [region, oblique]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || cameraAction.id === appliedAction.current) return;
    appliedAction.current = cameraAction.id;
    if (cameraAction.kind === "home") centerView(viewer, region, oblique);
    else if (cameraAction.kind === "focus") centerView(viewer, region, oblique, props.selected);
    else {
      const amount = Math.max(10_000, viewer.camera.positionCartographic.height * 0.22);
      if (cameraAction.kind === "in") viewer.camera.zoomIn(amount);
      else viewer.camera.zoomOut(amount);
    }
    viewer.scene.requestRender();
  }, [cameraAction, region, oblique, props.selected]);

  return <><div ref={root} className="cesium-host" aria-label={label}
    data-projection={oblique ? "oblique" : "globe"} />
    <canvas className="flow-trails" ref={trails} aria-hidden="true" />
    <canvas className="globe-overlay" ref={overlay} aria-hidden="true" /></>;
}
