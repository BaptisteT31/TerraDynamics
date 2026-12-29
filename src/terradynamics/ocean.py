"""Protocol 4. Marine overlap weights, matched sampling and regional evaluation."""
import numpy as np

from .evaluation import diagnostics, trend_interval

BOXES = {
    "belt": (-180, 180, -50, 50),
    "northAtlantic": (-65, -10, 15, 50),
    "southAtlantic": (-35, 10, -40, -10),
    "northPacific": (145, -135, 15, 50),
    "equatorialPacific": (-170, -120, -5, 5),
    "indian": (55, 95, -30, 5),
}


def areas(grid):
    return (np.diff(np.sin(np.radians(grid.lat_bounds)), axis=1)
            * np.diff(np.radians(grid.lon_bounds), axis=1).T * 6371000.0**2).ravel()


def overlap_weights(grid, longitude, latitude, lon_bounds, lat_bounds, area):
    """Split supplied native wet area by equal-area planar intersections."""
    import shapely as geo

    lon = np.asarray(longitude, dtype=float).reshape(-1, 1)
    x = lon + (np.asarray(lon_bounds, dtype=float).reshape(-1, 4) - lon + 180) % 360 - 180
    x -= 360 * np.floor((lon + 180) / 360)
    lat = np.asarray(lat_bounds, dtype=float).reshape(-1, 4)
    wet = np.flatnonzero((area.ravel() > 0) & np.isfinite(area.ravel())
                         & (lat.min(axis=1) < 50) & (lat.max(axis=1) > -50))
    coords = np.stack([x[wet], np.sin(np.radians(lat[wet]))], axis=-1)
    poly = geo.polygons(coords)
    cx = (lon[wet, 0] + 180) % 360 - 180
    cy = np.sin(np.radians(latitude.ravel()[wet].astype(float)))
    ratio = geo.area(poly) * (np.pi / 180) * 6371000.0**2 / area.ravel()[wet]
    keep = (geo.is_valid(poly) & (np.abs(ratio - 1) <= .1)
            & geo.covers(poly, geo.points(cx, cy)))
    minimum = np.minimum(coords.min(axis=1), np.stack([cx, cy], axis=1))
    maximum = np.maximum(coords.max(axis=1), np.stack([cx, cy], axis=1))
    bad = geo.STRtree(geo.box(*minimum[~keep].T, *maximum[~keep].T))
    rejected = wet[~keep].tolist()
    blocked = set()
    poly, wet = poly[keep], wet[keep]
    targets = np.flatnonzero(np.repeat(np.abs(grid.lat) < 50, grid.lon.size))
    y, z = np.unravel_index(targets, (grid.lat.size, grid.lon.size))
    south, north = np.sin(np.radians(grid.lat_bounds[y])).T
    west, east = grid.lon_bounds[z].T
    tree = geo.STRtree(poly)
    parts = []
    for shift in (-360, 0, 360):
        rectangles = geo.box(west + shift, south, east + shift, north)
        blocked.update(targets[bad.query(rectangles)[0]].tolist())
        dst, src = tree.query(rectangles)
        intersection = geo.area(geo.intersection(poly[src], rectangles[dst]))
        weight = area.ravel()[wet[src]] * intersection / geo.area(poly[src])
        valid = weight > 0
        parts.append((targets[dst[valid]], wet[src[valid]], weight[valid]))
    dest, source, weights = [np.concatenate(a) for a in zip(*parts, strict=True)]
    support = np.bincount(dest, weights, minlength=grid.lat.size * grid.lon.size)
    return (dest, source, weights, support), rejected, sorted(blocked)


def remap_ocean(months, mapping):
    dest, src, weights, support = mapping
    out = np.full((len(months), len(support)), np.nan)
    for row, values in zip(out, months, strict=True):
        contributors = values.ravel()[src]
        # One missing contributor makes its target unavailable.
        sums = np.bincount(dest, weights * contributors, minlength=len(support))
        np.divide(sums, support, out=row, where=support > 0)
    return out


def evaluate(fields, eligible, grid, days, region, strict):
    west, east, south, north = BOXES[region]
    lon, lat = np.meshgrid(grid.lon, grid.lat)
    x = ((lon >= west) & (lon < east)) if west < east else ((lon >= west) | (lon < east))
    base = eligible & (x & (lat >= south) & (lat < north)).ravel()
    area = areas(grid)
    common = np.logical_and.reduce([np.isfinite(v) for v in fields.values()])
    if common.shape != (54, 12, len(area)) or days.shape != (34, 12):
        raise ValueError("Expected 1961–2014 with 34 test years")
    mask = base & (common[:34].sum(0) >= (34 if strict else 30)).all(0)
    mask &= (common[34:].sum(0) >= (20 if strict else 18)).all(0)
    total, retained = area[base].sum(), area[mask].sum()
    coverage = retained / total if total else 0
    weight = common[:, :, mask] * area[mask]
    monthly_area = weight.sum(axis=-1)
    minimum = monthly_area.min() / retained if retained else 0
    result = {
        "region": region, "bounds": BOXES[region], "strict": strict,
        "eligible": np.flatnonzero(base).tolist(), "cells": np.flatnonzero(mask).tolist(),
        "coverage": coverage, "min_monthly": minimum, "area_km2": retained / 1e6,
        "eligible_km2": total / 1e6, "metrics": {},
    }
    if mask.sum() < 5 or coverage < .20 or minimum < .70:
        return result
    for name, values in fields.items():
        subset = np.where(common[:, :, mask], values[:, :, mask], np.nan)
        anomalies = subset - np.nanmean(subset[34:], axis=0, dtype=np.float64)
        residual = np.max(np.abs(np.nanmean(anomalies[34:], axis=0)))
        if not np.isfinite(residual) or residual >= 1e-6:
            raise ValueError("Marine climatology failed closure")
        monthly = np.nansum(anomalies * weight, axis=-1) / monthly_area
        stats = diagnostics(monthly[:34], days)
        stats["closure"] = float(residual)
        result["metrics"][name] = stats
    obs = result["metrics"]["HadSST4"]
    for name, stats in result["metrics"].items():
        if name != "HadSST4":
            delta = np.asarray(stats["annual"]) - obs["annual"]
            stats.update(bias=delta.mean(), rmse=np.sqrt(np.mean(delta**2)),
                         difference=stats["trend"] - obs["trend"], interval=trend_interval(delta))
    return result
