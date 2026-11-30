# Risk register

Impact and likelihood are Phase 0 design judgements.

| Risk | Impact / likelihood | Control and proof | Owner role |
|---|---|---|---|
| Vertical offset, missing epoch or mismatched water reference | Critical / high | Audit datum chain against independent controls. Keep the coastal mapping gate closed until sign, epoch and uncertainty are established. | Geospatial science |
| Double-counted VLM or sea-level contributions | Critical / medium | Use assessed totals, preserve lineage and audit the background component. Joint workflows are required for new probability estimates. | Sea-level science |
| False connections or exclusions (NoData, dikes, culverts, AOI seams) | High / high | Synthetic basins and barriers, buffered contiguous topology, known sea seeds, separate unknown class. Test sensitivity to defences. | Coastal methods |
| Geographic visual precision exceeds physical support | High / high | Expose native/effective resolution and support. Document display interpolation and limit scale of interpretation. | Science and UI |
| CMIP mismatch in grid, calendars, branches or ensembles | High / high | Strict keys and intersection of comparators, calendar and area weighting fixtures. Independent computation and ensemble disclosure. | Climate pipeline |
| Vector rotation, polar errors or animation confusion | High / medium | Rotate to geographic components, test seams and metric, label mean-field advection. | Atmosphere and graphics |
| Scenario outside calibration or incompatible chemistry | High / medium | Units/species registry, calibration locks and bounded downstream links. | Scenario science |
| Emulator leakage and unsupported extrapolation | High / high | Model-family and scenario holdouts, simple benchmark, out-of-domain checks. | Emulator evaluation |
| Numerical instability or drift | High / medium | Convergence, mass balance, seeds and tolerances suited to each workload. | Numerical science |
| Incomplete overlap and provider drift | High / high | Inventory first, pin and checksum, bound downloads, use mirror priority. Report missing assets. | Data engineering |
| Chunk amplification, exhausted memory or disk | High / high | Preflight, bounded worker, atomic cache, profile query/layout alternatives. | Execution |
| Browser/driver or packaging failures | Medium / high | 2D essentials, graphics profile matrix, offline cold launch. | Distribution |
| Licence, attribution and redistribution violations | High / medium | Versioned inventory for code, solver, calibration, weights, data and tiles. Review release bundle. | Maintainer |
| Hazard from imported input or localhost API | High / medium | Bounded schemas, controlled worker, origin check, allowlisted sources, logs without secrets. | Software |
| Work exceeds individual maintenance capacity | High / high | Thin vertical slice, upstream adapters, independent interfaces and limited environment matrix. | Maintainer |
| Results used as deterministic forecast or design flood levels | Critical / medium | Put origin, conditional assumptions and scientific class on maps and exports. Identify the official regulatory sources independently. | Product and coastal science |
