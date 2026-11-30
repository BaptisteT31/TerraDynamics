# Phase 0 design study

Design baseline · 30 November 2026

## Executive brief

Build a local scientific application that reads existing climate runs, runs a reduced global model on demand and calculates coastal exposure only where the sea-level reference is defensible. Use Python for science and GIS, a local HTTP interface with a CLI, and TypeScript with CesiumJS for 3D. Deliver one verified vertical slice before broadening coverage. Run the coastal datum investigation alongside the globe spike so a missing vertical link cannot derail the atlas.

### A. Feasibility

| Workload | Recommended execution | Evidence and constraints |
|---|---|---|
| Local atlas, point series and model comparisons | Desktop reads prepared slices and small cubes | Start at monthly or annual frequencies on a limited product set. Precompute climatologies, spatial indexes and display representations. |
| Historical winds and meteorology | Read selected ERA5 reanalysis inputs | The wind view can animate trajectories through a field. Absolute fields, normalized anomalies and animated advection convey different things. |
| Global emissions experiments | CPU runs an existing reduced model | Start with FaIR, a documented calibration and a declared ensemble. Exclude unsupported species or socioeconomic implications from the numerical engine. |
| Spatial responses to custom emissions | Statistical emulator, optional local inference | Required for authoring new spatial trajectories without rerunning an ESM. Assess each variable, horizon and scenario domain. A climate-mean temperature emulator cannot synthesize circulation. |
| Sea-level relative change | Read assessed AR6 outputs | Point or regional products are cheap to use. Pair them with their own reference period, quantile and vertical land motion treatment. |
| Coastal static exposure | CPU graph or raster operation | City-size domains fit typical RAM if scoped. Tides, surges, drainage, time to flood and velocity require a dynamic model. |
| Coastal flood dynamics | External depth-averaged physical solver | Small domains can run on workstations after calibration. High-resolution storms, structures and ensembles can require HPC and defensible boundary data. |
| Global coupled ESM | Precomputed CMIP or research HPC | Century-scale coupled atmosphere–ocean–land–ice ensembles at high resolution belong on HPC. Specialist regional downscaling or retraining neural models can also need HPC. |
| Model-internal physics and climate AI | Research tracks | Physical circulation, compound flooding, low-confidence ice responses, and out-of-distribution neural downscaling each need an independent research and validation budget. |

### B. State of the art

