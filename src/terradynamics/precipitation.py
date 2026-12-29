"""Water-equivalent precipitation accumulated over explicit CF time intervals."""
import json

import numpy as np

from .assets import source_prefix
from .climate import (ANNUAL_IDS, FIRST_YEAR, LAST_YEAR, MONTHLY_IDS, frame_metadata,
                      load_months, read_grid, read_month_axis)

SCALE = [(0, "#e4c487"), (250, "#fbefc4"), (500, "#bde6d7"), (1000, "#4eb8bd"),
         (1500, "#2680ad"), (2000, "#3d55a4"), (3000, "#492174"), (4000, "#28123e")]
MONTH_SCALE = [(value / 10, color) for value, color in SCALE]


def accumulate(rate, days):
    """1 kg m-2 is 1 mm water equivalent. Propagate missing months into the annual total."""
    rate = np.asarray(rate)
    days = np.asarray(days, dtype=np.float64)
    if (rate.ndim != 3 or len(rate) % 12 or not len(rate) or days.shape != (len(rate),)
            or not np.all(np.isfinite(days) & (days > 0)) or np.isinf(rate).any()
            or np.any(rate < 0)):
        raise ValueError("Invalid monthly precipitation flux or duration")
    monthly = rate * (days * 86400)[:, None, None]
    annual = monthly.reshape(-1, 12, *rate.shape[1:]).sum(axis=1)
    return annual, monthly


def read_precipitation(cache, scenario, model):
    prefix = source_prefix(scenario, model, "pr")
    meta = json.loads((cache / f"{prefix}-meta.json").read_bytes())["metadata"]
    source, field = meta[".zattrs"], meta["pr/.zattrs"]
    if ((source["source_id"], source["experiment_id"], source["variant_label"],
         source["grid_label"], source["table_id"], source["variable_id"])
            != (model, scenario, "r1i1p1f1", "gn", "Amon", "pr")
            or field["standard_name"] != "precipitation_flux" or field["units"] != "kg m-2 s-1"
            or field["_ARRAY_DIMENSIONS"] != ["time", "lat", "lon"]
            or "time: mean" not in field["cell_methods"]):
        raise ValueError("Unexpected precipitation identity, statistic or units")
    grid = read_grid(cache, meta, prefix)
    indices, bounds, days, calendar = read_month_axis(cache, meta, prefix, FIRST_YEAR, LAST_YEAR)
    annual, monthly = accumulate(load_months(cache, meta, prefix, indices, "pr"), days)
    frames = [frame_metadata(year, "annual", bounds[i * 12, 0], bounds[i * 12 + 11, 1])
              for i, year in enumerate(ANNUAL_IDS)]
    frames.extend(frame_metadata(month, "monthly", start, stop)
                  for month, (start, stop) in zip(MONTHLY_IDS, bounds[-12:], strict=True))
    return grid, np.concatenate((annual, monthly[-12:])), frames, source, calendar
