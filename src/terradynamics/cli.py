"""Command-line entry point for acquisition, builds and the local explorer."""

import argparse
import json
from pathlib import Path
from urllib.error import URLError

from .assets import (COMPONENTS, DEFAULT_MODEL, DEFAULT_SCENARIO, DEFAULT_VARIABLE, MODELS,
                     SCENARIOS, fetch_sources, product_keys, source_assets)
from .product import PilotProduct, build_product


def main():
    parser = argparse.ArgumentParser(prog="terra", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    assets = commands.add_parser("asset").add_subparsers(dest="action", required=True)
    plan = assets.add_parser("plan")
    plan.add_argument("--scenario", choices=SCENARIOS)
    plan.add_argument("--model", choices=MODELS)
    plan.add_argument("--variable", choices=COMPONENTS)
    fetch = assets.add_parser("fetch")
    fetch.add_argument("--scenario", choices=SCENARIOS)
    fetch.add_argument("--model", choices=MODELS)
    fetch.add_argument("--variable", choices=COMPONENTS)
    fetch.add_argument("--cache", type=Path, default=Path(".scratch"))

    products = commands.add_parser("product").add_subparsers(dest="action", required=True)
    build = products.add_parser("build")
    build.add_argument("--scenario", choices=(*SCENARIOS, "all"), default="all")
    build.add_argument("--model", choices=(*MODELS, "all"), default="all")
    build.add_argument("--variable", choices=(*COMPONENTS, "all"), default="all")
    build.add_argument("--cache", type=Path, default=Path(".scratch"))
    build.add_argument("--data", type=Path, default=Path("local-data"))
    inspect = products.add_parser("inspect")
    inspect.add_argument("--scenario", choices=SCENARIOS, default=DEFAULT_SCENARIO)
    inspect.add_argument("--model", choices=MODELS, default=DEFAULT_MODEL)
    inspect.add_argument("--variable", choices=COMPONENTS, default=DEFAULT_VARIABLE)
    inspect.add_argument("--data", type=Path, default=Path("local-data"))

    point = commands.add_parser("point")
    point.add_argument("latitude", type=float)
    point.add_argument("longitude", type=float)
    point.add_argument("--scenario", choices=SCENARIOS, default=DEFAULT_SCENARIO)
    point.add_argument("--model", choices=MODELS, default=DEFAULT_MODEL)
    point.add_argument("--variable", choices=COMPONENTS, default=DEFAULT_VARIABLE)
    point.add_argument("--period", choices=("annual", "monthly"), default="monthly")
    point.add_argument("--data", type=Path, default=Path("local-data"))

    serve = commands.add_parser("serve")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--data", type=Path, default=Path("local-data"))
    serve.add_argument("--web", type=Path, default=Path("apps/web/dist"))

    args = parser.parse_args()
    try:
        if args.command == "asset":
            if args.action == "plan":
                items = source_assets(args.scenario, args.model, args.variable)
                result = {"total_bytes": sum(item["bytes"] for item in items.values()), "assets": items}
            else:
                result = {"verified_bytes": fetch_sources(args.cache, args.scenario, args.model, args.variable)}
        elif args.command == "product":
            if args.action == "build":
                keys = product_keys(None if args.scenario == "all" else args.scenario,
                                    None if args.model == "all" else args.model,
                                    None if args.variable == "all" else args.variable)
                if not keys:
                    raise ValueError("No matching source product for the requested model and variable.")
                built = [build_product(args.cache, args.data, scenario, model, variable)
                         for model, scenario, variable in keys]
                result = {"products": [{key: value[key] for key in ("id", "revision", "frames")}
                                       for value in built]}
            else:
                result = PilotProduct.active(args.data, args.scenario, args.model, args.variable).manifest
        elif args.command == "point":
            if not (-90 <= args.latitude <= 90 and -180 <= args.longitude <= 180):
                parser.error("coordinates must lie within [-90, 90] and [-180, 180]")
            result = PilotProduct.active(args.data, args.scenario, args.model, args.variable).series(
                args.latitude, args.longitude, args.period)
            if not result["values"]:
                raise ValueError(f"No {args.period} frames in this prepared product.")
        else:
            if not 1024 <= args.port <= 65535:
                parser.error("the port must be between 1024 and 65535")
            import uvicorn
            from .api import create_app

            uvicorn.run(create_app(args.data, args.web), host="127.0.0.1", port=args.port)
            return
    except (ValueError, KeyError, OSError, URLError) as error:
        parser.exit(1, f"terra: {error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
