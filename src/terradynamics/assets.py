"""Checksum-pinned source assets for the climate atlas."""

import hashlib
import json
from importlib.resources import files
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal
from urllib.request import Request, urlopen


Scenario = Literal["ssp245", "ssp585"]
Model = Literal["MIROC6", "MPI-ESM1-2-LR"]
Period = Literal["annual", "monthly"]
Variable = Literal["tas", "wind", "pr"]
DEFAULT_MODEL = "MIROC6"
DEFAULT_SCENARIO = "ssp245"
DEFAULT_VARIABLE = "tas"
SCENARIOS = {"ssp245": "SSP2-4.5", "ssp585": "SSP5-8.5"}

MODELS = {
    "MIROC6": "https://gmd.copernicus.org/articles/12/2727/2019/",
    "MPI-ESM1-2-LR": "https://doi.org/10.1029/2018MS001400",
}

COMPONENTS = {"tas": ("tas",), "pr": ("pr",), "wind": ("uas", "vas")}
PRODUCT_MODELS = {"tas": tuple(MODELS), "pr": tuple(MODELS), "wind": (DEFAULT_MODEL,)}


def product_keys(scenario=None, model=None, variable=None):
    variables = COMPONENTS if variable is None else (variable,)
    scenarios = SCENARIOS if scenario is None else (scenario,)
    return [(model_id, scenario_id, item) for item in variables
            for model_id in PRODUCT_MODELS[item] if model is None or model_id == model
            for scenario_id in scenarios]


def source_prefix(scenario, model, component="tas"):
    field = component if scenario == DEFAULT_SCENARIO else f"{component}585"
    return field if model == DEFAULT_MODEL else f"{model.lower()}-{field}"


def source_assets(scenario=None, model=None, variable=None):
    assets = json.loads(files("terradynamics").joinpath("sources.json").read_text(
        encoding="utf-8"
    ))
    keys = product_keys(scenario, model, variable)
    if not keys:
        raise ValueError("No matching source product for the requested model and variable.")
    prefixes = tuple(source_prefix(s, m, c) + "-" for m, s, v in keys for c in COMPONENTS[v])
    return {name: asset for name, asset in assets.items()
            if name.startswith(prefixes) or name == "ne-coastline.geojson"}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verified_sources(cache, scenario, model, variable=DEFAULT_VARIABLE):
    assets = source_assets(scenario, model, variable)
    for name, asset in assets.items():
        path = cache / name
        if not path.is_file() or path.stat().st_size != asset["bytes"]:
            raise ValueError(f"{name}: missing or wrong size. Run terra asset fetch.")
        if sha256(path) != asset["sha256"]:
            raise ValueError(f"{name}: source checksum differs from the pinned revision.")
    return assets


def fetch_sources(cache, scenario=None, model=None, variable=None):
    assets = source_assets(scenario, model, variable)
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
