# Software architecture

## Runtime

Run a Python process with a versioned CLI and local HTTP API, plus a static browser bundle served from the same origin. On Windows, Linux and macOS use native wheels where available. Scientific commands work headlessly. Use one bounded local worker for long jobs with throttled progress and cancellation, isolated from request/response work. The initial storage backend is local disk and SQLite. A server deployment can later replace storage and jobs behind the same interfaces.

```mermaid
flowchart LR
  S[ESGF / ERA5 / AR6 / terrain] --> I[Inspect and pin assets]
  I --> C[(Immutable source cache)]
  C --> A[Scientific and geospatial adapters]
  E[Scenario input] --> A
  A --> P[(Versioned products and manifests)]
  P --> L[Local CLI and HTTP API]
  L --> V[2D maps, charts and 3D globe]
```

Catalogue records distinguish known, pinned, downloaded, built and available. Use a SQLite index for filter/query and immutable JSON sidecars for interchange. Expose STAC Items/Collections for suitable spatial assets. Use climate facets, native-calendar information and additional project metadata with versioned semantics.

## Contracts

| Boundary | Minimal interface and invariants |
|---|---|
| Catalogue → ingest | `DatasetRef`: authority, stable ID, version, source URL/DOI, facets, variable/schema, native axes/resolution, period, terms and attribution. `AssetRef`: file or object keys, range support, byte estimate, remote revision, integrity state. |
| Ingest → science | `FieldRef`: dataset hash or dataset manifest, variable, units, axes and bounds, CRS/grid/type, vector frame, reference period, masks, calendar, level and processing history. Core analytics use native values unless a derivation is explicit. |
| Scenario → model | `ScenarioSpec`: schema version, annual support, driver table, species, mass basis, units, historical splice, mode and external forcings. Immutable content hash. |
| Model adapter | `inspect()`, `plan(inputs, options)`, `run(plan, context)`. Adapter declares software/version, inputs/outputs and their types, provenance, resource budget, scope, errors, validation and uncertainty. Explicit registration for shipped adapters. |
| Sea level → coastal | `RegionalSeaLevel` carries site/grid, year axis, baseline, published quantiles, confidence/workflow, units and VLM treatment. `WaterSurfaceSpec` includes target vertical CRS/epoch, reference definition and transformation provenance. Coastal service requires this second contract even in manual mode. |
| Science → renderer | `LayerDescriptor` carries typed asset references, revision, matrix set / array layout, render resampling, display units, legend scale, time/member, missing encoding and provenance. Render tiles and particle textures are derivative. `PointSeries` carries analytical resolution, sampling strategy, native location and calendar. |
| Jobs → storage | `RunManifest` holds normalized configuration, source IDs/checksums, lock identity, git revision, methods and grid weights, periods/units, seeds, execution info, errors, output hashes, citations and validation IDs. Versioned schema with read compatibility and atomic completion. |

Use immutable asset hashes or stable tuple identity for source metadata, a content-addressed derived key over ordered source identities, algorithm/version, options and schema, and separate run timestamp/ID. HTTPS downloads use approved hosts, size estimates and bounded bytes, timeouts, revision checks and checksum validation. Use a same-filesystem temporary path, atomic promotion and per-key lock. Failed or cancelled jobs leave published results intact. Resume only verified partial data with stable source revision. Clip AOIs server-side, check bounds and shape, and estimate memory, scratch space, download bytes, approximate cost and predicted output before enqueuing. Stop if device budgets or prerequisites fail. Report unknown estimates explicitly.

API proposal includes `GET /v1/catalog`, `GET /v1/layers/{id}`, `GET /v1/series`, `POST /v1/jobs`, `GET /v1/jobs/{id}` and `POST /v1/jobs/{id}/cancel`. CLI proposal includes `terra catalog query`, `terra asset inspect`, `terra product build`, `terra run reproduce` and `terra serve`. Use the same schemas in web and CLI. Bind to loopback by default, validate Origin and Host for mutations, use a short-lived session token, reject path traversal/unsafe URL fetching, cap uploads and run installed adapters only. Secrets stay out of manifests and logs. A local distribution package contains no protected source assets by default.

## Data and rendering

Retain original NetCDF/GRIB wherever its access meets requirements. Translate frequently queried regular cubes to chunked units suited to actual access. Benchmark separate time slice vs point time-axis layout, and add secondary indexes/products only if worth the duplication. Preserve CF metadata and verify round-trips. Store analytical elevation/depth in COG with mask and compatible overviews, interchange vectors in GeoJSON or GeoParquet, and separate mesh tiles from analytical rasters. Defer distributed schedulers, a spatial database and a universal data lake.

Render scalar rasters through tiles or global textures, with a NoData mask, quantization documented and fixed comparison limits. Upload current wind frames as two-component data with explicit units and valid mask. Bind an immutable frame revision to a display step. Compute particles through browser GPU ping-pong buffers/textures or a bounded CPU fallback. Adapt particle counts and display density to capability. Keep quantitative data queries on the science path. Use high-priority prefetch for adjacent frames with a small memory budget, and cancel superseded reads. Cesium ellipsoid-to-terrain navigation and local georeferenced mesh use the same globe. Pick 2D and 3D terrain samples through common coordinates and tests. Avoid external tokens by default, bundle permitted basemap assets and treat optional remote providers independently.

## Repository layout

```text
README.md  AGENTS.md  CLAUDE.md
docs/                    Phase 0 references, methods, ADRs and user guides
experiments/             Isolated Phase 0 code, protocols and measurements
src/terradynamics/       Python distribution, pure domain code first
  catalog/              Dataset identity, availability and adapters
  climate/              CF ingestion, normalization and products
  scenarios/           Drivers and model adapters
  coastal/             Sea-level import, vertical chain and exposure
  geo/                 Raster, grids and transforms shared across pipelines
  execution/           Planning, cache, jobs, provenance and budgets
  interfaces/          CLI and local HTTP API
schemas/                 Versioned JSON Schemas and shared examples
apps/web/                TypeScript UI, rendering adapters, EN and FR resources
examples/                Small reproducible configurations and input references
tests/                   Unit, contract, scientific, integration and UI checks
benchmarks/              Repeatable profile commands and baseline reports
.github/                 CI matrix, issue forms and PR template
```

Start Phase 1 with only populated packages. Keep datasets outside Git. Before public release, add LICENSE, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, CHANGELOG, CITATION.cff, dependency locks, SBOM, notices, tutorials, screenshots and a reproducible demo and video. Use semantic release versions, with independently versioned scientific schemas and product IDs. CI starts with Windows and Linux fixture checks, then macOS smoke tests and scheduled reference-data checks as ports mature.
