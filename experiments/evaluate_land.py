"""Rebuild the historical land evaluation from pinned monthly sources."""
import argparse
import calendar
import json
from pathlib import Path

import numpy as np

from terradynamics.assets import MODELS, SCENARIOS, download_source, sha256, source_assets, source_prefix
from terradynamics.climate import load_months, read_block, read_grid, read_month_axis
from terradynamics.evaluation import (
    REGIONS, check_branch, reference_anomalies, remap, remap_weights, score_region,
)
from terradynamics.history import grid

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "apps/web/src/evaluation.json"
TARGET = grid()
DATASETS = {
    "MIROC6": "Tatebe & Watanabe, MIROC6 historical, ESGF. https://doi.org/10.22033/ESGF/CMIP6.5603",
    "MPI-ESM1-2-LR": "Wieners et al., MPI-ESM1.2-LR historical, ESGF. https://doi.org/10.22033/ESGF/CMIP6.6595",
}
DAYS = np.array([[calendar.monthrange(y, m)[1] for m in range(1, 13)] for y in range(1850, 2015)])
ATTRIBUTION = (
    "CRUTEM.5.2.0.0 data were obtained from http://www.metoffice.gov.uk/hadobs/crutem5 "
    "on 29 December 2026 and are © British Crown Copyright, Met Office 2026, provided under "
    "an Open Government License, http://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
)


def verify_inputs(cache, fetch):
    assets = json.loads(Path(__file__).with_name("evaluation_inputs.json").read_text())
    assets.update({name: asset for name, asset in source_assets(variable="tas").items()
                   if "-data" not in name and name != "ne-coastline.geojson"})
    print(len(assets), "files,", sum(a["bytes"] for a in assets.values()), "bytes")
    if fetch:
        cache.mkdir(parents=True, exist_ok=True)
    for name, asset in assets.items():
        path = cache / name
        if fetch and not path.exists():
            download_source(path, asset)
        if path.stat().st_size != asset["bytes"] or sha256(path) != asset["sha256"]:
            raise ValueError(f"{name}: source revision differs from the protocol")
    return assets


def observations(cache):
    import netCDF4

    with netCDF4.Dataset(cache / "crutem.nc") as src:
        t, v = src["time"], src["tas"]
        if (src.version != "CRUTEM.5.2.0.0" or "Open Government Licence" not in src.licence
                or v.units != "K" or v.standard_name != "air_temperature_anomaly"
                or v.dimensions != ("time", "latitude", "longitude")
                or t.units != "days since 1850-01-01 00:00:00" or t.calendar != "standard"):
            raise ValueError("Unexpected CRUTEM5 release, terms, calendar or variable")
        for axis, key in [("latitude", "lat"), ("longitude", "lon")]:
            np.testing.assert_array_equal(src[axis][:], getattr(TARGET, key))
            np.testing.assert_array_equal(src[axis + "_bnds"][:], getattr(TARGET, key + "_bounds"))
        ends = np.cumsum(DAYS)
        np.testing.assert_array_equal(src["time_bnds"][:1980], np.stack([ends - DAYS.ravel(), ends], axis=1))
        np.testing.assert_array_equal(t[:1980], ends - DAYS.ravel() / 2)
        return src["tas"][:1980].filled(np.nan), src.reference


def metadata(cache, prefix, model, experiment, variable="tas", *, member="r1i1p1f1"):
    meta = json.loads((cache / f"{prefix}-meta.json").read_text(encoding="utf-8"))["metadata"]
    a, v = meta[".zattrs"], meta[variable + "/.zattrs"]
    expected = (("air_temperature", "K", ["time", "lat", "lon"]) if variable == "tas"
                else ("land_area_fraction", "%", ["lat", "lon"]))
    if ((a["source_id"], a["experiment_id"], a["variant_label"], a["grid_label"])
            != (model, experiment, member, "gn")
            or "Creative Commons Attribution ShareAlike 4.0" not in a["license"]
            or (v["standard_name"], v["units"], v["_ARRAY_DIMENSIONS"]) != expected):
        raise ValueError(f"Unexpected identity, license or variable: {prefix}")
    return meta, read_grid(cache, meta, prefix)


def check_grid(left, right):
    # MPI-M fixed and monthly latitude coordinates differ at machine precision.
    for axis in ("lat", "lon", "lat_bounds", "lon_bounds"):
        np.testing.assert_allclose(getattr(left, axis), getattr(right, axis), atol=1e-10, rtol=0)


