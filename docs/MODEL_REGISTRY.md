# Model registry

A registry entry is scoped to an adapter, a version, a product and a validation level.

### Historical precipitation and flow overlays

The [experiment record](../experiments/FLOW.md) links the [protocol](RAIN_PROTOCOL.md), data terms and [versioned inputs and output checksums](../apps/web/public/flow/manifest.json).

| Evidence | Historical Amon pr, 1979–2014 | MIROC6 Amon psl, 2100 and NOAA GDP v3.10 monthly currents |
|---|---|---|
| Numerical verification | Calendar checks, 432 area means per source, fixed mask, totals and cycle closure, synthetic missing data | Wind and pressure native support, cyclic contour test, vector packing, missing pairs, synthetic advection |
| External comparison | Two single members compared with GPCP v2.3 on five domains and three time windows | None. The observed current product is a separate layer. |
| Use-case validation | Unavailable for local prediction, extremes, scenario skill or model selection | Unavailable for storm tracking, navigation or individual drifter paths |

### Marine temperature and precipitation

The [water record](../experiments/WATER.md) covers MIROC6 and MPI-ESM1-2-LR, r1i1p1f1 gn. [Protocol 4](OCEAN_PROTOCOL.md) and its [snapshot](../apps/web/src/ocean.json) describe the historical marine sample.

| Evidence | ScenarioMIP Amon pr, 2015–2100 | Historical Omon tos, 1961–1994 |
|---|---|---|
| Numerical verification | All four native-grid products match independent Gregorian time integration. Annual sums and the 2100 monthly fields agree. | Calendar and grid identity, constant preservation and climatology closure passed. Suspect polygons and affected targets are excluded. Synthetic tests include the antimeridian and missing months. |
| External comparison | Historical counterpart assessed separately under protocol 5. Future scenarios remain unverified. | Compared against the HadSST.4.2.0.0 median for five regions under two sampling rules. Equatorial Pacific scores withheld for insufficient coverage under both rules. |
| Use-case validation | Open for all applications, including extremes and flood impacts. | Open. One realization per model and only a subset of the ocean. No validation of local forecasts or projections. |

### Historical land air temperature · protocol 1

The [evaluation record](../experiments/LAND_EVALUATION.md) covers CMIP6 historical MIROC6 and MPI-ESM1-2-LR r1i1p1f1 gn. Monthly 2 m temperatures and land fractions yield regional anomalies on fixed 5° samples relative to 1995–2014. See the [protocol](HINDCAST_PROTOCOL.md) and [snapshot](../apps/web/src/evaluation.json) for domains, windows, terms and source identities.

| Evidence | Status and scope |
|---|---|
| Numerical verification | Passed on the pinned inputs for calendars, reference closure, four branch boundaries and alternative annual aggregation. Synthetic tests exercise masking, spatial overlap, trend recovery and failed branch checks. |
| External comparison | Completed against the station-based CRUTEM.5.2.0.0 analysis on 16 of 28 selections. Twelve insufficient samples remain unavailable. Follow-ups are documented in protocols 2 and 4. |
| Use-case validation | Open. No calibration or model ranking. No claim for forecast skill, absolute temperatures, local decisions, wind, marine or coastal impacts. |

### Reference and sample sensitivity · protocol 2

The [follow-up](../experiments/REFERENCE_SENSITIVITY.md) retains protocol 1 as the station comparator. The second product is the HadCRUT.5.2.0.0 analysis ensemble mean, with shared CRUTEM5 land data and a marine component. The grid, member selection, units and reference years remain fixed.

| Evidence | Status and scope |
|---|---|
| Numerical verification | Original support and annual values reproduced. Cell slopes recover regional trends. Synthetic missing-cell and fixed-mask checks passed. |
| External comparison | HadCRUT5 sensitivity on 16 identical station samples and 28 expanded analysis samples. Shared stations and reconstruction limit independence. |
| Use-case validation | Open. No inferred local skill, forecast accuracy, model weights or station density. |

