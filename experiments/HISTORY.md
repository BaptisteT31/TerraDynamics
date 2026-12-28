# History and projection extension

## What the two timelines represent

The observation-based analysis covers 1850–2025. The map uses the HadCRUT.5.2.0.0 analysis ensemble mean, a blend of land air and ocean surface temperatures with statistical reconstruction in parts of the grid. Each 5° × 5° value is an anomaly relative to 1961–1990. A missing month makes the annual cell unavailable. The map is transparent there. The valid area fraction uses spherical bounds. It counts cells with 12 finite monthly estimates, including inferred values. It cannot measure direct observational coverage.

The official global mean and its 2.5% and 97.5% limits come from the separate global annual CSV. These limits include coverage uncertainty and apply to the global series only. The local annual grid has no estimated confidence limits in this release. The source NetCDF ends in October 2026, so both products stop in December 2025. Map colour saturates at ±4 °C. Point exports retain the numerical values.

The projection view includes 86 annual means from 2015–2100 and January through December 2100, on each native model grid. The two additional MIROC6 chunks and the existing MPI chunks contain all 1,032 months per run. Schema 3 preserves the member, calendars, bounds, licence and source versions from the [prior recipe](../docs/ATLAS_2070_2100.md). The earlier products remain readable. The 2015–2025 overlap permits browsing the two sources separately. Air temperature in the models and the blended historical anomaly have different physical definitions.

## Reproduction

The checked-in analysis archive is 1,234,012 bytes, SHA-256 `c703ef34bd4ea3d4e479e93f83c4835617b69f1d287fa81da03e659b76a9e965`. The [source inventory](../src/terradynamics/history.py) specifies the URLs, sizes and checksums. The upstream files can change under the same URL. Archive the matching inputs for exact reproduction. The build rejects later revisions. The Met Office term and attribution record accompanies the exported manifest.

HadCRUT.5.2.0.0 data were obtained from [the Met Office](https://www.metoffice.gov.uk/hadobs/hadcrut5/) on 28 December 2026 and are © British Crown Copyright, Met Office 2026, provided under an [Open Government License](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). [Morice et al. (2021)](https://doi.org/10.1029/2019JD032361) · [Data and uncertainty documentation](https://www.metoffice.gov.uk/hadobs/hadcrut5/data/HadCRUT.5.2.0.0/download.html) · [Terms](https://www.metoffice.gov.uk/hadobs/hadcrut5/terms_and_conditions.html)

The four new inputs total 127,695,162 bytes. The pre-transfer working-space estimate was under 350 MB of additional disk space. Scientific source files and rebuilt CMIP6 products stay local. For the optional source check, place the named NetCDF and CSV in `.scratch` and provide netCDF4 1.7.5.1.post1 in the experiment environment. Only regeneration and source checks use netCDF4.

```powershell
python experiments/prepare_hadcrut.py
terra asset fetch --variable tas
terra product build --variable tas
python experiments/check_history.py
python -m unittest discover -s tests -q
npm run build --prefix apps/web
.\Lancer-TerraDynamics.bat --no-browser
py tests/browser_smoke.py --out .scratch/atlas-history-browser
```

## Local results

Windows, Python 3.13.14 for the atlas, Python 3.14.3 for Playwright, Node 26.14.0, Chrome 159.0.8154.113. The source check used the cached netCDF4 package. The browser test used the six local products and the bundled analysis.

| Test | Result |
|---|---|
| Recompute each annual cell using calendar month lengths independently of CF duration decoding | 456,192 grid positions including missing values. Maximum absolute error on finite cells 2.38 × 10⁻⁷ °C, tolerance 10⁻⁶ °C. Missing masks matched. |
| Compare published global summary, lower and upper values | All 176 rows matched the annual CSV exactly. The area represented on the map was 30.85% in 1850 and 97.74% in 2025. |
| Recompute temperature at 46.16° N, 1.22° W directly from monthly blocks | 344 annual values across four runs within 0.00002 K. |
| Load previous builds and compare every overlapping field | All four combinations matched the old 31 annual and 12 monthly arrays element by element. |
| Local API and numerical tests | 17 passed. The history tests also run without any CMIP6 cache. |
| Browser, SwiftShader and WebGL disabled | Both passed the history selection, export, return to 2015 and existing explorer checks. No external requests. First readiness 13.71 s and 5.16 s respectively. One 2D switch took 12.42 s and 0.23 s respectively. A five-second wait failed in an earlier run. The suite now waits up to 25 s. These individual measurements do not establish throughput or a hardware performance guarantee. |

These are transformation and integration checks. An evaluation against an independent dataset and validation for a named scientific use remain open.
