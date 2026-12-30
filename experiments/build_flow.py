"""Reproduce the currents, pressure contours and protocol 5 precipitation snapshot."""
import argparse
from hashlib import sha256 as digest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

import netCDF4
import numpy as np
from PIL import Image

from evaluate_land import DATASETS, DAYS, ROOT, TARGET
from terradynamics.assets import SCENARIOS, sha256, verified_sources
from terradynamics.climate import NativeGrid, load_months, read_grid, read_month_axis
from terradynamics.flow import BOXES, average_currents, conservative_rates, pressure_lines, rainfall
from terradynamics.wind import read_wind

PUBLIC = ROOT / "apps/web/public/flow"
INPUTS = json.loads(Path(__file__).with_name("flow_inputs.json").read_bytes())
DRIFTER_DIGEST = "1a4932d31cbcfc7045995d385a17b7e2c9bcd85b0fdceac9022ad1e4ea1e0761"
SHARE = "https://creativecommons.org/licenses/by-sa/4.0/"
PALETTE = [(0, "#102544"), (.05, "#184979"), (.10, "#147e9b"), (.20, "#27caaa"),
           (.40, "#eddb7c"), (.60, "#ff9457"), (1., "#f24876")]


def verify(cache, fetch):
    cache.mkdir(parents=True, exist_ok=True)
    for name, asset in INPUTS.items():
        path = cache / name
        if not path.exists() and fetch:
            with TemporaryDirectory(dir=cache) as tmp:
                download = Path(tmp) / name
                with urlopen(asset["url"], timeout=180) as src, download.open("wb") as out:
                    while chunk := src.read(1048576):
                        if out.tell() + len(chunk) > asset["bytes"]:
                            raise ValueError(f"{name} exceeds budget")
                        out.write(chunk)
                if download.stat().st_size != asset["bytes"] or (
                        name != "drifter.nc" and sha256(download) != asset["sha256"]):
                    raise ValueError(f"Different source revision for {name}")
                download.replace(path)
        # ERDDAP writes a fresh generation timestamp on each delivery. Verify decoded arrays below.
        if path.stat().st_size != asset["bytes"] or (name != "drifter.nc" and sha256(path) != asset["sha256"]):
            raise ValueError(f"Different source revision for {name}")


def atmosphere(cache, model, experiment, field):
    prefix = f"{model}-{experiment}-{field}"
    meta = json.loads((cache / f"{prefix}-meta.json").read_bytes())["metadata"]
    source, var = meta[".zattrs"], meta[field + "/.zattrs"]
    expected = {"pr": ("precipitation_flux", "kg m-2 s-1"), "psl": ("air_pressure_at_mean_sea_level", "Pa")}
    if ((source["source_id"], source["experiment_id"], source["variable_id"], source["table_id"],
         source["variant_label"], source["grid_label"]) != (model, experiment, field, "Amon", "r1i1p1f1", "gn")
            or "Creative Commons Attribution ShareAlike 4.0" not in source["license"]
            or (var["standard_name"], var["units"]) != expected[field]
            or var["_ARRAY_DIMENSIONS"] != ["time", "lat", "lon"] or "time: mean" not in var["cell_methods"]):
        raise ValueError(prefix)
    grid = read_grid(cache, meta, prefix)
    years = (1979, 2014) if field == "pr" else (2100, 2100)
    indices, bounds, days, calendar = read_month_axis(cache, meta, prefix, *years)
    values = load_months(cache, meta, prefix, indices, field)
    info = dict(calendar=calendar, shape=list(values.shape), tracking_id=source["tracking_id"],
                source=source["further_info_url"], license=SHARE)
    return grid, bounds, days, values, info


def write_json(path, value):
    path.write_bytes((json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False) + "\n").encode())


