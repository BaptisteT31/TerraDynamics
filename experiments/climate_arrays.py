"""Measure real CMIP6 block reads and export one aligned wind frame."""

import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter

import cftime
import numpy as np
import xarray as xr

from remote_arrays import metadata, read_chunk

MONTH = (2100, 1)


def field(root, variable):
    meta = metadata(root, variable)
    coordinate = {
        axis: read_chunk(root, meta, axis, f"{variable}-{axis}.bin")
        for axis in ("lat", "lon", "time")
    }
    time_spec = meta["time/.zattrs"]
    dates = cftime.num2date(coordinate.pop("time"), time_spec["units"],
                          calendar=time_spec["calendar"])
    index, = [i for i, dt in enumerate(dates) if (dt.year, dt.month) == MONTH]
    spec = meta[f"{variable}/.zarray"]
    block_size = spec["chunks"][0]
    if index // block_size != 1:
        raise ValueError(f"{variable}: requested date is outside the pinned block")
    data = read_chunk(root, meta, variable, f"{variable}-data.bin")
    attrs = {k: v for k, v in meta[f"{variable}/.zattrs"].items()
             if k not in ("_ARRAY_DIMENSIONS", "coordinates")}
    values = data[index % block_size].copy()
    fill_value = spec["fill_value"]
    if fill_value is not None and np.isfinite(float(fill_value)):
        values[values == float(fill_value)] = np.nan
    return xr.DataArray(values, dims=("lat", "lon"), coords=coordinate,
                        name=variable, attrs=attrs), dates[index], data.nbytes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".scratch"))
    args = parser.parse_args()
    root = args.root
    results = {}
    layers = {}
    for variable in ("tas", "uas", "vas"):
        times = []
        for _ in range(7):
            start = perf_counter()
            layer, date, decoded = field(root, variable)
            times.append((perf_counter() - start) * 1000)
        if not np.isfinite(layer.values).all():
            raise ValueError("This selected global fixture expects complete fields")
        results[variable] = {
            "decoded_block_bytes": decoded,
            "compressed_block_bytes": (root / f"{variable}-data.bin").stat().st_size,
            "first_ms": round(times[0], 3),
            "repeat_median_ms": round(median(times[1:]), 3),
            "units": layer.attrs["units"],
            "grid_shape": list(layer.shape),
            "date": str(date),
        }
        layers[variable] = layer

    frame_path = root / "tas-prepared.npy"
    np.save(frame_path, layers["tas"].values, allow_pickle=False)
    prepared_times = []
    for _ in range(7):
        start = perf_counter()
        values = np.load(frame_path, allow_pickle=False)
        prepared_times.append((perf_counter() - start) * 1000)
    np.testing.assert_array_equal(values, layers["tas"].values)
    results["prepared_tas_frame"] = {
        "file_bytes": frame_path.stat().st_size,
        "repeat_median_ms": round(median(prepared_times[1:]), 3),
    }

    u, v = xr.align(layers["uas"], layers["vas"], join="exact")
    if results["uas"]["date"] != results["vas"]["date"]:
        raise ValueError("Vector component timestamps differ")
    if (u.attrs["standard_name"], v.attrs["standard_name"]) != (
            "eastward_wind", "northward_wind"):
        raise ValueError("Expected earth-relative wind components")
    if u.attrs["units"] != "m s-1" or v.attrs["units"] != "m s-1":
        raise ValueError("Unexpected wind units")
    np.savez(root / "wind.npz", lat=u.lat.values, lon=u.lon.values,
             u=u.values, v=v.values)
    results["wind_speed_mps_max"] = float(np.hypot(u.values, v.values).max())
    (root / "climate-results.json").write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
