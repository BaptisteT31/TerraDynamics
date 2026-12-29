"""Reproduce the paired reference, expanded sample and cell trend diagnostics."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from evaluate_land import DAYS, ROOT, SNAPSHOT, TARGET, historical, rounded, verify_inputs
from terradynamics.assets import MODELS, download_source, sha256
from terradynamics.evaluation import cell_trends, reference_anomalies, score_region
from terradynamics.history import INPUTS

OUTPUT = SNAPSHOT.with_name("sensitivity.json")
PROTOCOL = ROOT / "docs/REFERENCE_SENSITIVITY.md"
ACKNOWLEDGEMENT = (
    "HadCRUT.5.2.0.0 data were obtained from http://www.metoffice.gov.uk/hadobs/hadcrut5 "
    "on 28 December 2026 and are © British Crown Copyright, Met Office 2026, provided under "
    "an Open Government License, http://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
)


def read_reference(path, reader):
    if reader:
        payload = subprocess.check_output([reader, Path(__file__).with_name("read_land.py"), path])
        data = np.frombuffer(payload, dtype="<f8")
    else:
        from read_land import read
        data = read(path)
    return data.reshape(165, 12, 36, 72)


def compare(original, fields, land):
    args = (land, TARGET, DAYS, original["region"], original["start"], original["threshold"])
    station = {k: v for k, v in fields.items() if k != "HadCRUT5"}
    analysis = {k: v for k, v in fields.items() if k != "CRUTEM5"}
    a = score_region(station, *args)
    if any(a[k] != original[k] for k in ("cells", "eligible_cells")) or a["metrics"].keys() != original["metrics"].keys():
        raise ValueError("Protocol 1 support changed")
    for name, result in a["metrics"].items():
        np.testing.assert_allclose(result["annual"], original["metrics"][name]["annual"],
                                   rtol=0, atol=1e-7)
    b = score_region(analysis, *args, reference="HadCRUT5", required_cells=a["cells"])
    c = score_region(analysis, *args, reference="HadCRUT5")
    if b["metrics"]:
        for model in MODELS:
            np.testing.assert_array_equal(a["metrics"][model]["annual"], b["metrics"][model]["annual"])
    for report in (b, c):
        report["trends"] = cell_trends(analysis, report, TARGET, DAYS)
    return {
        "region": a["region"], "start": a["start"], "threshold": a["threshold"],
        "station_trends": cell_trends(station, a, TARGET, DAYS), "paired": b, "expanded": c,
    }


def build(cache, fetch, reader):
    if sha256(SNAPSHOT) != "cb4be85c3ce5b213dca28f25cd38fad280edc460ac4c776805d8e7ebaae0686d":
        raise ValueError("Unexpected protocol 1 revision")
    original = json.loads(SNAPSHOT.read_bytes())
    if verify_inputs(cache, fetch) != original["inputs"]:
        raise ValueError("Unexpected protocol 1 sources")
    extra = INPUTS["had-grid.nc"]
    path = cache / "had-grid.nc"
    if fetch and not path.exists():
        download_source(path, extra)
    if path.stat().st_size != extra["bytes"] or sha256(path) != extra["sha256"]:
        raise ValueError("Unexpected HadCRUT5 revision")
    fields, masks = {}, []
    for name, filename in [("CRUTEM5", "crutem.nc"), ("HadCRUT5", "had-grid.nc")]:
        fields[name], residual = reference_anomalies(read_reference(cache / filename, reader))
        print(name, "reference residual", residual)
    for model in MODELS:
        monthly, mask, _ = historical(cache, model)
        fields[model], _ = reference_anomalies(monthly.reshape(165, 12, 36, 72))
        masks.append(mask)
    land = np.minimum.reduce(masks)
    cases = [compare(r, fields, land) for r in original["reports"]]
    for mode in ("paired", "expanded"):
        print(mode, sum(bool(case[mode]["metrics"]) for case in cases), "available")
    return {
        "protocol": "docs/REFERENCE_SENSITIVITY.md", "protocol_sha256": sha256(PROTOCOL),
        "original_sha256": sha256(SNAPSHOT), "input": extra, "credit": ACKNOWLEDGEMENT,
        "citation": "Morice et al. (2021), https://doi.org/10.1029/2019JD032361",
        "reference": "HadCRUT.5.2.0.0 analysis ensemble mean, monthly K anomalies, standard calendar, "
                     "5 degree land air and ocean surface blend, 1961-1990 rebased to 1995-2014.",
        "dependency": "Shared CRUTEM5 land data. Statistical reconstruction may increase coverage.",
        "method": "Protocol 1 with paired original cells or expanded complete analysis sample. "
                  "Cell slopes in degrees C per decade follow the order of cells in each report.",
        "derived_license": original["derived_license"], "cases": cases,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / ".scratch")
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--reader", help="Optional separate Python executable with h5py and numpy")
    args = parser.parse_args()
    result = build(args.cache, args.fetch, args.reader)
    payload = (json.dumps(rounded(result), allow_nan=False, sort_keys=True, indent=2) + "\n").encode()
    if args.write:
        OUTPUT.write_bytes(payload)
    elif OUTPUT.read_bytes() != payload:
        raise ValueError("Sensitivity snapshot differs")
    print("SHA-256", sha256(OUTPUT))
