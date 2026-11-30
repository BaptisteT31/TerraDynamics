# Performance and resource budget

Values below are planning estimates, with float32 at 4 bytes per cell per variable unless indicated. The [experiment log](../experiments/README.md) contains local measurements.

| Workload, assumptions | Estimate |
|---|---|
| Global 1° grid, 180 × 360 | 259,200 B scalar, 518,400 B for two wind components. Add mask, metadata and renderer padding. |
| 2015–2100 monthly at 1° | 1032 × 64,800 × 4 = 267.5 MB/variable. Two models × two SSPs × three fields = 3.21 GB. Matching historical data 1850–2014 for two models × three fields add 3.08 GB on the same hypothetical grid. |
| ERA5 hourly 0.25°, non-leap year | 1440 × 721 × 8760 × 4 = 36.38 GB/variable. Two wind components ≈72.76 GB. Subset small historical windows. |
| Pilot distribution | Aim for ≤1 GiB of prepared demo data. 86 annual time steps × 12 series of global grids at 1° ≈267 MB uncompressed. Budget high-resolution terrain and imagery independently. |
| 20 × 20 km terrain at 10 m | 4M cells. 16 MB elevation, 16 MB depth/spill, 4 MB per byte mask. A planning envelope of 20–40 bytes/cell means 80–160 MB for arrays, plus process overhead and any heap. |
| Same AOI at 1 m | 400M cells, 1.6 GB for one band. 20–40 B/cell gives 8–16 GB before overhead. Process small areas and solve inter-tile topology. |
| Reduced model | 352 time bounds × 2 scenarios × 8 configs × 61 species × 8 B ≈2.75 MB per representative array. 841 configs scales that term roughly 105-fold. Add solver matrices, temporaries and outputs. Batch after equivalence and seed checks. |

Transfer at 10–100 Mbit/s takes 8–80 s per 100 MB before latency and retries. Local sequential throughput of 250–1000 MB/s implies 0.1–0.4 s per 100 MB before decode. Actual I/O is driven by source chunk size and layout. Inspect compressed and decoded bytes for the specific query.

| Profile | Scientific processes |
|---|---|
| Minimum, 4–8 cores and 8–16 GB RAM | Published demo, static 2D and one bounded worker. Initial targets ≤2 GB typical app/browser peak and up to 5 GB free disk. Graphics capabilities determine 3D options. |
| Standard, 8–16 cores and 32 GB RAM | Selective coastal blocks, preprocessing and larger cubes. Initial 20–50 GB working disk, including remaps and temporary files. |
| Advanced, 64 GB RAM and optional dedicated GPU | Multiple analyses, more derivatives, terrain and particle budgets. 100+ GB working storage as the catalogue grows. |
| Expert workstation/HPC | Large ensembles, dynamical modelling, downscaling or retraining. Budget by domain, timestep, ensemble and output volume. |

Targets to test on a named minimum-profile Windows reference device: local demo first usable view ≤5 s p95 with warm installation, cached time change ≤350 ms p95, cached point chart ≤500 ms p95, cancel acknowledgement ≤500 ms p95, animation frame interval ≤33.3 ms p95 on an explicitly reported graphics profile. Static 2D must function without WebGL. A 10 m connected mask over 4M loaded cells targets ≤1.5 s p95. Measure cold/warm runs, acquisition, peak RSS, disk/scratch, GPU renderer, CPU, browser and OS separately.

Preflight inspects object sizes, effective chunks, dtype and mask arrays, staging/overviews, available disk/RAM and graphics capability. Estimate CPU cost with previous measured runs and declare unknowns. Bounds and concurrency precede any user-approved change to working resolution. Record estimates and measured use per run.
