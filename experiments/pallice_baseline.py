"""Inventory PSMSL 466 baseline coverage and check the published SHOM RAM sign."""

import argparse
from calendar import monthrange
from datetime import date
import hashlib
import json
from pathlib import Path
from statistics import mean

FROM, THROUGH = 1995, 2014


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def baseline(path):
    slots = {date(y, m, 1) for y in range(FROM, THROUGH + 1) for m in range(1, 13)}
    observed = {}
    seen = set()
    for line in path.read_text().splitlines():
        fraction, height, missing, flag = (field.strip() for field in line.split(";"))
        position = float(fraction)
        year = int(position)
        if not FROM <= year <= THROUGH:
            continue
        month = round((position - year) * 12 + 0.5)
        when = date(year, month, 1)
        if when in seen:
            raise ValueError(f"Duplicate PSMSL month {when}")
        seen.add(when)
        amount = int(height)
        if amount != -99999:
            observed[when] = (amount, int(missing), flag)

    complete = {when: record[0] for when, record in observed.items()
                if record[1] == 0 and record[2] == "000"}
    weights = {when: monthrange(when.year, when.month)[1] for when in complete}
    average = sum(value * weights[when] for when, value in complete.items()) / sum(weights.values())
    return {
        "expected_months": len(slots),
        "available_months": len(observed),
        "complete_unflagged_months": len(complete),
        "missing_months": [when.isoformat()[:7] for when in sorted(slots.difference(observed))],
        "available_but_excluded_from_complete_months": [
            {"month": when.isoformat()[:7], "missing_days": record[1], "flag": record[2]}
            for when, record in sorted(observed.items()) if when not in complete
        ],
        "available_months_equal_weight_mm_rlr": round(mean(record[0] for record in observed.values()), 3),
        "complete_months_day_weighted_mm_rlr": round(average, 3),
    }


def ram_check(path):
    source = json.loads(path.read_text())
    feature, = source["features"]
    values = feature["properties"]
    if values["site"] != "La Rochelle - La Pallice" or values["reference"] != "IGN69":
        raise ValueError("Unexpected SHOM site or datum")
    if abs(values["rf_ref"] - values["rf_zh"] - values["zh_ref"]) > 0.0005:
        raise ValueError("Inconsistent SHOM vertical sign")
    return {
        "site": values["site"],
        "ram_site_id": values["pgid"],
        "reference": values["reference"],
        "benchmark": values["rf"],
        "benchmark_year": values["date_rf"],
        "benchmark_height_above_chart_datum_m": values["rf_zh"],
        "benchmark_height_ign69_m": values["rf_ref"],
        "chart_datum_ign69_m": values["zh_ref"],
        "characteristic_mean_sea_level_above_chart_datum_m": values["nm"],
        "characteristic_mean_sea_level_ign69_m": round(values["nm"] + values["zh_ref"], 3),
        "retrieved_feature_time": source["timeStamp"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".scratch"))
    args = parser.parse_args()
    gauge = args.root / "psmsl-466.rlrdata"
    ram = args.root / "shom-ram-la-pallice.json"
    result = {
        "baseline_period": [FROM, THROUGH],
        "psmsl_station": 466,
        "PSMSL_rlr": baseline(gauge),
        "SHOM_ram": ram_check(ram),
        "input_sha256": {file.name: digest(file) for file in (gauge, ram)},
        "mapping_status": "unavailable: RLR to IGN69 common benchmark and effective epoch open",
    }
    (args.root / "pallice-audit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