### Historical realization spread · protocol 3

The [historical member study](../experiments/HISTORICAL_MEMBERS.md) adds r2–r5 with i1p1f1 per model on the protocol 1 and 2 samples. It preserves previous snapshots and all single-member scenario links.

| Evidence | Status and scope |
|---|---|
| Numerical verification | Passed grid, calendar and monthly reference checks for ten historical runs. The 600 member series reproduce the published slopes under a separate fit. |
| External comparison | CRUTEM5 and HadCRUT5 fixed masks and regional reference trends retained. Analyses share land inputs. Only the original historical member has verified scenario continuity. |
| Use-case validation | Open. The sample range is descriptive. No probabilities, ranking, local predictive skill or attribution. |

### Other products

[HadCRUT.5.2.0.0 and the extended CMIP6 temperature atlas](../experiments/HISTORY.md) are numerically tested. The bundled observation-based analysis covers 1850–2025. Schema 3 temperature projections cover 2015–2100. Independent external comparison and validation for local impacts remain pending.

The [scenario difference layer](SCENARIO_DIFFERENCES.md) is a derived CMIP6 product. Numerical checks cover signed subtraction and missing cells on synthetic inputs, with arithmetic cross-checks on prepared MIROC6 temperature and wind. External reference comparison and use-case validation are pending. See the [experiment record](../experiments/SCENARIO_DIFFERENCES.md).

| Candidate | Inputs → outputs and support | Limits and evidence | Local status |
|---|---|---|---|
| CMIP6 ESM outputs | Published experiment and member → field at declared grid/time/units | Coverage varies by experiment, source and variable. Free-running projections are conditional. The [2070–2100 atlas](ATLAS_2070_2100.md) covers two models and two scenarios on their published grids. The [wind atlas](WIND_ATLAS_2100.md) adds two MIROC6 monthly wind products. | Six products tested locally |
| ERA5 | Assimilated observations and forecast model → reanalysis fields | Identified assimilation, resolution and bias by variable and product. | Proposed adapter |
| FaIR 2.2.4 | Global emissions / concentrations / forcings → concentrations, radiative forcing, temperature and energy diagnostics | Apache-2.0 code. Calibration v1.4.1 and upstream illustrative drafts have separate versions. Needs user-input and SSP validation. | Upstream-input trial tested |
| Hector / MAGICC | Global drivers → global reduced climate outputs | Alternative assumptions for structural comparison. Review actual releases, licence and input terms. | Evaluated as candidates |
| Pattern scaling / MESMER | Global trajectory and independently trained fields → variable-specific spatial anomalies | Validate by variable and spatial/temporal support. MESMER-M-TP has a specific temperature and precipitation use case. | Proposed |
| ClimateBench / neural methods | Published training/holdout and driver sets → candidate learned fields | Research comparison. Diagnose leakage, circulation, OOD behaviour, cross-variable coherence and uncertainty. | Research |
| AR6 relative sea level / FACTS | Published assessed scenario/site/workflow → relative level change and uncertainty | Baseline, background component, support and confidence. Importing data and running FACTS with new drivers have different evidence. | One workflow block tested. Publication-summary import and custom coupling proposed. |
| Static connected exposure | Known water reference, DEM, ocean seeds, barriers → wet mask, depth, area | Static and conditional. Elevation errors may dominate. | Synthetic verification passed. Real-site validation pending. |
| SFINCS / TELEMAC-2D / ANUGA / ADCIRC / D-Flow FM | Terrain/bathymetry, friction, boundary forcing → timed water levels, depths and velocities | Calibration and convergence essential. Review exact installer and dataset terms. | Evaluated as candidates |

Required fields for shipped adapters include name/version, upstream links, code and input/output terms, protocol, variable contracts with units and time axes, resolution/domain, calibration, uncertainty type, resource envelope, failures and validation record IDs. See [science architecture](SCIENTIFIC_ARCHITECTURE.md) and [technology decisions](TECHNOLOGY_DECISIONS.md).
