# OSM Road/Building Wrapped Handoff Data QA Report

Date: 2026-06-24
Owner: Data QA Owner
Status: raw handoff accepted with restrictions

## Scope

Validate the fresh wrapped OSM road/building handoff artifacts under `local_temp_osm_handoff/` for ADR-0004 raw handoff hygiene, geometry health, provenance consistency, path hygiene, and allowed/blocked downstream uses.

This report covers only:

- `raw_roads.geoparquet`
- `raw_buildings.geoparquet`
- `manifest.json`
- `validation.json`

## Non-Scope

- Running `local_osm_pipeline/`.
- Running OSMnx, Overpass retrieval, scraping, network access, extraction, or data generation.
- Approving OSM/source-use rights for production.
- Approving final scorecard use.
- Deriving road intersections, pedestrian infrastructure, POIs, parking, commercial frontage, routing, or walkability.
- Editing wrapper code, shared memory, ADRs, owner role docs, or external pipeline files.

## Sanitized Artifact References

- Fresh wrapped artifacts: `local_temp_osm_handoff/`
- External local source context: `local_osm_pipeline/`

No real absolute local paths are intentionally recorded in this report.

## Files and Artifacts Inspected

Project context:

- `AGENTS.md`
- `docs/ai/current-state.md`
- `docs/ai/INDEX.md`
- `docs/ai/owners/data-qa-owner.md`
- `docs/ai/data/osm-poi-access-source-inventory-and-preprocessing-contract.md`
- `docs/ai/data/osm-local-pipeline-discovery-report.md`
- `docs/ai/data/source-registry.md`
- `docs/ai/data/pipeline-map.md`
- `docs/ai/decisions/ADR-0004-shared-local-processing-format-and-runtime.md`
- `tools/processing/osm_raw_handoff.py`
- `tools/processing/README.md`

Fresh handoff artifacts:

- `local_temp_osm_handoff/raw_roads.geoparquet`
- `local_temp_osm_handoff/raw_buildings.geoparquet`
- `local_temp_osm_handoff/manifest.json`
- `local_temp_osm_handoff/validation.json`

External local context inspected read-only:

- `local_osm_pipeline/data/raw/osm_extraction_report_tashkent.json`
- `local_osm_pipeline/data/output/osm_quality_analysis_tashkent.json`
- `local_osm_pipeline/docs/output_contract.md`

## Verdict Summary

| Gate | Status | Rationale |
| --- | --- | --- |
| Raw handoff acceptance | `pass_with_restrictions` | GeoParquet files are readable, row counts match manifest/validation/source summaries, GeoParquet metadata is present, path hygiene passed, and wrapper validation has 0 blockers. |
| Feature dry-run readiness | `restricted_roads_buildings_proxy_only` | Roads/buildings may be used only as weak geometry/proxy inputs in a dry run after parent/Data QA accepts proxy semantics. No access, walkability, parking, POI, commercial-frontage, or exhaustive coverage claims are allowed. |
| Scoring readiness | `blocked` | Full OSM tags are not preserved, source-use status is unresolved, missing layers remain absent, and no parent/Data QA acceptance exists for scorecard proxy semantics. |
| Missing-layer status | `must_fetch_or_extract` | `raw_pois`, `raw_pedestrian_infrastructure`, `raw_parking`, and `raw_road_intersections` are absent. Full source tag payloads for roads/buildings should also be recovered or re-extracted if stronger semantics are needed. |

## Row Counts and Geometry Metadata

| Artifact | Rows | CRS | GeoParquet metadata | Geometry types | Bounds | Empty | Invalid |
| --- | ---: | --- | --- | --- | --- | ---: | ---: |
| `raw_roads.geoparquet` | 39,087 | EPSG:4326 / WGS 84 | present, version `1.0.0`, WKB, primary column `geometry` | `LineString`: 39,087 | `[69.122925, 41.153994, 69.541436, 41.417945]` | 0 | 0 |
| `raw_buildings.geoparquet` | 11,111 | EPSG:4326 / WGS 84 | present, version `1.0.0`, WKB, primary column `geometry` | `Polygon`: 11,106; `MultiPolygon`: 5 | `[69.138289, 41.165039, 69.523784, 41.413073]` | 0 | 0 |

CRS and measurement notes:

