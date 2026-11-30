"""Exercise FaIR with eight configurations from its upstream calibration example."""

import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter

import fair
import numpy as np
import pandas as pd
from fair import FAIR
from fair.interface import fill, initialise
from fair.io import read_properties

SCENARIOS = ["low", "high-extension"]


def run_trial(root):
    species_file = root / "species_configs_properties_calibration1.4.1.csv"
    params_file = root / "calibrated_constrained_parameters_calibration1.4.1.csv"
    configs = pd.read_csv(params_file, index_col=0).head(8)
    model = FAIR(ch4_method="Thornhill2021")
    model.define_time(1750, 2101, 1)
    model.define_scenarios(SCENARIOS)
    model.define_configs(configs.index.tolist())
    species, properties = read_properties(filename=species_file)
    model.define_species(species, properties)
    model.allocate()
    model.fill_from_csv(
        emissions_file=str(root / "extensions_1750-2500.csv"),
        forcing_file=str(root / "volcanic_solar.csv"),
    )
    for specie in ("Volcanic", "Solar"):
        scale = configs[f"forcing_scale[{specie}]"].to_numpy()
        fill(model.forcing, model.forcing.sel(specie=specie) * scale, specie=specie)
    model.fill_species_configs(str(species_file))
    model.override_defaults(str(params_file))
    initialise(model.concentration, model.species_configs["baseline_concentration"])
    for array in (model.forcing, model.temperature, model.cumulative_emissions,
                  model.airborne_emissions, model.ocean_heat_content_change):
        initialise(array, 0)
    start = perf_counter()
    model.run(progress=False)
    return model, configs.index.tolist(), (perf_counter() - start) * 1000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".scratch"))
    args = parser.parse_args()
    runs = []
    end_to_end = []
    for _ in range(5):
        start = perf_counter()
        model, config_ids, run_ms = run_trial(args.root)
        runs.append(run_ms)
        end_to_end.append((perf_counter() - start) * 1000)
    co2 = model.concentration.sel(timebounds=2100, specie="CO2")
    temp = model.temperature.sel(layer=0)
    start_year, end_year = 1850, 1900
    historical_bounds = temp.sel(timebounds=slice(start_year, end_year + 1)).values
    baseline = ((historical_bounds[:-1] + historical_bounds[1:]) / 2).mean(axis=0)
    anomaly = (temp.sel(timebounds=2100).values + temp.sel(timebounds=2101).values
               ) / 2 - baseline
    assert np.isfinite(anomaly).all() and np.isfinite(co2).all()
    assert np.all(co2.sel(scenario="high-extension") > co2.sel(scenario="low"))
    assert np.all(anomaly[1] > anomaly[0])
    result = {
        "fair_version": fair.__version__,
        "calibration": "1.4.1",
        "scenarios": SCENARIOS,
        "scenario_status": "upstream illustrative draft extensions",
        "config_ids": config_ids,
        "reference_period": "1850-1900",
        "temperature_anomaly_2100_c_median": np.median(anomaly, axis=1).tolist(),
        "co2_at_2100_boundary_ppm_median": co2.median("config").values.tolist(),
        "run_first_ms": round(runs[0], 3),
        "run_repeat_median_ms": round(median(runs[1:]), 3),
        "configure_and_run_repeat_median_ms": round(median(end_to_end[1:]), 3),
    }
    (args.root / "fair-results.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
