"""Reproduce the fixed marine comparison from the protocol 4 archive."""
import argparse
import json
from pathlib import Path

import netCDF4
import numpy as np

from evaluate_land import DATASETS, DAYS, ROOT, TARGET
from terradynamics.assets import MODELS, download_source, sha256
from terradynamics.climate import load_months, read_block, read_month_axis
from terradynamics.ocean import BOXES, areas, evaluate, overlap_weights, remap_ocean

OUTPUT = ROOT / "apps/web/src/ocean.json"
START = (1961 - 1850) * 12
CREDIT = ("HadSST.4.2.0.0 data were obtained from http://www.metoffice.gov.uk/hadobs/hadsst4 "
          "on 29 December 2026 and are © British Crown Copyright, Met Office 2026, provided under "
          "an Open Government Licence, https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/")


def observed(cache):
    with netCDF4.Dataset(cache / "hadsst.nc") as src:
        v, time = src["tos"], src["time"]
        if (src.version != "HadSST.4.2" or "Open Government Licence" not in src.license
                or v.units != "K" or v.standard_name != "sea_water_temperature_anomaly"
                or v.dimensions != ("time", "latitude", "longitude")
                or time.units != "days since 1850-01-01T00:00:00Z" or time.calendar != "standard"):
            raise ValueError("Unexpected HadSST metadata")
        for axis, key in [("latitude", "lat"), ("longitude", "lon")]:
            np.testing.assert_array_equal(src[axis][:], getattr(TARGET, key))
            np.testing.assert_array_equal(src[axis + "_bnds"][:], getattr(TARGET, key + "_bounds"))
        ends = DAYS.cumsum()
        np.testing.assert_array_equal(src["time_bnds"][:1980], np.stack([ends - DAYS.ravel(), ends], axis=1))
        if not np.all((time[:1980] >= ends - DAYS.ravel()) & (time[:1980] < ends)):
            raise ValueError("HadSST dates outside their monthly bounds")
        return v[START:1980].filled(np.nan).astype(float).reshape(54, 12, -1)


def metadata(cache, model, variable, table, standard, units):
    prefix = f"{model}-{variable}"
    meta = json.loads((cache / f"{prefix}-meta.json").read_bytes())["metadata"]
    a, v = meta[".zattrs"], meta[variable + "/.zattrs"]
    if ((a["source_id"], a["experiment_id"], a["variant_label"], a["grid_label"],
         a["table_id"], a["variable_id"], v["standard_name"], v["units"])
            != (model, "historical", "r1i1p1f1", "gn", table, variable, standard, units)
            or "Creative Commons Attribution ShareAlike 4.0" not in a["license"]):
        raise ValueError(f"{prefix}: invalid identity, units or license")
    return prefix, meta


def simulated(cache, model):
    prefix, meta = metadata(cache, model, "tos", "Omon", "sea_surface_temperature", "degC")
    key, fixed = metadata(cache, model, "areacello", "Ofx", "cell_area", "m2")
    dims = fixed["areacello/.zattrs"]["_ARRAY_DIMENSIONS"]
    if (meta["tos/.zattrs"]["_ARRAY_DIMENSIONS"] != ["time", *dims]
            or "time: mean" not in meta["tos/.zattrs"]["cell_methods"]):
        raise ValueError("Unexpected SST dimensions or statistic")
    axes = {}
    for axis in ("longitude", "latitude", "vertices_longitude", "vertices_latitude"):
        axes[axis] = read_block(cache, meta, axis, f"{prefix}-{axis}.bin")
        np.testing.assert_array_equal(axes[axis], read_block(cache, fixed, axis, f"{key}-{axis}.bin"))
    area = read_block(cache, fixed, "areacello", key + "-data-0.bin").astype(float)
    area[area == fixed["areacello/.zarray"]["fill_value"]] = 0
    if np.any((area < 0) | (area > 1e12)) or not np.isfinite(area).all():
        raise ValueError("Invalid wet area")
    indices, _, days, clock = read_month_axis(cache, meta, prefix, 1850, 2014)
    np.testing.assert_array_equal(days, DAYS.ravel())
    mapping, rejected, blocked = overlap_weights(
        TARGET, axes["longitude"], axes["latitude"], axes["vertices_longitude"],
        axes["vertices_latitude"], area)
    print(model, "rejected native cells", len(rejected), "blocked target cells", len(blocked))
    check = remap_ocean(np.ones((1, *area.shape)), mapping)
    np.testing.assert_allclose(check[0, mapping[3] > 0], 1, atol=1e-8, rtol=0)
    values = load_months(cache, meta, prefix, indices[START:], "tos")
    if values.shape[1:] != area.shape or np.nanmax(np.abs(values)) > 60:
        raise ValueError("Invalid SST field")
    source = {"dataset": DATASETS[model], "calendar": clock, "grid_shape": area.shape,
              "rejected_native": rejected, "blocked_targets": blocked,
              "terms": meta[".zattrs"]["license"], "description": MODELS[model]}
    ratio = mapping[3] / areas(TARGET)
    ratio[blocked] = 0
    return remap_ocean(values, mapping).reshape(54, 12, -1), (ratio >= .95) & (ratio <= 1.05), source


