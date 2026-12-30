# Development roadmap

**30 December 2026** · [Protocol 5 results](../experiments/FLOW.md) cover historical precipitation on five domains. The atlas also includes pressure contours and a separate drifter climatology. A second precipitation reference, ensemble spread and marine uncertainty remain open. No phase gate has changed.

**Atlas progress, 29 December 2026.** [Precipitation totals and the first marine comparison](../experiments/WATER.md) are available for two models. The historical precipitation comparison, marine ensemble uncertainty and the remaining phase gates are open. This work does not promote the alpha to beta.

Priority P0 blocks the first release. P1 expands a validated product. P2 is research. Iteration ranges are planning estimates for a single developer and exclude external review, data access delays and scientific calibration. Every release has a reproducible installation and recorded evidence.

| Phase | Priority, dependencies and work | Tests, acceptance and deliverable |
|---|---|---|
| 0. Design and spikes | P0. Review state of the art, choose architecture and legal path, exercise six critical paths, estimate resources and nominate a coastal AOI. | Publish design and test evidence. Record any unmet spike target and the Phase 1 work needed to close it. |
| 1A. Local foundation and first globe | P0, after 0. Initialize Git and CI when implementation begins. Establish Python package, schemas, input catalogue, CLI, local API and EN/FR web shell. Implement provider-free Cesium globe, CPU 2D reference and one real MIROC6 layer. | Smoke installation on Windows/Linux, offline launch, one real layer with native point query and a reproducible manifest. Profile browser, prepared slices, long jobs and cache. Deliver internal alpha. |
| 1B. Coastal datum and asset audit | P0, in parallel with 1A. Identify La Pallice AR6 point summary, SHOM tide-gauge/baseline and RAM vertical reference, DEM/ortho coverage and defences. Plan a buffered AOI with genuine ocean edges. | Independent signed control checks, authenticated station/product identity, upstream summary cross-check and loss/completeness report. Deliver a traceable datum feasibility report. Report whether projected exposure can be mapped. |
| 2. Global atlas | P0, after 1A. Catalogue two data-compatible models and SSP2-4.5 / SSP5-8.5. Prepare historical comparators, temperature, genuine 10 m wind, timeline, model/scenario comparison and point charts. Add selected ERA5 historical wind. | Exact cases for calendar/grid alignment and fallback, source sample equality, stable legends, source metadata, years supported, offline use and workload benchmarks. Deliver atlas beta. Add remaining SSPs, precipitation and pressure by availability after the beta. |
| 3. Sea level and local exposure | P0, after 1B and core from 1A. Integrate regional AR6 summaries and quantiles. Render connected mask/depth in 2D, basemap/aerial overlay, two compared water levels and 3D terrain/water. | Known controls and independent map comparison on matched assumptions. Pass mask fixtures and cross-boundary cases. Check datum, water uncertainty and defences. Ship manual-level mode with a documented datum while projection-driven mode depends on successful vertical validation. |
| 3R. First public demonstration | P0, after 2 and 3. Package one real globe-to-city walkthrough. Freeze assets, checksums, file sizes and rights. Add notices, installer instructions, scientific documentation, GitHub contribution set and test report. | 12-function checklist below. Document limits and profiles. If projection-to-terrain mapping fails, offer a clearly scoped atlas or coastal technical preview and keep the full demonstration gate open. |
| 4. Custom scenarios | P1, after 1A and learning from 3R. Emissions editor, validated CSV/JSON, historical splice, species/forcing units, FaIR adapter and ensemble comparisons. | Reproduce an upstream reference configured identically. Test mass basis, historical continuity, invalid ranges, numeric stability and batching. Deliver global concentration, forcing and temperature experiments and exports. |
| 5. Spatial emulation | P1, after 2 and 4. Establish pattern-scaling baseline, evaluate MESMER for selected anomalies, publish training support and held-out comparisons. | Leave-one-family/scenario-out, out-of-distribution rules, coverage and comparison with baseline. Release only supported variables. |
| 6. Oceans, cryosphere and interactions | P1, after 2. Add ocean temperature, salinity, currents, heat content, sea ice, glaciers and sea-level components by provenance. | Validate staggered vector grids and layer/volume accounting. Compare independent marine reference products. Release versioned data adapters. |
| 7. Physical dynamics | P2, after 3 and local reference data. Evaluate SFINCS first, compare alternatives and small-domain boundary conditions. Explore coupled feedbacks only on justified use cases. | Standard cases, convergence, mass conservation, observed-event comparison and licensing review. Deliver validated scope per site, or retain experimental status. |
| 8. Scientific AI and optimization | P2, after 5. Profile actual bottlenecks, benchmark classical/vectorized methods, optional CPU/GPU kernels and learned downscaling. | Quantify gains at comparable error. Hold out models/scenarios, measure spatial/temporal coherence and document out-of-domain limits. |
| 9. Advanced public release | P1, after stable products 4–6 and gated optional features 7–8. Mature workflows, formal API/CLI, reproducible packages, independent review and contribution onboarding. | Repeat full regression and benchmark suites, publish scientific validation reports, dataset and dependency inventories, citation metadata, documentation and known limits. |

