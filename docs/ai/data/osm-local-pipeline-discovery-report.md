# OSM Local Pipeline Discovery Report

Date: 2026-06-24
Owner: OSM Data Owner
Status: Phase 0D source discovery report

## Scope

Inspect the provided local OSM pipeline folder read-only and determine what OSM/POI/access data, outputs, code, schemas, and QA evidence appear available for BizMap Phase 0D.

Sanitized source signature: `local_osm_pipeline/`

## Non-Scope

- Running the OSM pipeline.
- Downloading, scraping, or refreshing OSM/Overpass data.
- Installing dependencies.
- Modifying external pipeline files.
- Implementing BizMap parsers or wrappers.
- Editing parent-owned shared memory, ADRs, owner role docs, code, or existing data contracts.
- Approving source-use/legal rights.

## Path Existence and Project Type

The provided local path exists. It appears to be a small Python OSM extraction and feature-calculation project, not a Git repository.

Project shape:

- Code pipeline: yes, under `local_osm_pipeline/src/`.
- Raw data/artifacts: yes, under `local_osm_pipeline/data/raw/`.
- Generated analytical outputs: yes, under `local_osm_pipeline/data/output/`.
- Input boundary/mahalla files: yes, under `local_osm_pipeline/data/input/`.
- Docs/contracts: yes, `local_osm_pipeline/README.md` and `local_osm_pipeline/docs/output_contract.md`.
- Tests: no explicit test files discovered.
- Config/dependencies: `local_osm_pipeline/requirements.txt`.
- Cache: yes, OSMnx/Overpass-shaped JSON cache files under `local_osm_pipeline/cache/`.

The pipeline's own documentation says it handles OSM-derived roads/buildings and mahalla-level accessibility/building-density features only. It explicitly excludes opportunity scoring, competition scoring, Yandex parser logic, review NLP, ratings, business/review enrichment, POI enrichment, and LLM data marts.

## Inventory Summary

Concise inventory of relevant discovered files:

- `local_osm_pipeline/README.md`: project overview, commands, input/output descriptions, known quality notes.
- `local_osm_pipeline/requirements.txt`: Python geospatial dependencies, including GeoPandas, Shapely, OSMnx, Pandas, PyProj, Rtree, and Pyogrio.
- `local_osm_pipeline/docs/output_contract.md`: stable output contract for road/building raw GeoJSON and mahalla-level feature outputs.
- `local_osm_pipeline/src/extract_osm.py`: OSMnx-based extraction script for roads and buildings.
- `local_osm_pipeline/src/calculate_features.py`: calculates mahalla-level road/building accessibility features.
- `local_osm_pipeline/src/analyze_osm_quality.py`: analyzes output quality, zero/missing values, outliers, encoding issues, and scoring usability.
- `local_osm_pipeline/data/input/tashkent_city_boundary.geojson`: city boundary input.
- `local_osm_pipeline/data/input/tashkent_mahallas.geojson`: mahalla input used by the pipeline.
- `local_osm_pipeline/data/raw/osm_roads_tashkent.geojson`: full road raw output candidate.
- `local_osm_pipeline/data/raw/osm_buildings_tashkent.geojson`: full building raw output candidate.
- `local_osm_pipeline/data/raw/osm_extraction_report_tashkent.json`: extraction summary.
- `local_osm_pipeline/data/raw/*_test.*`: smaller test extraction outputs.
- `local_osm_pipeline/data/output/area_accessibility_features_tashkent.{json,csv}`: mahalla-level derived features.
- `local_osm_pipeline/data/output/area_accessibility_features_report.json`: feature run summary.
- `local_osm_pipeline/data/output/osm_quality_analysis_tashkent.{json,csv}`: quality analysis outputs.
- `local_osm_pipeline/cache/*.json`: OSMnx/Overpass cache files; treated as cache, not canonical raw handoff artifacts.

File-family summary:

| Extension | Count | Notes |
| --- | ---: | --- |
| `.geojson` | 6 | Inputs plus road/building full and test outputs. |
| `.json` | 10 | Reports, features, input JSON, and cache files. |
| `.csv` | 2 | Analyst copies of feature and QA outputs. |
| `.py` | 3 | Extraction, feature calculation, quality analysis. |
| `.md` | 2 | README and output contract. |
| `.txt` | 1 | Requirements. |
| `.pyc` | 3 | Python bytecode cache; not useful for BizMap. |

