"""Read-only local HTTP API and static explorer bundle."""

from contextlib import asynccontextmanager
import csv
from io import StringIO
import logging
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import __version__
from .assets import (DEFAULT_MODEL, DEFAULT_SCENARIO, DEFAULT_VARIABLE, PRODUCT_MODELS, SCENARIOS,
                     Model, Period, Scenario, Variable, product_keys)
from .product import PilotProduct, frame_filename

log = logging.getLogger(__name__)


def point_csv(result, manifest, period):
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    frames = {frame["id"]: frame for frame in manifest["frames"]}
    query = result["query"]
    cell = result["native_cell"] or {}
    variable = manifest["variable"]
    wind_columns = ("eastward_mps", "northward_mps", "from_deg") if variable["id"] == "wind" else ()
    writer.writerow(("frame", "start", "end_exclusive", "calendar", "period",
                     "value", "unit", *wind_columns, "query_lat", "query_lon",
                     "cell_lat", "cell_lon", "model", "member", "grid", "scenario",
                     "variable", "height_m", "source_version", "source_licence", "product_revision"))
    for point in result["values"]:
        frame = frames[point["id"]]
        writer.writerow((point["id"], frame["start"], frame["end"], variable["calendar"],
                         period, point["value"], result["units"],
                         *(point[key] for key in wind_columns), query["lat"], query["lon"],
                         cell.get("lat"), cell.get("lon"), manifest["model"]["id"],
                         manifest["model"]["member"], manifest["model"]["grid_label"],
                         manifest["scenario"]["id"], variable["id"], variable["height_m"],
                         manifest["sources"]["cmip6"]["version"],
                         manifest["sources"]["cmip6"]["licence"], manifest["revision"]))
    return stream.getvalue().encode("utf-8-sig")


def create_app(data_root: Path, web_root: Path):
    @asynccontextmanager
    async def lifespan(app):
        products = {}
        for model, scenario, variable in product_keys():
            try:
                products[model, scenario, variable] = PilotProduct.active(
                    data_root, scenario, model, variable)
            except (OSError, ValueError, KeyError) as error:
                log.warning("Product %s/%s/%s is unavailable: %s", model, scenario, variable, error)
        comparisons = {}
        for variable, models in PRODUCT_MODELS.items():
            comparisons[variable] = {}
            for model in models:
                pair = [products.get((model, scenario, variable)) for scenario in SCENARIOS]
                if pair[0] is not None and pair[1] is not None:
                    comparisons[variable][model] = [period for period in ("annual", "monthly")
                                                    if pair[0].matches_support(pair[1], period)]
        app.state.products = products
        app.state.comparisons = comparisons
        yield

    app = FastAPI(title="TerraDynamics", version=__version__, lifespan=lifespan)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    def product(model, scenario, variable):
        active = app.state.products.get((model, scenario, variable))
        if active is None:
            raise HTTPException(503, detail="PRODUCT_UNAVAILABLE")
        return active

    @app.get("/api/v1/health")
    def health():
        active = next(iter(app.state.products.values()), None)
        return {"ready": active is not None, "revision": active.manifest["revision"] if active else None}

    @app.get("/api/v1/catalog")
    def catalog():
        if not app.state.products:
            raise HTTPException(503, detail="PRODUCT_UNAVAILABLE")
        return {
            "products": [item.manifest for item in app.state.products.values()],
            "comparison_available": "monthly" in app.state.comparisons[DEFAULT_VARIABLE].get(DEFAULT_MODEL, []),
            "comparisons_by_model": app.state.comparisons[DEFAULT_VARIABLE],
            "comparisons_by_variable": app.state.comparisons,
        }

    @app.get("/api/v1/series")
    def series(lat: Annotated[float, Query(ge=-90, le=90)],
               lon: Annotated[float, Query(ge=-180, le=180)],
               scenario: Scenario = DEFAULT_SCENARIO, model: Model = DEFAULT_MODEL,
               period: Period = "monthly", variable: Variable = DEFAULT_VARIABLE,
               format: Literal["json", "csv"] = "json"):
        current = product(model, scenario, variable)
        result = current.series(lat, lon, period)
        if not result["values"]:
            raise HTTPException(404, detail="PERIOD_UNAVAILABLE")
        if format == "csv":
            filename = f"terradynamics-{model.lower()}-{scenario}-{variable}-{period}.csv"
            return Response(point_csv(result, current.manifest, period), media_type="text/csv",
                            headers={"Content-Disposition": f'attachment; filename="{filename}"'})
        return result

    @app.get("/api/v1/frames/{month}.png")
    def frame(month: str, scenario: Scenario = DEFAULT_SCENARIO, model: Model = DEFAULT_MODEL,
              variable: Variable = DEFAULT_VARIABLE, arrows: bool = False):
        current = product(model, scenario, variable)
        if not any(item["id"] == month for item in current.manifest["frames"]):
            raise HTTPException(404, detail="FRAME_UNAVAILABLE")
        return FileResponse(current.path / frame_filename(month, variable, arrows), media_type="image/png")

    @app.get("/api/v1/coastline")
    def coastline():
        current = next(iter(app.state.products.values()), None)
        if current is None:
            raise HTTPException(503, detail="PRODUCT_UNAVAILABLE")
        return FileResponse(current.path / "coastline.geojson", media_type="application/geo+json")

    @app.get("/api/v1/manifest")
    def manifest(scenario: Scenario = DEFAULT_SCENARIO, model: Model = DEFAULT_MODEL,
                 variable: Variable = DEFAULT_VARIABLE):
        filename = f"terradynamics-{model.lower()}-{scenario}-manifest.json"
        if variable == "wind":
            filename = f"terradynamics-{model.lower()}-{scenario}-wind-manifest.json"
        return FileResponse(product(model, scenario, variable).path / "manifest.json",
                            media_type="application/json", filename=filename)

    if (web_root / "index.html").is_file():
        app.mount("/", StaticFiles(directory=web_root, html=True), name="explorer")
    else:
        @app.get("/")
        def web_unavailable():
            raise HTTPException(503, detail="WEB_BUNDLE_UNAVAILABLE; build apps/web with npm")

    return app
