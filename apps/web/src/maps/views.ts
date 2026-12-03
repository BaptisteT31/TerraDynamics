export const COASTLINE_URL = import.meta.env.BASE_URL + "geography/coastline-50m.geojson";

export const views = {
  world: { lat: 26, lon: -17, height: 19_200_000, zoom: 1 },
  europe: { lat: 48, lon: 12, height: 5_800_000, zoom: 3.8 },
  atlantic: { lat: 28, lon: -38, height: 11_000_000, zoom: 2 },
  pacific: { lat: 12, lon: -165, height: 14_500_000, zoom: 1.65 },
  arctic: { lat: 90, lon: 0, height: 8_000_000, zoom: 3.3 },
  antarctic: { lat: -90, lon: 0, height: 8_000_000, zoom: 3.3 },
} as const;

export type Region = keyof typeof views;
export type MapView = "globe" | "flat" | "oblique";
