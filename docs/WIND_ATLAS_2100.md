# MIROC6 surface wind, 2100

The atlas includes twelve monthly MIROC6 wind frames for 2100 in each of SSP2-4.5 and SSP5-8.5. Both use member `r1i1p1f1`, native grid `gn` at 128 × 256 cells and archive version `v20190627`. The inputs are CMIP6 Amon `uas` and `vas`, the eastward and northward monthly mean wind components. The checked scalar height coordinate is 10 m above the surface. [CMIP6 Amon variable definitions](https://github.com/PCMDI/cmip6-cmor-tables/blob/main/Tables/CMIP6_Amon.json) · [CF standard names](https://cfconventions.org/Data/cf-standard-names/85/build/cf-standard-name-table.html) · [AWS CMIP6 archive](https://registry.opendata.aws/cmip6/)

## Reading the map and point series

- Colour shows the magnitude of the monthly mean vector at each cell, calculated from the source components as `sqrt(u² + v²)`. The colour scale saturates at 15 m/s and point queries retain higher magnitudes when present.
- Arrows point along the flow. The turquoise arrow uses the selected point's cell. The inspector dial also points downwind with north up, while the numerical bearing gives the wind origin. Norms below 0.1 m/s retain their scalar value and omit symbols. Symbols are limited to ±75°. The interactive [vector layer](../experiments/VECTOR_DISPLAY.md) samples visible cells as the camera moves. Legacy PNG downloads with `arrows=true` retain their original spacing of eight latitude rows and twelve longitude columns.
- A point query returns the signed eastward and northward components in m/s, vector magnitude and wind origin in degrees clockwise from geographic north. For example, an eastward flow originates from 270°. Missing component values leave the vector undefined. A zero vector has no origin direction.
- Both scenarios use matching cell bounds and monthly support. Scenario curves share the native cell, horizontal period and vertical level for this product. The inspector reports the spherical area-weighted mean over valid cell magnitudes.

The preparation pipeline independently decodes both components and checks variable identity, units, model and member, height, native axes and bounds, monthly support and calendar before combining them. The 2D and globe views use the same prepared imagery and point query. The wind manifest includes individual input handles, versions, licences and SHA-256 fingerprints, plus the rendering method and supported periods. The producer's archived inputs are CC BY-SA 4.0. [MIROC6 model description](https://gmd.copernicus.org/articles/12/2727/2019/) · [CMIP terms](https://www.wcrp-cmip.org/cmip-data-citation-and-licenses/)

## Reproduction

```text
terra asset plan --variable wind
terra asset fetch --variable wind
terra product build --variable wind
terra point 46.16 -1.22 --variable wind --scenario ssp585
terra serve
```

The two wind products require about **34.8 MB** of public source inputs, plus the shared coastline file. The complete temperature and wind cache requires about **186.1 MB**. The API accepts `variable=wind` for series, frames and manifest retrieval. Wind frames accept `arrows=true`. Temperature remains the default variable of the unqualified routes.

Wind arrows, component bounds and monthly comparisons are tested in the local browser and API. The Phase 0 wind animation experiments remain recorded separately. [Phase 0 experiments](../experiments/README.md)

The preparation loads one source chunk at a time. The largest decoded wind chunk is about 126 MB before temporary masks and render buffers. Twelve local numerical and HTTP checks passed. The two January SSP2-4.5 arrays match the separate Phase 0 extraction bit for bit. The point checks use the same pinned source files. [Numerical verification](../experiments/results/wind-atlas.json)

Chrome validation exercised both map modes, the arrow toggle, point components and the wind manifest. The test recorded zero external requests with SwiftShader and with WebGL disabled. [Browser verification](../experiments/results/wind-browser.json)
