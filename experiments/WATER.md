# Water-equivalent precipitation and marine temperature

## Numerical verification of precipitation

Four CMIP6 ScenarioMIP products use the native Amon `pr` fields of MIROC6 (v20190627, Gregorian, 128 × 256) and MPI-ESM1-2-LR (v20190710, proleptic Gregorian, 96 × 192). Each uses r1i1p1f1, gn, SSP2-4.5 or SSP5-8.5. The [archive manifest](../src/terradynamics/sources.json) pins URLs, sizes and SHA-256 digests. Source metadata and citations accompany each product manifest. The producers declare [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

The model supplies a time-mean flux in kg m⁻² s⁻¹. Multiply by each CF interval in seconds in double precision. One kilogram per square metre is one millimetre of water equivalent, including solid precipitation. Require twelve months for each annual sum. A missing value leaves the corresponding annual cell unavailable. Negative or infinite rates fail preparation. Retain all 86 annual totals from 2015 through 2100 and the twelve monthly totals in 2100. Global means use native cell areas. Differences are SSP5-8.5 minus SSP2-4.5 in mm within each model. Only the colour scale saturates.

The [independent calendar check](check_precipitation.py) decodes the original monthly dates, computes Gregorian month lengths with Python's calendar library and adds the individual amounts sequentially. It shares the source reader with preparation. On 29 December 2026 the maximum absolute difference over 10,035,200 prepared values was 0 mm. The twelve monthly amounts in 2100 also summed to the corresponding annual amount in every cell within 10⁻⁸ mm.

| Area mean in 2100, mm | SSP2-4.5 | SSP5-8.5 |
|---|---:|---:|
| MIROC6 | 1191.50 | 1205.38 |
| MPI-ESM1-2-LR | 1064.72 | 1085.79 |

This verifies time integration. No historical precipitation observations were used. A single projected year is subject to internal variability. Monthly means cannot recover individual storms or daily extremes.

## Historical sea surface temperature

[Protocol 4](../docs/OCEAN_PROTOCOL.md) fixes the regions, sampling, geometric exclusions and scores. The [offline report](../apps/web/src/ocean.json) contains every selected cell, the geometrically eligible cells, blocked targets, inputs and annual series. Its SHA-256 is `24a48db7786c2542a2d49fe59344251b4d8df4cf2bacaad491f7d4cc966ad9f5`. The [input inventory](ocean_inputs.json) pins all 39 objects.

- Historical Omon `tos` in °C and Ofx `areacello` in m², r1i1p1f1 gn. [MIROC6](https://doi.org/10.22033/ESGF/CMIP6.5603) v20181212 and v20190311 respectively, 256 × 360, Gregorian. [MPI-ESM1-2-LR](https://doi.org/10.22033/ESGF/CMIP6.6595) v20190710, 220 × 256, proleptic Gregorian.
- HadSST.4.2.0.0 data were obtained from [the Met Office](https://www.metoffice.gov.uk/hadobs/hadsst4/) on 29 December 2026 and are © British Crown Copyright, Met Office 2026, provided under an [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). [Kennedy et al. (2019)](https://doi.org/10.1029/2018JD029867) and [Sandford and Rayner (2026)](https://doi.org/10.1002/joc.70388). Monthly median anomalies in K on 36 × 72 cells, standard calendar. Anomaly increments have the same numerical value in °C. The combined derived report is licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- The model surface layer and ship and buoy samples differ in depth and spatial support. The comparison uses 5° targets with 95–105% wet area support in both models. Native polygon overlap is approximate. Both remaps preserved a constant within 10⁻⁸. Geometry checks rejected 142 MPI cells and blocked 41 target cells, with no MIROC6 exclusions. These targets are excluded from the eligible denominator.
- Use only dates available in all three series for each cell. Centre each calendar month against 1995–2014. Cell climatologies closed within 10⁻⁶ °C. Compute area-weighted monthly anomalies, day-weighted annual anomalies and least-squares trends over 1961–1994. The table shows the matched-month sample and a sensitivity check requiring every month in 1961–2014. A dash means insufficient support.

| Domain | Retained / eligible | HadSST4 | MIROC6 | MPI | Complete records | HadSST4 | MIROC6 | MPI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 50°S–50°N | 577 / 862 | 0.136 | 0.052 | 0.100 | 344 | 0.108 | 0.044 | 0.093 |
| North Atlantic | 66 / 66 | 0.111 | 0.085 | 0.060 | 65 | 0.111 | 0.085 | 0.059 |
| South Atlantic | 40 / 54 | 0.205 | 0.008 | 0.147 | 15 | 0.186 | 0.017 | 0.182 |
| North Pacific | 93 / 94 | −0.002 | −0.028 | 0.102 | 79 | −0.028 | −0.044 | 0.103 |
| Equatorial Pacific | 12 / 20 | — | — | — | 0 | — | — | — |
| Indian Ocean | 46 / 56 | 0.165 | 0.105 | 0.067 | 18 | 0.169 | 0.099 | 0.072 |

Trends are in °C per decade. For the matched 50°S–50°N sample, model minus reference trend differences were −0.084 [−0.135, −0.032] and −0.035 [−0.069, −0.002] respectively. Annual anomaly RMSE was 0.192 °C and 0.134 °C. The 95% intervals use paired five-year circular residual blocks, 2,000 replicates, seed 1850. They omit systematic measurement errors, the HadSST ensemble spread, sensitivity to the reference period and variability across model runs.

The matched sample covers 69.3% of geometrically eligible area in the band, falling to 40.4% for complete records. Changing coverage changes the observed slope. The equatorial Pacific reaches only 66.7% in its least sampled month, below the 70% gate. No missing month is reconstructed. One realization per model and this restricted open-ocean sample cannot establish a global ranking, predictive skill for a site or suitability for future impact assessment.

## Reproduction

Local checks passed on 29 December 2026 with 34 Python tests including prepared products. Chrome 159.0.8154.113 completed the offline browser checks with SwiftShader and with WebGL disabled. Both recorded zero external requests. The browser checks include matched and strict samples, insufficient coverage, report download, mobile layout and switching between annual and monthly precipitation.

Windows, CPython 3.13.14, NumPy 2.1.2, Shapely 2.1.2, netCDF4 1.7.5.1.post1. Budget before acquisition was about 1 GB of transfers and 2 GB of extra disk space with an existing atlas. Pinned payloads total 349,700,895 bytes for precipitation and 641,404,792 bytes for marine evaluation. Raw caches and prepared projection products stay local. The marine archive is only needed to recompute the report. Source updates with different checksums must be treated as new revisions.

From the repository root with the virtual environment active and web dependencies installed, run

```powershell
python -m pip install -e ".[test,evaluation,browser]"
terra asset plan --variable pr
terra asset fetch --variable pr
terra product build --variable pr
python experiments/check_precipitation.py
$env:OPENBLAS_NUM_THREADS = "1"
python experiments/evaluate_ocean.py --fetch
python experiments/evaluate_ocean.py
python -m unittest discover -s tests -v
npm.cmd run build --prefix apps/web
```

The marine command compares the computed JSON byte for byte with the published snapshot. Use `--write` only when intentionally regenerating a reviewed snapshot. Synthetic tests cover calendar lengths, invalid fluxes, missing months, a split at 180°, rejected geometry, matched dates and insufficient coverage. Offline checks recompute slopes and errors from the bundled annual data. Tests of prepared projections require all four local precipitation products. After restarting the server with the updated products, run `python tests/browser_smoke.py --out .scratch/atlas-water` in a second terminal for the Chrome checks.
