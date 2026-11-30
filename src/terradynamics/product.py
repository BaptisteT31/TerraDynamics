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
from .assets import DEFAULT_SCENARIO, SCENARIOS, sha256, verified_sources
from .climate import NativeGrid, read_temperature

RECIPE = "native-cell-monthly-1"
WIDTH, HEIGHT = 1024, 512
SCALE = [
    (-55, "#293a87"), (-40, "#305ec7"), (-25, "#318bc9"),
    (-10, "#43b9bd"), (5, "#a6c76f"), (20, "#edd67c"),
    (35, "#f0945f"), (45, "#cc5154"),
]


def active_path(root, scenario):
    name = "active.json" if scenario == DEFAULT_SCENARIO else f"active-{scenario}.json"
    return root / name


def product_id(scenario):
    return f"miroc6-tas-{scenario}-2100"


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
    present = np.isfinite(cells)
    for channel in range(3):
        rgba[:, :, channel][present] = np.rint(
            np.interp(cells[present], breaks, rgb[:, channel])
        ).astype(np.uint8)
    rgba[:, :, 3][present] = 255
    Image.fromarray(rgba).save(path, optimize=True)


def build_product(cache, data_root, scenario=DEFAULT_SCENARIO):
    assets = verified_sources(cache, scenario)
    software = {"terradynamics": __version__}
    software.update({name: version(name) for name in ("numpy", "cftime", "numcodecs", "Pillow")})
    digest = hashlib.sha256(json_bytes([RECIPE, software, assets])).hexdigest()
    data_root.mkdir(exist_ok=True, parents=True)
    builds = data_root / "builds"
    builds.mkdir(exist_ok=True)
    target = builds / digest
    if not target.is_dir():
        grid, values, frames, source, calendar = read_temperature(cache, scenario)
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
            model = {
                "id": "MIROC6",
                "member": source["variant_label"],
                "grid_label": source["grid_label"],
                "native_grid": source["grid"],
                "nominal_resolution": source["nominal_resolution"],
                "shape": [int(grid.lat.size), int(grid.lon.size)],
            }
            manifest = {
                "schema_version": 1,
                "id": product_id(scenario),
                "revision": digest,
                "built_at": datetime.now(timezone.utc).isoformat(),
                "recipe": RECIPE,
                "software": software,
                "status": "physical_model_projection",
                "scenario": {"id": scenario, "label": SCENARIOS[scenario]},
                "model": model,
                "variable": {"id": "tas", "height_m": 2, "units": "°C",
                             "source_units": "K", "calendar": calendar, "frequency": "monthly"},
                "render": {"size": [WIDTH, HEIGHT], "bounds": [-180, -90, 180, 90],
                           "crs": "EPSG:4326", "palette": SCALE,
                           "method": "colorize the native containing cell"},
                "point_method": "return the value of the native cell containing the selected coordinates",
                "global_mean_method": "spherical area-weighted mean from source cell bounds",
                "frames": frames,
                "sources": {
                    "cmip6": {
                        "licence": "CC-BY-SA-4.0",
                        "tracking_id": source["tracking_id"],
                        "version": "v20190627",
                        "documentation": "https://gmd.copernicus.org/articles/12/2727/2019/",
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
    product = PilotProduct.load(target, scenario)
    with NamedTemporaryFile(mode="wb", dir=data_root, prefix=".active-", delete=False) as pointer:
        pending_pointer = Path(pointer.name)
        pointer.write(json_bytes({"revision": digest}))
    try:
        pending_pointer.replace(active_path(data_root, scenario))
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
    def load(cls, path, scenario=DEFAULT_SCENARIO):
        manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        frames = manifest["frames"]
        months = [f"2100-{month:02}" for month in range(1, 13)]
        if [item["id"] for item in frames] != months:
            raise ValueError("Invalid prepared product month catalogue")
        required = ["grid.npz", "coastline.geojson", *(f"tas-{month}.png" for month in months)]
        if (manifest["schema_version"] != 1 or manifest["id"] != product_id(scenario)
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
    def active(cls, data_root, scenario=DEFAULT_SCENARIO):
        revision = json.loads(active_path(data_root, scenario).read_text(encoding="utf-8"))["revision"]
        if len(revision) != 64 or any(symbol not in "0123456789abcdef" for symbol in revision):
            raise ValueError("Invalid active product revision")
        return cls.load(data_root / "builds" / revision, scenario)

    def matches_support(self, other):
        def times(manifest):
            return [(frame["id"], frame["start"], frame["end"]) for frame in manifest["frames"]]

        return (self.manifest["model"] == other.manifest["model"]
                and self.manifest["variable"] == other.manifest["variable"]
                and times(self.manifest) == times(other.manifest)
                and all(np.array_equal(getattr(self.grid, axis), getattr(other.grid, axis))
                        for axis in ("lat", "lon", "lat_bounds", "lon_bounds")))

    def series(self, latitude, longitude):
        row, col = self.grid.index(latitude, longitude)
        center_lon = float(self.grid.lon[col])
        center_lon = ((center_lon + 180) % 360) - 180
        return {
            "query": {"lat": latitude, "lon": longitude},
            "native_cell": {"lat": float(self.grid.lat[row]), "lon": center_lon},
            "units": "°C",
            "values": [{
                "id": frame["id"],
                "value": round(float(value) - 273.15, 2) if np.isfinite(value) else None,
            } for frame, value in zip(self.manifest["frames"], self.kelvin[:, row, col], strict=True)],
        }
