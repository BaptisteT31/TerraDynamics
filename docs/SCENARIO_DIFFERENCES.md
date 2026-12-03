# Scenario difference layers

Select **Difference** in the atlas map toolbar to map SSP5-8.5 minus SSP2-4.5. The subtraction order stays fixed when changing the selected scenario. Map picking, coordinates, timeline and the point chart use the same signed field. The point panel exports the full series and its source metadata as JSON.

The local catalogue enables this layer only when both prepared products share model, member, units, calendar, native grid and frame intervals for the requested period. Current prepared temperature pairs support monthly 2100 and annual 2070–2100 for MIROC6 and MPI-ESM1-2-LR. The MIROC6 wind pair supports monthly 2100. Unavailable pairs return `MATCHED_SCENARIO_PAIR_UNAVAILABLE`.

The computation subtracts the two prepared native values on the intersection of their finite-cell masks. Air-temperature differences are in kelvin. The wind result is the difference of the magnitudes of two mean monthly 10 m wind vectors, in metres per second. It has no flow direction. Temperature and wind use fixed symmetric display limits of ±8 K and ±4 m/s. Colour saturates beyond those limits while exported point values retain the calculated magnitude to two decimal places. Missing map cells are transparent and missing point samples are null.

The local API serves `/api/v1/difference/series` and `/api/v1/difference/frames/{frame_id}.png`. Both accept model, variable and period. The series also accepts latitude and longitude and describes its containing cell. Series and PNG metadata include the subtraction order, source versions, citations, terms, source file records, prepared revisions and native grid checksums. The PNG embeds that metadata in the `TerraDynamics` text field and returns `X-Content-SHA256` for the image bytes.

The layer describes two conditional model runs. It is an experimental comparison product without a historical reference period, an ensemble uncertainty estimate or an external observational evaluation. See the [experiment record](../experiments/SCENARIO_DIFFERENCES.md) for the numerical and browser checks.
