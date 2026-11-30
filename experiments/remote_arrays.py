"""Read the specific consolidated, unfiltered Zarr v2 chunks in the trials."""

import json

import numpy as np
from numcodecs import get_codec


def metadata(root, prefix):
    return json.loads((root / f"{prefix}-meta.json").read_text(
        encoding="utf-8"))["metadata"]


def read_chunk(root, meta, array, filename):
    spec = meta[f"{array}/.zarray"]
    if spec["zarr_format"] != 2 or spec["filters"]:
        raise ValueError("This experiment expects unfiltered Zarr v2 chunks")
    payload = (root / filename).read_bytes()
    if spec["compressor"]:
        payload = get_codec(spec["compressor"]).decode(payload)
    return np.frombuffer(payload, dtype=spec["dtype"]).reshape(
        spec["chunks"], order=spec["order"]
    )
