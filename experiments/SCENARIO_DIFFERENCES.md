# Scenario difference verification

Run on 3 December 2026 on Windows 11 build 26200.9974 with Python 3.13.14 for the atlas and numerical tests, Python 3.14.3 for Playwright, Node 24.13.1, npm 11.8.0 and Chrome 158.0.8127.89. The browser evaluated the locally built bundle with external requests blocked. No scientific assets were downloaded.

| Prepared pair | SSP2-4.5 revision | SSP5-8.5 revision |
|---|---|---|
| MIROC6 temperature | `71983f7ae42006e1e07566d832d3a7b92c85b2035acdc894ba7150dbacee453f` | `0e9a91376a60b3e65e0d8ed35049c9977a0bda696d517968877f1ed83a9de21c` |
| MPI-ESM1-2-LR temperature | `e1501f53d99720b69a2cf4212cabaf25289bf9a9eb865396e14d75b789276308` | `f4931790e10c3fb0982215a049ad5c6007574f5973bfe4e59c8db5101a87c317` |
| MIROC6 wind | `6069c779b4482d15df649e58a1e5af6e6b34447db6274813aaf34c4a90e08ffc` | `a7c4bb278d7d11e94fd73046e450b170e6d1839d53006127be1149d769181bc4` |

```powershell
npm run build --prefix apps/web
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe -m terradynamics serve --port 8766
# In a second terminal
py tests\browser_smoke.py --url http://127.0.0.1:8766/ --out .scratch/atlas-difference-browser
```

- Numerical checks passed for the synthetic positive, negative, zero, non-finite and mismatched-shape cases. The HTTP test compared 43 MIROC6 temperature point values at La Rochelle–La Pallice against direct subtraction from prepared Kelvin arrays and one MIROC6 wind point value against direct component-based magnitudes. The two sampled temperature PNGs passed the provenance and payload checksum checks. Requests for unavailable support were rejected. The complete local Python suite passed 13 tests.
- Browser smoke passed with SwiftShader 3D and with WebGL disabled. Both downloaded a 12-sample temperature difference series and checked its units and subtraction order. The SwiftShader profile also rendered the difference layer on the globe. Each profile attempted zero external requests. First atlas readiness took 1545 ms and 576 ms respectively in these runs.
- External reference comparison and use-case validation remain pending. The arithmetic comparison uses the same prepared inputs as the atlas.
