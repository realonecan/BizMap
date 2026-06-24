# OSM Missing Layers Extraction Report

Date: 2026-06-24
Owner: OSM Data Owner / extractor implementation agent
Status: extraction completed; wrapper/Data QA still required before BizMap feature use

## Scope

Extract the OSM groups that were missing after the prior road/building handoff:

- POI/anchors.
- Pedestrian infrastructure.
- Parking.
- Road intersections derived deterministically from roads.
- Full-tag roads and buildings in separate files, without overwriting existing simplified outputs.

All external pipeline references in this report use the sanitized source signature `local_osm_pipeline/`.

## Non-Scope

- No BizMap scorecard implementation.
- No normalized H3/catchment feature generation.
- No final scoring or user-facing access, walkability, parking, commercial-frontage, or demand claims.
- No dependency installs, migrations, secret/config changes, destructive commands, or commits.
- No edits to BizMap parent-owned shared memory.
- No source-use/legal approval for production.

## External Files Changed or Created

Code:

- `local_osm_pipeline/src/extract_missing_osm_layers.py`

Generated candidate raw outputs:

- `local_osm_pipeline/data/raw/osm_roads_full_tags_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_buildings_full_tags_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_pois_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_pedestrian_infrastructure_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_parking_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_road_intersections_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_missing_layers_extraction_report_tashkent.json`

Run logs:

- `local_osm_pipeline/logs_extract_missing_20260624_221453.out`
- `local_osm_pipeline/logs_extract_missing_20260624_221453.err`

Existing simplified road/building outputs were preserved and not overwritten.

## Commands Run

Dependency/runtime inspection:

- `python -m py_compile src\extract_missing_osm_layers.py`
- `python src\extract_missing_osm_layers.py --help`
- Python import smoke check for GeoPandas, Shapely, OSMnx, Pandas, PyProj, Rtree, and Pyogrio.

Live extraction:

- `python src\extract_missing_osm_layers.py --datasets roads_full_tags buildings_full_tags pois pedestrian parking intersections`

Read-only QA:

- Python/GeoPandas read of all six generated GeoJSON outputs and the generated extraction JSON report.
- Required-field checks.
- Row count and geometry-type checks.
- Empty/invalid geometry checks.
- Duplicate source ID, intersection ID, and row-hash checks.
- String-column path-hygiene scan for real local path patterns.

## Live Extraction Status

Live extraction ran successfully. It completed without stderr output in the run log and produced all requested candidate outputs.

The extractor used the Tashkent city boundary input from `local_osm_pipeline/`, OSMnx with local cache enabled, WGS84 persisted geometries, and EPSG:32642 for the deterministic road-intersection derivation.

Feature-level OSM `last_modified` timestamps were not available in the OSMnx feature response. The generated outputs therefore preserve extraction timestamp and source-freshness limitation fields, not per-object OSM freshness.

Source-use status remains `unresolved_for_production`.

## Output Counts and Geometry Types

| Output | Rows | CRS | Geometry types | Full tags |
| --- | ---: | --- | --- | --- |
| `local_osm_pipeline/data/raw/osm_roads_full_tags_tashkent.geojson` | 39,384 | EPSG:4326 | `LineString`: 39,381; `Polygon`: 3 | Preserved in `source_tags_json` |
| `local_osm_pipeline/data/raw/osm_buildings_full_tags_tashkent.geojson` | 289,536 | EPSG:4326 | `Polygon`: 289,376; `Point`: 139; `MultiPolygon`: 14; `LineString`: 7 | Preserved in `source_tags_json` |
| `local_osm_pipeline/data/raw/osm_pois_tashkent.geojson` | 21,025 | EPSG:4326 | `Point`: 16,464; `Polygon`: 4,458; `LineString`: 101; `MultiPolygon`: 2 | Preserved in `source_tags_json` |
| `local_osm_pipeline/data/raw/osm_pedestrian_infrastructure_tashkent.geojson` | 42,700 | EPSG:4326 | `LineString`: 34,260; `Point`: 7,774; `Polygon`: 666 | Preserved in `source_tags_json` |
| `local_osm_pipeline/data/raw/osm_parking_tashkent.geojson` | 4,611 | EPSG:4326 | `Polygon`: 4,471; `Point`: 95; `LineString`: 45 | Preserved in `source_tags_json` |
| `local_osm_pipeline/data/raw/osm_road_intersections_tashkent.geojson` | 40,331 | EPSG:4326 | `Point`: 40,331 | Derived from full-tag roads; road refs preserved |