- Manifest records source CRS assumption as WGS84 lon/lat and stored geometry CRS as EPSG:4326.
- Manifest records projected measurement CRS as EPSG:32642.
- Persisted raw geometries are source-shaped lon/lat geometry, which is consistent with ADR-0004 raw geometry expectations.
- Any distance, buffer, catchment, or area use must be projected/geodesic-safe downstream. Do not measure meters directly in EPSG:4326.

## Manifest and Validation Consistency

Passed:

- `manifest.json` schema version is `osm_raw_handoff.v0.1`.
- `validation.json` schema version is `osm_raw_handoff.v0.1`.
- `validation.json` has `ok=true`.
- `validation.json` reports 0 blockers, 2 warnings, and 0 info issues.
- Manifest record counts match independent GeoParquet reads:
  - roads: 39,087 manifest rows = 39,087 Parquet rows = 39,087 GeoPandas rows.
  - buildings: 11,111 manifest rows = 11,111 Parquet rows = 11,111 GeoPandas rows.
- Manifest geometry QA matches independent geometry checks for geometry types, duplicate `osm_id`, missing `osm_id`, empty geometry, invalid geometry, and bounds.
- Manifest input source counts match `local_osm_pipeline/` extraction summary for roads and buildings.
- Manifest enabled datasets are only `raw_roads` and `raw_buildings`.
- Manifest disabled datasets explicitly list `raw_pois`, `raw_road_intersections`, `raw_pedestrian_infrastructure`, and `raw_parking`.

Expected warnings:

- `source_tags_not_preserved`: full OSM source tags are missing from the discovered road/building GeoJSON source.
- `missing_osm_layers`: POI, pedestrian infrastructure, parking, and road-intersection artifacts are absent.

## Path Hygiene Checks

Passed:

- `manifest.json`: 0 absolute local path hits.
- `validation.json`: 0 absolute local path hits.
- `raw_roads.geoparquet` inspected string/object columns: 0 absolute local path hits.
- `raw_buildings.geoparquet` inspected string/object columns: 0 absolute local path hits.
- Row-level `source_signature` is consistently `local_osm_pipeline/`.
- Input artifact references in the manifest are sanitized relative refs under `local_osm_pipeline/`.

External context warning:

- `local_osm_pipeline/` generated reports contain real local paths. The wrapper did not propagate those into `local_temp_osm_handoff/`, and this report must not use those external report paths as shared-doc references.

## Duplicate and Missing ID Checks

| Check | Roads | Buildings |
| --- | ---: | ---: |
| Missing `osm_id` | 0 | 0 |
| Duplicate `osm_id` | 0 | 0 |
| Missing `raw_record_hash` | 0 | 0 |
| Duplicate `raw_record_hash` | 0 | 0 |
| Missing `raw_record_ref` | 0 | 0 |

No within-artifact duplicate blocker was found. This does not resolve cross-source duplicate policy, especially future OSM POIs versus Yandex businesses.

## Geometry Validity, Empty, and Type Checks

Passed:

- Roads contain only supported line geometry in the wrapped file: 39,087 `LineString` rows.
- Buildings contain supported polygonal geometry: 11,106 `Polygon` rows and 5 `MultiPolygon` rows.
- Empty geometry count is 0 for both artifacts.
- Invalid geometry count is 0 for both artifacts.
- Bounds are plausible for the documented Tashkent source scope.

Limitations:

- Raw artifacts are Tashkent-scope outputs, not clipped to Yunusobod H3 candidates or 500m catchments.
- Downstream H3/catchment joins must handle coverage and edge semantics explicitly.
- The external pipeline's mahalla-level feature outputs are not BizMap's scoring unit and must not replace H3/catchment feature generation.

## Source Freshness and Provenance Assessment

Recorded provenance:

- `source_family`: `openstreetmap_like`
- `source_signature`: `local_osm_pipeline/`
- `extract_scope`: `tashkent_city_osm_pipeline`
- `source_freshness`: `2026-05-23T09:33:14Z`
- `source_use_status`: `unresolved_for_production`
- Wrapper run ID: `osm_raw_handoff_v0_1`
- Wrapped timestamp: `2026-06-24T17:03:49+00:00`
- Input artifact SHA-256 values are present in the manifest.
- Row hash policy is documented as SHA-256 over canonical JSON of source properties and geometry before wrapper-added fields.

