"""Independent Gregorian accumulation check over all prepared precipitation grids."""
from calendar import monthrange
from pathlib import Path
import json

import numpy as np

from terradynamics.assets import product_keys, source_prefix, verified_sources
from terradynamics.climate import read_block
from terradynamics.product import PilotProduct
import cftime


def check(cache, data):
    for model, scenario, variable in product_keys(variable="pr"):
        verified_sources(cache, scenario, model, variable)
        prefix = source_prefix(scenario, model, "pr")
        meta = json.loads((cache / f"{prefix}-meta.json").read_bytes())["metadata"]
        spec, clock = meta["pr/.zarray"], meta["time/.zattrs"]
        dates = cftime.num2date(read_block(cache, meta, "time", prefix + "-time.bin"),
                                clock["units"], calendar=clock["calendar"])
        if clock["calendar"] not in ("gregorian", "standard", "proleptic_gregorian"):
            raise ValueError("This reference calculation requires Gregorian dates")
        product = PilotProduct.active(data, scenario, model, variable)
        annual = np.zeros_like(product.values[:86])
        totals = np.zeros_like(product.values[86:])
        size = spec["chunks"][0]
        for offset in range(0, len(dates), size):
            i = offset // size
            suffix = "data.bin" if i == 1 else f"data-{i}.bin"
            block = read_block(cache, meta, "pr", f"{prefix}-{suffix}")
            for stamp, rate in zip(dates[offset:offset+size], block):
                if not np.all(np.isfinite(rate) & (rate >= 0) & (rate != spec["fill_value"])):
                    raise ValueError("Unexpected missing or invalid rate in pinned reference")
                amount = rate.astype(float) * 86400 * monthrange(stamp.year, stamp.month)[1]
                annual[stamp.year - 2015] += amount
                if stamp.year == 2100:
                    totals[stamp.month - 1] = amount
        expected = np.concatenate((annual, totals))
        np.testing.assert_allclose(product.values, expected, rtol=0, atol=1e-8)
        np.testing.assert_allclose(totals.sum(axis=0), annual[-1], rtol=0, atol=1e-8)
        print(model, scenario, product.values.size, "max error (mm)",
              np.max(np.abs(expected - product.values)), "2100 area mean (mm)",
              product.grid.area_mean(annual[-1]))


if __name__ == "__main__":
    check(Path(".scratch"), Path("local-data"))
