"""Reproduce the bundled 1850–2025 analysis from the pinned Met Office snapshot."""

import csv
from datetime import date
from pathlib import Path

import netCDF4
import numpy as np

from terradynamics.assets import sha256
from terradynamics.climate import annual_mean
from terradynamics.history import INPUTS, YEARS, DATA


def build(cache):
    for name, source in INPUTS.items():
        if sha256(cache / name) != source["sha256"]:
            raise ValueError(f"{name} differs from the frozen source snapshot")

    with netCDF4.Dataset(cache / "had-grid.nc") as dataset:
        time = dataset["time"]
        field = dataset["tas_mean"]
        if (dataset.version != "HadCRUT.5.2.0.0" or field.units != "K"
                or field.dimensions != ("time", "latitude", "longitude")
                or time.calendar != "standard" or time.units != "days since 1850-01-01 00:00:00"):
            raise ValueError("Unexpected HadCRUT5 source identity or dimensions")
        for axis, limit in (("latitude", 90), ("longitude", 180)):
            edges = np.arange(-limit, limit + 1, 5)
            np.testing.assert_array_equal(dataset[axis][:], edges[:-1] + 2.5)
            np.testing.assert_array_equal(dataset[axis + "_bnds"][:], np.column_stack((edges[:-1], edges[1:])))
        starts = [date(year, month, 1) for year in YEARS for month in range(1, 13)]
        starts.append(date(YEARS[-1] + 1, 1, 1))
        days = np.array([(start - starts[0]).days for start in starts])
        bounds = np.column_stack((days[:-1], days[1:]))
        np.testing.assert_array_equal(dataset["time_bnds"][:len(bounds)], bounds)
        np.testing.assert_array_equal(time[:len(bounds)], bounds.mean(axis=1))
        fields = []
        for index in range(0, len(bounds), 12):
            months = field[index:index + 12].filled(np.nan)
            fields.append(annual_mean(months, np.diff(days[index:index + 13])))

    with (cache / "had-global.csv").open(encoding="utf-8", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows) != ["Time", "Anomaly (deg C)", "Lower confidence limit (2.5%)",
                         "Upper confidence limit (97.5%)"]:
            raise ValueError("Unexpected columns for global analysis")
        summary = np.array([row for row in rows if int(row[0]) <= YEARS[-1]], dtype=float)
    np.testing.assert_array_equal(summary[:, 0], YEARS)
    if not (np.isfinite(summary).all() and (summary[:, 2] <= summary[:, 1]).all()
            and (summary[:, 1] <= summary[:, 3]).all()):
        raise ValueError("Invalid global values or confidence bounds")
    np.savez_compressed(DATA, annual=np.stack(fields), global_series=summary[:, 1:])
    print(DATA.name, DATA.stat().st_size, sha256(DATA))


if __name__ == "__main__":
    build(Path(".scratch"))
