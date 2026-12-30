import type { Region } from "./maps/views";

export type Location = { lat: number; lon: number };

export type Period = "annual" | "monthly";
export type Variable = "tas" | "wind" | "pr";

export type Frame = {
  id: string;
  period?: Period;
  start: string;
  end: string;
  global_mean_c?: number | null;
  global_mean_mps?: number | null;
  global_mean_mm?: number | null;
  lower_c?: number;
  upper_c?: number;
  area_fraction?: number;
};

export type Product = {
  id: string;
  revision: string;
  scenario: { id: string; label: string };
  model: { id: string; member: string; grid_label: string; nominal_resolution: string; shape: [number, number] };
  variable: { id: Variable; height_m: number | null; units: string; source_units: string; calendar: string };
  spatial_support?: { latitude_bounds: [number, number]; coverage_fraction: number };
  render: { size: [number, number]; palette: [number, string][]; monthly_palette?: [number, string][] };
  frames: Frame[];
  sources: {
    files: Record<string, { sha256: string }>;
    cmip6: { licence: string; version: string; documentation: string; terms: string };
    coastline: { name: string; terms: string };
  };
};

export type Catalog = {
  history?: {
    id: string;
    frames: Frame[];
    palette: [number, string][];
    acknowledgement: string;
    terms: string;
  } | null;
  products: Product[];
  comparisons_by_model?: Record<string, Period[]>;
  comparisons_by_variable?: Partial<Record<Variable, Record<string, Period[]>>>;
  comparison_available?: boolean;
  difference_styles?: Record<Variable, { units: string; palette: [number, string][]; monthly_palette?: [number, string][] }>;
};

export type Series = {
  native_cell: Location | null;
  units: string;
  values: Array<{
    id: string; value: number | null; eastward_mps?: number | null;
    northward_mps?: number | null; from_deg?: number | null; toward_deg?: number | null;
  }>;
};

export type MapProps = {
  frameUrl: string;
  wind?: import("./maps/wind").WindField;
  particles?: import("./maps/wind").WindField;
  pressure?: import("./maps/flow").Isobar[];
  spacing: number;
  graticule: boolean;
  selected: Location;
  outlines: boolean;
  onSelect: (location: Location) => void;
  onReady: () => void;
  onFailure: () => void;
  cameraAction: { id: number; kind: "in" | "out" | "home" | "focus" };
  label: string;
  region: Region;
};

export type Coastline = {
  features: { geometry: { type: "LineString"; coordinates: [number, number][] } }[];
};

export const API = "/api/v1";
export const DEFAULT_LOCATION: Location = { lat: 46.16, lon: -1.22 };
