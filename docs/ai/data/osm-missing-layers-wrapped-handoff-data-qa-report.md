# OSM Missing-Layers Wrapped Handoff Data QA Report

Date: 2026-06-24
Owner: Data QA Owner
Status: canonical raw handoff accepted with restrictions

## Scope

Validate the OSM missing-layers canonical raw handoff artifacts under `local_temp_osm_missing_layers_handoff_parent_smoke/` for ADR-0004 compatibility, row-count consistency, GeoParquet metadata, geometry health, provenance fields, raw tag preservation, derived-intersection semantics, path hygiene, and allowed/blocked downstream uses.

This report covers:

- `raw_roads.geoparquet`
- `raw_buildings.geoparquet`
- `raw_pois.geoparquet`
- `raw_pedestrian_infrastructure.geoparquet`
- `raw_parking.geoparquet`
- `raw_road_intersections.geoparquet`
- `manifest.json`
- `validation.json`

## Non-Scope

- Running the external OSM extractor.
- Running OSMnx, Overpass retrieval, scraping, network access, dependency installs, migrations, destructive commands, or config/secret changes.
- Editing wrapper code, shared memory, ADRs, owner docs, or temp output artifacts.
- Approving production source-use rights.
- Approving final scorecard scoring, evidence packets, user-facing access/walkability/parking/commercial-frontage claims, or top-zone ranking.
- Solving OSM POI versus Yandex business duplicate/taxonomy policy.

## Verdict Summary

| Gate | Status | Rationale |
| --- | --- | --- |
| Canonical raw handoff | `pass_with_restrictions` | All six GeoParquet files are readable, have GeoParquet metadata, match expected and manifest row counts, use EPSG:4326, have 0 empty/invalid geometries, preserve required IDs/hashes, and path hygiene passed. |
| Limited feature dry-run | `allowed_with_proxy_caveats` | Feature-layer experiments may proceed only if OSM-derived fields are labeled as proxies, source coverage caveats remain visible, and unsupported semantics are not zero-filled or promoted into claims. |
| Final scoring | `blocked` | Source-use status, completeness, cross-source duplicate policy, and proxy semantics are unresolved. Scoring must not treat these layers as authoritative ground truth. |
| User-facing claims | `blocked` | The handoff does not justify claims about good/bad access, walkability, parking, commercial frontage, demand, or competitor saturation. |

## Manifest and Validation Consistency

Passed:

- `manifest.json` is readable.
- `validation.json` is readable.
- Manifest and validation schema version match: `osm_missing_layers_handoff.v0.1`.
- `validation.json` reports `ok=true`.
- Wrapper issue counts: 0 blockers, 4 warnings, 0 info.
- Manifest output artifact names match the expected six GeoParquet files plus `manifest.json` and `validation.json`.
- Manifest record counts match independent GeoParquet reads for every layer.
- Manifest and validation path hygiene checks found 0 real local path hits.

Expected wrapper warnings:

- `raw_roads_polygon_highway_features`: 3 road polygon features.
- `raw_buildings_non_polygon_features`: 146 non-polygon building records.
- `raw_parking_nan_category_helpers`: 44 parking `nan`/null category helper values.
- `raw_road_intersections_proxy_semantics`: intersections are deterministic vertex-cluster proxies, not routing topology.

## Row Counts and Geometry QA

| Artifact | Rows | Expected | CRS | GeoParquet metadata | Geometry types | Empty | Invalid |
| --- | ---: | ---: | --- | --- | --- | ---: | ---: |
| `raw_roads.geoparquet` | 39,384 | 39,384 | EPSG:4326 | present | `LineString`: 39,381; `Polygon`: 3 | 0 | 0 |
| `raw_buildings.geoparquet` | 289,536 | 289,536 | EPSG:4326 | present | `Polygon`: 289,376; `MultiPolygon`: 14; `Point`: 139; `LineString`: 7 | 0 | 0 |
| `raw_pois.geoparquet` | 21,025 | 21,025 | EPSG:4326 | present | `Point`: 16,464; `Polygon`: 4,458; `LineString`: 101; `MultiPolygon`: 2 | 0 | 0 |
| `raw_pedestrian_infrastructure.geoparquet` | 42,700 | 42,700 | EPSG:4326 | present | `LineString`: 34,260; `Point`: 7,774; `Polygon`: 666 | 0 | 0 |
| `raw_parking.geoparquet` | 4,611 | 4,611 | EPSG:4326 | present | `Polygon`: 4,471; `Point`: 95; `LineString`: 45 | 0 | 0 |
| `raw_road_intersections.geoparquet` | 40,331 | 40,331 | EPSG:4326 | present | `Point`: 40,331 | 0 | 0 |

