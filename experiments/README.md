# Phase 0 experiment log

Measurements recorded on 30 November 2026 on Windows 11 build 26200, Intel Core Ultra 9 185H (16 physical cores, 22 logical processors), 31.4 GiB installed RAM and Python 3.13.14. Numerical versions are listed in [requirements.txt](requirements.txt) and OpenBLAS was limited to one thread. Chrome 158.0.8127.88 ran headless at a 960 × 655 viewport with a 900 × 540 canvas and explicit ANGLE SwiftShader. These timings describe one workstation. Warm repetition may benefit from the filesystem cache, and source acquisition, peak RSS and end-to-end application latency were outside the timed sections.

| Trial | Measured result | Evidence and scope |
|---|---|---|
| 1. CMIP6 block reading | Warm median 42.89 ms for tas, 33.94 ms for uas and 33.21 ms for vas. A prepared 131,200-byte tas frame read in 0.275 ms median. | One native MIROC6 member, SSP2-4.5, 2100-01 monthly mean, 128 × 256 native T85 Gaussian grid, nominal 250 km from producer metadata. Source tas block alone was 34.21 MB compressed and 78.64 MB decoded. A single time step touches the whole block. The equality check for the prepared frame passed. [Read observations](results/cmip-read.json) · [Input manifest](results/cmip-inputs.json) |
| 2. Global wind rendering | The final 5,000-particle WebGL2 passes yielded p50 16.7–33.3 ms and p95 50.0–66.7 ms frame intervals. An earlier 2,500-particle variant yielded p95 49.9–50.1 ms. The initial Canvas 2D trial at 5,000 particles yielded p95 350 ms. | Real monthly mean 10 m eastward/northward components, matched grid and time, orthographic globe, CPU particle advection, WebGL drawing. Metric and seam assertions passed. The 5,000-particle software profile missed the 33.3 ms p95 budget. The Canvas trial used an earlier uniform-latitude seed layout. Moving the per-frame WebGL error check to after the timing window lowered median invocation cost but left intermittent stalls. [Final WebGL passes](results/browser-webgl-final.json) · [Earlier 5,000-particle run](results/browser-webgl-5000.json) · [Earlier 2,500-particle run](results/browser-webgl-2500.json) · [Initial Canvas run](results/browser-canvas-initial.json) |
| 3. FaIR | Solver median 332.3 ms, 1.221 s median including local configuration and run. All eight parameter sets had finite 2100 outputs and responded in the expected direction for the two pathways. | FaIR v2.2.4, calibration 1.4.1, eight identified configs and two upstream illustrative **draft** pathway extensions, 1750–2101 boundaries. This checks execution and basic response. Independent reproduction of a reference ensemble and release validation remain open. [Run observations](results/fair-run.json) · [Input manifest](results/fair-inputs.json) |
| 4. Regional AR6 reading | 33.0 ms warm median including decoding and calculation of sample quantiles. The downloaded data block was 39.88 MB and expands to 101.2 MB. | La Rochelle–La Pallice ID 466, SSP2-4.5, workflow 1e, 2100, 5,000 of 20,000 draws. Quantiles in the raw record are calculated from the selected sample block. Full assessed summary, comparison with an authoritative point export and vertical tie to the DEM remain open. [Read observations](results/ar6-read.json) · [Input manifest](results/ar6-inputs.json) |
| 5. Connected static inundation | Five masks took 70.6 ms median on 1024² cells and 437.2 ms on 2048². The Python minimax reference took 341.4 ms at 256² and matched the five propagation masks cell for cell. | Synthetic terrain, known sea seeds, barrier overtopping, closed basin, diagonal and NoData controls. Data loading/creation is outside the timings. Real-site vertical and topology validation remain open. [Mask observations](results/coastal-mask.json) |
| 6. 3D water surface | On a 128² synthetic terrain, the 6,262 wet cells generated 12,524 water triangles and 71,425 distinguishable water pixels. Final mesh/shader setup 28.7–33.0 ms in three runs, buffered draw call p95 0.2 ms. | The mesh follows the connected mask at 3 m in a synthetic reference system. The loop calls gl.finish(), then verifies a separate framebuffer read. Draw times reflect this browser/driver harness, with no camera movement or Cesium. Terrain alignment against real-world controls remains open. [WebGL observations](results/browser-webgl-final.json) |

