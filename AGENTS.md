# TerraDynamics project instructions

Read [design study](docs/DESIGN_STUDY.md), [scientific architecture](docs/SCIENTIFIC_ARCHITECTURE.md) and [validation plan](docs/VALIDATION_PLAN.md) before changing a scientific pipeline. Check [roadmap](docs/ROADMAP.md) for phase gates.

- Keep public code and documentation in English. Keep interface copy in translation resources when an interface is added.
- Capture source versions, citations, terms, units, grids, calendars, transformations and checksums for scientific outputs.
- Place small experiments in `experiments/`. Record the environment, commands, input identities, exact test scope and locally measured results. Keep managed dependencies, source downloads and generated caches ignored.
- Separate a numerical test, a comparison with an independent reference and validation for a use case in the registry. Label synthetic fixtures everywhere they appear.
- Estimate data transfers and peak storage before fetching scientific assets. Check rights per asset before redistributing it.
- Treat a missing coastal datum transform, input licence or scenario coverage as an explicit unavailable result. Preserve earlier evidence when specifications change.
- Keep computational modules runnable independently of the renderer. Prefer tests with local, small fixtures and no credentials.
