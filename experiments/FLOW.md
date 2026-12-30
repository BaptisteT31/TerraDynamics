# Monthly circulation and historical precipitation

Local record, 30 December 2026. The atlas ships [49 derived files and a manifest](../apps/web/public/flow/manifest.json). The [39 input objects](flow_inputs.json) carry byte counts, URLs and SHA-256 digests. Source archives remain outside Git. The three products have separate time axes.

## Historical precipitation

[Protocol 5](../docs/RAIN_PROTOCOL.md) was fixed in 33a0e53 and clarified in bff28d7 before calculating scores. The [machine-readable assessment](../apps/web/public/flow/rain.json) contains the protocol digest, inputs, checks, cell indices, annual totals, monthly climatologies and errors for each period. The [registry](../docs/MODEL_REGISTRY.md) separates numerical verification, reference comparison and use-case validation.

### Inputs and scope

- NOAA PSL, Boulder, Colorado, USA provided the [monthly GPCP v2.3 precipitation analysis](https://psl.noaa.gov/data/gridded/data.gpcp.html). [Adler et al., NOAA CDR](https://doi.org/10.7289/V56971M6). This merged satellite and gauge reference uses a 72 × 144 grid, 2.5°, standard calendar, mm/day. Estimates are subject to observation and retrieval uncertainty.
- [Tatebe and Watanabe, MIROC6 historical](https://doi.org/10.22033/ESGF/CMIP6.5603), v20181212, 128 × 256, and [Wieners et al., MPI-ESM1.2-LR historical](https://doi.org/10.22033/ESGF/CMIP6.6595), v20190710, 96 × 192. Both use Amon pr, gn, r1i1p1f1, proleptic Gregorian coordinates. MIROC6 uses Gregorian bounds, identical in this interval. Multiply kg m⁻² s⁻¹ by 86,400 for mm/day.
- Each month from January 1979 to December 2014 was averaged by spherical overlap onto the same 5° grid. Use the same complete cells across all 432 months and all three sources. Rectangles include land and ocean. The Pacific region crosses the date line. Annual accumulation uses calendar days, including leap days.
- All 433 GPCP consecutive month starts matched. One published interval end differs by one day in February 2000. Using 29 days instead of 28 adds 0.0795 mm/year to the 36-year reference mean for 60°S–60°N. The code only accepts the documented exception. The original source is unchanged.

### Measured results

Mean annual totals in mm/year, area weighted. Every eligible 5° cell passed the stated common support requirement.

| Domain | Cells | GPCP | MIROC6 | MPI-ESM1-2-LR |
|---|---:|---:|---:|---:|
| 60°S–60°N | 1,728 | 1,059.05 | 1,243.46 | 1,114.25 |
| Europe | 50 | 864.13 | 778.10 | 727.68 |
| Sahel | 22 | 436.90 | 511.52 | 241.43 |
| South Asia | 35 | 1,390.95 | 1,653.12 | 1,360.90 |
| Equatorial Pacific | 56 | 1,496.18 | 1,957.71 | 1,367.23 |

| 60°S–60°N | Bias in mm/year | Seasonal RMSE in mm/day | Spatial RMSE in mm/year |
|---|---:|---:|---:|
| MIROC6 | +184.42 | 0.508 | 353.18 |
| MPI-ESM1-2-LR | +55.20 | 0.155 | 451.04 |

The area mean and seasonal cycle favor MPI-ESM1-2-LR for this sample. Its spatial error is larger, since regional errors can cancel in the mean. Both models are dry relative to GPCP in the European box. For the broad band, biases in 1979–1996 and 1997–2014 respectively are +184.42 and +184.42 for MIROC6 at this precision, +54.70 and +55.70 for MPI-ESM1-2-LR. One realization per model and one reference leave internal variability and reference uncertainty unresolved. No skill claim follows for daily extremes, local rainfall or future scenarios.

Numerical checks covered constant preservation, independent native versus regridded area means across 60°S–60°N (largest difference 2.18 × 10⁻¹⁴ mm/day across 1,296 comparisons), fixed masks, calendar lengths and consistency of annual and seasonal totals. Synthetic tests include missing months and insufficient coverage.

## Circulation

**Pressure.** MIROC ScenarioMIP MIROC6 Amon psl v20190627, r1i1p1f1 gn, [SSP2-4.5](https://furtherinfo.es-doc.org/CMIP6.MIROC.MIROC6.ssp245.none.r1i1p1f1) and [SSP5-8.5](https://furtherinfo.es-doc.org/CMIP6.MIROC.MIROC6.ssp585.none.r1i1p1f1). Check each of the 12 Gregorian months in 2100 against the corresponding 10 m wind input, including time bounds and the 128 × 256 native grid. Divide mean sea-level pressure in Pa by 100. ContourPy traces 4 hPa intervals on a cyclic longitude axis, split at ±180°, rounded to 0.001°. These monthly means cannot resolve individual storms. The overlay is unavailable for scenario differences or incompatible wind inputs.

**Ocean.** The selected catalogue lacked matching paired near-surface current fields for the MIROC6 wind scenarios. The independent [NOAA AOML Global Drifter Program v3.10](https://erddap.aoml.noaa.gov/gdp/erddap/griddap/drifter_monthlymeans.html) climatology uses observations through 28 February 2023. [Laurindo, Mariano and Lumpkin (2017)](https://doi.org/10.1016/j.dsr.2017.04.009). Twelve climatological months have no scenario or individual year. Transpose U and V in m/s from longitude × latitude, then average the four paired estimates in each 2 × 2 block by spherical area. Any missing pair masks the block. The 632 × 1,440 grid becomes 316 × 720, 73°S–85°N, west edge 180°W, spacing 0.5°. Signed little-endian 16-bit components use 0.0001 m/s per count and −32768 for missing data. Pixel colors and point speed use the norm of the packed mean vector in cm/s. A missing estimate is distinct from calm water.

**Particles.** A midpoint step on a sphere of radius 6,371 km samples the monthly vector in the containing cell, with wrapped longitude. The display accelerates winds and currents independently. Motion stops outside coverage, at missing samples and below 0.1 m/s for wind or 0.005 m/s for currents. Wind glyphs and trails stop beyond 75° latitude. The user can disable trails or vary density. The speed scale and short trails illustrate flow direction only. They cannot reconstruct trajectories, coastal transport or navigation conditions.

**Attribution.** We acknowledge the World Climate Research Programme, the CMIP6 modelling groups MIROC and MPI-M, ESGF and the CMIP6 public cloud archive. Pressure contours and the combined precipitation assessment are adaptations under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). NOAA current grids and previews are adaptations under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source terms and identifiers accompany the derived data. No endorsement is implied.

## Reproduction

Windows x64, CPython 3.13.14, NumPy 2.1.2, netCDF4 1.7.5.1.post1, Pillow 12.1.0, ContourPy 1.3.3. From the repository root in an activated environment, after the [application setup](../README.md#run-locally), allow 594,032,515 bytes of additional source transfers and approximately 1.4 GB of working storage beyond the existing wind cache and packages. Check the separate wind plan first.

```powershell
python -m pip install -e ".[evaluation,test]"
terra asset plan --variable wind
terra asset fetch --variable wind
$env:OPENBLAS_NUM_THREADS = "1"
python experiments/build_flow.py --fetch
python experiments/build_flow.py
python -m unittest discover -s tests
node --test apps/web/tests/wind.test.mjs apps/web/tests/flow.test.mjs
npm.cmd run build --prefix apps/web
```

Without flags the script uses cached inputs, rebuilds in a temporary directory and compares all 50 files byte for byte. The local repeat matched, including manifest SHA-256 `91cb848b5c8be155a042a4809d8b4f46e99d20120e1cb8c3801d2457a86d6d17`. Use `--write` only when intentionally regenerating the snapshot. Floating-point libraries and PNG encoders can affect exact bytes on other systems. Live NOAA endpoints may change. A different GPCP revision requires the archived file matching the recorded digest or a new assessment. For ERDDAP the generation timestamp changes, so verify the size and SHA-256 of decoded month, longitude, latitude, U and V arrays in order as little-endian float64 with missing values mapped to NaN. The original response digest is also preserved.

With the complete atlas running on localhost port 8765, Chrome and Playwright installed, run `python tests/browser_flow.py` and `python tests/browser_smoke.py --out .scratch/atlas-flow-full`. Local Chrome 159.0.8154.113 exercised SwiftShader and disabled WebGL, particle motion on canvas, pressure scenario changes, point export, regional precipitation controls, language switching and mobile layout. Rendering tests establish interface behavior only.
