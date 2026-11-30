# Validation plan

States are **experimental**, **implemented**, **tested**, **validated for a named use case**, and **unavailable**. An upstream publication and local verification are separate evidence. Fix thresholds prospectively for each new validation.

| Area | Verification and release evidence |
|---|---|
| CF import and provenance | Gregorian, 360-day and no-leap fixtures with time bounds, signed units, masks and dimension order. Compare selection, conversion, annual weights and DJF against independent calculations. Quantitative exports preserve source metadata. |
| Grids and scenario pairing | Analytic scalar/vector fields including antimeridian, poles, permutations, missing cells and staggered axes. Check conservation within a pre-registered tolerance and branch/grid/member compatibility. No silent loss of reference period. |
| Historical climate | Compare area-weighted temperature anomalies against HadCRUT5 and published atlas products on matching spatial/temporal support. Compare ERA5 wind climatology, seasonal cycles, distribution and vector RMSE. Report biases, trend error and direction above a declared calm threshold. Use independent observations where feasible and label assimilation dependencies. Free-running models are evaluated on distributions and climatology. |
| Published projections | Spot-check raw samples against provider and aggregate against an independent script. Publish sample counts, individual model differences and available internal variability. Test that point exports and displayed time series agree. |
| FaIR | Pin version, calibration and source drivers. Compare concentration, forcing and annual temperature to upstream reference values with documented tolerances. Test units, mass basis, historical continuity, zero input changes, unsupported drivers and seed reproducibility. Declare any calibration overlap in historical evaluation. |
| Emulators | Freeze holdouts by model family, scenario, space and time before tuning. Evaluate area-weighted MAE/RMSE, slope, spatial correlation, spectra and cross-variable coherence. Use CRPS and interval coverage when probabilities are meaningful. Compare with simple pattern scaling and climatology, map out-of-domain failures and release per variable and domain. |
| Regional sea level | Test location, year axis, unit, scenario, baseline, quantile ordering, confidence and VLM. Compare against authoritative downloadable series for the exact workflow and site. |
| Vertical reference | Test sign, epoch and units against independent control points and water relations. Report accuracy and coverage. Define a per-site error budget from terrain accuracy and use-case sensitivity. Missing reference or epoch blocks projection-to-terrain mapping. |
| Static coastal | Exact masks for enclosed basin, barrier overtopping, minimum path, diagonal dependency, NoData, seed behaviour and connection across seams. Check monotonicity and equality between flood-fill and threshold for uniform water. Compare area/depth with an independent matched screening map or LiDAR study. Report IoU and sensitivity to datum, elevations, water and protection states. |
| Dynamic solver | Standard benchmarks, convergence, mass balance and independent event conditions. Report uncertainty of roughness, structures, boundary datasets, water levels, depth, timing and velocities. |
| Graphics and integration | Verify winding, picking, antimeridian, time sync, overlays with known controls, water geometry from source mask and fallback. Test keyboard, EN/FR and reduced motion. Benchmark on two graphics profiles. |

Record case IDs, fixture versions/checksums, method, baseline, environment, thresholds, observed values and verdict. Retain negative results. Fast tests use local controlled arrays, with small approved public reference subsets in scheduled integration tests.

## Uncertainty representation

For atmospheric ensembles show model and member counts with quantiles, spread and sign agreement. If members differ in number, use explicit per-model aggregation with equal model weighting for descriptive results and account for related model families. Scenario choice is separate from ensemble spread. For reduced climate and spatial emulation, track parametric, structural and emulator error separately. For coastal maps provide independently configurable projection quantiles, DEM error scenario and defence states. A sensitivity map is conditional on those settings. Coverage and NoData are visible. Aggregate uncertainty jointly only when dependence and calibration are supported.