def pressure(cache):
    metadata = {}
    for exp in SCENARIOS:
        grid, bounds, _, values, info = atmosphere(cache, "MIROC6", exp, "psl")
        wind_inputs = verified_sources(cache, exp, "MIROC6", "wind")
        wind_grid, _, frames, _, calendar = read_wind(cache, exp, "MIROC6")
        if not grid.matches(wind_grid) or calendar != info["calendar"]:
            raise ValueError("Incompatible wind grid or calendar")
        for frame, pair, field in zip(frames, bounds, values, strict=True):
            if (frame["start"], frame["end"]) != tuple(t.isoformat() for t in pair):
                raise ValueError("Wind / pressure intervals differ")
            lines = pressure_lines(grid, field)
            write_json(PUBLIC / f"{exp}-{frame['id']}.json",
                       dict(scenario=exp, month=frame["id"], lines=lines))
        metadata[exp] = {**info, "wind_sha256": {k: v["sha256"] for k, v in wind_inputs.items()}}
    return metadata


def currents(cache):
    with netCDF4.Dataset(cache / "drifter.nc") as src:
        if (src.version != "3.10" or "28-Feb-2023" not in src.datadate
                or "creativecommons.org/licenses/by/4.0/" not in src.license):
            raise ValueError("Different drifter version or terms")
        h = digest()
        for key in ["ClimatologicalMonth", "longitude", "latitude", "U", "V"]:
            values = src[key][:].astype(float).filled(np.nan)
            h.update(np.asarray(values, dtype="<f8").tobytes())
        if h.hexdigest() != DRIFTER_DIGEST:
            raise ValueError("Drifter array revision differs")
        np.testing.assert_array_equal(src["ClimatologicalMonth"][:], np.arange(12))
        np.testing.assert_array_equal(src["longitude"][:], np.arange(-179.875, 180, .25))
        latitude = np.arange(-72.875, 85, .25)
        np.testing.assert_array_equal(src["latitude"][:], latitude)
        for key, name in [("U", "Zonal velocity"), ("V", "Meridional velocity")]:
            var = src[key]
            if (var.dimensions != ("ClimatologicalMonth", "longitude", "latitude")
                    or var.long_name != name or var.units != "meters per second"):
                raise ValueError(key)
        limits, colors = zip(*PALETTE, strict=True)
        rgb = np.array([list(bytes.fromhex(c[1:])) for c in colors])
        for i in range(12):
            fields = [src[k][i].filled(np.nan).T for k in ("U", "V")]
            uv = average_currents(*fields, latitude)
            valid = np.isfinite(uv).all(axis=2)
            if np.nanmax(np.abs(uv)) >= 3.2767:
                raise ValueError("Velocity packing overflow")
            packed = np.where(valid[:, :, None], np.rint(uv * 10000), -32768).astype("<i2")
            np.testing.assert_allclose(packed[valid] / 10000, uv[valid], atol=.00005, rtol=0)
            stem = PUBLIC / f"current-{i+1:02}"
            stem.with_suffix(".bin").write_bytes(packed.tobytes())
            speed = np.hypot(*np.moveaxis(packed.astype(float) / 10000, -1, 0))
            image = np.full((360, 720, 3), [14, 26, 41], np.uint8)
            for channel in range(3):
                image[34:350, :, channel][valid] = np.interp(speed[valid], limits, rgb[:, channel])
            Image.fromarray(image[::-1]).save(stem.with_suffix(".png"))
        return dict(version=src.version, date=src.datadate, license=src.license, citation=src.author,
                    array_sha256=h.hexdigest(), palette=PALETTE,
                    method="2x2 area-weighted paired monthly means, no gap filling. 316x720 cells "
                    "from 73S to 85N and 180W eastward, 0.5 degrees. Interleaved east/north signed "
                    "little-endian int16, 0.0001 m/s, -32768 missing. Months 01-12, no scenario.")


