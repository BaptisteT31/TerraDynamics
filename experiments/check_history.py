"""Recheck the shipped field values against source months and the previous atlas."""

import calendar
import csv
import json
from pathlib import Path

import netCDF4
import numpy as np

from terradynamics.assets import product_keys, source_prefix
from terradynamics.climate import read_block
from terradynamics.history import History, YEARS
from terradynamics.product import PilotProduct

cache = Path(".scratch")
root = Path("local-data")
history = History.load()
max_error = 0
with netCDF4.Dataset(cache / "had-grid.nc") as source:
    for i, year in enumerate(YEARS):
        values = source["tas_mean"][12*i:12*i+12].filled(np.nan)
        durations = [calendar.monthrange(year, m)[1] for m in range(1, 13)]
        expected = sum(month * days for month, days in zip(values, durations, strict=True)) / sum(durations)
        np.testing.assert_allclose(history.fields[i], expected, rtol=0, atol=1e-6, equal_nan=True)
        max_error = max(max_error, float(np.nanmax(abs(history.fields[i] - expected))))
print("Historical years, grid values, max absolute error", len(YEARS), history.fields.size, max_error)
with (cache / "had-global.csv").open() as stream:
    rows = list(csv.reader(stream))[1:len(YEARS)+1]
    for row, frame in zip(rows, history.manifest["frames"], strict=True):
        assert row[0] == frame["id"]
        assert list(map(float, row[1:])) == [frame["global_mean_c"], frame["lower_c"], frame["upper_c"]]
for i in [0, 50, 100, -1]:
    print(history.manifest["frames"][i])

for model, scenario, variable in product_keys(variable="tas"):
    current = PilotProduct.active(root, scenario, model)
    prefix = source_prefix(scenario, model)
    meta = json.loads((cache / f"{prefix}-meta.json").read_text())["metadata"]
    dates = meta["time/.zattrs"]
    times = netCDF4.num2date(read_block(cache, meta, "time", f"{prefix}-time.bin"),
                             dates["units"], calendar=dates["calendar"])
    row, col = current.grid.index(46.16, -1.22)
    blocks = [read_block(cache, meta, "tas", f"{prefix}-{suffix}.bin")[:, row, col].copy()
              for suffix in ("data-0", "data")]
    series = np.concatenate(blocks)
    for year in range(2015, 2101):
        months = [(float(series[i]), calendar.monthrange(year, date.month)[1])
                  for i, date in enumerate(times) if date.year == year]
        assert len(months) == 12
        expected = sum(v * d for v, d in months) / sum(d for _, d in months)
        assert abs(float(current.values[year - 2015, row, col]) - expected) < 0.00002
    print(current.manifest["id"], current.manifest["revision"], "86 point values passed")
    for manifest_path in (root / "builds").glob("*/manifest.json"):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest["id"] == f"{model.lower()}-tas-{scenario}-2070-2100":
            prior = PilotProduct.load(manifest_path.parent, scenario, model)
            np.testing.assert_array_equal(prior.values, current.values[-43:])
            print("Earlier product matched", prior.manifest["revision"], prior.values.size)
