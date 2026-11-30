# TerraDynamics

**Stage** · Public source alpha, local climate explorer.

TerraDynamics is a local-first Earth-system laboratory. The first atlas compares the twelve monthly means of near-surface air temperature in 2100 from MIROC6 under SSP2-4.5 and SSP5-8.5. It includes a provider-free 3D globe, a CPU 2D reference view, native cell queries and paired point series, English and French interfaces, and an exportable provenance manifest for each scenario.

## Run locally

Use Python 3.13 and Node 24, with Chrome installed for optional browser tests. Clone the repository and run the following in PowerShell from the project root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
npm ci --prefix apps/web
npm run --prefix apps/web build
.\.venv\Scripts\terra.exe asset plan
.\.venv\Scripts\terra.exe asset fetch
.\.venv\Scripts\terra.exe product build
.\.venv\Scripts\terra.exe serve
```

Open [the local explorer](http://127.0.0.1:8765/). The asset command checks pinned sizes and hashes and reads existing files from `.scratch/` when available. Fresh acquisition transfers around 68.5 MB for both scenarios, in addition to the package installations. Once prepared, the explorer runs from local files, including its 3D base assets and coastlines.

For an offline point query, use `terra point 46.16 -1.22 --scenario ssp585` in the environment. Download or build one scenario with `--scenario ssp245` or `--scenario ssp585`. The server loads a snapshot of the active revisions at startup. Restart it after rebuilding a revision.

## Project references

- [Phase 1 alpha and test record](docs/PHASE_1_ALPHA.md)
- [La Rochelle–La Pallice vertical-reference audit](docs/COASTAL_PILOT_LA_PALLICE.md)
- [Phase 0 design study](docs/DESIGN_STUDY.md) and [technical experiments](experiments/README.md)
- [Roadmap](docs/ROADMAP.md) and [repository organization](docs/SOFTWARE_ARCHITECTURE.md#repository-layout)
- [Scientific architecture](docs/SCIENTIFIC_ARCHITECTURE.md), [technology decisions](docs/TECHNOLOGY_DECISIONS.md), [data sources](docs/DATA_SOURCES.md), [model registry](docs/MODEL_REGISTRY.md) and [validation plan](docs/VALIDATION_PLAN.md)
- [Project vision](docs/PROJECT_VISION.md), [performance budget](docs/PERFORMANCE_BUDGET.md), [risk register](docs/RISK_REGISTER.md) and [design system](docs/DESIGN_SYSTEM.md)

## Licence and source attribution

Project code is available under [Apache-2.0](LICENSE). MIROC6 climate data use CC BY-SA 4.0 as declared by the producer. The coastline is from Natural Earth, whose data are public domain. The build downloads data separately using the pinned source catalogue, and each prepared product carries its own data provenance. [CMIP citation and licences](https://www.wcrp-cmip.org/cmip-data-citation-and-licenses/) · [Natural Earth terms](https://www.naturalearthdata.com/about/terms-of-use/)

Public documentation is written in English. See [Contributing](CONTRIBUTING.md) for the development and scientific review workflow.
