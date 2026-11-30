"""Fetch only the bounded public inputs used in the Phase 0 experiments."""

import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

CMIP = ("https://cmip6-pds.s3.amazonaws.com/CMIP6/ScenarioMIP/MIROC/"
        "MIROC6/ssp245/r1i1p1f1/Amon")
AR6 = ("https://storage.googleapis.com/ar6-lsl-simulations-public-standard/"
       "tide-gauges/full_sample_workflows/wf_1e/ssp245/total-workflow.zarr")
FAIR = ("https://raw.githubusercontent.com/OMS-NetZero/FAIR/v2.2.4/"
        "examples/data/calibrated_constrained_ensemble")
MIB = 1024**2

INPUTS = {"cmip": {}, "ar6": {}, "fair": {}}
for variable in ("tas", "uas", "vas"):
    root = f"{CMIP}/{variable}/gn/v20190627"
    INPUTS["cmip"].update(
        {f"{variable}-{name}.bin": (f"{root}/{key}", limit)
         for name, key, limit in (
             ("data", f"{variable}/1.0.0", 40 * MIB if variable == "tas" else 10 * MIB),
             ("lat", "lat/0", 16384), ("lon", "lon/0", 16384),
             ("time", "time/0", 32768),
         )}
    )
    INPUTS["cmip"][f"{variable}-meta.json"] = (f"{root}/.zmetadata", 200000)

for array in ("lat", "lon", "years", "locations"):
    INPUTS["ar6"][f"ar6-{array}.bin"] = (f"{AR6}/{array}/0", 65536)
INPUTS["ar6"].update({
    "ar6-meta.json": (f"{AR6}/.zmetadata", 200000),
    "ar6-block.bin": (f"{AR6}/sea_level_change/0.1.0", 60 * MIB),
    "ar6-locations.txt": (
        "https://raw.githubusercontent.com/Rutgers-ESSP/IPCC-AR6-Sea-Level-Projections/"
        "main/location_list.txt", 3 * MIB
    ),
})

for name in (
    "calibrated_constrained_parameters_calibration1.4.1.csv",
    "extensions_1750-2500.csv",
    "species_configs_properties_calibration1.4.1.csv",
    "volcanic_solar.csv",
):
    INPUTS["fair"][name] = (f"{FAIR}/{name}", 12 * MIB)


def fetch(path, url, limit, prior, expected):
    if path.is_file() and prior and path.stat().st_size <= limit:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if (digest == prior["sha256"] and prior["url"] == url
                and (expected is None or
                     (digest == expected["sha256"] and url == expected["url"]))):
            return prior

    # A full remote object is fetched only if its advertised size is within its cap.
    with urlopen(Request(url, method="HEAD"), timeout=20) as reply:
        declared = int(reply.headers.get("Content-Length", 0))
    if not 0 < declared <= limit:
        raise ValueError(f"{path.name}: advertised {declared} bytes, cap {limit}")
    partial = path.with_suffix(path.suffix + ".part")
    digest = hashlib.sha256()
    size = 0
    try:
        with urlopen(url, timeout=30) as reply, partial.open("wb") as target:
            for block in iter(lambda: reply.read(1024 * 1024), b""):
                size += len(block)
                if size > declared or size > limit:
                    raise ValueError(f"{path.name}: transfer exceeds advertised size")
                digest.update(block)
                target.write(block)
        if size != declared:
            raise ValueError(f"{path.name}: {size} bytes received, expected {declared}")
        if expected and (url != expected["url"] or digest.hexdigest() != expected["sha256"]):
            raise ValueError(f"{path.name}: source differs from the Phase 0 manifest")
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)
    return {"url": url, "bytes": size, "sha256": digest.hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=INPUTS)
    parser.add_argument("--out", type=Path, default=Path(".scratch"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    manifest_path = args.out / f"{args.group}-inputs.json"
    records = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    baseline = Path(__file__).with_name("results") / manifest_path.name
    expected = json.loads(baseline.read_text()) if baseline.exists() else {}
    for name, (url, limit) in INPUTS[args.group].items():
        records[name] = fetch(args.out / name, url, limit, records.get(name), expected.get(name))
        print(f"{name}: {records[name]['bytes']:,} bytes", flush=True)
        temporary = manifest_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
        temporary.replace(manifest_path)


if __name__ == "__main__":
    main()
