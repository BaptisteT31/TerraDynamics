export type Location = { lat: number; lon: number };

export type Period = "annual" | "monthly";

export type Frame = {
  id: string;
  period?: Period;
  start: string;
  end: string;
  global_mean_c: number | null;
};

export type Product = {
  id: string;
  revision: string;
  scenario: { id: string; label: string };
  model: { id: string; member: string; nominal_resolution: string; shape: [number, number] };
  variable: { id: string; height_m: number; units: string; source_units: string; calendar: string };
  spatial_support?: { latitude_bounds: [number, number]; coverage_fraction: number };
  render: { size: [number, number]; palette: [number, string][] };
  frames: Frame[];
  sources: {
    cmip6: { licence: string; version: string; documentation: string; terms: string };
    coastline: { name: string; terms: string };
  };
};

export type Catalog = {
  products: Product[];
  comparisons_by_model?: Record<string, Period[]>;
  comparison_available?: boolean;
};

export type Series = {
  native_cell: Location | null;
  units: string;
  values: Array<{ id: string; value: number | null }>;
};

export type MapProps = {
  frameUrl: string;
  selected: Location;
  outlines: boolean;
  onSelect: (location: Location) => void;
  onReady: () => void;
  onFailure: () => void;
  cameraAction: { id: number; kind: "in" | "out" | "home" };
  label: string;
};

export type Coastline = {
  features: { geometry: { type: "LineString"; coordinates: [number, number][] } }[];
};

export const API = "/api/v1";
export const DEFAULT_LOCATION: Location = { lat: 46.16, lon: -1.22 };
