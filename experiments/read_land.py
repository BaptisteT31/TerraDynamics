"""Decode the two pinned Met Office HDF5 fields, streaming one array to stdout."""
from calendar import monthrange
from pathlib import Path
import sys

import h5py
import numpy as np


def read(path):
    version, name = {
        "had-grid.nc": (b"HadCRUT.5.2.0.0", "tas_mean"),
        "crutem.nc": (b"CRUTEM.5.2.0.0", "tas"),
    }[path.name]
    with h5py.File(path) as src:
        v, time = src[name], src["time"]
        if (src.attrs["version"] != version
                or b"Open Government Licence" not in src.attrs["licence"]
                or v.attrs["units"] != b"K"
                or [list(d.keys()) for d in v.dims] != [["time"], ["latitude"], ["longitude"]]
                or time.attrs["calendar"] != b"standard"
                or time.attrs["units"] != b"days since 1850-01-01 00:00:00"):
            raise ValueError(f"Unexpected reference metadata in {path.name}")
        for axis, limit in (("latitude", 90), ("longitude", 180)):
            edges = np.arange(-limit, limit + 1, 5)
            np.testing.assert_array_equal(src[axis][:], edges[:-1] + 2.5)
            np.testing.assert_array_equal(src[axis + "_bnds"][:], np.stack([edges[:-1], edges[1:]], axis=1))
        days = np.array([monthrange(y, m)[1] for y in range(1850, 2015) for m in range(1, 13)])
        ends = days.cumsum()
        np.testing.assert_array_equal(src["time_bnds"][:1980], np.stack([ends - days, ends], axis=1))
        np.testing.assert_array_equal(time[:1980], ends - days / 2)
        data = v[:1980]
        data[data == v.attrs["_FillValue"].item()] = np.nan
        return data.astype("<f8", copy=False)


if __name__ == "__main__":
    sys.stdout.buffer.write(read(Path(sys.argv[1])).tobytes())
