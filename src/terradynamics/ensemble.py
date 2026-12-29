"""Regional time series and spread within one historical model."""
import numpy as np

from .evaluation import linear_fit


def annual_sample(values, grid, days, report):
    """Use exactly the published sample, including the complete reference period."""
    rows, cols = np.unravel_index(report["cells"], (grid.lat.size, grid.lon.size))
    start, stop = report["start"] - 1850, report["end"] - 1849
    sampled = values[start:, :, rows, cols]
    if not rows.size or not np.isfinite(sampled).all():
        raise ValueError("Missing support for a fixed ensemble sample")
    # All published samples use the uniform 5 degree grid.
    weights = (np.diff(np.sin(np.radians(grid.lat_bounds)), axis=1)[rows, 0]
               * np.diff(grid.lon_bounds, axis=1)[cols, 0])
    monthly = np.average(sampled[:stop - start], axis=-1, weights=weights)
    duration = days[start:stop]
    return np.sum(monthly * duration, axis=1) / duration.sum(axis=1)


def summarize(members, reference):
    """Describe five realizations without treating empirical ranges as confidence limits."""
    names = [f"r{i}i1p1f1" for i in range(1, 6)]
    if set(members) != set(names):
        raise ValueError("Expected five distinct member identities")
    values = np.stack([members[name] for name in names])
    if (values.ndim != 2 or values.shape[1] < 2 or not np.isfinite(values).all()
            or not np.isfinite(reference)):
        raise ValueError("Incomplete annual series or reference trend")
    slopes = np.array([linear_fit(row)[0] for row in values])
    mean = values.mean(axis=0)
    np.testing.assert_allclose(linear_fit(mean)[0], slopes.mean(), atol=1e-8, rtol=0)
    delta = slopes - reference
    return {
        "members": {name: {"annual": row.tolist(), "trend": slope, "difference": diff}
                    for name, row, slope, diff in zip(names, values, slopes, delta, strict=True)},
        "mean": slopes.mean(), "std": slopes.std(ddof=1),
        "quantiles": np.quantile(slopes, [0, .25, .5, .75, 1], method="linear").tolist(),
        "above": int((delta > 0).sum()), "below": int((delta < 0).sum()),
        "equal": int((delta == 0).sum()), "mean_difference": delta.mean(),
    }
