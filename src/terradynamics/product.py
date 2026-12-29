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
from .assets import (DEFAULT_MODEL, DEFAULT_SCENARIO, DEFAULT_VARIABLE, MODELS, SCENARIOS,
                     sha256, source_prefix, verified_sources)
from .climate import ANNUAL_IDS, MONTHLY_IDS, NativeGrid, read_temperature
from . import precipitation
from .wind import (ARROW_LATITUDE_LIMIT, ARROW_MIN_MAGNITUDE, WIND_SCALE,
                   direction_from, draw_arrows, read_wind)

RECIPE = "native-cell-monthly-and-annual-2015-4"
WIND_RECIPE = "native-monthly-vector-1"
PR_RECIPE = "native-water-equivalent-2015-2100-1"
WIDTH, HEIGHT = 1024, 512
SCALE = [
    (-55, "#293a87"), (-40, "#305ec7"), (-25, "#318bc9"),
    (-10, "#43b9bd"), (5, "#a6c76f"), (20, "#edd67c"),
    (35, "#f0945f"), (45, "#cc5154"),
]


def active_path(root, scenario, model, variable=DEFAULT_VARIABLE):
    if variable != DEFAULT_VARIABLE:
        return root / f"active-{model.lower()}-{scenario}-{variable}.json"
    if model != DEFAULT_MODEL:
        return root / f"active-{model.lower()}-{scenario}.json"
    return root / ("active.json" if scenario == DEFAULT_SCENARIO else f"active-{scenario}.json")


def product_id(scenario, model, legacy=False, *, variable=DEFAULT_VARIABLE):
    interval = "2100" if legacy or variable == "wind" else f"{ANNUAL_IDS[0]}-{ANNUAL_IDS[-1]}"
    return f"{model.lower()}-{variable}-{scenario}-{interval}"


def frame_filename(frame_id, variable, arrows=False):
    layer = "wind-arrows" if variable == "wind" and arrows else variable
    return f"{layer}-{frame_id}.png"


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


def render_frame(grid, values, palette, offset):
    longitudes = -180 + (np.arange(WIDTH) + 0.5) * 360 / WIDTH
    latitudes = 90 - (np.arange(HEIGHT) + 0.5) * 180 / HEIGHT
    rows, cols = grid.index(latitudes[:, None], longitudes[None, :])
    cells = values[rows, cols].astype(np.float64) - offset
    breaks, colors = zip(*palette)
    rgb = np.array([list(bytes.fromhex(color[1:])) for color in colors])
    rgba = np.zeros((HEIGHT, WIDTH, 4), dtype=np.uint8)
    present = grid.contains_latitude(latitudes[:, None]) & np.isfinite(cells)
    for channel in range(3):
        rgba[:, :, channel][present] = np.rint(
            np.interp(cells[present], breaks, rgb[:, channel])
        ).astype(np.uint8)
    rgba[:, :, 3][present] = 255
    return Image.fromarray(rgba)


def render_frames(staging, grid, fields, frames, variable, vectors, palette):
    wind = variable == "wind"
    offset = 273.15 if variable == "tas" else 0
    for index, (frame, field) in enumerate(zip(frames, fields, strict=True)):
        scale = precipitation.MONTH_SCALE if variable == "pr" and frame_period(frame) == "monthly" else palette
        image = render_frame(grid, field, scale, offset)
        name = frame_filename(frame["id"], variable)
        image.save(staging / name, optimize=True)
        average = grid.area_mean(field)
        frame["image"] = name
        frame[{"wind": "global_mean_mps", "tas": "global_mean_c", "pr": "global_mean_mm"}[variable]] = (
            None if average is None else round(average - offset, 2)
        )
        if wind:
            arrow_name = frame_filename(frame["id"], variable, arrows=True)
            draw_arrows(image, grid, *vectors[:, index])
            image.save(staging / arrow_name, optimize=True)
            frame["image_arrows"] = arrow_name


