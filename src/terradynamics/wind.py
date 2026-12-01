"""Native monthly wind components and direction symbols for the climate atlas."""

import json
import math

import numpy as np
from PIL import ImageDraw

from .assets import source_prefix
from .climate import LAST_YEAR, MONTHLY_IDS, frame_metadata, load_months, read_block, read_grid, read_month_axis

WIND_FIELDS = {"uas": "eastward_wind", "vas": "northward_wind"}
ARROW_LATITUDE_LIMIT = 75
ARROW_MIN_MAGNITUDE = 0.1
WIND_SCALE = [
    (0, "#172b55"), (3, "#23628f"), (6, "#4aa9ae"),
    (9, "#a9cd8b"), (12, "#f4d781"), (15, "#e9915c"),
]


def read_wind(cache, scenario, model):
    components = {}
    reference = None
    for component, standard_name in WIND_FIELDS.items():
        prefix = source_prefix(scenario, model, component)
        metadata = json.loads((cache / f"{prefix}-meta.json").read_text(
            encoding="utf-8"))["metadata"]
        source = metadata[".zattrs"]
        variable = metadata[f"{component}/.zattrs"]
        height = metadata["height/.zattrs"]
        if (source.get("source_id"), source.get("experiment_id"),
                source.get("variant_label"), source.get("grid_label")) != (
                model, scenario, "r1i1p1f1", "gn"):
            raise ValueError(f"{component}: unexpected model, scenario, member or grid")
        if (variable.get("standard_name"), variable.get("units"),
                variable.get("_ARRAY_DIMENSIONS")) != (
                standard_name, "m s-1", ["time", "lat", "lon"]):
            raise ValueError(f"{component}: unexpected component or units")
        if "time: mean" not in variable.get("cell_methods", ""):
            raise ValueError(f"{component}: expected monthly means")
        if (height.get("standard_name"), height.get("units"), height.get("positive")) != (
                "height", "m", "up"):
            raise ValueError(f"{component}: unexpected height coordinate")
        level = float(read_block(cache, metadata, "height", f"{prefix}-height.bin"))
        if level != 10:
            raise ValueError(f"{component}: expected the 10 m wind level")

        grid = read_grid(cache, metadata, prefix)
        indices, bounds, _, calendar = read_month_axis(cache, metadata, prefix, LAST_YEAR, LAST_YEAR)
        if reference is None:
            reference = (grid, bounds, calendar)
        elif (not grid.matches(reference[0]) or calendar != reference[2]
              or not np.array_equal(bounds, reference[1])):
            raise ValueError("Wind components do not have matching grids and monthly support")
        components[component] = (load_months(cache, metadata, prefix, indices, component), source)

    grid, bounds, calendar = reference
    vectors = np.stack([components[key][0] for key in WIND_FIELDS])
    frames = [frame_metadata(frame_id, "monthly", start, stop)
              for frame_id, (start, stop) in zip(MONTHLY_IDS, bounds, strict=True)]
    return grid, vectors, frames, {key: components[key][1] for key in WIND_FIELDS}, calendar


def direction_from(eastward, northward):
    """Return the wind's origin clockwise from north for a nonzero vector."""
    if not (math.isfinite(eastward) and math.isfinite(northward)):
        return None
    if eastward == 0 and northward == 0:
        return None
    return round(math.degrees(math.atan2(-eastward, -northward))) % 360


def projected_arrow(eastward, northward, latitude):
    """Screen displacement along the flow in an equiangular image."""
    speed = math.hypot(eastward, northward)
    if not math.isfinite(speed) or speed < ARROW_MIN_MAGNITUDE:
        return None
    dx = eastward / math.cos(math.radians(latitude))
    dy = -northward
    pixels = 5 + min(speed, WIND_SCALE[-1][0]) * 1.15
    projected = math.hypot(dx, dy)
    return pixels * dx / projected, pixels * dy / projected


def draw_arrows(image, grid, eastward, northward):
    """Overlay sampled directions at native cell centres."""
    draw = ImageDraw.Draw(image)
    width, height = image.size
    for row in range(0, grid.lat.size, 8):
        latitude = grid.lat[row]
        if abs(latitude) > ARROW_LATITUDE_LIMIT:
            continue
        y = (90 - latitude) * height / 180
        for col in range(0, grid.lon.size, 12):
            delta = projected_arrow(eastward[row, col], northward[row, col], latitude)
            if delta is None:
                continue
            longitude = (grid.lon[col] + 180) % 360
            x = longitude * width / 360
            dx, dy = delta
            length = math.hypot(dx, dy)
            ux, uy = dx / length, dy / length
            tip = (x + dx / 2, y + dy / 2)
            tail = (x - dx / 2, y - dy / 2)
            head = min(5, length * 0.45)
            wing1 = (tip[0] - head * (ux + 0.55 * uy), tip[1] - head * (uy - 0.55 * ux))
            wing2 = (tip[0] - head * (ux - 0.55 * uy), tip[1] - head * (uy + 0.55 * ux))
            for shift in (-width, 0, width):
                main = [(tail[0] + shift, tail[1]), (tip[0] + shift, tip[1])]
                wings = [(wing1[0] + shift, wing1[1]), main[1], (wing2[0] + shift, wing2[1])]
                for points in (main, wings):
                    draw.line(points, fill="#142334", width=4)
                for points in (main, wings):
                    draw.line(points, fill="#f3f6e8", width=2)
