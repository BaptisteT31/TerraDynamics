# Atlas views and coastline verification

The atlas bundles the Natural Earth 1:50m physical coastline as display context. The source archive identifies itself as version 4.1.0 in its version file. The Natural Earth download page listed version 4.0.0 when checked on 3 December 2026.

| Asset | Bytes | SHA-256 |
|---|---:|---|
| [Natural Earth coastline ZIP](https://naturalearth.s3.amazonaws.com/50m_physical/ne_50m_coastline.zip) | 455936 | `640f805509b822f57f4840a2e18d9ff2412cf1cf6976124701c2789436166fde` |
| [Bundled GeoJSON](../apps/web/public/geography/coastline-50m.geojson) | 1255403 | `366f5e8725919e0b11e518a794ba7e068ac33650a12b3a906b219812c9c55b25` |

Natural Earth grants public-domain use and redistribution in its [terms](https://www.naturalearthdata.com/about/terms-of-use/). The conversion retains longitude and latitude in degrees and rounds each coordinate to four decimal places. It produced 1,429 lines and 60,416 vertices. An adjacent-coordinate check found zero jumps greater than 180 degrees in longitude. The globe and oblique views lift the vector lines by 2,500 m for display depth separation. The coastline serves as cartographic context and is separate from the scientific raster and coastal exposure calculation.

The pre-download estimate for this asset was 500 kB of transfer and less than 8 MB of staged storage, including the archive and both copies of the output. The archive, tracked output and built copy total about 3 MB. The source archive remains in the ignored scratch directory.

```powershell
py experiments\prepare_coastline.py .scratch\ne_50m_coastline.zip apps\web\public\geography\coastline-50m.geojson
npm run build --prefix apps/web
.venv\Scripts\python.exe -m unittest discover -s tests -q
.\Lancer-TerraDynamics.bat --no-browser
py tests\browser_smoke.py --out .scratch/atlas-views-release
```

The local Python suite passed 13 tests on Windows 11 with Python 3.13.14. Browser checks use Chrome 158.0.8127.89 through Playwright on Python 3.14.3. The atlas build uses Node 24.13.1 and npm 11.8.0.

The browser suite passed in SwiftShader 3D and with WebGL disabled. Both profiles verified the local coastline asset, the Pacific framing and 2D dragging without a point change. The 3D profile also checked the oblique transition and its retained point selection. The two profiles made zero external requests and reported first readiness at about 3.0 s and 1.3 s, respectively, in that run. Screenshots confirmed the coastlines on the globe, the European oblique view and the Pacific 2D map. A separate mobile check after the compact layout adjustment measured a 306 px world map at a 402 px viewport with no horizontal overflow.
