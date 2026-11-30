# Project vision

TerraDynamics lets users explore the climate system from published global fields down to local exposure assessments. Three workflows share a catalogue and provenance model.

1. **Explore** observations, reanalysis and published projections using maps, time series, and comparisons.
2. **Estimate coastal exposure** using a declared scenario, regional relative sea-level change, a compatible water reference surface and a terrain model.
3. **Run experiments** with custom emissions, a reduced-complexity climate model and, after independent evaluation, selected spatial emulators.

Every output carries an origin, data version, scenario or experiment, units, grid, effective spatial scale, time support, method, licence and limitations. The user can retrieve the underlying asset and export the run manifest. Classification and trust are orthogonal. An observed field can be provisional, and a published projection can be locally unverified.

## First public demonstration

A local package opens an interactive globe with two SSPs, two climate models where the data overlap, real temperature and near-surface wind fields, a decades-long timeline, point series and paired scenario comparisons. A coastal pilot shows a published regional relative sea-level series with quantiles, plus connected static exposure and depth at multiple supported water levels. The map shows a real orthophoto or basemap, terrain provenance and the treatment of defences. The quantitative 2D view works with CPU-only essential workflows. The 3D surface is conditional on graphics capability.

The proposed pilot is La Rochelle–La Pallice, with an initial compact AOI spanning genuine sea boundaries, lowlands and at least one barrier. The tide gauge and national terrain sources make the location worth testing. A release map depends on proving compatible water and elevation references for the area. A separately labelled manual-level demonstration can proceed once the water level's reference is defined. [SHOM station](https://refmar.shom.fr/donnees/34) · [IGN LiDAR HD terrain product](https://www.data.gouv.fr/datasets/mnt-lidar-hd).

## Product boundaries

Project-level observation does not resolve a building-scale climate signal. Screen pixels, source-grid spacing and effective physical resolution are separate metadata. The platform represents individual ESM members, model aggregates, emulator draws and assessed probabilistic products with their own statistical meanings. Projected conditions remain conditional on scenario and method. Custom global emissions initially lead to global climate outputs. Every additional link to regional climate or coastal impacts requires its own scientific evidence and applicability rules.
