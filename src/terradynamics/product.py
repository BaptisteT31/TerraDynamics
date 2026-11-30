"""Prepare immutable pilot products and query the native dataset."""

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile, TemporaryDirectory

import numpy as np
from PIL import Image

from . import __version__
from .assets import DEFAULT_MODEL, DEFAULT_SCENARIO, MODELS, SCENARIOS, sha256, source_prefix, verified_sources
from .climate import ANNUAL_IDS, MONTHLY_IDS, NativeGrid, read_temperature

RECIPE = "native-cell-monthly-and-annual-3"
WIDTH, HEIGHT = 1024, 512
SCALE = [
    (-55, "#293a87"), (-40, "#305ec7"), (-25, "#318bc9"),
    (-10, "#43b9bd"), (5, "#a6c76f"), (20, "#edd67c"),
    (35, "#f0945f"), (45, "#cc5154"),
]


def active_path(root, scenario, model):
    if model != DEFAULT_MODEL:
        return root / f"active-{model.lower()}-{scenario}.json"
    return root / ("active.json" if scenario == DEFAULT_SCENARIO else f"active-{scenario}.json")


def product_id(scenario, model, legacy=False):
    interval = "2100" if legacy else f"{ANNUAL_IDS[0]}-{ANNUAL_IDS[-1]}"
    return f"{model.lower()}-tas-{scenario}-{interval}"


def frame_period(frame):
    return frame.get("period", "monthly")


def source_licence(metadata):
    licence = metadata["license"].lower().replace("-", " ")
    if "creative commons attribution sharealike 4.0" in licence:
        return "CC-BY-SA-4.0"
    if "creative commons attribution 4.0" in licence:
        return "CC-BY-4.0"
    raise ValueError("Unrecognized licence in the pinned source metadata")


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def write_frame(path, grid, values):
    longitudes = -180 + (np.arange(WIDTH) + 0.5) * 360 / WIDTH
    latitudes = 90 - (np.arange(HEIGHT) + 0.5) * 180 / HEIGHT
    rows, cols = grid.index(latitudes[:, None], longitudes[None, :])
    cells = values[rows, cols].astype(np.float64) - 273.15
    breaks, colors = zip(*SCALE)
    rgb = np.array([list(bytes.fromhex(color[1:])) for color in colors])
    rgba = np.zeros((HEIGHT, WIDTH, 4), dtype=np.uint8)
    present = grid.contains_latitude(latitudes[:, None]) & np.isfinite(cells)
    for channel in range(3):
        rgba[:, :, channel][present] = np.rint(
            np.interp(cells[present], breaks, rgb[:, channel])
        ).astype(np.uint8)
    rgba[:, :, 3][present] = 255
    Image.fromarray(rgba).save(path, optimize=True)


def build_product(cache, data_root, scenario=DEFAULT_SCENARIO, model=DEFAULT_MODEL):
    assets = verified_sources(cache, scenario, model)
    software = {"terradynamics": __version__}
    software.update({name: version(name) for name in ("numpy", "cftime", "numcodecs", "Pillow")})
    digest = hashlib.sha256(json_bytes([RECIPE, software, assets])).hexdigest()
    data_root.mkdir(exist_ok=True, parents=True)
    builds = data_root / "builds"
    builds.mkdir(exist_ok=True)
    target = builds / digest
    if not target.is_dir():
        grid, values, frames, source, calendar = read_temperature(cache, scenario, model)
        with TemporaryDirectory(prefix=".build-", dir=builds) as pending:
            staging = Path(pending) / "product"
            staging.mkdir()
            np.savez(staging / "grid.npz", lat=grid.lat, lon=grid.lon,
                     lat_bounds=grid.lat_bounds, lon_bounds=grid.lon_bounds, tas=values)
            shutil.copyfile(cache / "ne-coastline.geojson", staging / "coastline.geojson")
            for frame, kelvin in zip(frames, values, strict=True):
                name = f"tas-{frame['id']}.png"
                write_frame(staging / name, grid, kelvin)
                average = grid.global_mean(kelvin)
                frame.update(image=name, global_mean_c=None if average is None else round(average, 2))
            model_info = {
                "id": model,
                "member": source["variant_label"],
                "grid_label": source["grid_label"],
                "native_grid": source["grid"],
                "nominal_resolution": source["nominal_resolution"],
                "shape": [int(grid.lat.size), int(grid.lon.size)],
            }
            manifest = {
                "schema_version": 2,
                "id": product_id(scenario, model),
                "revision": digest,
                "built_at": datetime.now(timezone.utc).isoformat(),
                "recipe": RECIPE,
                "software": software,
                "status": "physical_model_projection",
                "scenario": {"id": scenario, "label": SCENARIOS[scenario]},
                "model": model_info,
                "variable": {"id": "tas", "height_m": 2, "units": "°C",
                             "source_units": "K", "calendar": calendar,
                             "frequencies": ["annual", "monthly"]},
                "annual_mean_method": "weight native monthly means by the duration of their CF time bounds",
                "time_order_method": "sort by decoded time while preserving original source indices",
                "render": {"size": [WIDTH, HEIGHT], "bounds": [-180, -90, 180, 90],
                           "crs": "EPSG:4326", "palette": SCALE,
                           "method": "colorize the native containing cell"},
                "point_method": "return the value of the native cell containing the selected coordinates",
                "global_mean_method": "spherical area-weighted mean over valid cells using published bounds",
                "spatial_support": {
                    "latitude_bounds": [float(grid.lat_bounds[0, 0]), float(grid.lat_bounds[-1, 1])],
                    "coverage_fraction": float(np.diff(np.sin(np.deg2rad(
                        grid.lat_bounds[[0, -1], [0, 1]])))[0] / 2),
                },
                "frames": frames,
                "sources": {
                    "cmip6": {
                        "licence": source_licence(source),
                        "tracking_id": source["tracking_id"],
                        "version": assets[f"{source_prefix(scenario, model)}-meta.json"]["url"].split("/")[-2],
                        "documentation": MODELS[model],
                        "further_information": source.get("further_info_url"),
                        "access": "https://registry.opendata.aws/cmip6/",
                        "terms": "https://www.wcrp-cmip.org/cmip-data-citation-and-licenses/",
                    },
                    "coastline": {
                        "name": "Natural Earth 1:110m",
                        "licence": "Public domain",
                        "terms": "https://www.naturalearthdata.com/about/terms-of-use/",
                    },
                    "files": assets,
                },
                "outputs": {file.name: sha256(file) for file in sorted(staging.iterdir())},
            }
            (staging / "manifest.json").write_bytes(json_bytes(manifest))
            try:
                staging.rename(target)
            except OSError:
                if not target.is_dir():
                    raise
    product = PilotProduct.load(target, scenario, model)
    with NamedTemporaryFile(mode="wb", dir=data_root, prefix=".active-", delete=False) as pointer:
        pending_pointer = Path(pointer.name)
        pointer.write(json_bytes({"revision": digest}))
    try:
        pending_pointer.replace(active_path(data_root, scenario, model))
    finally:
        pending_pointer.unlink(missing_ok=True)
    return product.manifest


