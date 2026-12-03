import { useEffect, useRef } from "react";
import {
  ArcType, Cartesian3, Color, ConstantProperty, Credit, CreditDisplay, EllipsoidTerrainProvider, GeoJsonDataSource, ImageryLayer,
  Math as CesiumMath, PolylineOutlineMaterialProperty, SceneMode, ScreenSpaceEventHandler, ScreenSpaceEventType,
  SingleTileImageryProvider, Viewer,
} from "cesium";
import type { Entity } from "cesium";
import "cesium/Build/Cesium/Widgets/widgets.css";
import type { Coastline, MapProps } from "../types";
import { COASTLINE_URL, views } from "./views";
import type { Region } from "./views";

function centerView(viewer: Viewer, region: Region, oblique: boolean) {
  const { lon, lat, height } = views[region];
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

export default function CesiumMap({ frameUrl, selected, outlines, onSelect, onReady,
                                    onFailure, cameraAction, label, region, oblique }: MapProps & {
  oblique: boolean;
}) {
  const root = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<Viewer | null>(null);
  const marker = useRef<Entity | null>(null);
  const coastRef = useRef<GeoJsonDataSource | null>(null);
  const imageLayer = useRef<ImageryLayer | null>(null);
  const pick = useRef(onSelect);
  pick.current = onSelect;
  const shouldShowCoast = useRef(outlines);
  shouldShowCoast.current = outlines;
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
      });
    } catch {
      onFailure();
      return;
    }
    viewerRef.current = viewer;
    viewer.scene.backgroundColor = Color.fromCssColorString("#0a131e");
    viewer.scene.globe.baseColor = Color.fromCssColorString("#15283e");
    viewer.scene.globe.showGroundAtmosphere = false;
    viewer.scene.globe.depthTestAgainstTerrain = true;
    viewer.scene.postProcessStages.fxaa.enabled = true;
    marker.current = viewer.entities.add({});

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
    }).then(collection => GeoJsonDataSource.load({
      ...collection,
      features: collection.features.map(shape => ({
        ...shape, geometry: {
          ...shape.geometry,
          coordinates: shape.geometry.coordinates.map(([lon, lat]) => [lon, lat, 2_500]),
        },
      })),
    }, { strokeWidth: 2.8 })).then(source => {
      if (viewer.isDestroyed()) return;
      const material = new PolylineOutlineMaterialProperty({
        color: Color.fromCssColorString("#122335"),
        outlineColor: Color.fromCssColorString("#eff6fc").withAlpha(0.62),
        outlineWidth: 0.75,
      });
      for (const entity of source.entities.values) {
        if (entity.polyline) {
          entity.polyline.material = material;
          entity.polyline.arcType = new ConstantProperty(ArcType.GEODESIC);
        }
      }
      source.show = shouldShowCoast.current;
      coastRef.current = source;
      return viewer.dataSources.add(source).then(() => {
        if (!viewer.isDestroyed()) {
          viewer.scene.requestRender();
          root.current?.setAttribute("data-coastline", "ready");
        }
      });
    }).catch(() => undefined);
    return () => {
      request.abort();
      events.destroy();
      removeRenderError();
      viewer.scene.canvas.removeEventListener("webglcontextlost", contextLost);
      viewer.destroy();
      viewerRef.current = null;
      marker.current = null;
      coastRef.current = null;
      imageLayer.current = null;
    };
  }, [onFailure]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;
    let active = true;
    SingleTileImageryProvider.fromUrl(frameUrl).then(provider => {
      if (!active || viewer.isDestroyed()) return;
      const layer = viewer.imageryLayers.addImageryProvider(provider, 0);
      if (imageLayer.current) viewer.imageryLayers.remove(imageLayer.current, true);
      imageLayer.current = layer;
      viewer.scene.requestRender();
      onReady();
    }).catch(() => { if (active) onFailure(); });
    return () => { active = false; };
  }, [frameUrl, onFailure, onReady]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !marker.current) return;
    viewer.entities.remove(marker.current);
    marker.current = viewer.entities.add({
      position: Cartesian3.fromDegrees(selected.lon, selected.lat, 8_000),
      point: { color: Color.fromCssColorString("#fff9de"), pixelSize: 9,
               outlineColor: Color.fromCssColorString("#112532"), outlineWidth: 3 },
    });
    viewer.scene.requestRender();
  }, [selected]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (coastRef.current && viewer) {
      coastRef.current.show = outlines;
      viewer.scene.requestRender();
    }
  }, [outlines]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (viewer) centerView(viewer, region, oblique);
  }, [region, oblique]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || cameraAction.id === appliedAction.current) return;
    appliedAction.current = cameraAction.id;
    if (cameraAction.kind === "home") centerView(viewer, region, oblique);
    else {
      const amount = Math.max(10_000, viewer.camera.positionCartographic.height * 0.22);
      if (cameraAction.kind === "in") viewer.camera.zoomIn(amount);
      else viewer.camera.zoomOut(amount);
    }
    viewer.scene.requestRender();
  }, [cameraAction, region, oblique]);

  return <div ref={root} className="cesium-host" aria-label={label}
    data-projection={oblique ? "oblique" : "globe"} />;
}
