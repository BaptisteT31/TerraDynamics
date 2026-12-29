# Does the regional result depend on which cells are included?

29 December 2026 · [Protocol 2](../docs/REFERENCE_SENSITIVITY.md) · [Results](../apps/web/src/sensitivity.json) · [Original comparison](LAND_EVALUATION.md)

**In the South America box, the MIROC6 discrepancy depends on coverage.** On the same 25 cells, changing the analysis alters the estimated trend difference by only −0.0043 °C per decade. Expanding the analysis to 45 cells reduces that difference by another 0.0758 °C per decade. The expanded MIROC6 interval includes zero. The MPI interval remains positive. The analysis is exploratory and follows inspection of protocol 1 results.

## South America, 1961–1994

All trends and trend differences are in °C per decade. Brackets give conditional 95% intervals for model minus reference. Eligibility requires 95% land in both model masks. The box spans 85°W–35°W and 55°S–10°N. The station sample covers 53.73% of eligible cell area, the expanded analysis 100%.

| Reference and sample | Cells | Reference trend | MIROC6 difference | MPI-ESM1-2-LR difference |
|---|---:|---:|---:|---:|
| A · CRUTEM5 | 25 | −0.0106 | +0.2004 [+0.0601, +0.3458] | +0.1805 [+0.0743, +0.2847] |
| B · HadCRUT5 on A | 25 | −0.0062 | +0.1961 [+0.0545, +0.3432] | +0.1761 [+0.0707, +0.2807] |
| C · HadCRUT5 expanded | 45 | +0.0197 | +0.1203 [−0.0422, +0.2892] | +0.1596 [+0.0650, +0.2561] |

At the 99% land threshold the expanded sample contains 39 cells. Differences are +0.1337 [−0.0321, +0.3034] for MIROC6 and +0.1742 [+0.0767, +0.2725] for MPI. These are overlapping samples. Changing the sample changes the spatial average for each simulation as well as the reference. An interval containing zero does not establish equivalence.

## Wider coverage and limitations

Across all eligible cells at 95% land, A and B have 245 complete cells for 1961–1994 and C has 532. For 1901–1994 the corresponding counts are 88 and 395 out of 549. The first two cases fail the 25% area requirement in the longer window. The wider analysis covers 89.11% of eligible area in that window. Its estimated trend is +0.0561 °C per decade, compared with +0.0473 for MIROC6 and +0.0729 for MPI. These are land-dominated samples, not global temperature estimates.

A and B support 16 of 28 region, threshold and window combinations each. C supports all 28. The original gaps stay visible. A and B never inherit C's results. HadCRUT5 uses CRUTEM5 on land, HadSST4 over water and a statistical reconstruction. The larger area includes inferred values. It cannot be interpreted as new stations or independent replication. Results apply to one realization per model. The bootstrap does not propagate observational ensemble uncertainty. Cell maps show descriptive slopes only.

## Method and evidence

- The [original input manifest](evaluation_inputs.json), four scenario axes and [protocol 1 snapshot](../apps/web/src/evaluation.json) remain unchanged. Protocol 2 pins the extra source using [the history inventory](../src/terradynamics/history.py). The JSON records both snapshot and protocol hashes, input URL, terms and citation.
- Both monthly sources use the standard calendar and the same 5° grid. Decode the first 1,980 months, verify dimensions, axes, time bounds and midpoints. Convert the declared fill value to missing. Recenter monthly anomalies in K from 1961–1990 to 1995–2014 at each cell. Differences have equal numerical values in K and °C. All [original simulation processing](LAND_EVALUATION.md) and area and day weighting are retained.
- For each eligible sample, fit a trend by least squares to each complete cell's annual series. Area-weighted cell trends agreed with the separately fitted regional trends to within 1e-8 °C per decade. The two maximum absolute monthly climatology residuals were below 1.4 × 10⁻¹⁵ °C. Published station annual values were checked to 1e-7 °C. Model series were identical between A and B before rounding.
- The interface reports B − A and C − B on model-minus-reference trend differences, computed from stored eight-decimal values. Missing operands yield unavailable contrasts. The JSON export contains the three samples, selected mode, contrasts, masks and ordered cell slopes. The map colour scale clips at ±0.3 °C per decade. Hover values and exports preserve magnitudes beyond that range.

## Reproduction

No source transfers were needed locally. A fresh acquisition totals 282,984,341 bytes with the original 63 inputs. Allow 600 MB of disk space for data and temporary files. Use the existing environment with the evaluation extra installed, then run from the project root.

```powershell
python experiments/evaluate_sensitivity.py --fetch
python experiments/evaluate_sensitivity.py
python -m unittest discover -s tests -p test_sensitivity.py
npm run build --prefix apps/web
```

The first command downloads only missing pinned assets. Upstream updates at the same URL fail the checksum check. Use `--write` only for an intentional new snapshot. The local run used Python 3.13.14 with NumPy 2.1.2, cftime 1.6.6.1 and numcodecs 0.17.1. The HDF5 decoder ran separately with `--reader C:\Python314\python.exe` using h5py 3.16.0 and NumPy 2.4.4. OpenBLAS used one thread. A rebuild from cached inputs reproduced SHA-256 `e32e030e6722eed015e35276d6beb79eba128158db9a5f75f8cb432401e1778e`. No clean network download was tested. The synthetic missing-cell fixture and the real offline snapshot checks passed.

## Local regression checks

The original installation denied direct reads of four test manifests. Rebuilt all six products in a separate ignored directory from the verified cache. No installed product was changed. All 25 Python tests passed with these products. The web build passed with a large Cesium bundle warning. Chrome 159.0.8154.113 completed both software 3D and WebGL-disabled runs with zero external requests. The browser test covered switching between the three samples, missing results, cell counts, JSON contrasts, English and French text, a 360 px viewport and navigation back to the projections. No hardware graphics benchmark was run.

```powershell
python -m terradynamics product build --data .scratch/validation-v2/local-data
Push-Location .scratch/validation-v2
..\..\.venv\Scripts\python.exe -m unittest discover -s ..\..\tests -v
Pop-Location
py tests/browser_smoke.py --out .scratch/sensitivity-full
```

## Sources and rights

HadCRUT.5.2.0.0 data were obtained from http://www.metoffice.gov.uk/hadobs/hadcrut5 on 28 December 2026 and are © British Crown Copyright, Met Office 2026, provided under an Open Government License, http://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/

[Morice et al. (2021)](https://doi.org/10.1029/2019JD032361) · [Met Office analysis and dependencies](https://www.metoffice.gov.uk/hadobs/hadcrut5/) · [Terms](https://www.metoffice.gov.uk/hadobs/hadcrut5/terms_and_conditions.html). CRUTEM5, MIROC6 and MPI-M credits, versions and source terms are given in [protocol 1 results](LAND_EVALUATION.md#inputs-and-rights). Derived comparisons and cell trends are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