Assessment:

- Freshness is recorded and is good enough for raw QA and offline prototype inspection.
- Production/source-use rights are not resolved, so production and user-facing claims remain blocked.
- The extraction appears to be Tashkent-city scoped, which is better than Yunusobod-only for edge catchments, but it is still not a documented guarantee of complete 500m catchment coverage for every candidate edge case.
- Source freshness comes from the local pipeline context and wrapper argument, not an official source manifest with source-use/legal terms.

## Full-Tag Limitation Assessment

The raw handoff does not preserve full OSM tags:

- Row-level `raw_tags_preserved` is consistently `False`.
- Row-level `source_tag_payload_status` is consistently `not_preserved_in_simplified_pipeline_output`.
- Manifest `raw_tag_payload_status` is `not_preserved_in_simplified_pipeline_outputs`.
- `source_tags_json` is null because the upstream road/building GeoJSON already reduced the payload.

This blocks or restricts:

- Road access semantics: no reliable `access`, `motor_vehicle`, `service`, `oneway`, surface, lane, or restriction interpretation.
- Walkability and pedestrian friction: road rows do not preserve sidewalk, crossing, barrier, step, footway, or pedestrian access tags.
- Building use semantics: `building_type` is only a simplified proxy; missing use tags are unknown, not residential/non-commercial.
- Commercial frontage and ground-floor retail: not supported.
- Parking convenience: no parking features or capacity/access/fee tags.
- POI anchors and food/business duplicate review: no POI artifacts and no full tags.
- Final scoring semantics: blocked unless the parent and Data QA explicitly accept a narrow proxy design and the scorecard excludes unsupported claims.

The external pipeline's own contract labels some mahalla-level road-density outputs as safe for its module. Data QA does not accept that as BizMap scoring readiness because BizMap uses H3/catchment units, requires ADR-0004 raw provenance, and needs access/proxy semantics to be accepted explicitly before scorecard use.

## Missing Data Assessment

Missing groups that must be fetched or extracted before their feature groups can be used:

| Missing group | Status | Impact |
| --- | --- | --- |
| POI / anchors | `must_fetch_or_extract` | Blocks POI anchor density, transit/education/retail/leisure/civic anchors, OSM food POI review, and any OSM-like demand or competition claims. |
| Pedestrian infrastructure | `must_fetch_or_extract` | Blocks sidewalk/crossing/footway/barrier/steps signals and all walkability or pedestrian-friction feature groups. Missing pedestrian tags must remain unknown, not negative evidence. |
| Parking | `must_fetch_or_extract` | Blocks parking presence, capacity, fee, access, public/private, and parking-convenience features. Missing parking data must remain unknown, not no parking. |
| Road intersections | `must_fetch_or_extract_or_derive` | Blocks intersection density, visibility/connectivity proxy features, and graph/topology intersection claims. This should be derived deterministically from validated `raw_roads` with algorithm/tolerance metadata, not invented as an independent layer by default. |
| Full OSM tags for roads/buildings | `should_recover_or_reextract` | Blocks stronger road access, building-use, commercial-frontage, pedestrian-side tags on roads, and source-contract-compliant raw tag analysis. |

## Allowed Uses

Allowed now:

- Raw handoff archival and inspection for the two wrapped artifacts.
- Wrapper QA, provenance QA, path-hygiene QA, CRS/GeoParquet QA, duplicate-key QA, and geometry QA.
- Development of downstream readers that can tolerate proxy-only road/building semantics.
- Limited feature-layer dry-run planning using roads/buildings only as weak geometry/proxy inputs, provided the dry-run labels those fields as proxy-only and preserves missing-layer caveats.

## Restricted Uses

Restricted to explicit parent/Data QA acceptance before use:

- H3/catchment road geometry counts, road length, main-road proximity, or road density as visibility/access proxies.
- H3/catchment building footprint count/area/density as built-form proxies.
- Any evidence-packet inclusion of road/building features.
- Any confidence contribution from OSM roads/buildings.

Conditions for restricted use:

- Keep source label and caveats visible.
- Do not zero-fill absent POI, pedestrian, parking, or intersection signals.
- Do not treat missing OSM tags as absence on the ground.
- Do not treat building footprint density as demand proof.
- Do not treat road density as unambiguously positive access; major roads can also imply pedestrian friction.
- Use EPSG:32642 or documented geodesic methods for all distance/area calculations.

