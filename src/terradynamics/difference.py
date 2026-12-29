"""Signed scenario differences on matched native cells."""

from io import BytesIO

import numpy as np
from PIL.PngImagePlugin import PngInfo

from .product import HEIGHT, WIDTH, frame_period, json_bytes, render_frame


PALETTES = {
    variable: [(-limit, "#244b9e"), (-limit / 2, "#79a9dc"), (0, "#eeeae0"),
               (limit / 2, "#e78967"), (limit, "#a53035")]
    for variable, limit in {"tas": 8, "wind": 4, "pr": 1000}.items()
}
PR_MONTHLY = [(v / 5, color) for v, color in PALETTES["pr"]]
UNITS = {"tas": "K", "wind": "m/s", "pr": "mm"}


def subtract(higher, lower):
    """Keep only cells with finite values in both parents."""
    valid = np.isfinite(higher) & np.isfinite(lower)
    if higher.shape != lower.shape:
        raise ValueError("Scenario fields must have identical shapes")
    result = np.full(higher.shape, np.nan)
    np.subtract(higher, lower, out=result, where=valid, dtype=np.float64)
    return result


def matched_frames(higher, lower, period):
    def indices(product):
        return {frame["id"]: index for index, frame in enumerate(product.manifest["frames"])
                if frame_period(frame) == period}

    lower_indices = indices(lower)
    return {name: (index, lower_indices[name]) for name, index in indices(higher).items()}


def provenance(higher, lower, period):
    variable = higher.manifest["variable"]["id"]
    parents = []
    for item in (higher, lower):
        manifest = item.manifest
        parents.append({
            "scenario": manifest["scenario"], "revision": manifest["revision"],
            "sources": manifest["sources"], "grid_sha256": manifest["outputs"]["grid.npz"],
        })
    return {
        "operation": "ssp585 minus ssp245", "period": period, "units": UNITS[variable],
        "variable": higher.manifest["variable"], "model": higher.manifest["model"],
        "parents": parents, "mask": "intersection of finite native cells",
        "statistic": {"wind": "difference of magnitudes of monthly mean wind vectors",
                      "tas": "difference of air temperatures",
                      "pr": "difference of accumulated precipitation"}[variable],
    }


def difference_series(higher, lower, period, latitude, longitude):
    frames = matched_frames(higher, lower, period)
    cell = None
    values = np.full(len(frames), np.nan)
    if higher.grid.contains_latitude(latitude):
        row, col = higher.grid.index(latitude, longitude)
        cell = {"lat": float(higher.grid.lat[row]),
                "lon": (float(higher.grid.lon[col]) + 180) % 360 - 180}
        first, second = zip(*frames.values(), strict=True)
        values = subtract(higher.values[list(first), row, col], lower.values[list(second), row, col])
    return {
        "native_cell": cell, "units": UNITS[higher.manifest["variable"]["id"]],
        "query": {"lat": latitude, "lon": longitude},
        "values": [
            {**frame_interval(higher.manifest["frames"][first]),
             "value": round(float(value), 2) if np.isfinite(value) else None}
            for (first, _), value in zip(frames.values(), values, strict=True)
        ],
        "provenance": provenance(higher, lower, period),
    }


def frame_interval(frame):
    return {key: frame[key] for key in ("id", "start", "end")}


def difference_png(higher, lower, period, indices):
    first, second = indices
    details = provenance(higher, lower, period)
    palette = PALETTES[details["variable"]["id"]]
    if details["variable"]["id"] == "pr" and period == "monthly":
        palette = PR_MONTHLY
    details["frame"] = frame_interval(higher.manifest["frames"][first])
    details["render"] = {"size": [WIDTH, HEIGHT], "bounds": [-180, -90, 180, 90],
                         "crs": "EPSG:4326", "palette": palette,
                         "method": "colorize the native containing cell"}
    image = render_frame(higher.grid, subtract(higher.values[first], lower.values[second]), palette, 0)
    metadata = PngInfo()
    metadata.add_itxt("TerraDynamics", json_bytes(details).decode())
    with BytesIO() as stream:
        image.save(stream, format="PNG", pnginfo=metadata)
        return stream.getvalue()