## Relevant Files Inspected

- `local_osm_pipeline/README.md`: inspected to identify project purpose, commands, input/output files, field lists, and known quality notes.
- `local_osm_pipeline/docs/output_contract.md`: inspected to identify stable output schemas and the module's own scoring-usability guidance.
- `local_osm_pipeline/requirements.txt`: inspected to confirm runtime dependencies and that this is a Python/GeoPandas/OSMnx pipeline.
- `local_osm_pipeline/src/extract_osm.py`: inspected to identify extracted OSM tags, output fields, geometry types, CRS logic, and whether raw tags are preserved.
- `local_osm_pipeline/src/calculate_features.py`: inspected to identify derived feature formulas, mahalla join keys, geometry repair, projected measurements, and quality flags.
- `local_osm_pipeline/src/analyze_osm_quality.py`: inspected to identify QA checks, suspicious flags, raw summary fields, and scoring recommendations.
- `local_osm_pipeline/data/raw/osm_extraction_report_tashkent.json`: inspected for row counts, bounds, metric CRS, and generated output sizes.
- `local_osm_pipeline/data/output/area_accessibility_features_report.json`: inspected for mahalla counts, road/building coverage, density ranges, and quality flags.
- `local_osm_pipeline/data/output/osm_quality_analysis_tashkent.json`: inspected for raw road/building summaries, zero/missing analysis, and scoring-usability guidance.
- `local_osm_pipeline/data/raw/osm_roads_tashkent.geojson`: inspected only for metadata/feature count and one small feature-shape sample.
- `local_osm_pipeline/data/raw/osm_buildings_tashkent.geojson`: inspected only for metadata/feature count and one small feature-shape sample.
- `local_osm_pipeline/cache/*.json`: inspected only for high-level cache metadata timestamps, not as canonical source artifacts.

## Available Datasets Mapped to BizMap Raw Datasets

| BizMap raw dataset | Discovery result | Fit for current contract |
| --- | --- | --- |
| `raw_pois` | No explicit POI raw output discovered. Cache files may contain some non-road tagged OSM elements, but no pipeline output or contract exposes POI features. | Not available for BizMap use. Requires new extraction/wrapper and taxonomy/duplicate policy. |
| `raw_roads` | Candidate data exists as `local_osm_pipeline/data/raw/osm_roads_tashkent.geojson`. Full output has 39,087 road features; test output has 766 road features. | Partial fit only. Geometry exists, but raw tags are reduced to `osm_id`, `road_type`, `road_name`, and `is_main_road`; access/service/oneway/source tag payloads are not preserved. |
| `raw_road_intersections` | No derived intersection layer discovered. | Not available. Could be derived later from validated `raw_roads`, but needs a deterministic policy and topology QA. |
| `raw_pedestrian_infrastructure` | No pedestrian infrastructure output discovered. Some cache snippets include crossing/barrier-like OSM tags, but they are not exposed by the pipeline. | Not available. Requires explicit extraction of footways, sidewalks, crossings, barriers, steps, access tags, and QA. |
| `raw_buildings` | Candidate data exists as `local_osm_pipeline/data/raw/osm_buildings_tashkent.geojson`. Full output has 11,111 building features; test output has 204 building features. | Partial fit only. Geometry and simplified building type exist, but full source tags are not preserved and building-use semantics are sparse proxies. |
| `raw_parking` | No parking output discovered. | Not available. Requires explicit parking extraction and capacity/access/fee preservation. |

## Existing Schemas, Commands, Formats, and Caveats

Discovered commands from docs/source:

- `python src/extract_osm.py`
- `python src/extract_osm.py --test`
- `python src/calculate_features.py`
- `python src/analyze_osm_quality.py`

Important caveat: `extract_osm.py` downloads OSM features via OSMnx/Overpass. It was not run during this discovery task.

Discovered raw road schema:

- `osm_id`
- `road_type`
- `road_name`
- `is_main_road`
- `geometry` as `LineString` or `MultiLineString`

Discovered raw building schema:

- `osm_id`
- `building_type`
- `building_area_m2`
- `geometry` as `Polygon` or `MultiPolygon`