The generated extraction JSON report recorded the same output keys and the intersection algorithm metadata.

## Full-Tag Preservation Status

Full source tag payloads are preserved for extracted source layers through `source_tags_json`.

Selected raw tag helper fields are also present across the source layers, including:

- `highway_raw`
- `building_raw`
- `amenity_raw`
- `shop_raw`
- `office_raw`
- `public_transport_raw`
- `railway_raw`
- `leisure_raw`
- `tourism_raw`
- `footway_raw`
- `sidewalk_raw`
- `crossing_raw`
- `barrier_raw`
- `parking_raw`
- `capacity_raw`
- `access_raw`
- `motor_vehicle_raw`
- `service_raw`
- `oneway_raw`
- `fee_raw`
- `name_raw`
- `operator_raw`
- `brand_raw`
- `levels_raw`
- `building_levels_raw`

`raw_road_intersections` is a derived layer, so it does not have per-intersection OSM tags. It preserves `source_road_refs_json`, `degree_count`, `road_class_summary_json`, `derivation_algorithm`, `tolerance_m`, and `metric_crs`.

## Road-Intersection Derivation

Intersections were derived from `osm_roads_full_tags_tashkent.geojson` using `shared_projected_vertex_cluster_v1`.

Algorithm notes:

- Project road geometry to EPSG:32642.
- Cluster road vertices by a 1.0 meter tolerance.
- Emit an intersection only when at least two unique source road features share the cluster.
- Persist the point geometry back in EPSG:4326.
- Preserve contributing road references and road class summaries.

Observed degree counts:

| Degree | Rows |
| ---: | ---: |
| 2 | 35,490 |
| 3 | 3,732 |
| 4 | 1,014 |
| 5 | 84 |
| 6 | 9 |
| 7 | 1 |
| 8 | 1 |

Limitation: the method does not infer non-node crossings where OSM road geometries cross without shared vertices.

## QA Results

Passed:

- All six generated GeoJSON outputs are readable with GeoPandas.
- All generated outputs have CRS EPSG:4326.
- Empty geometry count is 0 for every output.
- Invalid geometry count is 0 for every output.
- Required provenance/source fields are present in all source-layer outputs.
- Required derivation fields are present in the intersection output.
- Missing `source_feature_id`: 0 for all source-layer outputs.
- Duplicate `source_feature_id`: 0 for all source-layer outputs.
- Missing `osm_id`: 0 for all source-layer outputs.
- Duplicate `osm_id`: 0 for all source-layer outputs.
- Missing `source_tags_json`: 0 for all source-layer outputs.
- Duplicate `raw_record_hash`: 0 for all outputs.
- Missing `intersection_id`: 0.
- Duplicate `intersection_id`: 0.
- Path hygiene scan of inspected string columns: 0 real local path hits in all generated outputs.
- Path hygiene scan of generated extraction JSON report: 0 real local path hits.

Important QA warnings:

- Full-tag roads contain 3 `Polygon` highway features. A downstream wrapper must either keep them as source-shaped road-area records with explicit semantics or filter them out for line-only road-network features.
- Full-tag buildings include 139 `Point` and 7 `LineString` features in addition to polygonal footprints. A downstream building-footprint wrapper must enforce polygonal geometry if the target dataset is footprints only.
- Full-tag buildings are much broader than the prior simplified building output because `building=True` captures all building-tagged objects, not only the earlier selected building classes.
- Parking has 44 rows whose `raw_category_value` reads as literal `nan` after GeoJSON round-trip; these likely come from parking lane/condition tags not represented by the simple category priority and need wrapper cleanup before canonical use.
- POI buckets are draft extractor buckets only. They do not resolve the OSM POI versus Yandex business duplicate/taxonomy problem.
- Pedestrian and parking completeness remains unknown; missing mapped OSM features must not be interpreted as absence on the ground.
- GeoJSON outputs are candidate extraction artifacts, not ADR-0004 canonical BizMap artifacts. They still need a wrapper to GeoParquet plus manifest.

## Top Raw Category Snapshots

Road full-tag `raw_category_value` top values:

- `service`: 31,092
- `primary`: 2,251
- `secondary`: 2,196
- `residential`: 1,601
- `tertiary`: 1,278
- `trunk`: 966

