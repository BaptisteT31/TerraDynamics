import { useEffect, useRef } from "react";
import {
  Cartesian3, Color, Credit, CreditDisplay, EllipsoidTerrainProvider, GeoJsonDataSource, ImageryLayer,
  Math as CesiumMath, ScreenSpaceEventHandler, ScreenSpaceEventType,
  SingleTileImageryProvider, Viewer,
} from "cesium";
import type { Entity } from "cesium";
import "cesium/Build/Cesium/Widgets/widgets.css";
import { API } from "../types";
import type { MapProps } from "../types";

const HOME = Cartesian3.fromDegrees(-17, 26, 19_200_000);
CreditDisplay.cesiumCredit = new Credit(
  '<a href="https://cesium.com/platform/cesiumjs/" target="_blank" rel="noopener noreferrer">CesiumJS</a>',
  true,
);

export default function CesiumMap({ frameUrl, selected, outlines, onSelect, onReady,
                                    onFailure, cameraAction, label }: MapProps) {
  const root = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<Viewer | null>(null);
  const marker = useRef<Entity | null>(null);
  const coastRef = useRef<GeoJsonDataSource | null>(null);
  const imageLayer = useRef<ImageryLayer | null>(null);
  const pick = useRef(onSelect);
  pick.current = onSelect;
  const shouldShowCoast = useRef(outlines);
  shouldShowCoast.current = outlines;
  const appliedAction = useRef(0);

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
        scene3DOnly: true,
        skyAtmosphere: false,
        skyBox: false,
        requestRenderMode: true,
        maximumRenderTimeChange: Infinity,
        msaaSamples: 1,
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
    viewer.camera.setView({ destination: HOME });
    marker.current = viewer.entities.add({
      position: Cartesian3.fromDegrees(0, 0, 1200),
      point: { color: Color.fromCssColorString("#fff9de"), pixelSize: 9,
               outlineColor: Color.fromCssColorString("#112532"), outlineWidth: 3 },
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

    GeoJsonDataSource.load(API + "/coastline", {
      stroke: Color.fromCssColorString("#192239").withAlpha(0.9),
      strokeWidth: 1.05,
      clampToGround: false,
    }).then(source => {
      if (viewer.isDestroyed()) return;
      source.show = shouldShowCoast.current;
      coastRef.current = source;
      void viewer.dataSources.add(source);
      viewer.scene.requestRender();
    }).catch(() => undefined);
    return () => {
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
      position: Cartesian3.fromDegrees(selected.lon, selected.lat, 1200),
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
    if (!viewer || cameraAction.id === appliedAction.current) return;
    appliedAction.current = cameraAction.id;
    if (cameraAction.kind === "home") viewer.camera.setView({ destination: HOME });
    else {
      const amount = Math.max(10_000, viewer.camera.positionCartographic.height * 0.22);
      if (cameraAction.kind === "in") viewer.camera.zoomIn(amount);
      else viewer.camera.zoomOut(amount);
    }
    viewer.scene.requestRender();
  }, [cameraAction]);

  return <div ref={root} className="cesium-host" aria-label={label} />;
}