@dataclass(frozen=True)
class PilotProduct:
    path: Path
    manifest: dict
    grid: NativeGrid
    kelvin: np.ndarray

    @classmethod
    def load(cls, path, scenario=DEFAULT_SCENARIO, model=DEFAULT_MODEL):
        manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        frames = manifest["frames"]
        schema = manifest["schema_version"]
        legacy = schema == 1 and model == DEFAULT_MODEL
        expected = MONTHLY_IDS if legacy else ANNUAL_IDS + MONTHLY_IDS
        if tuple(item["id"] for item in frames) != expected:
            raise ValueError("Invalid prepared product frame catalogue")
        if not legacy and [item.get("period") for item in frames] != (
                ["annual"] * len(ANNUAL_IDS) + ["monthly"] * len(MONTHLY_IDS)):
            raise ValueError("Invalid prepared product time frequencies")
        required = ["grid.npz", "coastline.geojson", *(f"tas-{frame}.png" for frame in expected)]
        if (not (legacy or schema == 2) or manifest["id"] != product_id(scenario, model, legacy)
                or manifest["model"]["id"] != model
                or manifest["scenario"] != {"id": scenario, "label": SCENARIOS[scenario]}
                or manifest["revision"] != path.name
                or set(required) != set(manifest["outputs"])):
            raise ValueError("Invalid prepared product manifest")
        for file in required:
            if sha256(path / file) != manifest["outputs"][file]:
                raise ValueError(f"{file}: prepared asset checksum differs from its manifest")
        with np.load(path / "grid.npz", allow_pickle=False) as arrays:
            grid = NativeGrid(*(arrays[name] for name in ("lat", "lon", "lat_bounds", "lon_bounds")))
            kelvin = arrays["tas"]
        if kelvin.shape != (len(frames), grid.lat.size, grid.lon.size):
            raise ValueError("Grid dimensions do not match the prepared product")
        return cls(path, manifest, grid, kelvin)

    @classmethod
    def active(cls, data_root, scenario=DEFAULT_SCENARIO, model=DEFAULT_MODEL):
        revision = json.loads(active_path(data_root, scenario, model).read_text(encoding="utf-8"))["revision"]
        if len(revision) != 64 or any(symbol not in "0123456789abcdef" for symbol in revision):
            raise ValueError("Invalid active product revision")
        return cls.load(data_root / "builds" / revision, scenario, model)

    def matches_support(self, other, period="monthly"):
        def times(manifest):
            return [(frame["id"], frame["start"], frame["end"]) for frame in manifest["frames"]
                    if frame_period(frame) == period]

        own_times = times(self.manifest)
        keys = ("id", "height_m", "units", "source_units", "calendar")
        return (bool(own_times) and self.manifest["model"] == other.manifest["model"]
                and all(self.manifest["variable"][key] == other.manifest["variable"][key] for key in keys)
                and own_times == times(other.manifest)
                and all(np.array_equal(getattr(self.grid, axis), getattr(other.grid, axis))
                        for axis in ("lat", "lon", "lat_bounds", "lon_bounds")))

    def series(self, latitude, longitude, period="monthly"):
        native_cell = None
        values = np.full(len(self.kelvin), np.nan)
        if self.grid.contains_latitude(latitude):
            row, col = self.grid.index(latitude, longitude)
            center_lon = ((float(self.grid.lon[col]) + 180) % 360) - 180
            native_cell = {"lat": float(self.grid.lat[row]), "lon": center_lon}
            values = self.kelvin[:, row, col]
        return {
            "query": {"lat": latitude, "lon": longitude},
            "native_cell": native_cell,
            "units": "°C",
            "values": [{
                "id": frame["id"],
                "value": round(float(value) - 273.15, 2) if np.isfinite(value) else None,
            } for frame, value in zip(self.manifest["frames"], values, strict=True)
                if frame_period(frame) == period],
        }
