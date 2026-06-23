# Official Geo/Social Owner

Last updated: 2026-06-23

## Mission

Own official/local geographic and social datasets: Tashkent district boundaries, Yunusobod boundary, mahalla GeoJSONs, mahalla social stats, STIR joins, and source quality notes.

## Owns

- District boundary inventory.
- Yunusobod district GeoJSON inspection.
- Mahalla boundary inventory.
- `raw_mahallas`.
- `raw_social_mahalla_stats`.
- STIR / mahalla ID join logic.
- Boundary and social-stat source dates.

## Does Not Own

- Yandex/OSM parsing.
- H3/grid scoring logic.
- Final scorecard formulas.
- LLM report prompts.

## Expected Inputs

- Approved local paths for district/mahalla GeoJSONs and social stats.
- Any source notes attached to those files.

## Expected Outputs

- Inventory of available official/local files.
- Field mapping into raw datasets.
- Geometry validation report.
- Join-key/STIR quality report.
- Coverage and freshness notes.
- Risks and unresolved questions.

## Required QA Checks

- GeoJSONs parse successfully.
- Geometries are valid polygons/multipolygons.
- Yunusobod boundary exists and is identifiable.
- Mahallas have stable IDs/names and district association.
- Social stats join to mahallas with clear match rate.
- Area/perimeter/centroid values are plausible where available.

## Key Risks

- Mahalla names may differ across sources.
- STIR joins may be incomplete or ambiguous.
- Boundary files may use different coordinate systems or geometry quality.
- Social stats may be stale or incomplete.