Discovered mahalla-level feature schema includes:

- `mahalla_id`, `stir`, `mahalla_name`, `district_id`, `district_oktmo`
- `mahalla_area_km2`
- `main_road_length_m`
- `main_road_density_per_km2`
- `nearest_main_road_distance_m`
- `residential_building_count`
- `residential_building_area_m2`
- `residential_density_proxy`
- `commercial_building_count`
- `commercial_building_area_m2`
- `commercial_density_proxy`
- `data_quality_flags`

Discovered data quality flags:

- `no_roads_found`
- `no_buildings_found`
- `no_main_road_nearby`
- `invalid_geometry`
- `missing_stir`
- `missing_mahalla_name`

Format caveats:

- Existing raw outputs are GeoJSON, not GeoParquet.
- Existing feature outputs are JSON/CSV, not Parquet.
- No ADR-0004-style JSON manifest was discovered.
- Generated report JSON contains real local output paths in some fields; these must not be propagated into BizMap shared docs or manifests.
- Raw OSM tag payloads are not preserved in the road/building outputs, which blocks contract-compliant raw handoff.
- Road access tags such as access, motor vehicle, service, and oneway are not retained.
- Building outputs retain only simplified building type and computed area, not full tag payloads.
- Some name strings show encoding/mojibake artifacts in inspected outputs.

## Existing Outputs and High-Level Shape

Full extraction summary:

- Roads: 39,087 features.
- Main roads: 6,434 features.
- Buildings: 11,111 features.
- Residential buildings: 9,943 features.
- Commercial buildings: 590 features.
- Metric CRS used for calculations: `EPSG:32642`.
- Extracted data bounds are plausible for Tashkent.

Raw road type counts from QA:

- `service`: 31,054
- `secondary`: 2,129
- `primary`: 2,105
- `residential`: 1,599
- `tertiary`: 1,274
- `trunk`: 926

Raw building type counts from QA:

- `house`: 5,029
- `apartments`: 4,660
- `retail`: 352
- `residential`: 254
- `commercial`: 238
- `school`: 409
- `university`: 138
- `hospital`: 31

Mahalla feature output summary:

- Total mahalla rows: 585.
- Yunusobod rows by district code `1726266`: 64.
- Mahallas with roads: 585.
- Mahallas without roads: 0.
- Mahallas with buildings: 511.
- Mahallas without buildings: 74.
- Yunusobod mahallas without buildings: 3.
- Yunusobod mahallas with zero commercial buildings: 41.
- Yunusobod mahallas with zero residential buildings: 7.
- `nearest_main_road_distance_m` is zero in 578 of 585 rows, so it is weak as a distance differentiator.

Cache metadata:

- Four OSMnx/Overpass cache JSON files were present.
- Cache metadata showed OSM base timestamps around `2026-05-23T09:33:14Z` to `2026-05-23T09:35:20Z`.
- Cache files should remain non-canonical unless a later owner explicitly designs a cache-to-raw wrapper with provenance and path hygiene.

## Fit and Gaps Against OSM Contract and ADR-0004

Useful fit:

- The folder has concrete local OSM-derived road and building artifacts for Tashkent.
- The outputs include a known Yunusobod subset through mahalla `district_oktmo`/`district_id` code `1726266`.
- The scripts use projected metric calculations with `EPSG:32642` fallback, consistent with Phase 0 Tashkent measurement guidance.
- Existing QA already flags sparse building coverage, sparse commercial tags, zero distance artifacts, outliers, and name encoding problems.
- The pipeline keeps OSM module boundaries separate from Yandex/review/scoring logic.

Critical gaps:

- Existing outputs do not satisfy ADR-0004 canonical artifact requirements: no GeoParquet raw artifacts, no Parquet feature artifacts, and no JSON manifests.
- Existing reports contain unsanitized absolute path strings.
- Full source tags are not preserved, violating the OSM contract requirement for `source_tags_json`.
- Source feature references are simplified to `osm_id`; object type and full OSM-shaped identity are not explicitly preserved.
- Source freshness is inferable from cache/report metadata but not recorded as a manifest-level provenance field.
- Source-use status is not recorded in a BizMap-compatible manifest.
- Road access semantics are not preserved enough for access scoring.
- No POI, pedestrian infrastructure, parking, or road-intersection output exists.
- Existing derived features are mahalla-level, while BizMap Phase 0 scoring uses H3 resolution 9 candidates and 500m catchments.
- Existing road/building extraction appears city-boundary based. It does not explicitly document coverage for 500m catchments outside Yunusobod or outside the city edge.
- Commercial building tags are too sparse to support commercial-environment claims.
- Name encoding issues are present and must not leak into user-facing evidence without cleanup.