def rain(cache):
    days = DAYS[-36:]
    with netCDF4.Dataset(cache / "gpcp.nc") as src:
        p = src["precip"]
        if (src.version != "V2.3" or p.units != "mm/day" or p.dimensions != ("time", "lat", "lon")
                or src["time_bnds"].units.split(" 00")[0] != "days since 1800-01-01"):
            raise ValueError("Unexpected GPCP metadata")
        ends = days.cumsum() + netCDF4.date2num(netCDF4.num2date(0, "days since 1979-01-01"),
                                               src["time_bnds"].units)
        expected = np.stack([ends-days.ravel(), ends], axis=1)
        if expected[253, 1] != 73108 or src["time"].avg_period != "0000-01-00 00:00:00":
            raise ValueError("Unexpected February 2000 metadata")
        expected[253, 1] = 73107  # exact published exception, protocol 5
        np.testing.assert_array_equal(src["time_bnds"][:432], expected)
        np.testing.assert_array_equal(src["time"][:433], np.r_[ends[0]-days[0, 0], ends])
        grid = NativeGrid(*(np.array(src[key][:], dtype=float) for key in ["lat", "lon", "lat_bnds", "lon_bnds"]))
        np.testing.assert_array_equal(grid.lat, np.arange(-88.75, 90, 2.5))
        np.testing.assert_array_equal(grid.lon, np.arange(1.25, 360, 2.5))
        reference, checks = conservative_rates(p[:432].astype(float).filled(np.nan), grid, TARGET)
    fields, sources = {"GPCP": reference}, {"GPCP": dict(checks=checks, calendar="standard", version="2.3",
        citation="Adler et al., https://doi.org/10.7289/V56971M6. Monthly analysis provided by NOAA PSL, "
        "Boulder, Colorado, USA, https://psl.noaa.gov/data/gridded/data.gpcp.html")}
    for model, citation in DATASETS.items():
        grid, _, durations, values, info = atmosphere(cache, model, "historical", "pr")
        np.testing.assert_array_equal(durations, days.ravel())
        fields[model], checks = conservative_rates(values.astype(float) * 86400, grid, TARGET)
        sources[model] = dict(**info, citation=citation, checks=checks)
    reports = [rainfall(fields, TARGET, days, name) for name in BOXES]
    for r in reports:
        print(r["region"], len(r["cells"]), r["eligible"], [round(s["mean"], 2) for s in
              r["periods"][0]["metrics"].values()] if r["periods"] else "unavailable")
    return dict(reports=reports, sources=sources, protocol="docs/RAIN_PROTOCOL.md",
                digest=sha256(ROOT / "docs/RAIN_PROTOCOL.md"), license=SHARE,
                inputs={k: v for k, v in INPUTS.items() if "-pr-" in k or k == "gpcp.nc"},
                methods="Protocol 5. Fixed complete 5 degree sample. Rows south to north starting at "
                "87.5S, 72 columns from 177.5W. Bounds W/E/S/N. Annual, mean, bias and spatial RMSE "
                "in mm/year. Cycle and seasonal RMSE in mm/day. CMIP6 historical r1i1p1f1 gn vs GPCP.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    cache = ROOT / ".scratch"
    verify(cache, args.fetch)
    with TemporaryDirectory() as tmp:
        target = PUBLIC
        PUBLIC = Path(tmp)
        press = pressure(cache)
        marine = currents(cache)
        write_json(PUBLIC / "rain.json", rain(cache))
        write_json(PUBLIC / "manifest.json", dict(
            pressure=press, currents=marine, inputs=INPUTS,
            contours="2100 MIROC6 r1i1p1f1 gn Amon psl. Monthly mean Pa / 100. Cyclic 4 hPa contours.",
            outputs={p.name: sha256(p) for p in sorted(PUBLIC.iterdir()) if p.name != "manifest.json"}))
        if args.write:
            target.mkdir(exist_ok=True, parents=True)
        for path in PUBLIC.iterdir():
            if args.write:
                (target / path.name).write_bytes(path.read_bytes())
            if sha256(path) != sha256(target / path.name):
                raise ValueError(f"Different output for {path.name}")
        print("Manifest", sha256(PUBLIC / "manifest.json"))
