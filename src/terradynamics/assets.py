"""Checksum-pinned source assets for the first climate product."""

import hashlib
import json
from importlib.resources import files
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal
from urllib.request import Request, urlopen


Scenario = Literal["ssp245", "ssp585"]
DEFAULT_SCENARIO = "ssp245"
SCENARIOS = {"ssp245": "SSP2-4.5", "ssp585": "SSP5-8.5"}


def source_prefix(scenario):
    return "tas" if scenario == DEFAULT_SCENARIO else "tas585"


def source_assets(scenario=None):
    assets = json.loads(files("terradynamics").joinpath("sources.json").read_text(
        encoding="utf-8"
    ))
    if scenario is None:
        return assets
    prefix = source_prefix(scenario) + "-"
    return {name: asset for name, asset in assets.items()
            if name.startswith(prefix) or name == "ne-coastline.geojson"}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verified_sources(cache, scenario):
    assets = source_assets(scenario)
    for name, asset in assets.items():
        path = cache / name
        if not path.is_file() or path.stat().st_size != asset["bytes"]:
            raise ValueError(f"{name}: missing or wrong size. Run terra asset fetch.")
        if sha256(path) != asset["sha256"]:
            raise ValueError(f"{name}: source checksum differs from the pinned revision.")
    return assets


def fetch_sources(cache, scenario=None):
    assets = source_assets(scenario)
    cache.mkdir(parents=True, exist_ok=True)
    for name, asset in assets.items():
        path = cache / name
        if (path.is_file() and path.stat().st_size == asset["bytes"]
                and sha256(path) == asset["sha256"]):
            continue
        download_source(path, asset)
    return sum(asset["bytes"] for asset in assets.values())


def download_source(path, asset):
    expected_size = asset["bytes"]
    with urlopen(Request(asset["url"], method="HEAD"), timeout=15) as headers:
        if int(headers.headers.get("Content-Length", 0)) != expected_size:
            raise ValueError(f"{path.name}: source size differs from the pinned revision.")

    pending = None
    size = 0
    digest = hashlib.sha256()
    try:
        with urlopen(asset["url"], timeout=25) as source, NamedTemporaryFile(
            mode="wb", prefix=f".{path.name}-", dir=path.parent, delete=False
        ) as target:
            pending = Path(target.name)
            for block in iter(lambda: source.read(1024 * 1024), b""):
                size += len(block)
                if size > expected_size:
                    raise ValueError(f"{path.name}: transfer exceeded the pinned size.")
                digest.update(block)
                target.write(block)
        if size != expected_size or digest.hexdigest() != asset["sha256"]:
            raise ValueError(f"{path.name}: length or checksum check failed.")
        pending.replace(path)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)
