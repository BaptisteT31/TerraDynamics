"""Test connected static inundation on explicitly synthetic projected rasters."""

import argparse
import heapq
import json
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np
from scipy import ndimage

NEIGHBOURS = ((-1, 0), (1, 0), (0, -1), (0, 1))
CONNECTIVITY = ndimage.generate_binary_structure(2, 1)


def exposure(dem, seeds, water):
    traversable = np.isfinite(dem) & (dem <= water)
    return ndimage.binary_propagation(seeds & traversable, structure=CONNECTIVITY,
                                     mask=traversable)


def spill_elevation(dem, seeds):
    """Minimum bottleneck elevation to a seed, with non-finite values blocked."""
    best = np.full(dem.shape, np.inf)
    heap = []
    for row, col in np.argwhere(seeds & np.isfinite(dem)):
        best[row, col] = dem[row, col]
        heap.append((float(dem[row, col]), row, col))
    heapq.heapify(heap)
    n_rows, n_cols = dem.shape
    while heap:
        value, row, col = heapq.heappop(heap)
        if value > best[row, col]:
            continue
        for dr, dc in NEIGHBOURS:
            y, x = row + dr, col + dc
            if (0 <= y < n_rows and 0 <= x < n_cols
                    and np.isfinite(dem[y, x])):
                candidate = max(value, dem[y, x])
                if candidate < best[y, x]:
                    best[y, x] = candidate
                    heapq.heappush(heap, (float(candidate), y, x))
    return best


def fixture(size):
    y, x = np.indices((size, size), dtype=np.float32) / size
    dem = np.broadcast_to(12 * x - 2, (size, size)).copy()
    dem += 1.2 * np.sin(y * np.pi * 6) * np.sin(x * np.pi * 4)
    basin = (x > 0.55) & (x < 0.68) & (y > 0.24) & (y < 0.60)
    dem[basin] = -1
    barrier = (x >= 0.22) & (x < 0.25)
    dem[barrier] = 4
    dem[barrier & (y > 0.58) & (y < 0.65)] = 1.75
    dem[(x > 0.33) & (x < 0.44) & (y > 0.10) & (y < 0.14)] = np.nan
    seeds = np.zeros_like(dem, dtype=bool)
    seeds[:, 0] = True
    return dem, seeds


def check_small_cases():
    dem = np.array([[-1, 0, 2, 0, 0],
                    [-1, 0, np.nan, 0, 0],
                    [8, 8, 8, 8, 8]], dtype=float)
    seeds = np.zeros_like(dem, dtype=bool)
    seeds[0, 0] = True
    expected = np.array([[True, True, False, False, False],
                         [True, True, False, False, False],
                         [False, False, False, False, False]])
    low = exposure(dem, seeds, 1)
    assert np.array_equal(low, expected)
    high = exposure(dem, seeds, 2)
    assert high.sum() == 9 and not high[1, 2]
    assert np.all(high[low])
    spill = spill_elevation(dem, seeds)
    assert np.array_equal(spill <= 1, low)
    assert np.array_equal(spill <= 2, high)
    diagonal = np.array([[0, 2], [2, 0]], dtype=float)
    assert exposure(diagonal, seeds[:2, :2], 0).sum() == 1
    assert not exposure(dem, seeds, -2).any()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".scratch"))
    args = parser.parse_args()
    root = args.root
    root.mkdir(exist_ok=True, parents=True)
    check_small_cases()
    results = []
    levels = (0, 1, 2, 3, 5)
    for size in (128, 256, 1024, 2048):
        dem, seeds = fixture(size)
        batches = []
        for _ in range(7):
            start = perf_counter()
            masks = [exposure(dem, seeds, level) for level in levels]
            batches.append((perf_counter() - start) * 1000)
        assert all(np.all(b[a]) for a, b in zip(masks, masks[1:]))
        detail = {"size": size, "levels": levels,
                  "wet_cells": [int(m.sum()) for m in masks],
                  "repeat_median_ms_five_levels": round(median(batches[1:]), 3)}
        if size <= 256:
            start = perf_counter()
            spill = spill_elevation(dem, seeds)
            detail["spill_first_ms"] = round((perf_counter() - start) * 1000, 3)
            assert all(np.array_equal(spill <= level, mask)
                       for level, mask in zip(levels, masks))
        results.append(detail)
        if size == 128:
            np.savez(root / "coast.npz", dem=dem, mask=masks[3], level=levels[3])
    (root / "coastal-results.json").write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