## Interpretation

The tested source layout forces a full block decode for each selected frame. Phase 1 should profile point reads separately. Favor local prepared products for the timeline and avoid using the illustrative single-frame format as the scientific archive. The successful gauge read establishes a feasible import path. Prefer the smaller published point summaries in the product. For coastal work, a real DEM and the water-reference audit are the first substantive gates. The synthetic calculation verifies connectivity assumptions and basic geometry, and its cost suggests starting with compiled per-level propagation before investing in a production spill raster.

## Reproduce

From the repository root, use a shell with Python 3.13 available as `python`. Install the pinned direct dependencies in an isolated environment, with Chrome installed for the graphical tests. On Linux/macOS, substitute the virtual environment path `.venv/bin/python`. Controlled versions of transitive dependencies and OS/GPU diversity are Phase 1 work.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r experiments\requirements.txt
$env:OPENBLAS_NUM_THREADS = '1'
.\.venv\Scripts\python.exe experiments\prepare_inputs.py cmip
.\.venv\Scripts\python.exe experiments\prepare_inputs.py ar6
.\.venv\Scripts\python.exe experiments\prepare_inputs.py fair
.\.venv\Scripts\python.exe experiments\climate_arrays.py
.\.venv\Scripts\python.exe experiments\sea_level_samples.py --site-id 466
.\.venv\Scripts\python.exe experiments\fair_trial.py
.\.venv\Scripts\python.exe experiments\coastal.py
.\.venv\Scripts\python.exe experiments\browser_trial.py --software --passes 3
.\.venv\Scripts\python.exe experiments\browser_trial.py --software --passes 3 --particles 2500
```

The downloader checks advertised size and caps every object, verifies SHA-256 against the retained manifests and uses local cache under `.scratch/`. Actual source totals were 51.75 MB CMIP, 42.56 MB AR6 and 2.94 MB FaIR, about 97.24 MB combined. Package downloads are separate. Browser runs save test measurements and labelled screenshots under `.scratch/`. `--wind-renderer canvas --passes 1` runs the slower Canvas comparator using the current particle initialization.

## Attribution

- **CMIP6** · MIROC6 ScenarioMIP, SSP2-4.5, r1i1p1f1, Amon, gn, v20190627. MIROC producer metadata declares CC BY-SA 4.0. Input manifests identify all used objects. [WCRP citation and licences](https://www.wcrp-cmip.org/cmip-data-citation-and-licenses/) · [AWS archive](https://registry.opendata.aws/cmip6/) · [MIROC6 model description](https://gmd.copernicus.org/articles/12/2727/2019/).
- **Sea level** · Fox-Kemper et al. (2021), IPCC WGI AR6 chapter 9. Kopp et al. (2023), FACTS v1.0. Garner et al. (2021), IPCC AR6 Sea Level Projections v20210809, accessed 30 November 2026. Data are CC BY 4.0 according to source metadata. Thanks to the projection authors, funding agencies and NASA Sea Level Change Team for the public data and viewer. [AR6 chapter 9](https://www.ipcc.ch/report/ar6/wg1/chapter/chapter-9/) · [FACTS](https://gmd.copernicus.org/articles/16/7461/2023/) · [Versioned dataset](https://zenodo.org/records/6382554) · [Rutgers data guide](https://github.com/Rutgers-ESSP/IPCC-AR6-Sea-Level-Projections).
- **FaIR** · FaIR project v2.2.4 and its published calibration example and files. [FaIR example documentation](https://docs.fairmodel.net/en/v2.2.4/examples/calibrated_constrained_ensemble.html) · [Tagged example inputs](https://github.com/OMS-NetZero/FAIR/tree/v2.2.4/examples/data/calibrated_constrained_ensemble).
