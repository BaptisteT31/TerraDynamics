# Historical land air temperature evaluation · 29 December 2026

**Evidence level — external comparison on a restricted sample.** The two historical simulations warm over the primary pooled sample. Their trends straddle the observed trend. Regional differences are larger. A single realization cannot separate forced response error from internal variability. Neither model is qualified here for forecasts or impact decisions.

The [protocol](../docs/HINDCAST_PROTOCOL.md) was committed locally at `db62c01` before inspecting the diagnostic results. The [machine-readable record](../apps/web/src/evaluation.json) contains all 28 selections, including 12 unavailable results. In the explorer, open **Evaluation**. The map shows cells with sufficient land fraction in both models. Teal cells have complete series, orange cells have gaps and grey cells lie outside the selected box. The JSON export includes the selected mask, diagnostic values, annual series, source URLs and checksums. No scientific download is needed to view the record.

## Findings

Linear trends in °C per decade for the 95% land threshold. Coverage is the area of retained cells as a share of the area of eligible cells. Boxes can include land outside the named geographical region. The pooled sample is geographically uneven. It cannot represent the whole Earth or all land.

| Window | Box | Retained / eligible | Area covered | CRUTEM5 | MIROC6 | MPI-ESM1-2-LR |
|---|---|---:|---:|---:|---:|---:|
| 1961–1994 | All | 245 / 549 | 53.2% | 0.1811 | 0.1259 | 0.2200 |
| | Europe | 17 / 17 | 100% | 0.2013 | 0.0233 | 0.3435 |
| | North America | 41 / 47 | 89.4% | 0.2079 | 0.1841 | 0.2764 |
| | East Asia | 32 / 32 | 100% | 0.2059 | 0.0351 | 0.1418 |
| | Australia | 12 / 16 | 75.1% | 0.1439 | 0.3277 | 0.0954 |
| | South America | 25 / 45 | 53.7% | −0.0106 | 0.1899 | 0.1699 |
| | Africa | 9 / 85 | 10.3% | — | — | — |
| 1901–1994 | All | 88 / 549 | 19.3% | — | — | — |
| | Europe | 15 / 17 | 86.7% | 0.0561 | −0.0116 | 0.0926 |
| | North America | 34 / 47 | 76.6% | 0.0529 | 0.0184 | 0.0883 |
| | East Asia | 3 / 32 | 8.5% | — | — | — |
| | Australia | 3 / 16 | 17.9% | — | — | — |
| | South America | 6 / 45 | 12.4% | — | — | — |
| | Africa | 2 / 85 | 2.3% | — | — | — |

The primary pooled mask retains 52.52 million km² from 98.70 million km² eligible. The mean biases of the anomalies are +0.108 °C and −0.014 °C respectively. Annual RMSE is 0.327 °C and 0.307 °C. These statistics describe runs with unsynchronized variability. Recentring separately removes absolute temperature offsets.

| 1961–1994 selection | MIROC6 trend difference [95% interval] | MPI-ESM1-2-LR trend difference [95% interval] |
|---|---:|---:|
| All, 95% | −0.055 [−0.151, +0.046] | +0.039 [−0.052, +0.131] |
| All, 99% | −0.058 [−0.154, +0.044] | +0.033 [−0.063, +0.132] |
| South America, 95% | +0.200 [+0.060, +0.346] | +0.180 [+0.074, +0.285] |
| South America, 99% | +0.235 [+0.091, +0.386] | +0.201 [+0.086, +0.313] |

Differences are model minus CRUTEM5 in °C per decade. The South American discrepancy warrants checking station coverage, independent analyses and additional runs. Raising the land fraction threshold retains 20 of 39 eligible cells there. The two thresholds use overlapping samples. A sensitivity test does not constitute independent replication.

Intervals use paired annual differences and the predeclared five-year circular residual block bootstrap. Their interpretation assumes sufficiently stationary residuals and dependence captured by the blocks. There is no multiple-comparison adjustment. Intervals omit systematic observational, baseline, structural and ensemble uncertainty. Zero inside an interval cannot establish equivalence. Sample changes preclude interpreting a difference between the two windows as acceleration.

## Inputs and rights

The [historical manifest](evaluation_inputs.json) pins 35 inputs. The [scenario manifest](../src/terradynamics/sources.json) supplies 28 metadata, grid and time files. Each input has a URL, size and SHA-256 digest. The upstream CRUTEM5 file may be revised in place. If its digest changes, retain the previous local copy and review a new revision separately.

