"""Decode and analyze native CMIP6 air temperature fields."""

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
        for centers, bounds in [
            (self.lat, self.lat_bounds),
            (self.lon, self.lon_bounds),
        ]:
            if (bounds.shape != (centers.size, 2)
                    or not np.isfinite(bounds).all()
                    or not np.all(np.diff(centers) > 0)
                    or not np.all((bounds[:, 0] < centers) & (centers < bounds[:, 1]))
                    or not np.allclose(bounds[:-1, 1], bounds[1:, 0], rtol=0, atol=1e-8)):
                raise ValueError("Invalid native grid cell boundaries")
        if self.lat_bounds[0, 0] < -90 or self.lat_bounds[-1, 1] > 90:
            raise ValueError("Latitude bounds are outside the poles")
        if not np.isclose(self.lon_bounds[-1, 1] - self.lon_bounds[0, 0], 360.0):
            raise ValueError("Expected a complete longitude axis")

    def contains_latitude(self, latitude):
        return (latitude >= self.lat_bounds[0, 0]) & (latitude <= self.lat_bounds[-1, 1])

    def index(self, latitude, longitude):
        west = self.lon_bounds[0, 0]
        wrapped = ((np.asarray(longitude) - west) % 360.0) + west
        y = np.searchsorted(self.lat_bounds[:, 1], latitude, side="right")
        x = np.searchsorted(self.lon_bounds[:, 1], wrapped, side="right")
        return np.clip(y, 0, self.lat.size - 1), np.clip(x, 0, self.lon.size - 1)

    def area_mean(self, values):
        lat_weight = np.diff(np.sin(np.deg2rad(self.lat_bounds)), axis=1)
        lon_weight = np.diff(np.deg2rad(self.lon_bounds), axis=1).T
        weights = lat_weight * lon_weight
        present = np.isfinite(values)
        total = weights[present].sum()
        if total == 0:
            return None
        return float(np.sum(values[present] * weights[present]) / total)

    def global_mean(self, kelvin):
        average = self.area_mean(kelvin)
        return None if average is None else average - 273.15

    def matches(self, other):
        return all(np.array_equal(getattr(self, axis), getattr(other, axis))
                   for axis in ("lat", "lon", "lat_bounds", "lon_bounds"))


FIRST_YEAR, LAST_YEAR = 2015, 2100
ANNUAL_IDS = tuple(str(year) for year in range(FIRST_YEAR, LAST_YEAR + 1))
MONTHLY_IDS = tuple(f"{LAST_YEAR}-{month:02}" for month in range(1, 13))


def annual_mean(kelvin, duration_days):
    """Combine the twelve monthly means on complete native cells."""
    return np.average(kelvin, axis=0, weights=duration_days).astype(np.float32)


def frame_metadata(frame_id, period, start, stop):
    return {"id": frame_id, "period": period, "start": start.isoformat(), "end": stop.isoformat()}


def load_months(cache, metadata, prefix, selected, variable="tas"):
    spec = metadata[f"{variable}/.zarray"]
    chunk_time, *spatial_chunks = spec["chunks"]
    if spatial_chunks != spec["shape"][1:]:
        raise ValueError("This atlas requires full spatial slices in each source chunk")

    chunks = selected // chunk_time
    output = np.empty((len(selected), *spatial_chunks), dtype=np.float32)
    for chunk in np.unique(chunks):
        filename = f"{prefix}-data.bin" if chunk == 1 else f"{prefix}-data-{chunk}.bin"
        block = read_block(cache, metadata, variable, filename)
        positions = np.flatnonzero(chunks == chunk)
        output[positions] = block[selected[positions] % chunk_time]
        del block
    output[output == np.float32(spec["fill_value"])] = np.nan
    return output


def read_grid(cache, metadata, prefix):
    return NativeGrid(*(read_block(cache, metadata, axis, f"{prefix}-{axis}.bin")
                        for axis in ("lat", "lon", "lat_bnds", "lon_bnds")))


