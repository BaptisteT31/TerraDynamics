"""Historical land air temperature comparisons on common, fixed spatial support."""

import cftime
import numpy as np


REGIONS = {
    "all": (-180, 180, -90, 90),
    "europe": (-10, 40, 35, 70),
    "northAmerica": (-130, -60, 25, 60),
    "eastAsia": (100, 145, 20, 55),
    "australia": (110, 155, -45, -10),
    "southAmerica": (-85, -35, -55, 10),
    "africa": (-20, 55, -35, 35),
}


def check_branch(parent, child, parent_end, child_start, child_bounds_units):
    """Compare decoded CF bounds with the declared parent and original child clocks."""
    for key in ("source_id", "variant_label", "experiment_id"):
        if child["parent_" + key] != parent[key]:
            raise ValueError(f"Branch parent mismatch: {key}")
    for key in ("source_id", "variant_label", "grid_label"):
        if child[key] != parent[key]:
            raise ValueError(f"Branch identity mismatch: {key}")
    clocks = [parent_end, child_start,
              cftime.num2date(child["branch_time_in_parent"], child["parent_time_units"],
                              calendar=parent_end.calendar),
              cftime.num2date(child["branch_time_in_child"], child_bounds_units,
                              calendar=child_start.calendar)]
    if any(t.calendar not in {"standard", "gregorian", "proleptic_gregorian"}
           or t.isoformat() != "2015-01-01T00:00:00" for t in clocks):
        raise ValueError("Incompatible historical branch boundary")


def overlap(target, source):
    left = np.maximum(target[:, :1], source[:, 0])
    right = np.minimum(target[:, 1:], source[:, 1])
    return np.maximum(0, right - left) / (target[:, 1:] - target[:, :1])


def remap_weights(target, source):
    lat = overlap(np.sin(np.deg2rad(target.lat_bounds)), np.sin(np.deg2rad(source.lat_bounds)))
    lon = sum(overlap(target.lon_bounds, source.lon_bounds + shift) for shift in (-360, 0, 360))
    return lat, lon


def remap(values, weights):
    """Treat any missing contributor or partial geometric support as unavailable."""
    lat, lon = weights
    valid = np.isfinite(values)
    coverage = lat @ valid.astype(float) @ lon.T
    result = lat @ np.where(valid, values, 0.0) @ lon.T
    return np.where(np.isclose(coverage, 1, atol=1e-10, rtol=0), result, np.nan)


def reference_anomalies(monthly):
    if monthly.shape[:2] != (165, 12):
        raise ValueError("Expected January 1850 through December 2014")
    baseline = monthly[-20:].mean(axis=0, dtype=np.float64)
    values = monthly - baseline
    residual = float(np.nanmax(np.abs(values[-20:].mean(axis=0))))
    if not np.isfinite(residual) or residual >= 1e-6:
        raise ValueError("Reference climatology did not close")
    return values, residual


def linear_fit(values):
    time = np.arange(len(values)) - (len(values) - 1) / 2
    slope = np.sum(time * values) / (time @ time)
    return slope * 10, values - values.mean() - slope * time


def trend_interval(differences):
    trend, residuals = linear_fit(differences)
    n = len(residuals)
    starts = np.random.default_rng(1850).integers(n, size=(2000, (n + 4) // 5))
    indices = ((starts[:, :, None] + np.arange(5)) % n).reshape(2000, -1)[:, :n]
    time = np.arange(n) - (n - 1) / 2
    sampled = trend + 10 * np.sum(residuals[indices] * time, axis=1) / (time @ time)
    return np.quantile(sampled, [0.025, 0.975]).tolist()


def diagnostics(monthly, days):
    series = np.sum(monthly * days, axis=1) / days.sum(axis=1)
    trend, residuals = linear_fit(series)
    return {
        "annual": series.tolist(), "trend": trend, "mean": series.mean(),
        "variability": residuals.std(ddof=1),
        "seasonal_range": np.ptp(monthly.mean(axis=0)),
    }


def score_region(fields, land, grid, days, region, start, threshold, *,
                 reference="CRUTEM5", required_cells=None):
    west, east, south, north = REGIONS[region]
    box = ((grid.lat[:, None] >= south) & (grid.lat[:, None] < north)
           & (grid.lon >= west) & (grid.lon < east))
    eligible = box & (land >= threshold)
    first = start - 1850
    valid = eligible.copy()
    for values in fields.values():
        valid &= np.isfinite(values[first:]).all(axis=(0, 1))
    if required_cells is not None:
        required = np.zeros_like(eligible)
        required.flat[required_cells] = True
        valid &= required
    areas = (np.diff(np.sin(np.deg2rad(grid.lat_bounds)), axis=1)
             * np.diff(np.deg2rad(grid.lon_bounds), axis=1).T * 6371.0**2)
    total = areas[eligible].sum()
    retained = areas[valid].sum()
    coverage = retained / total if total else 0
    report = {
        "region": region, "bounds": REGIONS[region], "start": start, "end": 1994,
        "threshold": threshold, "eligible": int(eligible.sum()), "count": int(valid.sum()),
        "box_km2": areas[box].sum(), "eligible_km2": total, "retained_km2": retained,
        "coverage": coverage,
        "eligible_cells": np.flatnonzero(eligible).tolist(),
        "cells": np.flatnonzero(valid).tolist(), "metrics": {},
    }
    if required_cells is not None and not np.array_equal(valid, required):
        report["unavailable"] = "incomplete_paired_mask"
        return report
    if valid.sum() < 5 or coverage < 0.25:
        return report
    metrics = report["metrics"]
    for name, values in fields.items():
        monthly = np.average(values[first:-20, :, valid], axis=-1, weights=areas[valid])
        metrics[name] = diagnostics(monthly, days[first:-20])
    observed = np.asarray(metrics[reference]["annual"])
    for name, result in metrics.items():
        if name == reference:
            continue
        delta = np.asarray(result["annual"]) - observed
        result.update(bias=delta.mean(), rmse=np.sqrt(np.mean(delta**2)),
                      trend_difference=linear_fit(delta)[0], interval=trend_interval(delta))
    return report


def cell_trends(fields, report, grid, days):
    """Signed °C/decade trends, in the same order as the published cell IDs."""
    if not report["metrics"]:
        return {}
    first, stop = report["start"] - 1850, report["end"] - 1849
    rows, cols = np.unravel_index(report["cells"], (len(grid.lat), len(grid.lon)))
    area = (np.diff(np.sin(np.radians(grid.lat_bounds)), axis=1)[rows, 0]
            * np.diff(grid.lon_bounds, axis=1)[cols, 0])
    duration = days[first:stop, :, None]
    slopes = {}
    for name, values in fields.items():
        monthly = values[first:stop, :, rows, cols]
        annual = np.sum(monthly * duration, axis=1) / duration.sum(axis=1)
        trends = np.polyfit(np.arange(stop - first), annual, 1)[0] * 10
        np.testing.assert_allclose(np.average(trends, weights=area),
                                   report["metrics"][name]["trend"], rtol=0, atol=1e-8)
        slopes[name] = trends.tolist()
    return slopes
