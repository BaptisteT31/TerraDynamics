# TerraDynamics

[![Windows and Linux checks](https://github.com/BaptisteT31/TerraDynamics/actions/workflows/ci.yml/badge.svg)](https://github.com/BaptisteT31/TerraDynamics/actions/workflows/ci.yml)
[![Code license](https://img.shields.io/badge/code-Apache%202.0-147e9b)](LICENSE)
[![Stage](https://img.shields.io/badge/stage-research%20alpha-27776b)](docs/ROADMAP.md)

**Explore the climate record from 1850, compare projections through 2100 and test how well climate models reproduce the past.** TerraDynamics runs locally in a browser with a Python analysis engine and a TypeScript and CesiumJS atlas.

[Get started](#run-locally) · [Explore the evidence](#model-evaluation) · [Scientific audit](docs/SCIENTIFIC_AUDIT.md) · [Roadmap](docs/ROADMAP.md) · [Contribute](CONTRIBUTING.md)

[![July 2100 mean winds, particle trails and sea-level isobars on the MIROC6 globe](docs/screenshots/wind.png)](docs/screenshots/wind.png)

*July 2100 under SSP2-4.5. The trails follow monthly mean 10 m winds. Gold contours mark mean sea-level pressure every 4 hPa. Select a grid cell to compare its monthly values across scenarios.*

## Explore the atlas

| [![Annual surface temperature anomalies](docs/screenshots/history.png)](docs/screenshots/history.png) | [![Drifter-derived near-surface ocean currents](docs/screenshots/currents.png)](docs/screenshots/currents.png) |
| --- | --- |
| **History** · Examine HadCRUT5 annual temperature anomalies for 1850–2025 against the 1961–1990 baseline. Compare a local series with the producer's global summary. | **Currents** · Inspect twelve monthly climatologies from NOAA drifting buoys, with observations through February 2023. Read velocity and direction or export the annual cycle. |

**Projections** covers two CMIP6 models, MIROC6 and MPI-ESM1-2-LR, and two scenarios, SSP2-4.5 and SSP5-8.5. Compare annual air temperatures and precipitation totals for 2015–2100 or step through the twelve months of 2100. The wind and pressure overlays use MIROC6. Animated paths illustrate the monthly flow at accelerated speed. The ocean climatology has no scenario or forecast year.

## Model evaluation

| [![Land temperature ensemble spread and observed coverage](docs/screenshots/ensemble.png)](docs/screenshots/ensemble.png) | [![Precipitation comparison against satellite and gauge estimates](docs/screenshots/precipitation.png)](docs/screenshots/precipitation.png) |
| --- | --- |
| **Land air temperature** · [Compare five runs per model](experiments/HISTORICAL_MEMBERS.md) with CRUTEM5 and test [sensitivity to coverage](experiments/REFERENCE_SENSITIVITY.md) using HadCRUT5. | **Precipitation** · [Inspect annual totals and seasonal cycles](experiments/FLOW.md) against GPCP v2.3 across five regions in 1979–2014. |

**Sea surface temperature** compares historical simulations with HadSST4 ship and buoy measurements for 1961–1994. Switch between matched months and complete records to inspect [sampling effects and coverage failures](experiments/WATER.md#historical-sea-surface-temperature).

The evaluation records distinguish numerical checks, comparisons with external data and demonstrated suitability for a specific use. Model spread is not a confidence interval. [Review the model registry](docs/MODEL_REGISTRY.md) before interpreting local values.

The [gallery script](tests/capture_gallery.py) captures the actual English interface. Screenshots include data from the [credited providers](#licence-and-source-attribution). Select any image to inspect it at full resolution.

## Run locally

Use Python 3.13 and Node 24, with Chrome installed for optional browser tests. Clone the repository and run the following in PowerShell from the project root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
npm ci --prefix apps/web
npm run --prefix apps/web build
# The three following commands are optional for History, Evaluation and Currents.
.\.venv\Scripts\terra.exe asset plan
.\.venv\Scripts\terra.exe asset fetch
.\.venv\Scripts\terra.exe product build
.\.venv\Scripts\terra.exe serve
```

After setup on Windows, double-click [Lancer-TerraDynamics.bat](Lancer-TerraDynamics.bat) to start the server and open the default browser. The launcher reuses a ready instance.

Open [the local explorer](http://127.0.0.1:8765/). The asset command checks pinned sizes and hashes and reads existing files from `.scratch/` when available. Fresh acquisition transfers around 631 MB for the ten temperature, precipitation and wind products, in addition to the package installations. Once prepared, the explorer runs from local files, including its 3D base assets and coastlines.

The map toolbar switches between the 3D globe, the 2D reference map and the oblique perspective. Choose a regional framing with the region selector, and drag a zoomed 2D map to pan. All three views use the same local [Natural Earth 1:50m display coastline](experiments/ATLAS_VIEWS.md).

Use the expand button for a larger map, Escape to return, and **Center** in the inspector to focus on the selected point. The optional grid marks 30° intervals. In the wind layer choose sparse, regular or dense arrows. The [screen-space arrows](experiments/VECTOR_DISPLAY.md) point downwind and adapt to the camera. The numerical bearing reports the direction the wind comes from.

For an offline point query, use `terra point 46.16 -1.22 --model MPI-ESM1-2-LR --scenario ssp585 --period annual` in the environment. Limit acquisition or preparation with `--model MIROC6` or `--model MPI-ESM1-2-LR`, `--scenario ssp245` or `--scenario ssp585`, and `--variable tas`, `--variable pr` or `--variable wind`. Existing monthly MIROC6 products remain readable. The server loads a snapshot of the active revisions at startup. Restart it after rebuilding a revision.

## Point series exports

The point inspector downloads a CSV per displayed scenario. The export includes every interval of the selected frequency, requested and native-cell coordinates, units, model, grid, calendar and product revision. Wind exports include both signed components and origin direction. Empty cells represent missing values. Files use comma delimiters, decimal points and UTF-8 with a byte order mark. The local API also supports `format=csv` on `/api/v1/series`.

## Project references

- [Scientific audit and 30 proposed improvements](docs/SCIENTIFIC_AUDIT.md)
- [Historical analysis, 2015–2100 projections and numerical verification](experiments/HISTORY.md)
- [Earlier 2070–2100 atlas and validation](docs/ATLAS_2070_2100.md)
- [MIROC6 10 m wind atlas](docs/WIND_ATLAS_2100.md)
- [Phase 1 alpha and test record](docs/PHASE_1_ALPHA.md)
- [La Rochelle–La Pallice vertical-reference audit](docs/COASTAL_PILOT_LA_PALLICE.md)
- [Phase 0 design study](docs/DESIGN_STUDY.md) and [technical experiments](experiments/README.md)
- [Roadmap](docs/ROADMAP.md) and [repository organization](docs/SOFTWARE_ARCHITECTURE.md#repository-layout)
- [Scientific architecture](docs/SCIENTIFIC_ARCHITECTURE.md), [technology decisions](docs/TECHNOLOGY_DECISIONS.md), [data sources](docs/DATA_SOURCES.md), [model registry](docs/MODEL_REGISTRY.md) and [validation plan](docs/VALIDATION_PLAN.md)
- [Project vision](docs/PROJECT_VISION.md), [performance budget](docs/PERFORMANCE_BUDGET.md), [risk register](docs/RISK_REGISTER.md) and [design system](docs/DESIGN_SYSTEM.md)

## Licence and source attribution

HadSST.4.2.0.0 data were obtained from [the Met Office](https://www.metoffice.gov.uk/hadobs/hadsst4/) on 29 December 2026 and are © British Crown Copyright, Met Office 2026, provided under an [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). [Kennedy et al. (2019)](https://doi.org/10.1029/2018JD029867) and [Sandford and Rayner (2026)](https://doi.org/10.1002/joc.70388). The [derived ocean comparison](apps/web/src/ocean.json) incorporates the same historical CMIP6 simulations cited below and is distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

CRUTEM.5.2.0.0 data were obtained from [the Met Office](https://www.metoffice.gov.uk/hadobs/crutem5/) on 29 December 2026 and are © British Crown Copyright, Met Office 2026, provided under an [Open Government License](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). [Osborn et al. (2021)](https://doi.org/10.1029/2019JD032352). The bundled [comparison](apps/web/src/evaluation.json) derives regional anomalies and diagnostics from CRUTEM5, [MIROC6](https://doi.org/10.22033/ESGF/CMIP6.5603) and [MPI-ESM1.2-LR](https://doi.org/10.22033/ESGF/CMIP6.6595). Its derived data are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

HadCRUT.5.2.0.0 data were obtained from [the Met Office](https://www.metoffice.gov.uk/hadobs/hadcrut5/) on 28 December 2026 and are © British Crown Copyright, Met Office 2026, provided under an [Open Government License](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The included annual grids are derived from monthly analysis fields. [Morice et al. (2021)](https://doi.org/10.1029/2019JD032361)

Project code is available under [Apache-2.0](LICENSE). The MIROC6 and MPI-ESM1-2-LR climate data use CC BY-SA 4.0 as declared by their producers. The coastline is from Natural Earth, whose data are public domain. The build downloads data separately using the pinned source catalogue, and each prepared product carries its own data provenance. [CMIP citation and licences](https://www.wcrp-cmip.org/cmip-data-citation-and-licenses/) · [Natural Earth terms](https://www.naturalearthdata.com/about/terms-of-use/)

NOAA PSL, Boulder, Colorado, USA provided the [GPCP monthly precipitation data](https://psl.noaa.gov/data/gridded/data.gpcp.html). The bundled precipitation assessment and MIROC6 pressure contours use [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The aggregated [NOAA AOML drifter](https://erddap.aoml.noaa.gov/gdp/erddap/griddap/drifter_monthlymeans.html) fields and images use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [Laurindo et al. (2017)](https://doi.org/10.1016/j.dsr.2017.04.009).

Public documentation is written in English. See [Contributing](CONTRIBUTING.md) for the development and scientific review workflow.
