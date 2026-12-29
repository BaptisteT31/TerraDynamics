# Historical land temperature evaluation · protocol 1

This design precedes inspection of the historical temperature scores. The question is whether each available single CMIP6 realization reproduces the magnitude and trend of regional land air temperature changes on a fixed sample. It is an exploratory evaluation of free-running historical simulations. It does not assess forecast skill, absolute temperature, local impacts or marine temperatures.

## Frozen design

- Read MIROC6 and MPI-ESM1-2-LR historical r1i1p1f1 gn Amon tas for 1850–2014 and matching fx sftlf. Check identity, units, calendars, month bounds and coverage. Check the two existing ScenarioMIP branches against the historical member, grid and January 2015 boundary. Exclude all scenario years from scores.
- Use standard [CRUTEM5](https://www.metoffice.gov.uk/hadobs/crutem5/) monthly land anomalies, 5° cells, as the external station-based reference. Model grid-cell means include ocean near coasts. Conservatively remap both native fields using exact spherical overlap of published bounds with wrapped longitudes. Require at least 95% land in both remapped masks, full geometric support and complete monthly data for every source throughout each evaluation and reference window. Also repeat with a 99% land threshold as a sensitivity check. No infilling or extrapolation.
- Use 1995–2014 as a separate reference. Subtract each cell's own 20-year mean for each calendar month. Require 20 finite values per month. Maximum absolute residual of the reference monthly climatology must be below 0.000001 °C in float64. Average monthly anomalies by calendar days and cells by spherical area on the same fixed mask. Model and observational monthly values are anomalies of air temperature on land, numerically identical in K and °C.
- Primary test window 1961–1994. Longer sensitivity window 1901–1994 with its own fixed mask. Neither overlaps the reference. Disclose the different retained areas. Use whole 5° cells inside the boxes below. Report the total eligible area and its retained fraction. Require at least five cells and 25% of eligible land-cell area for scores. Report unavailable otherwise.

| Region | Longitude | Latitude |
|---|---|---|
| All qualifying land cells | −180 to 180 | −90 to 90 |
| Europe | −10 to 40 | 35 to 70 |
| North America | −130 to −60 | 25 to 60 |
| East Asia | 100 to 145 | 20 to 55 |
| Australia | 110 to 155 | −45 to −10 |
| South America | −85 to −35 | −55 to 10 |
| Africa | −20 to 55 | −35 to 35 |

## Diagnostics and limits

Report regional mean anomaly bias (model minus observations), linear trend and trend difference per decade, detrended sample standard deviation, and annual RMSE. The latter is descriptive because weather and internal variability are unsynchronized. Also report the range of the 12 calendar-month mean anomalies, a diagnostic of seasonal change relative to the reference. Quantify trend-difference uncertainty with a paired circular moving-block residual bootstrap (five-year blocks, 2,000 replicates, fixed seed 1850, percentile 95% interval). This conditional interval omits observational systematic errors, baseline selection, structural uncertainty and ensemble spread. An interval containing zero cannot establish equivalence.

Report all outcomes, including unavailable regions. No model ranking or pass threshold for predictive skill. Test regridding on constant fields and the longitude seam, and verify regional aggregation independently from the production implementation. Publish source identities, terms, checksums and test scope alongside the results.