def historical(cache, model):
    prefix, fx = f"eval-{model}-tas", f"eval-{model}-sftlf"
    meta, native = metadata(cache, prefix, model, "historical")
    mask, fixed = metadata(cache, fx, model, "historical", "sftlf")
    land = read_block(cache, mask, "sftlf", fx + "-data-0.bin")
    check_grid(native, fixed)
    if (not np.all((land >= 0) & (land <= 100))
            or read_block(cache, meta, "height", prefix + "-height.bin").item() != 2
            or meta["height/.zattrs"]["units"] != "m"):
        raise ValueError(f"Unexpected fixed grid, land fraction or height for {model}")
    selected, bounds, duration, clock = read_month_axis(cache, meta, prefix, 1850, 2014)
    np.testing.assert_array_equal(duration, DAYS.ravel())
    branches = {}
    for scenario in SCENARIOS:
        key = source_prefix(scenario, model)
        child, future = metadata(cache, key, model, scenario)
        check_grid(native, future)
        _, intervals, _, child_clock = read_month_axis(cache, child, key, 2015, 2100)
        check_branch(meta[".zattrs"], child[".zattrs"], bounds[-1, 1], intervals[0, 0],
                     child["time_bnds/.zattrs"]["units"])
        branches[scenario] = {"start": intervals[0, 0].isoformat(), "calendar": child_clock,
                              "parent": child[".zattrs"]["parent_experiment_id"]}
    info = {"institution": meta[".zattrs"]["institution_id"], "citation": MODELS[model],
            "dataset": DATASETS[model],
            "calendar": clock, "bounds_calendar": meta["time_bnds/.zattrs"]["calendar"],
            "grid": list(land.shape), "branches": branches,
            "license": meta[".zattrs"]["license"]}
    weights = remap_weights(TARGET, native)
    monthly = load_months(cache, meta, prefix, selected)
    values = np.concatenate([remap(block, weights) for block in np.array_split(monthly, 33)])
    return values, remap(land, remap_weights(TARGET, fixed)), info


def independent_check(raw, reports):
    """Alternative order: explicit climatology sums, annual cells, then cosine weights."""
    worst = 0.0
    for report in reports:
        ids = report["cells"]
        weights = np.cos(np.radians(TARGET.lat[np.array(ids, dtype=int) // 72]))
        first = report["start"] - 1850
        for name, metrics in report["metrics"].items():
            data = raw[name].reshape(165, 12, -1)[:, :, ids]
            normals = sum(data[i] / 20 for i in range(145, 165))
            annual = np.average(data[first:145] - normals, axis=1,
                                weights=np.broadcast_to(DAYS[first:145, :, None], data[first:145].shape))
            check = annual @ weights / weights.sum()
            np.testing.assert_allclose(check, metrics["annual"], atol=1e-8, rtol=0)
            worst = max(worst, float(np.max(np.abs(check - metrics["annual"]))))
    print("Maximum independent annual difference", worst)


def build(cache, fetch):
    inputs = verify_inputs(cache, fetch)
    observed, citation = observations(cache)
    raw = {"CRUTEM5": observed}
    models, masks = {}, []
    for model in MODELS:
        raw[model], land, models[model] = historical(cache, model)
        masks.append(land)
    fields, residuals = {}, {}
    for name, values in raw.items():
        fields[name], residuals[name] = reference_anomalies(values.reshape(165, 12, 36, 72))
    print("Maximum baseline residuals", residuals)
    land = np.minimum(*masks)
    reports = [score_region(fields, land, TARGET, DAYS, region, start, threshold)
               for threshold in (95, 99) for start in (1961, 1901) for region in REGIONS]
    independent_check(raw, reports)
    for r in reports:
        print(r["threshold"], r["start"], r["region"], r["count"], r["eligible"],
              round(r["coverage"], 4), *[round(m["trend"], 4) for m in r["metrics"].values()])
    return {
        "protocol": "https://github.com/BaptisteT31/TerraDynamics/blob/db62c01/docs/HINDCAST_PROTOCOL.md",
        "scope": "Historical 2 m land air temperature, CMIP6 r1i1p1f1 gn vs CRUTEM5. No forecast validation.",
        "method": "Spherical overlap to 5 degrees, common complete cells, monthly anomalies vs "
                  "1995-2014, area and day weighting. Model minus reference. Circular residual "
                  "bootstrap on paired differences, 5 years, 2000 replicates, seed 1850, central 95%.",
        "units": "Degrees C, trends and interval per decade. Coverage fraction of eligible area.",
        "availability": "At least 5 cells and 25% of eligible area. Empty metrics otherwise.",
        "limitations": "Single realizations. Unsynchronized variability. Conditional intervals exclude "
                       "systematic observational, baseline, structural and ensemble uncertainty.",
        "cells": "Zero-based row-major 36 x 72, centers from -87.5 latitude and -177.5 longitude.",
        "bounds": "West, east, south, north in degrees.",
        "reference": {"credit": ATTRIBUTION, "citation": citation, "calendar": "standard"},
        "models": models, "derived_license": "https://creativecommons.org/licenses/by-sa/4.0/",
        "inputs": inputs, "reports": reports,
    }


def rounded(value):
    if isinstance(value, dict):
        return {key: rounded(v) for key, v in value.items()}
    if isinstance(value, list):
        return [rounded(v) for v in value]
    if isinstance(value, float):
        return round(value, 8)
    return value


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / ".scratch")
    parser.add_argument("--fetch", action="store_true", help="Download missing pinned inputs")
    parser.add_argument("--write", action="store_true", help="Replace the snapshot after all checks")
    args = parser.parse_args()
    result = build(args.cache, args.fetch)
    payload = (json.dumps(rounded(result), indent=2, allow_nan=False, sort_keys=True) + "\n").encode()
    if args.write:
        SNAPSHOT.write_bytes(payload)
    elif SNAPSHOT.read_bytes().replace(b"\r\n", b"\n") != payload:
        raise ValueError("Rebuilt snapshot differs")
    print("SHA-256", sha256(SNAPSHOT))
