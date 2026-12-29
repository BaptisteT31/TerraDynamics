# How much does a historical trend change across runs?

29 December 2026 · [Protocol 3](../docs/ENSEMBLE_PROTOCOL.md) · [Results and sources](../apps/web/src/members.json)

**The choice of realization affects the conclusion.** In the original 1961–1994 station sample, the first MPI run warmed faster than CRUTEM5. The average of its first five runs warmed more slowly. Both models have runs on either side of the observed trend. Neither result establishes forecast skill.

## Trends in °C per decade

All rows require at least 95% land in both model masks. Each model column gives the mean slope, the full range of the five fitted slopes and the count strictly above the reference. The pooled sample is geographically uneven. It is not a global mean.

| Sample | Reference | MIROC6 | MPI-ESM1-2-LR |
|---|---:|---|---|
| All, CRUTEM5, 1961–1994, 245 cells | +0.181 | +0.114 [−0.025, +0.205] · 1/5 | +0.140 [+0.014, +0.236] · 2/5 |
| Europe, CRUTEM5, 1961–1994, 17 cells | +0.201 | +0.110 [−0.222, +0.414] · 2/5 | +0.154 [−0.052, +0.344] · 3/5 |
| South America, CRUTEM5, 1961–1994, 25 cells | −0.011 | +0.075 [−0.115, +0.190] · 4/5 | +0.142 [+0.060, +0.216] · 5/5 |
| South America, expanded HadCRUT5, 1961–1994, 45 cells | +0.020 | +0.084 [−0.064, +0.176] · 4/5 | +0.137 [+0.049, +0.179] · 5/5 |
| All, expanded HadCRUT5, 1901–1994, 395 cells | +0.056 | +0.040 [+0.033, +0.047] · 0/5 | +0.072 [+0.057, +0.089] · 5/5 |

The South America box retains 53.73% of eligible cell area in the station sample. All five MPI trends exceed that reference and the expanded reference on their respective masks. One MIROC6 realization lies below each. This complements the [coverage sensitivity study](REFERENCE_SENSITIVITY.md). The studies share observations, runs and regional definitions.

For 1901–1994, coverage prevents a pooled station result. The expanded analysis includes statistically reconstructed cells. It cannot count as new station evidence. Each five-run subset samples only part of within-model variability. Shared model structure, historical forcings, reference uncertainty, limited sampling and related observations preclude probabilistic interpretation or formal attribution.

## Reading the explorer

The two model panels share a horizontal scale. A dot is one fitted trend, the thick segment spans the first and third quartiles, and the vertical mark shows the selected reference trend. Click a dot or use the run selector to inspect an annual sequence. The band spans the five annual values at each date. Different members can define its edges in different years. The table under the chart lists each fitted trend. The map of cell differences, original bootstrap intervals and coverage sensitivity table remain explicitly scoped to r1i1p1f1.

The JSON export identifies the active sample and plotted run, the five annual series per model, slopes, mean, standard deviation, linear quartiles and sign counts, together with the original comparison, coverage sensitivity and source inventories. The mean is equally weighted within each model. There is no pooled mean across models.

## Inputs and checks

The [design](../docs/ENSEMBLE_PROTOCOL.md) was fixed at commit `4825973` before scoring additional members. It extends the [historical study](LAND_EVALUATION.md). All ten historical runs use the first five realization indices with initialization, physics and forcing indices fixed at 1. No additional member has been joined to a scenario.

- [MIROC6 historical](https://doi.org/10.22033/ESGF/CMIP6.5603), Tatebe and Watanabe, MIROC, v20181212, 128 × 256.
- [MPI-ESM1.2-LR historical](https://doi.org/10.22033/ESGF/CMIP6.6595), Wieners et al., MPI-M, v20190710, 96 × 192.
- [Original files](evaluation_inputs.json) and [88 additional inputs](member_inputs.json) include URLs, sizes and SHA-256 digests. Source metadata declares CC BY-SA 4.0. The transformed results are shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). [CRUTEM5 and HadCRUT5 credits and OGL terms](../README.md#licence-and-source-attribution) apply to the observational inputs.

Verified historical identity, variant and realization index, Amon tas in K at 2 m, native gn grid, bounds and 1,980 months from January 1850 to December 2014 per run. The proleptic Gregorian coordinates and modern Gregorian bounds align. Spherical overlap maps the data to 5° cells. The largest absolute monthly climatology residual after per-member 1995–2014 centring was below 1.74 × 10⁻¹³ °C. Used the fixed cells published in protocols 1 and 2, area weights and calendar days. No changes were made to the original sample.

For each model, the slope of the mean series agreed with the mean slope to 1e-8 °C per decade. All first-run annual series reproduced the original eight-decimal values. The test suite independently fits the 600 stored member series using polynomial least squares. The 60 available selections are 16 station, 16 paired and 28 expanded. Overlapping windows, thresholds and samples are not independent replicates.

## Reproduction and resources

The additional raw data total 945,696,623 bytes. The original temperature assets used here total 236,427,167 bytes. Allow at least 1.5 GB of disk from a fresh checkout for this calculation, excluding dependencies. Source files remain in the ignored cache. The existing protocol 1 and 2 snapshots supply the masks and reference trends with pinned digests. To regenerate them separately, follow their respective records.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
python experiments/evaluate_members.py --fetch
python experiments/evaluate_members.py
python -m unittest discover -s tests -v
npm run build --prefix apps/web
py tests/browser_smoke.py --out .scratch/atlas-members-final
```

Local test environment was Windows, Python 3.13.14, NumPy 2.1.2, cftime 1.6.6.1 and numcodecs 0.17.1. Acquisition used the CMIP6 public S3 inventory and verified the sizes before recording the digests. The first run used `--write`. A second offline calculation from the pinned cache matched SHA-256 `f0775bd60cf227e99f36f58e6d3cd45207b1e975534f1fa032703c9d0a66d990`. The clean network acquisition path was not independently repeated.

All 28 Python tests passed locally, including the six prepared atlas products. The synthetic controls cover known slopes, ties, sample spread, incorrect membership and a missing reference month. The web build passed with large chunk warnings for the lazy evaluation and Cesium modules. The evaluation browser checks cover member selection, the annual chart, unsupported selections, JSON export and a 360 px viewport.