- [CRUTEM5](https://www.metoffice.gov.uk/hadobs/crutem5/) standard monthly land station analysis, [Osborn et al. (2021)](https://doi.org/10.1029/2019JD032352), original reference 1961–1990. CRUTEM.5.2.0.0 data were obtained from http://www.metoffice.gov.uk/hadobs/crutem5 on 29 December 2026 and are © British Crown Copyright, Met Office 2026, provided under an Open Government License, http://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/
- Tatebe and Watanabe, [MIROC6 historical](https://doi.org/10.22033/ESGF/CMIP6.5603), ESGF, Amon tas v20181212 and fx sftlf v20190311, 128 × 256. [Model description](https://gmd.copernicus.org/articles/12/2727/2019/).
- Wieners et al., [MPI-M MPI-ESM1.2-LR historical](https://doi.org/10.22033/ESGF/CMIP6.6595), ESGF, Amon tas and fx sftlf v20190710, 96 × 192. [Model description](https://doi.org/10.1029/2018MS001400).
- Both CMIP6 products use r1i1p1f1 gn. The pinned Zarr metadata states Creative Commons Attribution ShareAlike 4.0. Derived regional results are released under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The repository includes derived diagnostics and input identities. Raw model and station fields remain outside the repository.

CRUTEM5 is external to these simulations and shares the land component of HadCRUT5. It is not a second independent check of the History product. Historical forcings and model development can draw on observed climate. The evaluation is retrospective and does not establish out-of-sample predictive performance.

## Transformations and numerical evidence

1. Checked January 1850 to December 2014 inclusive, 1,980 months per series, 2 m model air temperature in K, land fraction in %, station anomalies in K, coordinates and month bounds. The station file uses the standard calendar. Historical axes are proleptic Gregorian. MIROC6 historical bounds use Gregorian dates, equivalent over this interval. MPI-M fixed and monthly latitudes differed by up to 1.42 × 10⁻¹⁴ degrees. Grid comparisons use an absolute 10⁻¹⁰ degree tolerance and each field uses its own bounds.
2. Both SSP2-4.5 and SSP5-8.5 children of both models matched historical parent identity, variant, grid, boundary and 1,032 complete months for 2015–2100. The historical end and child start are both 2015-01-01. The parent branch time is 60,265 days since 1850-01-01. Child branch numbers were checked using the original day units retained in time bounds, since the archive can re-encode coordinate hours. This checks metadata and chronology only. No scenario temperatures enter the scores and no physical continuity across that seam is inferred.
3. Remapped by spherical overlap to the 36 × 72 CRUTEM5 grid. Cells with missing overlap, including partial polar support, are excluded. Both remapped land fractions must meet the chosen threshold. Mixed land and ocean cells can still influence simulated air temperature. Station locations can be unrepresentative within a cell.
4. Subtracted separate 1995–2014 means for each calendar month and cell. Maximum absolute residuals in °C were 1.38 × 10⁻¹⁵ for CRUTEM5, 1.68 × 10⁻¹³ for MIROC6, and 1.73 × 10⁻¹³ for MPI. A missing month disqualifies the cell for the entire selection. The minimum sample is five cells and 25% of eligible area.
5. The annual calculation weights monthly regional anomalies by duration. Areas use spherical bounds with radius 6,371 km. A second calculation from the same remapped fields rebuilt the monthly reference, averaged years per cell first and used cosine-latitude weights. Maximum annual difference was 7.99 × 10⁻¹⁵ °C across all available selections. This checks aggregation only. Synthetic tests cover constant preservation, seam overlap, gaps, chronology, fixed masks and known trends.

## Reproduction

Windows, Python 3.13.14, NumPy 2.1.2, cftime 1.6.6.1, numcodecs 0.17.1 and netCDF4 1.7.5.1.post1. Source transfer budget was approximately 250 MB with less than 600 MB of additional disk space planned. Exact pinned total is 250,105,296 bytes, including locally reused scenario files. The rebuild verifies all digests. Network acquisition is opt-in.

```powershell
python -m pip install -e ".[test,evaluation]"
python experiments/evaluate_land.py --fetch
python experiments/evaluate_land.py
python -m unittest discover -s tests -v
npm run build --prefix apps/web
.\Lancer-TerraDynamics.bat --no-browser
py tests/browser_smoke.py --out .scratch/atlas-evaluation
```

The browser check uses a separate Python with Playwright, Chrome and all six prepared local products. The local computation used the existing virtual environment, cached netCDF4 in `.scratch/python`, a single OpenBLAS thread and the script with `--write` for the first snapshot. A second rebuild from cached inputs without `--write` matched the eight-decimal JSON snapshot exactly. The SHA-256 digest with LF line endings is `cb4be85c3ce5b213dca28f25cd38fad280edc460ac4c776805d8e7ebaae0686d`. A clean remote download of the same upstream revision was not tested.

All 23 local Python tests passed, including prepared products. The browser build passed. Chrome 159.0.8154.113 with SwiftShader and WebGL disabled in separate runs exercised selection, insufficient coverage, keyboard inspection, language switching, 360 px layout and JSON download with zero external requests. This does not measure hardware graphics performance. Continuous integration exercises the small snapshot and synthetic fixtures without rebuilding the scientific sources.
