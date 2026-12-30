# TerraDynamics

**Stage** · Public source alpha, local climate explorer.

**Flow layers** · Open Projections → Wind → Values for animated particles and 4 hPa sea-level isobars on the globe, oblique view or flat map. Select Currents for an independent monthly climatology from NOAA drifting buoys, with a point series and JSON export. Animation shows the direction of monthly mean vectors at accelerated speed.

**Rainfall evaluation** · Open Evaluation → Precipitation to compare 1979–2014 annual totals, the seasonal cycle and regional errors against GPCP v2.3. All five regions, both half periods and the complete report are bundled. See the [experiment, attribution and reproduction steps](experiments/FLOW.md).

TerraDynamics is a local-first Earth-system laboratory. History displays annual HadCRUT5 surface temperature anomalies for 1850–2025 relative to 1961–1990, with an independent global summary supplied by the same producer. Projections displays annual near-surface air temperature for 2015–2100 and twelve monthly means for 2100. Both MIROC6 and MPI-ESM1-2-LR support SSP2-4.5 and SSP5-8.5. MIROC6 also supplies 10 m monthly wind fields for both scenarios in 2100. The explorer includes a provider-free 3D globe, a CPU 2D reference view, paired point series, English and French interfaces, and exportable provenance manifests.

**Evaluation** compares historical MIROC6 and MPI-ESM1-2-LR land air temperature anomalies with CRUTEM5 for 1961–1994 and, where coverage allows, 1901–1994. Use the coverage map, annual series, uncertainty intervals and JSON export offline. The [evaluation record](experiments/LAND_EVALUATION.md) describes the restricted sample and unresolved questions about model performance.

The [reference and coverage study](experiments/REFERENCE_SENSITIVITY.md) adds HadCRUT5 on the station sample and on a wider reconstructed sample. Select a row in the sensitivity table and switch from coverage to cell differences to see where trends diverge. The land data are shared between the two observational products.

**Historical ensembles** show [five realizations per model](experiments/HISTORICAL_MEMBERS.md). In Evaluation, click a trend dot or choose a run to inspect its annual values. The shaded band spans the five runs each year. It does not represent a confidence interval. All results are bundled for offline use.

**Precipitation** adds annual totals for 2015–2100 and monthly totals in 2100, in millimetres of water equivalent. Select either model and switch between scenario totals and signed differences. These are projections. The [numerical verification](experiments/WATER.md) checks accumulation against the input fluxes.

**Ocean evaluation** compares one historical run per model with HadSST4 ship and buoy measurements for 1961–1994. Switch between matched months and complete records to inspect the effect of spatial sampling. The [marine comparison](experiments/WATER.md#historical-sea-surface-temperature) includes coverage failures and a downloadable record. No additional downloads are required to view it.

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