def read_month_axis(cache, metadata, prefix, first_year, last_year):
    time = metadata["time/.zattrs"]
    bounds_meta = metadata["time_bnds/.zattrs"]
    bounds_calendar = bounds_meta.get("calendar", time["calendar"])
    if bounds_calendar != time["calendar"]:
        # MIROC6 historical coordinates and bounds use two Gregorian conventions.
        if first_year < 1583 or {bounds_calendar, time["calendar"]} != {"gregorian", "proleptic_gregorian"}:
            raise ValueError("Incompatible time axis calendars")
    timesteps = cftime.num2date(read_block(cache, metadata, "time", f"{prefix}-time.bin"),
                               time["units"], calendar=time["calendar"])
    dated_bounds = cftime.num2date(
        read_block(cache, metadata, "time_bnds", f"{prefix}-time_bnds.bin"),
        bounds_meta.get("units", time["units"]), calendar=bounds_calendar,
    )
    if bounds_calendar != time["calendar"]:
        dated_bounds = np.array([date.change_calendar(time["calendar"])
                                 for date in dated_bounds.flat]).reshape(dated_bounds.shape)
    selected = np.array(sorted(
        (i for i, t in enumerate(timesteps) if first_year <= t.year <= last_year),
        key=lambda index: timesteps[index],
    ), dtype=np.intp)
    expected_months = [(year, month) for year in range(first_year, last_year + 1)
                       for month in range(1, 13)]
    if [(timesteps[i].year, timesteps[i].month) for i in selected] != expected_months:
        raise ValueError(f"Expected a complete monthly axis between {first_year} and {last_year}")

    boundaries = dated_bounds[selected]
    durations = []
    for position, (year, month) in enumerate(expected_months):
        start, stop = boundaries[position]
        end_date = (year + 1, 1, 1) if month == 12 else (year, month + 1, 1)
        if ((start.year, start.month, start.day) != (year, month, 1)
                or (stop.year, stop.month, stop.day) != end_date
                or not start <= timesteps[selected[position]] < stop
                or (position > 0 and start != boundaries[position - 1, 1])):
            raise ValueError("Unexpected monthly time bounds")
        hours = (stop - start).total_seconds() / 3600
        if hours <= 0 or hours % 24:
            raise ValueError("Expected nonzero whole-day monthly intervals")
        durations.append(hours / 24)

    return selected, boundaries, durations, time["calendar"]


def read_temperature(cache, scenario, model):
    prefix = source_prefix(scenario, model)
    metadata = json.loads((cache / f"{prefix}-meta.json").read_text(encoding="utf-8"))["metadata"]
    source = metadata[".zattrs"]
    tas = metadata["tas/.zattrs"]
    if (source.get("source_id"), source.get("experiment_id"),
            source.get("variant_label"), tas.get("units"), tas.get("standard_name")) != (
            model, scenario, "r1i1p1f1", "K", "air_temperature"):
        raise ValueError("Unexpected product or units in the pinned source")
    if tas.get("_ARRAY_DIMENSIONS") != ["time", "lat", "lon"]:
        raise ValueError("Unexpected dimension order in the pinned source")
    grid = read_grid(cache, metadata, prefix)
    selected, boundaries, durations, calendar = read_month_axis(
        cache, metadata, prefix, FIRST_YEAR, LAST_YEAR)

    monthly = load_months(cache, metadata, prefix, selected)
    annual = []
    frames = []
    for position, frame_id in enumerate(ANNUAL_IDS):
        offset = position * 12
        stop = offset + 12
        annual.append(annual_mean(monthly[offset:stop], durations[offset:stop]))
        frames.append(frame_metadata(frame_id, "annual", boundaries[offset, 0],
                                     boundaries[stop - 1, 1]))
    for frame_id, (start, stop) in zip(MONTHLY_IDS, boundaries[-12:], strict=True):
        frames.append(frame_metadata(frame_id, "monthly", start, stop))
    kelvin = np.concatenate((np.stack(annual), monthly[-12:]))
    return grid, kelvin, frames, source, calendar
