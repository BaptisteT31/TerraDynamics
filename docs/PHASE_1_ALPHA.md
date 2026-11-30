# Local alpha and first scenario comparison

The alpha connects a versioned CMIP6 source to a prepared grid, a read-only local API, a native point query and a provider-free web explorer. The first atlas increment adds scenario selection and a matched point comparison.

## Scientific scope

| Item | Implementation |
|---|---|
| Product | MIROC6 ScenarioMIP near-surface air temperature `tas`, member `r1i1p1f1`, grid `gn`, version `v20190627` |
| Experiments | SSP2-4.5 and SSP5-8.5, twelve monthly time intervals from January through December 2100 |
| Grid | Native 128 × 256 T85 Gaussian grid, nominal 250 km from producer metadata. Source latitude/longitude boundaries define the containing cell, with circular longitude handling and explicit pole edges. |
| Units | Preserve source Kelvin in the analytical array. Convert to °C for presentation and return native cell centres. Global means use spherical areas calculated from source cell bounds. |
| Renders | A colorized equirectangular image for each month, 1024 × 512 pixels over ±180° longitude and ±90° latitude. The legend is fixed across all months and scenarios. Globe and map read the same image and query the same native analysis. |
| Comparison | The server enables the paired point display only when model, member, grid bounds, variable and monthly support match. A scenario change preserves the month and geographic query. The two traces show conditional results from one model member. |

Each build uses pinned compressed objects and SHA-256 checks. The two scenarios get independent immutable output directories and active pointers, so preparing one preserves the other. The manifest reports source tracking IDs, version, calendar, bounds, licence, URLs, input/output checksums and software versions. The existing default HTTP routes continue to select SSP2-4.5 when a scenario parameter is omitted. [MIROC6 model description](https://gmd.copernicus.org/articles/12/2727/2019/) · [CMIP6 archive access](https://registry.opendata.aws/cmip6/) · [CMIP citation and licences](https://www.wcrp-cmip.org/cmip-data-citation-and-licenses/)

## Working components

- `terra asset plan`, `terra asset fetch`, `terra product build`, `terra product inspect`, `terra point` and `terra serve`.
- Loopback read-only API under `/api/v1`, including catalogue, health, point series, images, coastline and manifest.
- TypeScript/React explorer with CesiumJS, Natural Earth coastline, 2D Canvas fallback, French and English, monthly playback, numeric point entry and native data details.
- GitHub Actions for Windows and Linux fixture checks and web builds. The standard workflow needs no climate asset download.

## Verification method

Run `python -m unittest discover -s tests -v` and `npm run --prefix apps/web build` from the active developer environment. Unit and contract checks cover missing products, invalid coordinates, longitude wrapping, poles, grid area weighting, masks and trusted hosts. When local products are available, integration checks additionally cover image and manifest identity, month continuity, different scenario values and shared native support. The January SSP2-4.5 analytical array is bitwise identical to the separate Phase 0 extraction. All 32,768 grid cells are present in each January–December frame of that product.

For an end-to-end browser check, install `.[browser]` and run `python tests/browser_smoke.py` with the server running. The check blocks external requests and covers globe picking, explicit coordinate entry, manual and automatic 2D, scenario and month changes, matching export, language change and narrow viewport layout. It uses a real Chrome instance in headless mode. The results are observations on one Windows workstation. Six local numerical and HTTP checks passed. The browser check confirmed zero external requests both with SwiftShader and with WebGL disabled. First usable view in the comparison run took 20.7 seconds in the SwiftShader 3D profile and 0.60 seconds with WebGL disabled. The former exceeded the five-second target on that pass. Earlier single-scenario smoke timing is retained for context. [Comparison run](../experiments/results/atlas-browser.json) · [Initial browser run](../experiments/results/phase1-browser.json)

The wind performance objective from Phase 0 belongs to the planned wind integration. The independent coastal gate is recorded in the [La Pallice audit](COASTAL_PILOT_LA_PALLICE.md). Multi-model coverage, older periods, ERA5 and real coastal exposure remain later milestones in the [roadmap](ROADMAP.md).