## QA Blockers Before Enabling OSM/POI/Access Signals

OSM/POI/access signals should remain disabled for the feature-layer dry run until these blockers are resolved or explicitly waived:

1. Create a BizMap-owned wrapper that reads the candidate road/building GeoJSON and writes ADR-0004 GeoParquet plus JSON manifests.
2. Preserve full OSM source tags; the current simplified GeoJSON output is not enough for contract-compliant raw handoff.
3. Remove or sanitize all real local paths from any manifest/report fields before committing or using artifacts.
4. Record source family, `source_signature`, input artifact refs, extraction scope, source freshness, source-use caveat, row counts, geometry-type counts, CRS assumption, and validation status.
5. Validate geometry empties, invalid geometries, CRS, bounds, duplicate `osm_id` values, and geometry-type expectations for roads and buildings.
6. Decide whether current Tashkent-wide extraction scope is sufficient for Yunusobod 500m edge catchments; apply confidence penalties where coverage is incomplete.
7. Add explicit extraction/QA for POIs, pedestrian infrastructure, parking, and intersections if those feature groups are to be enabled.
8. Define deterministic road-intersection derivation policy before producing `raw_road_intersections`.
9. Keep road/building features proxy-labeled; do not treat missing commercial buildings, missing pedestrian tags, or missing parking as negative evidence.
10. Define cross-source duplicate/taxonomy handling before OSM food/amenity POIs interact with Yandex businesses.

## Recommended Next Step

Implementation owner should build a read-only BizMap OSM raw-handoff wrapper for only the two concrete candidate artifacts first:

- `local_osm_pipeline/data/raw/osm_roads_tashkent.geojson`
- `local_osm_pipeline/data/raw/osm_buildings_tashkent.geojson`

The wrapper should target `raw_roads.geoparquet`, `raw_buildings.geoparquet`, and adjacent manifests outside the repository, then run Data QA on path hygiene, row counts, CRS, geometry validity, duplicate IDs, source freshness, and the loss of raw tag payloads. POI, pedestrian, parking, and intersection feature groups should remain disabled until separate extraction artifacts exist.

## Handoff

Files touched:

- `docs/ai/data/osm-local-pipeline-discovery-report.md`

Assumptions:

- The external folder should be represented only as `local_osm_pipeline/` in shared documentation.
- Existing generated outputs are acceptable to inspect as source discovery evidence but are not automatically approved BizMap raw artifacts.
- File modification times and cache OSM base timestamps are discovery clues, not sufficient provenance manifests.
- No source-use/legal approval is implied by the presence of local artifacts.

Risks/unresolved questions:

- Current road/building outputs have already lost full OSM tag payloads, so they may be insufficient for final raw contracts unless the external cache or a rerun can restore source-shaped tags.
- Existing reports include real local paths and must not be reused directly.
- POI, pedestrian, parking, and intersection layers are absent.
- Mahalla-level feature outputs do not match H3/catchment scoring units.
- Commercial building and name fields have known quality issues.
- Source-use rights and OSM freshness acceptance remain unresolved.

Checks run/results:

- `Test-Path` on the provided external path: exists.
- `git status --short` in the external folder: failed because the folder is not a Git repository.
- `git log -1 --oneline` in the external folder: failed because the folder is not a Git repository.
- `rg --files` inventory of the external folder: completed.
- Small metadata/schema reads of README, output contract, requirements, scripts, extraction reports, QA reports, and one road/building feature shape sample: completed.
- No pipeline, scrape, download, network, install, migration, destructive, commit, or config/secret command was run.

Logical next step:

- Parent should assign implementation work for a narrow road/building raw-handoff wrapper only if it accepts the simplified-tag limitation for initial QA. Otherwise, assign OSM owner follow-up to recover or approve source-shaped OSM artifacts with full tag payloads before implementation.
