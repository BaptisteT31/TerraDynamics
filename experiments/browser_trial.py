"""Run render spikes in Chrome and record timings and screenshots."""

import argparse
import json
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".scratch"))
    parser.add_argument("--chrome", type=Path)
    parser.add_argument("--passes", type=int, default=3)
    parser.add_argument("--software", action="store_true")
    parser.add_argument("--wind-renderer", choices=("canvas", "webgl"), default="webgl")
    parser.add_argument("--particles", type=int, default=5000)
    args = parser.parse_args()
    if args.passes < 1 or not 1 <= args.particles <= 20000:
        parser.error("Use positive passes and 1 to 20000 particles")
    root = args.root
    window = {"width": 960, "height": 655}
    html = Path(__file__).with_name("render_trial.html").resolve().as_uri()
    with np.load(root / "wind.npz") as data:
        wind = {key: data[key].ravel().tolist() for key in ("lat", "lon", "u", "v")}
    wind.update(renderer=args.wind_renderer, count=args.particles)
    with np.load(root / "coast.npz") as data:
        dem, mask = data["dem"], data["mask"]
        terrain = {
            "size": dem.shape[0],
            "dem": [float(x) if np.isfinite(x) else None for x in dem.ravel()],
            "mask": mask.ravel().tolist(),
            "level": float(data["level"]),
        }

    with sync_playwright() as runtime:
        flags = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] if args.software else []
        browser = runtime.chromium.launch(
            executable_path=str(args.chrome) if args.chrome else None,
            channel=None if args.chrome else "chrome",
            headless=True,
            timeout=15000,
            args=flags,
        )
        result = {"browser": browser.version, "viewport": window,
                  "explicit_software_rendering": args.software}
        for name, payload in (("wind", wind), ("terrain", terrain)):
            runs = []
            for _ in range(args.passes):
                page = browser.new_page(viewport=window)
                page.goto(html, wait_until="load")
                runs.append(page.evaluate(f"(data) => window.{name}Trial(data)", payload))
                page.screenshot(path=root / f"{name}-trial.png", animations="disabled")
                page.close()
            result[name] = runs
        browser.close()
    file = root / f"browser-{args.wind_renderer}-{args.particles}-results.json"
    file.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
