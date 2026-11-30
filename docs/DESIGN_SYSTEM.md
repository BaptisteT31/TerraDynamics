# Design system

## Layout

Use the globe or map as the primary work area. Keep the scenario, model, variable and time controls immediately accessible. Use a collapsible left layer panel, a compact time strip below the viewport, and a right inspector for selected scientific context, series and provenance. Retain the current AOI and selection when the user changes between 2D and 3D. A comparison uses synchronized extents and consistent legend scales with explicit differences in native support.

| Surface | Phase and contents |
|---|---|
| Global Explorer | First release. Globe, 2D reference, variable/layer picker, time, point readout. |
| Climate Scenarios and Analytics | First release. Model and SSP comparison, point series and export. Regional polygons, weighted summaries and ETCCDI indicators require suitable support and later releases. |
| Sea Level & Coastal Impact | First release with validated datum. Gauge, trend and quantile controls, basemap, depth/exposure, hypothetical levels, before/after and 3D when supported. |
| Data Manager and Scientific Documentation | First release essentials. Availability, assets, sources, citations, technical and scientific status, reference periods and export. |
| Atmosphere, Oceans, Cryosphere, Simulation Laboratory | Expand after domain products pass gates. Show only working modules and available controls. |

## Visual tokens

| Token | Dark | Light | Role |
|---|---|---|---|
| Viewport | `#101822` | `#F2F6F9` | Quiet scientific canvas |
| Panel | `#182433` | `#FFFFFF` | Controls and data tables |
| Primary text | `#EAF1F7` | `#172230` | UI and labels |
| Secondary text | `#B7C7D6` | `#526477` | Provenance and secondary context |
| Focus / action | `#66CFE0` | `#006B80` | Keyboard focus and selected controls |

Use Inter or system sans. Use tabular numerals for tables and units. Use 4/8/16/24 px spacing as defaults. Review foreground contrast in both themes. Use a sequential palette for depth or absolute magnitude, a zero-centred diverging scale for signed anomalies, and a distinct patterned or neutral treatment for NoData and uncertain coverage. Give selected layers an explicit unit, range, origin and time support. Keep the scale fixed during scenario playback or comparison unless the user changes it.

## Interaction states

Exploration mode uses real displays with essential assumptions visible. Expert mode exposes method, baseline, resolution, quantiles, transformation and export details. A mode change preserves state. Use keyboard-accessible time and map controls, text labels for icons, reduced-motion option, focus visibility and screen-reader status for long jobs. Latency states include cached, loading with cancellable prefetch, unavailable with reason and degraded graphics mode. Avoid automatic transitions between hypothetical and projected water settings.

Wind labels distinguish historical reanalysis, projected mean and other temporal supports. The wind animation can stop independently from the timeline. Water views share a computed mask. Use realistic styling for context and a quantitative depth palette for reading values. The user can reach the source, processing metadata and validity limitations from the legend and chart. Store all prose labels in EN/FR dictionaries, format dates and numbers by locale, and retain scientific symbols/units in exports.
