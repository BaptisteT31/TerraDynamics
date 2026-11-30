"""Decode and analyze the first native MIROC6 climate field."""

from dataclasses import dataclass
import json

import cftime
import numpy as np
from numcodecs import get_codec

from .assets import source_prefix


def read_block(cache, metadata, array, filename):
    spec = metadata[f"{array}/.zarray"]
    if spec["zarr_format"] != 2 or spec["filters"]:
        raise ValueError(f"Unsupported source encoding for {array}")
    payload = (cache / filename).read_bytes()
    if spec["compressor"]:
        payload = get_codec(spec["compressor"]).decode(payload)
    return np.frombuffer(payload, dtype=spec["dtype"]).reshape(
        spec["chunks"], order=spec["order"]
    )


@dataclass(frozen=True)
class NativeGrid:
    lat: np.ndarray
    lon: np.ndarray
    lat_bounds: np.ndarray
    lon_bounds: np.ndarray

    def __post_init__(self):
        for centers, bounds, period in [
            (self.lat, self.lat_bounds, 180.0),
            (self.lon, self.lon_bounds, 360.0),
        ]:
            if (bounds.shape != (centers.size, 2)
                    or not np.isfinite(bounds).all()
                    or not np.all(np.diff(centers) > 0)
                    or not np.all((bounds[:, 0] < centers) & (centers < bounds[:, 1]))
                    or not np.allclose(bounds[:-1, 1], bounds[1:, 0], rtol=0, atol=1e-8)
                    or not np.isclose(bounds[-1, 1] - bounds[0, 0], period)):
                raise ValueError("Invalid native grid cell boundaries")
        if not np.allclose(self.lat_bounds[[0, -1], [0, 1]], [-90, 90]):
            raise ValueError("Expected complete pole-to-pole coverage")

    def index(self, latitude, longitude):
        west = self.lon_bounds[0, 0]
        wrapped = ((np.asarray(longitude) - west) % 360.0) + west
        y = np.searchsorted(self.lat_bounds[:, 1], latitude, side="right")
        x = np.searchsorted(self.lon_bounds[:, 1], wrapped, side="right")
        return np.clip(y, 0, self.lat.size - 1), np.clip(x, 0, self.lon.size - 1)

    def global_mean(self, kelvin):
        lat_weight = np.diff(np.sin(np.deg2rad(self.lat_bounds)), axis=1)
        lon_weight = np.diff(np.deg2rad(self.lon_bounds), axis=1).T
        weights = lat_weight * lon_weight
        present = np.isfinite(kelvin)
        total = weights[present].sum()
        if total == 0:
            return None
        return float(np.sum(kelvin[present] * weights[present]) / total - 273.15)


def read_temperature(cache, scenario):
    prefix = source_prefix(scenario)
    metadata = json.loads((cache / f"{prefix}-meta.json").read_text(encoding="utf-8"))["metadata"]
    source = metadata[".zattrs"]
    tas = metadata["tas/.zattrs"]
    if (source.get("source_id"), source.get("experiment_id"),
            source.get("variant_label"), tas.get("units"), tas.get("standard_name")) != (
            "MIROC6", scenario, "r1i1p1f1", "K", "air_temperature"):
        raise ValueError("Unexpected product or units in the pinned source")
    grid = NativeGrid(*(read_block(cache, metadata, axis, f"{prefix}-{axis}.bin")
                        for axis in ("lat", "lon", "lat_bnds", "lon_bnds")))
    time = metadata["time/.zattrs"]
    bounds_meta = metadata["time_bnds/.zattrs"]
    if any(time[key] != bounds_meta[key] for key in ("units", "calendar")):
        raise ValueError("Incompatible time axes")
    timesteps = cftime.num2date(read_block(cache, metadata, "time", f"{prefix}-time.bin"),
                               time["units"], calendar=time["calendar"])
    dated_bounds = cftime.num2date(
        read_block(cache, metadata, "time_bnds", f"{prefix}-time_bnds.bin"),
        time["units"], calendar=time["calendar"],
    )
    selected = [index for index, timestamp in enumerate(timesteps) if timestamp.year == 2100]
    if [timesteps[index].month for index in selected] != list(range(1, 13)):
        raise ValueError("Expected all twelve monthly frames of 2100")
    count = metadata["tas/.zarray"]["chunks"][0]
    block = read_block(cache, metadata, "tas", f"{prefix}-data.bin")
    if any(index // count != 1 for index in selected):
        raise ValueError("Requested months are outside the pinned time chunk")
    kelvin = block[[index % count for index in selected]].astype(np.float32)
    kelvin[kelvin == np.float32(metadata["tas/.zarray"]["fill_value"])] = np.nan

    frames = []
    for index in selected:
        timestamp = timesteps[index]
        start, stop = dated_bounds[index]
        expected_end = (2101, 1, 1) if timestamp.month == 12 else (2100, timestamp.month + 1, 1)
        if ((start.year, start.month, start.day) != (2100, timestamp.month, 1)
                or (stop.year, stop.month, stop.day) != expected_end
                or not start <= timestamp < stop):
            raise ValueError("Unexpected monthly time bounds")
        frames.append({"id": f"2100-{timestamp.month:02}", "start": start.isoformat(),
                       "end": stop.isoformat()})
    return grid, kelvin, frames, source, time["calendar"]