Building full-tag `raw_category_value` top values:

- `yes`: 275,194
- `house`: 5,086
- `apartments`: 4,660
- `industrial`: 545
- `detached`: 520
- `construction`: 496
- `school`: 408
- `retail`: 352
- `roof`: 346
- `residential`: 255

POI/anchor buckets:

- `retail_anchor`: 6,563
- `transit_anchor`: 3,866
- `civic_service_anchor`: 3,041
- `food_and_drink_anchor`: 2,577
- `leisure_anchor`: 2,026
- `office_work_anchor`: 1,735
- `education_anchor`: 1,217

Pedestrian top raw values:

- `footway`: 17,283
- `living_street`: 11,271
- `crossing`: 4,773
- `gate`: 2,300
- `wall`: 1,666
- `fence`: 1,541
- `steps`: 958

Parking top raw values:

- `parking_space`: 2,517
- `parking`: 2,010
- `parking_entrance`: 30

## Remaining Gaps and Blockers

- These are source extraction GeoJSONs, not canonical BizMap GeoParquet raw handoffs.
- A wrapper/Data QA pass must decide geometry filtering policy for road polygons and non-polygon building features.
- A wrapper/Data QA pass must convert the extracted layers into ADR-0004 GeoParquet plus JSON manifests with sanitized refs, schema version, source-use caveats, row hashes, field contracts, and validation status.
- Source-use rights remain unresolved for production.
- Feature-level OSM freshness is unavailable from this extraction; only extraction timestamp and the freshness limitation are recorded.
- Cross-source duplicate policy for OSM POIs versus Yandex businesses remains unresolved.
- OSM tag coverage is not proof of real-world completeness, especially for pedestrian infrastructure and parking.
- Parking category cleanup is needed before canonical handoff because some lane/condition-derived rows do not map cleanly to the current raw category helper fields.
- The intersection method is deterministic and documented, but it is a vertex-cluster proxy, not a full topology/routing model.

## Recommended Next Step

Assign a wrapper/Data QA task before BizMap feature use:

1. Wrap the six candidate GeoJSON outputs into ADR-0004 GeoParquet plus manifests.
2. Enforce dataset-specific geometry expectations or explicitly document source-shaped exceptions.
3. Re-run Data QA on row counts, CRS, required fields, duplicate IDs/hashes, path hygiene, full-tag preservation, source freshness caveats, and proxy semantics.
4. Keep these layers disabled for scoring and user-facing claims until Data QA and parent acceptance define allowed proxy use.

## Handoff

Files touched:

- `local_osm_pipeline/src/extract_missing_osm_layers.py`
- `local_osm_pipeline/data/raw/osm_roads_full_tags_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_buildings_full_tags_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_pois_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_pedestrian_infrastructure_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_parking_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_road_intersections_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_missing_layers_extraction_report_tashkent.json`
- `local_osm_pipeline/logs_extract_missing_20260624_221453.out`
- `local_osm_pipeline/logs_extract_missing_20260624_221453.err`
- `docs/ai/data/osm-missing-layers-extraction-report.md`

Assumptions:

- The external pipeline Tashkent boundary remains the intended OSM extraction scope for this missing-layer pass.
- OSMnx output is acceptable as the source-shaped local extractor input for candidate raw layers.
- GeoJSON is acceptable as an external pipeline candidate output, with canonical BizMap wrapping deferred to the next task.
- Source-layer full-tag preservation through canonical JSON strings is sufficient for this extraction-stage report.

Risks and unresolved questions:

- Production source-use approval is unresolved.
- OSM object freshness is not available per feature.
- Geometry-type exceptions need explicit wrapper/Data QA handling.
- OSM POI/Yandex business duplication remains unresolved.
- Pedestrian and parking sparsity can create false negatives if treated as absence rather than unknown.

Checks run and results:

- Python dependency/import smoke check: passed.
- Script compile check: passed.
- Script help/smoke check: passed.
- Live extraction: completed and produced all six requested outputs.
- Read-only GeoPandas QA over generated outputs: passed with warnings listed above.
- Required-field checks: passed.
- Duplicate ID/hash checks: passed.
- Geometry empty/invalid checks: passed.
- Path-hygiene checks on generated outputs and extraction JSON: passed.

Logical next step:

- Wrapper/Data QA must run before these OSM layers feed BizMap normalized feature generation, scoring, evidence packets, or user-facing reports.