| Reference | Capability | Implication |
|---|---|---|
| IPCC AR6 Interactive Atlas and its open source materials | Traceable regional analysis of projections and climate observations | Use as an independent comparison for documented aggregates and a model for versioning plots and scripts. [Atlas repository](https://github.com/IPCC-WG1/Atlas) · [Underlying dataset](https://cds.climate.copernicus.eu/datasets/projections-climate-atlas?tab=documentation) |
| Copernicus Interactive Climate Atlas and KNMI Climate Explorer | Mature parameter selection and spatial/temporal statistics | Benchmark common exploration tasks and provenance. [C3S Atlas](https://atlas.climate.copernicus.eu/atlas/) · [KNMI documentation](https://climexp.knmi.nl/help/atlas.shtml) |
| TerriaJS and earth | Open source geospatial cataloguing and interactive wind rendering | Reuse interaction patterns and inspect extension costs. A catalogue/rendering framework alone supplies no climate evaluation or coastal reference chain. [TerriaJS](https://github.com/TerriaJS/terriajs) · [earth](https://github.com/cambecc/earth) |
| CMIP6 and ScenarioMIP | Multi-model experiments with standardized metadata | Published projections are the atlas spine. DAMIP supports attribution, HighResMIP targets a distinct design, CORDEX supplies independently defined regional downscaling. [CMIP6](https://gmd.copernicus.org/articles/9/1937/2016/) · [ScenarioMIP](https://gmd.copernicus.org/articles/9/3461/2016/) · [HighResMIP](https://gmd.copernicus.org/articles/9/4185/2016/) · [DAMIP](https://gmd.copernicus.org/articles/9/3685/2016/) · [CORDEX archive](https://wcrp-cordex.github.io/archive-specifications/CORDEX-CMIP6_index/) |
| FaIR, Hector, MAGICC | Reduced global climate response with varying processes and calibration | FaIR is the first adapter. Hector is an independent structural comparator. Review MAGICC distribution terms and version before integration. [FaIR model](https://docs.fairmodel.net/en/v2.2.4/) · [Hector](https://gmd.copernicus.org/articles/17/4855/2024/) · [MAGICC](https://gitlab.com/magicc/magicc) |
| MESMER and ClimateBench | Statistical spatial emulation and a supervised research benchmark | Set a pattern-scaling baseline and reserve model families/scenarios for validation. A monthly temperature/precipitation emulator establishes no capability for winds. [MESMER](https://github.com/MESMER-group/mesmer) · [MESMER-M-TP](https://gmd.copernicus.org/articles/17/8283/2024/) · [ClimateBench](https://doi.org/10.1029/2021MS002954) |
| NASA/JPL AR6 tool and FACTS | Published regional sea-level distributions and modular projection workflows | Import assessed data first. Use FACTS workflows only with compatible forcing and calibrated component assumptions. [NASA tool](https://sealevel.nasa.gov/data_tools/17) · [FACTS](https://gmd.copernicus.org/articles/16/7461/2023/) |
| NOAA Sea Level Rise Viewer | Established coastal screening with connected exposure, low areas and confidence layers | Use as a method comparator for matched assumptions, including the water reference. [NOAA viewer](https://coast.noaa.gov/slr/) · [NOAA VDatum uncertainties](https://www.vdatum.noaa.gov/docs/est_uncertainties.html) |
| SFINCS, TELEMAC-2D, ANUGA, ADCIRC and D-Flow FM | Dynamic local and regional flooding through depth-integrated solvers with different mesh, coupling and setup costs | Evaluate SFINCS first for a coastal pilot. Use established solvers and their validation cases. [SFINCS](https://github.com/Deltares/SFINCS) · [TELEMAC](http://www.opentelemac.org/) · [ANUGA](https://github.com/anuga-community/anuga_core) · [ADCIRC](https://github.com/adcirc/adcirc) · [D-HYDRO](https://content.oss.deltares.nl/dhydro/D-Flow_FM_User_Manual.pdf) |

PlaSim offers a portable intermediate-complexity Earth-system research path. SPEEDY provides an established simplified atmospheric model, with the Julia-based SpeedyWeather as a separate modern option. JCM adds a differentiable atmospheric research track. Their forcings, configurations and validation cases differ. Evaluate a single standard experiment, cost per model year and cross-platform packaging before using any as a laboratory adapter. [PlaSim](https://www.mi.uni-hamburg.de/en/arbeitsgruppen/theoretische-meteorologie/modelle/plasim.html) · [ICTP SPEEDY](https://users.ictp.it/~kucharsk/speedy-net.html) · [SpeedyWeather](https://github.com/SpeedyWeather/SpeedyWeather.jl) · [JCM paper](https://gmd.copernicus.org/articles/19/6451/2026/).

The proposed distinction is a reproducible path between real global fields, assessed local relative sea-level change, and an exposure map that records every vertical transformation and assumption. This is a product hypothesis, with differentiation to be tested against the references above.

### C–H. Reference decisions

| Requested work | Reference |
|---|---|
| C. Science, interfaces, storage, renderer, flow and optimization | [Scientific architecture](SCIENTIFIC_ARCHITECTURE.md), [Software architecture](SOFTWARE_ARCHITECTURE.md), [Design system](DESIGN_SYSTEM.md) |
| D. Candidate technologies, maturities, trade-offs and licensing | [Technology decisions](TECHNOLOGY_DECISIONS.md) |
| E. Workstation requirements, volume estimates and timings | [Performance budget](PERFORMANCE_BUDGET.md), [Experiment log](../experiments/README.md) |
| F. Risks and controls | [Risk register](RISK_REGISTER.md), [Validation plan](VALIDATION_PLAN.md) |
| G. Dependencies, priorities and acceptance | [Roadmap](ROADMAP.md) |
| H. Proposed organization, registry and collaboration | [Repository layout](SOFTWARE_ARCHITECTURE.md#repository-layout), [Data sources](DATA_SOURCES.md), [Model registry](MODEL_REGISTRY.md), [AGENTS.md](../AGENTS.md), [CLAUDE.md](../CLAUDE.md) |

## Changes to the initial proposal

- **Move the coastal reference investigation forward.** A datum mistake shifts the entire water surface. Solve the vertical chain while building the atlas foundation.
- **Scope the first demonstration by inventory.** Start with SSP2-4.5 and SSP5-8.5, two candidate models, genuine temperature and 10 m wind, and a compact La Rochelle–La Pallice domain. Require proven overlap before choosing the final model pair. Add remaining SSPs as availability is established.
- **Give wind two named modes.** Historical synoptic fields and projected annual/seasonal dynamics answer different questions. Animating a monthly mean shows streamlines through that mean field. Monthly mean vector magnitude and monthly mean speed are different quantities.
- **Expose one shared scenario selection with multiple scientific products.** Climate CMIP and assessed AR6 sea-level outputs may have separate ensembles, baselines and time grids. Show them explicitly in the shared interface.
- **Gate every custom downstream model.** An emissions edit first yields a global response. Release spatial and sea-level links as independent methods after testing identifiability, applicability and uncertainty.
- **Make 2D the quantitative reference.** Both views read the same scientific products. Photo-real water is optional presentation over the same georeferenced wet mask and height. Keep a browser fallback, and limit HPC/GPU to workloads with measured benefit.