def build_product(cache, data_root, scenario=DEFAULT_SCENARIO, model=DEFAULT_MODEL,
                  variable=DEFAULT_VARIABLE):
    assets = verified_sources(cache, scenario, model, variable)
    wind = variable == "wind"
    recipe = {"wind": WIND_RECIPE, "tas": RECIPE, "pr": PR_RECIPE}[variable]
    software = {"terradynamics": __version__}
    software.update({name: version(name) for name in ("numpy", "cftime", "numcodecs", "Pillow")})
    digest = hashlib.sha256(json_bytes([recipe, software, assets])).hexdigest()
    data_root.mkdir(exist_ok=True, parents=True)
    builds = data_root / "builds"
    builds.mkdir(exist_ok=True)
    target = builds / digest
    if not target.is_dir():
        if wind:
            grid, vectors, frames, component_sources, calendar = read_wind(cache, scenario, model)
            values = np.hypot(*vectors)
            source = component_sources["uas"]
            arrays = {"uas": vectors[0], "vas": vectors[1]}
            palette = WIND_SCALE
            variable_info = {"id": "wind", "height_m": 10, "units": "m/s", "source_units": "m s-1",
                             "calendar": calendar, "frequencies": ["monthly"],
                             "components": ["uas", "vas"],
                             "statistic": "magnitude of monthly mean wind components"}
        elif variable == "pr":
            grid, values, frames, source, calendar = precipitation.read_precipitation(cache, scenario, model)
            vectors = None
            arrays = {"pr": values}
            palette = precipitation.SCALE
            variable_info = {"id": "pr", "height_m": None, "units": "mm", "source_units": "kg m-2 s-1",
                             "calendar": calendar, "frequencies": ["annual", "monthly"],
                             "statistic": "total precipitation water equivalent over each interval"}
        else:
            grid, values, frames, source, calendar = read_temperature(cache, scenario, model)
            vectors = None
            arrays = {"tas": values}
            palette = SCALE
            variable_info = {"id": "tas", "height_m": 2, "units": "°C", "source_units": "K",
                             "calendar": calendar, "frequencies": ["annual", "monthly"]}
        with TemporaryDirectory(prefix=".build-", dir=builds) as pending:
            staging = Path(pending) / "product"
            staging.mkdir()
            np.savez(staging / "grid.npz", lat=grid.lat, lon=grid.lon,
                     lat_bounds=grid.lat_bounds, lon_bounds=grid.lon_bounds, **arrays)
            shutil.copyfile(cache / "ne-coastline.geojson", staging / "coastline.geojson")
            render_frames(staging, grid, values, frames, variable, vectors, palette)
            model_info = {
                "id": model,
                "member": source["variant_label"],
                "grid_label": source["grid_label"],
                "native_grid": source["grid"],
                "nominal_resolution": source["nominal_resolution"],
                "shape": [int(grid.lat.size), int(grid.lon.size)],
            }
            manifest = {
                "schema_version": 2 if wind else 3,
                "id": product_id(scenario, model, variable=variable),
                "revision": digest,
                "built_at": datetime.now(timezone.utc).isoformat(),
                "recipe": recipe,
                "software": software,
                "status": "physical_model_projection",
                "scenario": {"id": scenario, "label": SCENARIOS[scenario]},
                "model": model_info,
                "variable": variable_info,
                "time_order_method": "sort by decoded time while preserving original source indices",
                "render": {"size": [WIDTH, HEIGHT], "bounds": [-180, -90, 180, 90],
                           "crs": "EPSG:4326", "palette": palette,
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
                        "version": assets[f"{source_prefix(scenario, model, 'uas' if wind else variable)}-meta.json"]["url"].split("/")[-2],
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
            if wind:
                manifest["sources"]["cmip6"]["components"] = {
                    component: {
                        "licence": source_licence(metadata),
                        "tracking_id": metadata["tracking_id"],
                        "version": assets[f"{source_prefix(scenario, model, component)}-meta.json"]["url"].split("/")[-2],
                        "further_information": metadata.get("further_info_url"),
                    } for component, metadata in component_sources.items()
                }
                manifest["render"]["arrows"] = {
                    "direction": "towards the flow, corrected for the equiangular projection",
                    "native_stride": [8, 12],
                    "latitude_limit": ARROW_LATITUDE_LIMIT,
                    "minimum_magnitude_mps": ARROW_MIN_MAGNITUDE,
                }
            elif variable == "pr":
                manifest["render"]["monthly_palette"] = precipitation.MONTH_SCALE
                manifest["accumulation_method"] = (
                    "Monthly mean flux times CF duration in seconds. Sum 12 complete months for annual mm. "
                    "One kg per square metre is one mm of water equivalent.")
            else:
                manifest["annual_mean_method"] = "weight native monthly means by the duration of their CF time bounds"
            (staging / "manifest.json").write_bytes(json_bytes(manifest))
            try:
                staging.rename(target)
            except OSError:
                if not target.is_dir():
                    raise
    product = PilotProduct.load(target, scenario, model, variable)
    with NamedTemporaryFile(mode="wb", dir=data_root, prefix=".active-", delete=False) as pointer:
        pending_pointer = Path(pointer.name)
        pointer.write(json_bytes({"revision": digest}))
    try:
        pending_pointer.replace(active_path(data_root, scenario, model, variable))
    finally:
        pending_pointer.unlink(missing_ok=True)
    return product.manifest


@dataclass(frozen=True)
class PilotProduct:
    path: Path
    manifest: dict
    grid: NativeGrid
    values: np.ndarray
    components: tuple[np.ndarray, np.ndarray] | None = None

    @property
    def kelvin(self):
        if self.manifest["variable"]["id"] != "tas":
            raise AttributeError("Kelvin values are available for temperature products.")
        return self.values

    @classmethod
    def load(cls, path, scenario=DEFAULT_SCENARIO, model=DEFAULT_MODEL,
             variable=DEFAULT_VARIABLE):
        manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        frames = manifest["frames"]
        schema = manifest["schema_version"]
        wind = variable == "wind"
        legacy = schema == 1 and model == DEFAULT_MODEL and variable == "tas"
        if variable == "pr" and (schema != 3 or manifest["recipe"] != PR_RECIPE
                                 or manifest["variable"]["units"] != "mm"):
            raise ValueError("Invalid precipitation product")
        annual_ids = ANNUAL_IDS[-31:] if schema == 2 else ANNUAL_IDS
        expected = MONTHLY_IDS if legacy or wind else annual_ids + MONTHLY_IDS
        if tuple(item["id"] for item in frames) != expected:
            raise ValueError("Invalid prepared product frame catalogue")
        periods = ["monthly"] * len(MONTHLY_IDS)
        if not wind and not legacy:
            periods = ["annual"] * len(annual_ids) + periods
        if not legacy and [item.get("period") for item in frames] != periods:
            raise ValueError("Invalid prepared product time frequencies")
        required = ["grid.npz", "coastline.geojson", *(frame_filename(frame, variable) for frame in expected)]
        if wind:
            required.extend(frame_filename(frame, variable, arrows=True) for frame in expected)
        expected_id = product_id(scenario, model, legacy, variable=variable)
        if schema == 2 and not wind:
            expected_id = f"{model.lower()}-tas-{scenario}-2070-2100"
        if (not (legacy or schema == 2 or (schema == 3 and not wind))
                or manifest["id"] != expected_id
                or manifest["variable"]["id"] != variable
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
            shape = (len(frames), grid.lat.size, grid.lon.size)
            components = (arrays["uas"], arrays["vas"]) if wind else None
            if components and any(component.shape != shape for component in components):
                raise ValueError("Wind component dimensions do not match the prepared grid")
            values = np.hypot(*components) if components else arrays[variable]
        if values.shape != shape:
            raise ValueError("Grid dimensions do not match the prepared product")
        return cls(path, manifest, grid, values, components)

    @classmethod
    def active(cls, data_root, scenario=DEFAULT_SCENARIO, model=DEFAULT_MODEL,
               variable=DEFAULT_VARIABLE):
        path = active_path(data_root, scenario, model, variable)
        revision = json.loads(path.read_text(encoding="utf-8"))["revision"]
        if len(revision) != 64 or any(symbol not in "0123456789abcdef" for symbol in revision):
            raise ValueError("Invalid active product revision")
        return cls.load(data_root / "builds" / revision, scenario, model, variable)

    def matches_support(self, other, period="monthly"):
        def times(manifest):
            return [(frame["id"], frame["start"], frame["end"]) for frame in manifest["frames"]
                    if frame_period(frame) == period]

        own_times = times(self.manifest)
        keys = ("id", "height_m", "units", "source_units", "calendar")
        return (bool(own_times) and self.manifest["model"] == other.manifest["model"]
                and all(self.manifest["variable"][key] == other.manifest["variable"][key] for key in keys)
                and own_times == times(other.manifest)
                and self.grid.matches(other.grid))

    def series(self, latitude, longitude, period="monthly"):
        native_cell = None
        values = np.full(len(self.values), np.nan)
        components = None
        if self.grid.contains_latitude(latitude):
            row, col = self.grid.index(latitude, longitude)
            center_lon = ((float(self.grid.lon[col]) + 180) % 360) - 180
            native_cell = {"lat": float(self.grid.lat[row]), "lon": center_lon}
            values = self.values[:, row, col]
            if self.components is not None:
                components = tuple(component[:, row, col] for component in self.components)
        wind = self.manifest["variable"]["id"] == "wind"
        offset = 273.15 if self.manifest["variable"]["id"] == "tas" else 0
        points = []
        for index, (frame, value) in enumerate(zip(self.manifest["frames"], values, strict=True)):
            if frame_period(frame) != period:
                continue
            valid = np.isfinite(value)
            point = {"id": frame["id"], "value": round(float(value) - offset, 2) if valid else None}
            if wind:
                east, north = (float(component[index]) for component in components) if valid else (None, None)
                point.update(eastward_mps=round(east, 2) if valid else None,
                             northward_mps=round(north, 2) if valid else None,
                             from_deg=direction_from(east, north) if valid else None)
            points.append(point)
        return {
            "query": {"lat": latitude, "lon": longitude},
            "native_cell": native_cell,
            "units": self.manifest["variable"]["units"],
            "values": points,
        }
