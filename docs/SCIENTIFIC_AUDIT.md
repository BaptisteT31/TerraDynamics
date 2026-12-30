# TerraDynamics scientific and product audit

**30 December 2026 follow-up.** Item 19 now includes an [external historical comparison](../experiments/FLOW.md) against GPCP. The smaller mean bias and the smaller spatial error occur in different models across 60°S–60°N. Repeat with additional members and a second reference before attributing these differences to model structure.

**29 December 2026 follow-up.** The [precipitation and ocean record](../experiments/WATER.md) documents numerical checks for item 19 and a separate comparison against HadSST4. The next tests should compare historical precipitation against observations and quantify the sensitivity of marine slopes to model members and observational uncertainty. The original findings below retain their audit scope.

## Scope and verdict

The audit starts at commit `828e6be` and includes the subsequent history extension. The review covers the Python ingestion and rendering paths, local API, browser, test workflow, source inventory, registry and coastal feasibility records. The [numerical record](../experiments/HISTORY.md) reports the new checks. Evidence for the coastal and reduced-model experiments comes from existing records.

**Current defensible use** is exploration of annual surface temperature anomalies, individual scenario runs, seasonal structure in 2100 and native-cell differences. Quantitative local impact, attribution, probability and flood-risk uses still require independent evaluation. A project can publish a tested transformation while its intended use remains unvalidated.

## Implementation follow-up · 29 December 2026

The [historical land benchmark](../experiments/LAND_EVALUATION.md) implements 01 and 02 for both historical members, with branch checks on the four temperature axes. It covers the land component of 03 and 04. The first observational reference is CRUTEM5. A marine comparison needs a corresponding ocean variable. Item 05 remains open because HadCRUT5 shares land observations with CRUTEM5.

The evaluation view implements parts of 06–09, 13, 16 and 17. Users can inspect the actual retained cells, compare raw annual series and export a selection with its input manifest. Offline tests check calendars, masks, statistics and branch failures. The full rebuild still needs external pinned assets. Multi-member sampling, a second observational analysis with documented dependencies and a preregistered application-specific acceptance criterion should precede any model selection.

## Reference sensitivity follow-up

The [second analysis and spatial comparison](../experiments/REFERENCE_SENSITIVITY.md) implements the common-mask and coverage sensitivity parts of 05 and 06. It also exposes cell-level trend differences. The original South American result is sensitive to spatial sampling. Independent station evidence, estimates across realizations and a matched marine analysis remain open. No reconstructed cell is presented as an additional station.

## Historical member follow-up

[Protocol 3 results](../experiments/HISTORICAL_MEMBERS.md) address the member-count and within-model spread part of item 18. Five historical realizations per model now expose individual series, quantiles and sign counts. The two SSPs remain single-member products. Family dependence, more observational evidence and explicit decision criteria remain open.

## Findings

| Priority | Evidence and consequence | Action or release condition |
|---|---|---|
| High | The former year constant in `climate.py` selected only 2070–2100. The archive index covers 2015–2100 and MPI already had both blocks. | Implemented a versioned 2015–2100 recipe and retained the earlier readers. Validate all 86 years per product and compare the earlier arrays. |
| High | An analysis of land air and sea surface anomalies and a scenario simulation of 2 m air temperature have different variables, grids and baselines. Directly joining them would introduce an artificial step. | Implemented separate History and Projections controls and separate APIs. Keep 2015–2025 as overlap, with both data origins visible. |
| High | A 12-month validity rule leaves 30.85% of Earth's area covered in 1850. Statistical infilling means coverage is not station density. | Implemented annual coverage, transparent missing cells, a global interval and the official global series. Use common masks for any regional comparisons. |
| High | The two CMIP6 models have one member each. The two SSPs from one model share structural assumptions. Scenario spread does not estimate probability. | Publish member counts and sensitivity to related models before any ensemble summary. |
| High | `PilotProduct.matches_support` compares the member, axes, variable attributes and intervals. It does not check the parent experiment, branching time or historical ancestry. | Verify parentage in prepared manifests before historical CMIP concatenation. |
| High | `tests/test_pilot.py` skips real-product tests when the ignored local data directory is missing. The CI workflow builds the client and runs unittest without acquiring CMIP products. | The bundled history now exercises actual data in a fresh checkout. Add small synthetic paired CMIP fixtures to exercise the other API paths in CI. |
| High | The [La Pallice audit](COASTAL_PILOT_LA_PALLICE.md) leaves the local baseline, datum and epoch chain unresolved. A regional rise cannot be added to arbitrary terrain heights. | Keep projected coastal exposure unavailable until independent surveyed controls close the chain. |
| Medium | `product.py` checks prepared file hashes against the local manifest. The same manifest supplies the expected identity and hashes, and code changes rely on manual recipe bumps. | Preserve source digests, lock tool versions, fingerprint transforms and verify release checksums independently. |
| Medium | The archive's calendar-aware annual calculation has explicit bounds. Calendar variants, gap injection and corrupted metadata need broader coverage than the local Gregorian examples. | Add Gregorian, no-leap and 360-day test vectors and deliberate malformed inputs. |
| Medium | `render_frame` samples native cells into 1024 × 512 pixels. The viewer overlays much finer coastline vectors. A precise-looking click still returns an entire model cell. | Draw the cell footprint and expose bounds and valid area in exports. |
| Medium | The UI previously advanced the timer even while imagery loaded. Long frames could be skipped on constrained machines. | Playback now waits for map readiness. Measure visible-frame latency on integrated graphics and slow storage. |
| Medium | Point values for projections are rounded to two decimals upstream. Comparing exported rounded points can differ from subtracting the native fields. | Add a full-precision export option and record rounding as a presentation rule. |
| Medium | Browser automation uses software WebGL or WebGL disabled. Existing evidence does not establish hardware rendering performance. | Run a repeatable camera path and compare decoded frames and picking across hardware profiles. |