def build(cache, fetch):
    assets = json.loads(Path(__file__).with_name("ocean_inputs.json").read_bytes())
    if fetch:
        cache.mkdir(exist_ok=True, parents=True)
    for name, asset in assets.items():
        path = cache / name
        if fetch and not path.exists():
            download_source(path, asset)
        if path.stat().st_size != asset["bytes"] or sha256(path) != asset["sha256"]:
            raise ValueError(f"{name}: unexpected revision")
    fields, models = {"HadSST4": observed(cache)}, {}
    eligible = np.ones(36 * 72, dtype=bool)
    for model in MODELS:
        fields[model], support, models[model] = simulated(cache, model)
        eligible &= support
    reports = [evaluate(fields, eligible, TARGET, DAYS[111:145], box, strict)
               for strict in (False, True) for box in BOXES]
    for r in reports:
        print(r["region"], r["strict"], len(r["cells"]), len(r["eligible"]),
              round(r["coverage"], 4), round(r["min_monthly"], 4),
              *[round(m["trend"], 5) for m in r["metrics"].values()])
    return {
        "protocol": "docs/OCEAN_PROTOCOL.md", "digest": sha256(ROOT / "docs/OCEAN_PROTOCOL.md"),
        "inputs": assets, "models": models, "derived_license": "https://creativecommons.org/licenses/by-sa/4.0/",
        "reference": {"credit": CREDIT, "calendar": "standard", "id": "HadSST.4.2.0.0 median",
                      "citations": ["Kennedy et al. (2019), https://doi.org/10.1029/2018JD029867",
                                    "Sandford and Rayner (2026), https://doi.org/10.1002/joc.70388"]},
        "scope": "CMIP6 historical r1i1p1f1 gn Omon tos vs in situ SST. 1961-1994. No forecast evaluation.",
        "method": "Longitude and sine-latitude polygon overlap times published wet areas. 95-105% area "
                  "support. Same paired months. 1995-2014 calendar-month anomalies. Area and day weights. "
                  "OLS trends. Paired 5-year circular residual bootstrap, 2000 replicates, seed 1850.",
        "mask": "At least 30/34 and 18/20 per month or complete records if strict. Require five cells, "
                "20% of eligible area and 70% of retained area every month.",
        "units": "degrees C, trend and model-minus-reference difference and interval per decade",
        "cells": "Row-major 36 x 72, 5 degree centres from -87.5 and -177.5. Bounds west/east/south/north.",
        "reports": reports,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / ".scratch")
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = build(args.cache, args.fetch)
    payload = (json.dumps(result, indent=2, allow_nan=False, sort_keys=True) + "\n").encode()
    if args.write:
        OUTPUT.write_bytes(payload)
    elif OUTPUT.read_bytes() != payload:
        raise ValueError("Ocean snapshot differs")
    print("SHA-256", sha256(OUTPUT))
