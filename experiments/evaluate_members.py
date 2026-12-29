"""Protocol 3. Rebuild historical member results from the fixed protocol 1 and 2 samples."""
import argparse
import json
from pathlib import Path

import numpy as np

from evaluate_land import DAYS, ROOT, SNAPSHOT, TARGET, check_grid, metadata, rounded
from terradynamics.assets import MODELS, download_source, sha256
from terradynamics.climate import load_months, read_block, read_month_axis
from terradynamics.ensemble import annual_sample, summarize
from terradynamics.evaluation import reference_anomalies, remap, remap_weights

OUTPUT = SNAPSHOT.with_name("members.json")
SENSITIVITY = SNAPSHOT.with_name("sensitivity.json")


def verify(cache, fetch):
    if (sha256(SNAPSHOT) != "cb4be85c3ce5b213dca28f25cd38fad280edc460ac4c776805d8e7ebaae0686d"
            or sha256(SENSITIVITY) != "e32e030e6722eed015e35276d6beb79eba128158db9a5f75f8cb432401e1778e"):
        raise ValueError("Unexpected baseline or mask revision")
    station = json.loads(SNAPSHOT.read_bytes())
    sensitivity = json.loads(SENSITIVITY.read_bytes())
    extras = json.loads(Path(__file__).with_name("member_inputs.json").read_bytes())
    sources = {name: asset for name, asset in station["inputs"].items()
               if name.startswith("eval-") and "-tas-" in name}
    if fetch:
        cache.mkdir(parents=True, exist_ok=True)
    for name, asset in {**sources, **extras}.items():
        path = cache / name
        if fetch and not path.exists():
            download_source(path, asset)
        if path.stat().st_size != asset["bytes"] or sha256(path) != asset["sha256"]:
            raise ValueError(f"{name}: wrong revision")
    return station, sensitivity, extras


def decode(cache, model, number, original_grid):
    member = f"r{number}i1p1f1"
    prefix = f"eval-{model}-tas" if number == 1 else f"ensemble-{model}-r{number}"
    meta, native = metadata(cache, prefix, model, "historical", member=member)
    check_grid(native, original_grid)
    source = meta[".zattrs"]
    if ((int(source["realization_index"]), source["table_id"], source["variable_id"])
            != (number, "Amon", "tas") or meta["height/.zattrs"]["units"] != "m"
            or read_block(cache, meta, "height", prefix + "-height.bin").item() != 2):
        raise ValueError(f"{prefix}: inconsistent member, table or height")
    selected, _, days, clock = read_month_axis(cache, meta, prefix, 1850, 2014)
    np.testing.assert_array_equal(days, DAYS.ravel())
    if clock != "proleptic_gregorian" or meta["tas/.zarray"]["shape"][0] != 1980:
        raise ValueError(f"{prefix}: unexpected calendar or duration")
    weights = remap_weights(TARGET, native)
    monthly = load_months(cache, meta, prefix, selected)
    remapped = np.concatenate([remap(block, weights) for block in np.array_split(monthly, 33)])
    anomalies, residual = reference_anomalies(remapped.reshape(165, 12, 36, 72))
    print(model, member, "reference residual", residual, flush=True)
    return member, anomalies


def build(cache, fetch):
    station, sensitivity, extras = verify(cache, fetch)
    selections = []
    for a, case in zip(station["reports"], sensitivity["cases"], strict=True):
        for mode, report in [("station", a), ("paired", case["paired"]), ("expanded", case["expanded"])]:
            if not report["metrics"]:
                continue
            reference = "CRUTEM5" if mode == "station" else "HadCRUT5"
            info = {k: report[k] for k in ("region", "start", "end", "threshold", "count")}
            info.update(mode=mode, reference=reference, observed=report["metrics"][reference]["trend"],
                        models={})
            selections.append((report, info))
    for model in MODELS:
        _, original = metadata(cache, f"eval-{model}-tas", model, "historical")
        runs = [{} for _ in selections]
        for number in range(1, 6):
            name, values = decode(cache, model, number, original)
            for record, (report, _) in zip(runs, selections, strict=True):
                annual = annual_sample(values, TARGET, DAYS, report)
                if number == 1:
                    np.testing.assert_allclose(annual, report["metrics"][model]["annual"], rtol=0, atol=1e-7)
                record[name] = annual
            del values
        for record, (report, info) in zip(runs, selections, strict=True):
            result = summarize(record, info["observed"])
            np.testing.assert_allclose(result["members"]["r1i1p1f1"]["trend"],
                                       report["metrics"][model]["trend"], rtol=0, atol=1e-7)
            info["models"][model] = result
    return {
        "protocol": "docs/ENSEMBLE_PROTOCOL.md", "protocol_sha256": sha256(ROOT / "docs/ENSEMBLE_PROTOCOL.md"),
        "parents": {p.name: sha256(p) for p in (SNAPSHOT, SENSITIVITY)},
        "scope": "CMIP6 historical Amon tas at 2 m (K), gn, 1850-2014. Five runs per model. No SSP pairing.",
        "method": "Protocol 1 remapping and monthly anomalies vs each run's 1995-2014. "
                  "Protocol 2 fixed samples. Annual anomalies in degrees C. Slopes in degrees C per decade. "
                  "Differences relative to stored eight-decimal reference trends. Linear quantiles 0/25/50/75/100.",
        "calendar": "proleptic_gregorian, Gregorian bounds for MIROC6",
        "limits": "Within-model sample spread only. No predictive probabilities or confidence limits.",
        "additional_inputs": extras, "derived_license": station["derived_license"],
        "cases": [info for _, info in selections],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / ".scratch")
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = build(args.cache, args.fetch)
    payload = (json.dumps(rounded(result), allow_nan=False, sort_keys=True, indent=2) + "\n").encode()
    if args.write:
        OUTPUT.write_bytes(payload)
    elif OUTPUT.read_bytes() != payload:
        raise ValueError("Member snapshot differs")
    print("SHA-256", sha256(OUTPUT))
