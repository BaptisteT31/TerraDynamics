# Camera-aware wind display

## Scope

The interactive globe, oblique projection and 2D reference map render wind arrows separately from the scalar PNG. No new scientific downloads, input changes or product rebuilds are required for an existing wind atlas. Restart the API after updating the code. The original PNG route with `arrows=true` is still available for earlier clients.

The [wind atlas](../docs/WIND_ATLAS_2100.md) identifies the MIROC6 member, monthly 10 m eastward and northward means, archive versions, terms and numerical checks. The [source inventory](../src/terradynamics/sources.json) contains the checksums. The [50m coastline](ATLAS_VIEWS.md) has the same source geometry as before. Its vertices are projected into a high-density canvas, with a dark core and a light casing. The optional 30° graticule is geographic. The rim around the ellipsoid is decorative. Neither overlay represents model resolution.

## Rendering contract

- Query `/api/v1/wind/2100-07.bin?model=MIROC6&scenario=ssp245` for July. The endpoint returns 527,400 bytes for the 128 × 256 native grid. Read little-endian float64 values in this order — format version 1, row count, column count, row count + 1 latitude edges in degrees, column count + 1 longitude edges in degrees, then complete row-major eastward and northward fields in m/s. Disabled or difference views need no vector query. Each response identifies its parent revision and payload SHA-256. A parent mismatch suppresses the arrows.
- A staggered screen lattice uses 54, 37 or 26 CSS pixels of horizontal spacing. Invert the camera projection at each sampled location and use the containing native cell, wrapping longitude. Keep at most one arrow per cell. Give the selected cell priority and draw its arrow in turquoise. Skip missing or sub-0.1 m/s magnitudes and locations beyond ±75°. Suppress arrows near the apparent limb when the view-normal cosine falls below 0.33.
- On the ellipsoid, project a short local east/north tangent into the current camera plane. In the equiangular reference view and the tilted geographic plane, correct longitude displacement by the cosine of latitude. Normalize in screen space. Arrow length increases with speed and saturates at 15 m/s. The indicator in the inspector points downwind on a north-up dial. The numerical bearing reports the opposite direction, clockwise from geographic north. These monthly mean vectors cannot resolve individual storms.
- Coastlines, the pin, grid and arrows use the same camera. The globe hides far-side vertices using the ellipsoid normal. Zooming changes the visible sample and leaves the source values and point exports unchanged.

## Local checks

Windows, Python 3.13, Node 26.14.0, CesiumJS 1.147.0 and Chrome 159.0.8154.113. Run with the local atlas prepared, web dependencies installed and server restarted on port 8765.

```powershell
python -m unittest discover -s tests -v
node --test apps/web/tests/wind.test.mjs
npm.cmd run build --prefix apps/web
py tests/browser_smoke.py --out .scratch/atlas-vector
```

All 34 Python checks passed with local products. The July 2100 API arrays and bounds were checked against the prepared fields for both scenarios. Three synthetic JavaScript tests passed. They cover binary layout, seam and polar handling, missing and calm cells, deduplication, arrow orientation and saturation, and 100 comparisons of tangent components against geographic finite differences with absolute tolerance 10⁻⁸.

The Chrome smoke suite exercised SwiftShader and disabled WebGL with zero external requests. The final targeted inspection used MIROC6 SSP2-4.5 in July 2100. At 1480 × 1000, regular spacing showed 149 arrows on the world globe and 526 after focusing on La Rochelle. At 390 × 844, 51 arrows were visible on the globe. Counts depend on viewport and camera. These are display checks. No independent wind reanalysis or weather station data were used.
