"""Read one AR6 workflow block and select the La Pallice gauge by ID."""

import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np

from remote_arrays import metadata, read_chunk


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".scratch"))
    parser.add_argument("--site-id", type=int, required=True)
    args = parser.parse_args()
    root = args.root
    meta = metadata(root, "ar6")
    axes = {a: read_chunk(root, meta, a, f"ar6-{a}.bin")
            for a in ("years", "locations", "lat", "lon")}
    site, = np.flatnonzero(axes["locations"] == args.site_id)
    block_shape = meta["sea_level_change/.zarray"]["chunks"]
    years = axes["years"][block_shape[1]:]
    index, = np.flatnonzero(years == 2100)
    times = []
    for _ in range(7):
        start = perf_counter()
        block = read_chunk(root, meta, "sea_level_change", "ar6-block.bin")
        samples = block[:, index, site]
        if not np.isfinite(samples).all():
            raise ValueError("Missing or non-finite sample values for selected site")
        quantiles = np.quantile(samples, [0.17, 0.5, 0.83])
        times.append((perf_counter() - start) * 1000)
    result = {
        "scenario": "ssp245",
        "workflow": "wf_1e",
        "sample_chunk_index": 0,
        "subset_sample_count": int(samples.size),
        "source_sample_count": meta["sea_level_change/.zarray"]["shape"][0],
        "site_id": int(args.site_id),
        "latitude": float(axes["lat"][site]),
        "longitude": float(axes["lon"][site]),
        "year": 2100,
        "unit": meta["sea_level_change/.zattrs"]["units"],
        "subset_q17_q50_q83": quantiles.tolist(),
        "compressed_block_bytes": (root / "ar6-block.bin").stat().st_size,
        "decoded_block_bytes": block.nbytes,
        "first_ms": round(times[0], 3),
        "repeat_median_ms": round(median(times[1:]), 3),
    }
    (root / "ar6-results.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