## Blocked Uses

Blocked:

- Final scorecard scoring.
- Top-zone ranking based on OSM roads/buildings.
- User-facing claims about good/bad access, walkability, parking, commercial frontage, ground-floor retail, or POI anchors.
- Road access semantics based on missing access/oneway/service tags.
- Pedestrian infrastructure features.
- Parking features.
- Road intersection features.
- OSM POI demand or competitor features.
- Merging future OSM food POIs with Yandex businesses without a duplicate/taxonomy policy.
- Treating missing layers as zero, negative evidence, or proof of opportunity.
- Production use while `source_use_status` remains unresolved.

## Concrete Next Missing-Data Tasks for OSM Owner/Extractor

1. POI extraction task: produce `raw_pois.geoparquet` plus manifest from `local_osm_pipeline/` or a newly approved source path, preserving full OSM tags, geometry type, `osm_id`/object refs, source freshness, source-use caveat, category raw fields, and path-hygiene validation.
2. Pedestrian infrastructure extraction task: produce `raw_pedestrian_infrastructure.geoparquet` plus manifest with footways, sidewalks, crossings, pedestrian streets, paths, steps, barriers, and access tags preserved; explicitly report tag coverage and geometry types.
3. Parking extraction task: produce `raw_parking.geoparquet` plus manifest with parking lots, entrances, street-parking tags where available, capacity/access/fee tags preserved, and null semantics documented as unknown.
4. Road-intersection derivation task: derive `raw_road_intersections.geoparquet` from validated `raw_roads` using a deterministic algorithm with snapping/tolerance policy in meters, contributing road refs, degree counts, geometry QA, and reproducible derivation metadata.
5. Full road/building tag recovery task: recover or re-extract source-shaped roads/buildings with full OSM tag payloads, especially road access/service/oneway tags and building use/shop/amenity/office/levels tags, then rerun wrapper/Data QA or request an explicit parent/Data QA waiver for proxy-only dry-run use.

## Handoff

Files touched:

- `docs/ai/data/osm-road-building-wrapped-handoff-data-qa-report.md`

Assumptions:

- `local_temp_osm_handoff/` is the fresh wrapped artifact directory requested for this QA pass.
- `local_osm_pipeline/` is read-only context and not a BizMap canonical artifact store.
- The wrapper's `source_freshness` value is accepted as artifact provenance for raw QA, not as production freshness approval.
- GeoParquet row reads via GeoPandas and metadata reads via PyArrow are sufficient for this bounded QA pass.

Risks and unresolved questions:

- Source-use rights remain unresolved for production.
- Full OSM tags are absent, which blocks strong access/building-use semantics.
- POI, pedestrian infrastructure, parking, and road intersections are absent.
- Tashkent-scope extraction likely helps Yunusobod edge catchments, but exact 500m catchment completeness is not proven.
- Cross-source duplicate policy for future OSM POIs versus Yandex businesses remains unresolved.
- External mahalla-level OSM features contain useful QA context but do not match BizMap's H3/catchment scoring unit.

Checks run and results:

- Read required project memory and task-specific docs: completed.
- Listed `local_temp_osm_handoff/`: found `raw_roads.geoparquet`, `raw_buildings.geoparquet`, `manifest.json`, and `validation.json`.
- Read `manifest.json`: row counts, CRS assumptions, disabled layers, source freshness, source-use status, and tag limitations present.
- Read `validation.json`: `ok=true`, 0 blockers, 2 expected warnings.
- Independent GeoParquet/GeoPandas/PyArrow inspection: row counts matched manifest; GeoParquet metadata present; CRS WGS84; 0 empty geometries; 0 invalid geometries; 0 missing or duplicate `osm_id`; 0 duplicate row hashes.
- Path hygiene inspection of manifest, validation, and GeoParquet string columns: 0 absolute local path hits.
- Read-only external context checks against `local_osm_pipeline/` extraction/QA/contract files: completed; no external command generated data.

Logical next step:

- Parent should either accept a proxy-only roads/buildings feature dry run with all missing layers disabled, or assign the OSM owner/extractor the bounded missing-data tasks above before any OSM/access feature group is enabled.
