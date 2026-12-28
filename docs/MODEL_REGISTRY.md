# Model registry

A registry entry is scoped to an adapter, a version, a product and a validation level.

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