## Proposed programme and acceptance gates

P0 items protect interpretation or reproducibility. P1 items are analysis and exploration capabilities. P2 items depend on earlier gates. Each row describes proposed work.

| # | Priority | Deliverable | How to decide it is ready |
|---|---|---|---|
| 01 | P0 | Historical CMIP6 runs for both models, 1850–2014 | Check parent experiment, variant, branch date, grid, calendar and January 2015 seam. Reject incompatible pairs. |
| 02 | P0 | Per-member 1995–2014 climatology | Require 20 complete years. Recompute baseline means independently and verify residuals with a declared tolerance. |
| 03 | P0 | Matched observations and simulations | Construct comparable land-air and ocean-surface diagnostics on a common grid and monthly mask. Report area lost at every step. |
| 04 | P0 | Historical evaluation report | Freeze regions, periods and metrics before running. Report mean bias, seasonal amplitude, variability and trend differences. Account for autocorrelation. |
| 05 | P0 | Independent observational cross-check | Compare a second documented analysis after rebaselining. Identify common station and marine inputs and their implications. |
| 06 | P0 | Coverage inspector | Show month count, valid area, infilling status when supplied and the effect of a common mask on a regional curve. |
| 07 | P0 | Source and calculation cards | Expose identity, reference, versions, rights, transformation, units, grid, uncertainty and evidence status for every displayed field. |
| 08 | P0 | Reproducible snapshot bundles | Pin inputs and environment, cite the source paper and package the exact selection. Rebuild a published example from a clean checkout. |
| 09 | P0 | Permanent CI fixtures | Test missing months, seam cells, mismatched members, valid zero, reversed axes and incompatible calendars offline on Windows and Linux. |
| 10 | P0 | Local data manager | Show missing bytes, verified cache hits, licence and working space. Interrupt and resume a build without changing the last complete pair. |
| 11 | P1 | Period comparison | Compare complete 20- or 30-year windows. Map the change and report how many cells and years qualified. |
| 12 | P1 | Seasonal and monthly archive | Test December–January–February across year boundaries and leap years. Suppress unsupported months. |
| 13 | P1 | Regional statistics | Start with bounding boxes, then polygons. Weight partial cells by intersection area and validate against rectangles with known spherical area. |
| 14 | P1 | Native-cell overlay | Display the selected cell boundary, centre and dimensions. Verify polar caps and antimeridian picking. |
| 15 | P1 | Synchronized comparison panes | Link the camera and date across scenarios. Use a shared physical scale and show unavailable cells explicitly. |
| 16 | P1 | Trend and variability tools | Add selectable windows, detrended residuals and uncertainty intervals. Verify recovery on synthetic data with known autocorrelation. |
| 17 | P1 | Annual and decadal line charts | Show the raw series with an optional labelled running mean. Leave incomplete endpoints open and preserve the raw export. |
| 18 | P1 | Multi-model diagnostics | Show each model separately, equal-weight model summaries, sign agreement, member counts and sensitivity to exclusions. |
| 19 | P1 | Precipitation | Preserve native rate units and integrate using CF interval durations. Check mass conservation and avoid unstable percentages around zero. |
| 20 | P1 | Reanalysis winds | Check component orientation, height and units. Separate magnitude of mean flow from mean speed. Compare seasonal distributions. |
| 21 | P1 | Extremes and thresholds | Require daily inputs for hot-day and heatwave indices. Publish threshold definition, missing-day policy and sensitivity. |
| 22 | P1 | Saved studies | Restore variables, location, dates, view, masks and exact data revisions from a local file. Warn when a revision is unavailable. |
| 23 | P1 | Figure export | Produce a high-resolution map and accessible table with legends, time bounds, status, citation and a matching machine-readable manifest. |
| 24 | P1 | Performance and accessibility | Measure p50 and p95 on repeated cold and warm runs. Exercise keyboard navigation, reduced motion, colour vision and touch. |
| 25 | P2 | AR6 regional sea-level timeline | Verify station identity, quantiles, baseline and vertical land motion against an independent published summary. |
| 26 | P2 | Local vertical datum ledger | Tie a local water level to surveyed terrain controls, document epochs and signs and propagate correlated offsets. |
| 27 | P2 | Connected exposure pilot | Compare spill thresholds with flood fill and an independent map. Report disconnected areas, barriers, unknown cells and sensitivity. |
| 28 | P2 | FaIR laboratory | Reproduce an upstream run under pinned parameters before exposing annual emissions editing. Keep the output global. |
| 29 | P2 | Physical consistency checks | Track mass, energy and unit consistency for each future coupling. Reject out-of-range forcing experiments. |
| 30 | P2 | Spatial emulation | Publish a pattern-scaling baseline first. Hold out entire model families and scenarios and show unsupported domains. |

## Suggested sequencing

1. **Scientific foundation** — 01, 02, 07, 08 and 09. End with a reproducible 1995–2014 reference and a tested historical join for one model.
2. **Evaluation** — 03–06, 11 and 13. End with a regional benchmark whose inputs, masks, coverage and limitations can be independently reviewed.
3. **User studies** — 10, 12, 14–18 and 22–24. End with a study another user can reopen and reproduce.
4. **New domains** — add variables by verified data availability. Run the coastal audit in parallel. Keep emulation behind a held-out evaluation.