CRS assessment:

- Persisted raw geometries are WGS84/EPSG:4326, consistent with ADR-0004 raw geometry expectations.
- Any downstream distance, area, buffer, catchment, or density calculation must use EPSG:32642 or a documented geodesic method. Do not calculate meters directly in EPSG:4326.

## Source-Layer Field QA

Source layers checked:

- `raw_roads`
- `raw_buildings`
- `raw_pois`
- `raw_pedestrian_infrastructure`
- `raw_parking`

Passed for every source layer:

- `source_feature_id` column present.
- `osm_id` column present.
- `source_tags_json` column present.
- Missing `source_feature_id`: 0.
- Duplicate `source_feature_id`: 0.
- Missing `osm_id`: 0.
- Duplicate `osm_id`: 0.
- Missing `source_tags_json`: 0.
- `raw_tags_preserved=true` for all rows.
- `source_tag_payload_status=preserved_in_source_tags_json`.

Assessment:

- Full source tags are preserved for all source-extracted layers.
- This resolves the earlier simplified road/building handoff's full-tag blocker for raw handoff QA.
- It does not by itself approve strong access, walkability, parking, or building-use semantics. Those require feature-specific parsing and coverage QA.

## Derived Intersection QA

Passed for `raw_road_intersections`:

- `intersection_id` present.
- `source_road_refs_json` present.
- `degree_count` present.
- `road_class_summary_json` present.
- `derivation_algorithm` present.
- `tolerance_m` present.
- `metric_crs` present.
- `derivation_semantics` present.
- Missing `intersection_id`: 0.
- Duplicate `intersection_id`: 0.
- `raw_tags_preserved=false` for all rows.
- `derivation_semantics=derived_vertex_cluster_proxy_not_routing_topology`.

Assessment:

- `raw_tags_preserved=false` is acceptable for this layer because it is derived, not a direct OSM feature layer.
- The layer can support cautious intersection-density/connectivity proxy experiments only.
- It must not be described as a routing graph, travel-time network, or authoritative topology model.

## Hash and Path Hygiene QA

Passed:

- `raw_record_hash` present in every layer.
- Missing `raw_record_hash`: 0 for every layer.
- Duplicate `raw_record_hash`: 0 for every layer.
- `manifest.json`: 0 real local path hits.
- `validation.json`: 0 real local path hits.
- GeoParquet string columns across all six layers: 0 real local path hits.
- Row-level `source_signature` uses sanitized source signature `local_osm_pipeline/`.
- This report records only sanitized artifact labels and relative artifact names.

## Warnings and Restrictions

### Road Polygon Features

`raw_roads` contains 3 `Polygon` records. They are acceptable in source-shaped raw handoff because they preserve source facts, but line-only road feature logic must filter or explicitly handle them. They must not silently enter road-length, road-density, or proximity calculations.

### Building Non-Polygon Records

`raw_buildings` contains 146 non-polygon records: 139 `Point` and 7 `LineString`. They are acceptable in source-shaped raw handoff, but building-footprint feature logic must filter to `Polygon`/`MultiPolygon` or separately define how non-footprint records are used.

### Parking Category Helpers

`raw_parking` contains 44 `raw_category_value` values that read as `nan`/null helper values. Canonical raw can preserve them, but feature mapping must clean or quarantine them before parking subtype features are generated. Missing category helper values mean unknown, not no parking or unusable parking.

### Intersection Proxy Semantics

`raw_road_intersections` is a deterministic vertex-cluster proxy. It is not routing topology and does not infer non-node crossings where road geometries cross without shared vertices. Any feature using this layer must carry proxy semantics.

## Allowed Uses

Allowed now:

- Canonical raw handoff archival and inspection for all six OSM missing-layer datasets.
- Wrapper QA, provenance QA, path-hygiene QA, CRS/GeoParquet QA, duplicate-key QA, hash QA, and geometry QA.
- Development of downstream readers that preserve proxy labels and null semantics.
- Limited normalized feature-layer dry-run using these layers only as proxy inputs after parent integration records the restrictions.

Allowed in limited feature dry-runs, with explicit caveats:

- Road geometry counts, road length, major-road proximity, and road density as ambiguous visibility/access/friction proxies.
- Building footprint count/area/density only after filtering non-polygon building records or explicitly handling them.
- POI/anchor proximity/count prototypes only as OSM-mapped context, not exhaustive demand or competition evidence.
- Pedestrian infrastructure counts/length/proximity only as mapped-infrastructure proxies, not a network walkability score.
- Parking feature prototypes only with null semantics preserved as unknown and without public/free/capacity claims.
- Intersection density/connectivity proxies only with `derived_vertex_cluster_proxy_not_routing_topology` semantics.

## Blocked Uses

Blocked:

- Final scorecard scoring.
- Top-zone ranking from OSM/access features.
- User-facing claims about good/bad access, walkability, parking, commercial frontage, ground-floor retail, or demand.
- Treating sparse or missing OSM tags as absence on the ground.
- Treating building density as demand proof.
- Treating major-road proximity as unambiguously positive.
- Treating parking absence in OSM as no parking.
- Treating pedestrian infrastructure absence in OSM as poor walkability.
- Treating `raw_road_intersections` as routing topology or travel-time graph evidence.
- Merging OSM food POIs with Yandex businesses without a duplicate/taxonomy policy.
- Production use while source-use status remains unresolved.

## Data Completeness Assessment

This QA pass confirms the handoff is structurally complete for the six requested OSM raw datasets. It does not prove real-world completeness.

Important limitations:

- OSM-mapped POIs, pedestrian infrastructure, parking, and buildings can be sparse or unevenly tagged by area.
- Source freshness is recorded as an extractor-level limitation rather than per-object OSM freshness.
- Cross-source duplicate handling with Yandex businesses remains unresolved.
- Coverage outside the selected district still needs feature-layer coverage checks for 500m edge catchments.
- Geometry exceptions must be handled before any metric feature calculation.

## Handoff

Files touched:

- `docs/ai/data/osm-missing-layers-wrapped-handoff-data-qa-report.md`

Assumptions:

- `local_temp_osm_missing_layers_handoff_parent_smoke/` is the parent real-smoke output directory requested for this QA pass.
- The six wrapped GeoParquet files are the canonical raw handoff candidates produced by `tools/processing/osm_missing_layers_handoff.py`.
- GeoPandas/PyArrow reads are sufficient for this bounded Data QA pass.
- Source layers are allowed to preserve source-shaped geometry exceptions in raw handoff; feature logic must decide how to handle them.
- Derived intersections do not need per-feature OSM tags if derivation provenance and source-road refs are preserved.

Risks and unresolved questions:

- Source-use rights remain unresolved for production.
- OSM POI versus Yandex business duplicate/taxonomy policy remains unresolved.
- OSM completeness and tag coverage are not proven and must not become false negatives.
- Road/building/parking/pedestrian/intersection features need feature-specific proxy rules before scoring.
- Non-polygon building records and road polygon records can corrupt length/area calculations if not filtered.
- Parking `nan`/null helper values can corrupt subtype mapping if not cleaned.

Checks run and results:

- Read required project memory and task-specific docs: completed.
- Listed `local_temp_osm_missing_layers_handoff_parent_smoke/`: found all six GeoParquet files, `manifest.json`, and `validation.json`.
- Read `manifest.json`: passed.
- Read `validation.json`: `ok=true`, 0 blockers, 4 expected warnings.
- Manifest/validation consistency check: passed.
- Independent GeoParquet/PyArrow metadata check: all six files readable with GeoParquet metadata present.
- Independent GeoPandas reads: all six files readable.
- CRS check: EPSG:4326 for every layer.
- Row-count checks: all six layers match expected extraction counts and manifest counts.
- Geometry checks: 0 empty geometries and 0 invalid geometries for every layer.
- Source-layer ID checks: `source_feature_id`, `osm_id`, and `source_tags_json` present; IDs present/unique; source tags present.
- Source-layer tag preservation checks: `raw_tags_preserved=true` for all source rows.
- Derived intersection checks: required derivation fields present; `intersection_id` present/unique; `derivation_semantics` marks proxy/non-routing topology; `raw_tags_preserved=false`.
- Row-hash checks: `raw_record_hash` present/unique for every layer.
- Path hygiene checks: no real local path hits in manifest, validation, or GeoParquet string columns.
- `git status --short` before report creation: clean.

Logical next step:

- Parent can integrate this Data QA report into shared memory and commit it after checks pass.
- The next implementation phase may define a normalized feature dry-run that uses these OSM layers only with the proxy restrictions above.
- Before scoring, assign feature-specific owner/implementation work to enforce geometry filtering, null semantics, cross-source duplicate policy, coverage metrics, and blocked-claim rules.
