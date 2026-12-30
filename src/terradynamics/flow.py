"""Operations on monthly mean sea-level pressure, marine velocity and precipitation."""
import numpy as np

from .evaluation import remap, remap_weights

BOXES = {
    "belt": (-180, 180, -60, 60), "europe": (-10, 40, 35, 60),
    "sahel": (-20, 35, 10, 20), "southAsia": (65, 100, 5, 30),
    "pacific": (170, -120, -10, 10),
}


def pressure_lines(grid, pascals):
    """Split cyclic contours at the date line, with no interpolation across poles."""
    import contourpy

    if not np.all(np.isfinite(pascals) & (pascals > 80000) & (pascals < 120000)):
        raise ValueError("Invalid mean sea-level pressure")
    x = (grid.lon.astype(float) + 180) % 360 - 180
    order = np.argsort(x)
    if x[order[0]] != -180:
        raise ValueError("Expected MIROC6 centre at the antimeridian")
    hpa = pascals[:, np.r_[order, order[0]]].astype(float) / 100
    generator = contourpy.contour_generator(x=np.r_[x[order], 180], y=grid.lat, z=hpa, name="serial")
    return [{"level": level, "points": line.round(3).tolist()}
            for level in range(int(np.ceil(hpa.min() / 4)) * 4, int(hpa.max()) + 1, 4)
            for line in generator.lines(level) if len(line) > 1]


def average_currents(east, north, latitude):
    """Aggregate 2 x 2 drifter cells by spherical area. Require four paired estimates."""
    if east.shape != north.shape or east.shape != (632, 1440):
        raise ValueError("Unexpected drifter grid")
    valid = np.isfinite(east) & np.isfinite(north)
    weights = np.cos(np.radians(latitude)).reshape(316, 2, 1, 1)
    def average(values):
        blocks = np.where(valid, values, np.nan).reshape(316, 2, 720, 2)
        return (blocks * weights).sum(axis=(1, 3)) / (2 * weights.sum(axis=1).reshape(316, 1))
    return np.stack((average(east), average(north)), axis=-1)


def conservative_rates(values, source, target):
    if values.shape != (432, source.lat.size, source.lon.size) or np.any(values < 0) or np.isinf(values).any():
        raise ValueError("Invalid 1979–2014 monthly rates")
    weights = remap_weights(target, source)
    single = remap(np.ones(values.shape[1:]), weights)
    np.testing.assert_allclose(single[np.isfinite(single)], 1, atol=1e-10, rtol=0)
    mapped = remap(values, weights)
    # Compare identical, fully covered latitude limits even for grids that stop short of the poles.
    def band_mean(grid, rates):
        bounds = np.clip(grid.lat_bounds.astype(float), -60, 60)
        area = (np.diff(np.sin(np.radians(bounds)), axis=1)
                * np.diff(np.radians(grid.lon_bounds.astype(float)), axis=1).T)
        use = area > 0
        return rates[:, use] @ (area[use] / area.sum())

    errors = np.abs(band_mean(source, values) - band_mean(target, mapped))
    if not np.isfinite(errors).all() or errors.max() >= 1e-5:
        raise ValueError("Area-mean precipitation is not conserved")
    return mapped, {"band": "60S-60N", "complete_months": len(errors), "maximum_error_mm_day": errors.max()}


def rainfall(fields, grid, days, name):
    """Protocol 5. All periods use one common spatial mask."""
    west, east, south, north = BOXES[name]
    x = (grid.lon >= west) & (grid.lon < east) if west < east else (grid.lon >= west) | (grid.lon < east)
    box = x[None, :] & ((grid.lat >= south) & (grid.lat < north))[:, None]
    valid = box & np.logical_and.reduce([np.isfinite(v).all(axis=0) for v in fields.values()])
    areas = (np.diff(np.sin(np.radians(grid.lat_bounds)), axis=1)
             * np.diff(np.radians(grid.lon_bounds), axis=1).T)
    coverage = areas[valid].sum() / areas[box].sum()
    report = dict(region=name, bounds=BOXES[name], coverage=coverage,
                  cells=np.flatnonzero(valid).tolist(), eligible=int(box.sum()), periods=[])
    if valid.sum() < 10 or coverage < .9:
        return report
    weights = areas[valid] / areas[valid].sum()
    for start, end in [(0, 36), (0, 18), (18, 36)]:
        metrics, spatial = {}, {}
        duration = days[start:end]
        for key, field in fields.items():
            rate = field[:, valid].reshape(36, 12, -1)[start:end]
            monthly = rate @ weights
            if key == "GPCP" and start == 0 and end == 36:
                report["leap_effect_mm_year"] = monthly[21, 1] / 36
            totals = (monthly * duration).sum(axis=1)
            cycle = (monthly * duration).sum(axis=0) / duration.sum(axis=0)
            spatial[key] = (rate * duration[:, :, None]).sum(axis=1).mean(axis=0)
            np.testing.assert_allclose(spatial[key] @ weights, totals.mean(), atol=1e-7, rtol=0)
            metrics[key] = dict(annual=totals.tolist(), cycle=cycle.tolist(), mean=totals.mean())
        ref = metrics["GPCP"]
        for key, stats in metrics.items():
            if key != "GPCP":
                stats.update(bias=stats["mean"] - ref["mean"],
                             seasonal=np.sqrt(np.mean(np.subtract(stats["cycle"], ref["cycle"]) ** 2)),
                             spatial=np.sqrt((spatial[key] - spatial["GPCP"]) ** 2 @ weights))
        report["periods"].append(dict(start=1979+start, end=1978+end, metrics=metrics))
    return report
