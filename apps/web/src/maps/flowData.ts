import { useEffect, useState } from "react";
import type { Location, Product, Series } from "../types";
import { cell, type WindField } from "./wind";
import { currentField, type Isobar } from "./flow";

export const currentMonths = Array.from({ length: 12 }, (_, i) => ({
  id: "month-" + String(i+1).padStart(2, "0"), period: "monthly" as const,
}));
export const currentPalette: [number, string][] = [[0, "#102544"], [5, "#184979"], [10, "#147e9b"],
  [20, "#27caaa"], [40, "#eddb7c"], [60, "#ff9457"], [100, "#f24876"]];

export function useCurrents(enabled: boolean) {
  const [data, set] = useState<WindField[] | null>();
  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    Promise.all(currentMonths.map(async frame => {
      const res = await fetch("/flow/current-" + frame.id.slice(-2) + ".bin", { signal: controller.signal });
      if (!res.ok) throw new Error("Missing current field");
      return currentField(new Int16Array(await res.arrayBuffer()));
    })).then(all => { if (!controller.signal.aborted) set(all); })
      .catch(() => { if (!controller.signal.aborted) set(null); });
    return () => { controller.abort(); set(undefined); };
  }, [enabled]);
  return data;
}

export function currentSeries(fields: WindField[], at: Location): Series {
  const i = cell(fields[0], at);
  return { units: "cm/s",
    native_cell: i < 0 ? null : { lat: fields[0].lat[Math.floor(i/720)] + .25, lon: fields[0].lon[i%720] + .25 },
    values: fields.map((f, index) => {
      const u = f.east[i], v = f.north[i], speed = Math.hypot(u, v);
      return { id: currentMonths[index].id, value: Number.isFinite(speed) ? speed * 100 : null,
        eastward_mps: Number.isFinite(u) ? u : null, northward_mps: Number.isFinite(v) ? v : null,
        toward_deg: speed ? Math.round(Math.atan2(u, v) * 180 / Math.PI + 360) % 360 : null };
    }),
  };
}

export function usePressure(enabled: boolean, product?: Product, month?: string) {
  const scenario = product?.scenario.id;
  const [result, set] = useState<{ key: string; lines?: Isobar[] }>();
  const key = enabled && scenario && month ? scenario + "-" + month : undefined;
  useEffect(() => {
    if (!key || !product) return;
    const controller = new AbortController();
    async function read() {
      if (!product || !scenario || product.model.id !== "MIROC6" || product.model.member !== "r1i1p1f1"
          || product.variable.calendar !== "gregorian" || product.sources.cmip6.version !== "v20190627"
          || product.model.grid_label !== "gn") throw new Error("Pressure support unavailable");
      const [manifest, res] = await Promise.all(["manifest", key].map(id =>
        fetch("/flow/" + id + ".json", { signal: controller.signal }).then(r => {
          if (!r.ok) throw new Error("Missing flow layer");
          return r.json();
        })));
      const expected = manifest.pressure[scenario].wind_sha256;
      if (res.month !== month || res.scenario !== scenario || !res.lines?.length ||
          Object.keys(expected).some(k => expected[k] !== product.sources.files[k]?.sha256))
        throw new Error("Wind and pressure identity mismatch");
      if (!controller.signal.aborted) set({ key: key!, lines: res.lines });
    }
    read().catch(() => { if (!controller.signal.aborted) set({ key }); });
    return () => controller.abort();
  }, [key, month, product, scenario]);
  return key && result?.key === key ? result : undefined;
}