## Current scope

The [historical ensemble comparison](../experiments/HISTORICAL_MEMBERS.md) covers ten runs on 60 available selections. Future projections still use one verified realization per model and scenario.

The [historical extension](../experiments/HISTORY.md) adds an observation-based 1850–2025 analysis and extends annual scenario temperatures to 2015–2100. [Historical land evaluation](../experiments/LAND_EVALUATION.md) now uses a matched 1995–2014 baseline. The [coverage study](../experiments/REFERENCE_SENSITIVITY.md) compares two analyses with shared land inputs. Independent replication and application-specific validation remain open. See the [audit and proposed priorities](SCIENTIFIC_AUDIT.md).

The [2070–2100 atlas](ATLAS_2070_2100.md) extends the [local alpha](PHASE_1_ALPHA.md) to MIROC6 and MPI-ESM1-2-LR, with annual and monthly temperature on each native grid for two scenarios. The [surface-wind increment](WIND_ATLAS_2100.md) adds monthly MIROC6 winds for both scenarios. Phase 2 still requires historical reference products, more wind coverage and additional variables. The [coastal audit](COASTAL_PILOT_LA_PALLICE.md) identifies the conditions that remain on the projection-to-terrain path.

## First public demonstration checklist

The [scenario difference layer](SCENARIO_DIFFERENCES.md) extends the atlas comparison tools on the existing matched pairs.

1. Opens a local globe, with an essential 2D path.
2. Selects at least two overlapping SSP experiments.
3. Shows real temperature fields with correct units and metadata.
4. Shows genuine wind components with explicit time support.
5. Browses decades of available outputs.
6. Compares scenarios using matched members, grids and color scales, with a second model where the inventory confirms overlap.
7. Reports a point series and native-cell support.
8. Displays an assessed regional sea-level series with quantiles.
9. Navigates to a published coastal pilot with real geographic context.
10. Shows connected static exposure and depth under the validated vertical chain.
11. Compares at least two levels and supports a separately labelled manual-height setting.
12. Shows sources, uncertainty and reproducibility information and exports a manifest.

## First implementation queue

- **P0. Inventory.** Select exact MIROC6 and second-model assets by common coverage and citation. Benchmark native access vs prepared layout on representative time and point queries.
- **P0. Vertical investigation.** Acquire audited sea-level, SHOM and DEM metadata, define admissible water surface reference and budget. Verify AOI and defence data before committing to a projected map.
- **P0. Architecture proof.** Implement schema and a minimal vertical slice from a pinned temperature asset through a CPU-native calculation, CLI and one rendered layer. Measure package start and cache, then add globe selection and paired wind.
- **P1. Scale checks.** Exercise raster seams, GPU adapters and peak memory. Delay broad integrations and plugin loading.
- **Deferred.** Whole-Earth live ESM, bulk hourly archives, generalized high-resolution downscaling, city-scale risk and impact models, buildings and high-fidelity photoreal water, dynamic compound flooding, dashboards dedicated to all climate domains, neural training, accelerated native wrappers and cloud-hosted multi-user deployment.
