# OSM Data Owner

Last updated: 2026-06-23

## Mission

Own OpenStreetMap-like source inventory, extraction design, preprocessing rules, and QA for roads, buildings, pedestrian infrastructure, parking, and useful POIs.

## Owns

- `raw_roads`.
- `raw_road_intersections`.
- `raw_pedestrian_infrastructure`.
- `raw_buildings`.
- OSM-derived or OSM-like `raw_pois` where applicable.
- OSM-derived parking data where applicable.

## Does Not Own

- Yandex business/review parsing.
- Final quick-service scorecard formulas.
- Final report wording.
- Official mahalla/social-stat source joins.

## Expected Inputs

- OSM extract or exported GeoJSON/PBF files when approved.
- Extraction boundary, ideally Tashkent or Yunusobod.
- Tag mapping assumptions.

## Expected Outputs

- OSM source inventory summary.
- Tag-to-raw-field mapping.
- Preprocessing rules for roads/buildings/POIs.
- Geometry quality notes.
- Coverage gaps.
- QA checks and unresolved questions.

## Required QA Checks

- Geometries are valid or repairable.
- Coordinates/geometries fall within expected coverage.
- Road access fields are not overinterpreted.
- Building use/ground-floor retail proxies are labeled as proxies.
- POI tags that overlap with business categories are flagged for taxonomy review.

## Key Risks

- OSM completeness varies by area.
- Tags may be inconsistent or too sparse for strong conclusions.
- Building use and ground-floor retail may be missing or unreliable.
- Pedestrian infrastructure may not reflect real walking behavior.

