# Official Geo/Social Preprocessing Contract

Last updated: 2026-06-23

Owner: Official Geo/Social Owner

Status: tightened after owner-agent critique; accepted for Phase 0B planning and future pilot parser implementation once the shared processing runtime is chosen.

## Purpose

Define how the Yunusobod CERR geo/social source files are converted into stable raw-layer records for BizMap Phase 0.

This contract covers only:

- `raw_mahallas`
- `raw_social_mahalla_stats`
- source-level QA needed before geospatial normalization

It does not define H3 candidate generation, catchments, scorecard formulas, Yandex/OSM parsing, or report wording.

## Source Inputs

Use sanitized source signatures only in shared docs and logs:

| Input | Source signature | Expected shape |
| --- | --- | --- |
| Tashkent city summary | `cerr_runs/1726_toshkent-shahri/summary.json` | JSON metadata with generation timestamp and district counts. |
| Yunusobod district metadata | `cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/district.json` | JSON district metadata and macro/KPI context. |
| Yunusobod mahalla geometry | `cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/geo.geojson` | GeoJSON `FeatureCollection`, expected 64 `MultiPolygon` mahalla features. |
| Yunusobod mahalla stats | `cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/mahallas.json` | JSON payload, expected 64 mahalla records. |

Do not commit real local absolute paths unless the project owner explicitly approves a local/untracked inventory policy.

## Snapshot And Identity Rules

Separate stable identity from source snapshot identity:

| Concept | Rule |
| --- | --- |
| `mahalla_id` | Stable BizMap source identity for one mahalla, recommended `cerr:mahalla:{stir}`. |
| `source_snapshot_id` | Stable ID for one extracted source snapshot, recommended `cerr:1726:tashkent:2026-05-06T16:01:05.780667` for the inspected pilot run. |
| `social_record_id` | Versioned social stats row ID, recommended `cerr:social:{source_snapshot_id}:{stir}`. |
| `source_generated_at` | Source run generation timestamp from summary metadata. |
| `source_period` / `source_date` | Embedded metric period/date from the social stats payload where available. |

Hashing rule:

- `raw_feature_hash` and `raw_record_hash` must be calculated from the raw source JSON object only.
- Use canonical JSON with sorted keys and stable UTF-8 encoding.
- Exclude normalized, repaired, projected, derived, or parser-added fields from raw hashes.

## Global Invariants

- Preserve source provenance and raw hashes for every row.
- Treat source coordinates as WGS84 lon/lat by explicit assumption when CRS is missing.
- Use `stir` as the only trusted join key between mahalla geometry and mahalla stats.
- Keep source names as labels, not join keys.
- Keep generated `ai_insights` text separate from official metrics.
- Do not convert missing values into zeros unless the source explicitly means zero.
- Do not infer opportunity, demand, or risk inside this preprocessing layer.
- Preserve raw source geometry separately from normalized/repaired geometry.
- Treat any Phase 0 geometry repair as an anomaly requiring owner review before parser output is accepted.
- Do not pass CERR `ai_insights` into the scorecard, evidence packet, or report LLM by default. It belongs in a quarantine/sidecar artifact unless a later parent decision explicitly permits use.

## `raw_mahallas`

One row per mahalla geometry feature.

### Required Fields

| Field | Required | Mapping / rule |
| --- | --- | --- |
| `mahalla_id` | yes | Stable internal ID, recommended `cerr:1726266:{stir}`. |
| `source_family` | yes | Constant `official_geo_social`. |
| `source_system` | yes | Constant `CERR archive`. |
| `source_signature` | yes | Sanitized relative signature for `geo.geojson`. |
| `source_snapshot_id` | yes | Snapshot ID shared across all rows from the same source run. |
| `source_generated_at` | yes | From Tashkent summary when available. |
| `region_code` | yes | `1726` for Tashkent city source run. |
| `district_code` | yes | `1726266`. |
| `district_oktmo` | yes | From feature property; must equal `1726266` for pilot. |
| `stir` | yes | Feature property; primary join key. |
| `mahalla_name_source` | yes | Raw feature `mahalla_name`. |
| `mahalla_name_normalized` | no | Normalized display label; must not be used for joining. |
| `rating_score_source` | no | Raw feature `rating_score`; keep as source-provided context. |
| `geometry_raw_wgs84` | yes | Raw source polygonal geometry in WGS84 lon/lat assumption, before any repair. |
| `geometry_normalized_wgs84` | yes | Validated polygonal geometry used by downstream joins. For the inspected pilot this should equal raw geometry. |
| `geometry_type` | yes | Expected `MultiPolygon`. |
| `geometry_valid` | yes | Boolean after validation. |
| `geometry_repair_applied` | yes | Boolean; true if deterministic repair was needed. |
| `geometry_repair_method` | no | Method name when repair was applied. |
| `geometry_repair_audit_json` | no | Repair reason, area delta, topology-change notes, and reviewer/waiver reference if repair was accepted. |
| `area_m2_projected` | yes | Area measured in EPSG:32642 or documented meter CRS. |
| `perimeter_m_projected` | no | Perimeter measured in projected CRS. |
| `centroid_lat` | yes | Centroid latitude. |
| `centroid_lon` | yes | Centroid longitude. |
| `bbox_min_lon` | yes | WGS84 bounds. |
| `bbox_min_lat` | yes | WGS84 bounds. |
| `bbox_max_lon` | yes | WGS84 bounds. |
| `bbox_max_lat` | yes | WGS84 bounds. |
| `source_crs_assumption` | yes | `WGS84 lon/lat; CRS not declared in source`. |
| `raw_feature_hash` | yes | Deterministic hash of raw source feature payload. |

### Row-Level Validation

Block the row if:

- `stir` is missing or duplicated within the pilot district.
- geometry is missing, empty, non-polygonal, or impossible to repair.
- coordinate ranges are not plausible WGS84 lon/lat for Tashkent.
- `district_oktmo` conflicts with the pilot district code.
- Phase 0 geometry repair was needed and no explicit owner review/parent waiver accepted the anomaly.

Warn and keep the row if:

- mahalla display name differs from stats source name after STIR join.
- `rating_score_source` is missing.
- non-critical metadata is missing but required geometry, STIR, district code, and source provenance are intact.

## `raw_social_mahalla_stats`

One row per mahalla stats record.

### Required Fields

| Field | Required | Mapping / rule |
| --- | --- | --- |
| `social_record_id` | yes | Stable internal ID, recommended `cerr:1726266:{stir}:social:{source_generated_at}`. |
| `source_family` | yes | Constant `official_geo_social`. |
| `source_system` | yes | Constant `CERR archive`. |
| `source_signature` | yes | Sanitized relative signature for `mahallas.json`. |
| `source_snapshot_id` | yes | Snapshot ID shared across all rows from the same source run. |
| `source_generated_at` | yes | From Tashkent summary when available. |
| `source_period` | no | Embedded metric period where available, for example `2026 Q1` appeals period. |
| `source_date` | no | Embedded source date where available, for example subsidy data date. |
| `region_code` | yes | From source payload or parent metadata. |
| `district_code` | yes | Must equal `1726266` for pilot. |
| `mahalla_id` | yes | Stable mahalla identity matching `raw_mahallas.mahalla_id`. |
| `stir` | yes | Stats record key; primary join key. |
| `mahalla_name_source` | yes | Raw stats record `name`. |
| `rating_score_source` | no | Raw stats record `rating_score`. |
| `population` | no | KPI `population`, nullable. |
| `active_businesses` | no | KPI `active_businesses`, nullable. |
| `poor_families` | no | KPI `poor_families`, nullable. |
| `unemployed` | no | KPI `unemployed`, nullable. |
| `problem_loans` | no | KPI `problem_loans`, nullable. |
| `rating_score_kpi` | no | KPI `rating_score`, nullable. |
| `kpi_metadata_json` | yes | Metadata for extracted KPIs: source label, unit/format, direction, provenance, district average, compare scope, and change percent when present. |
| `appeals_crime` | no | Appeal count; nullable is unknown, not zero. |
| `appeals_divorce` | no | Appeal count; nullable is unknown, not zero. |
| `appeals_aid` | no | Appeal count; nullable is unknown, not zero. |
| `appeals_employment` | no | Appeal count; nullable is unknown, not zero. |
| `appeals_gas` | no | Appeal count; nullable is unknown, not zero. |
| `appeals_registry` | no | Appeal count; nullable is unknown, not zero. |
| `appeals_year` | no | Expected 2026 in inspected pilot files. |
| `appeals_period` | no | Expected Q1 in inspected pilot files. |
| `road_km` | no | Infrastructure detail, nullable. |
| `road_dirt_km` | no | Infrastructure detail, nullable. |
| `road_asphalt_km` | no | Infrastructure detail, nullable. |
| `no_water` | no | Infrastructure detail, preserve source type/meaning. |
| `power_cuts` | no | Infrastructure detail, nullable. |
| `power_hrs` | no | Infrastructure detail, nullable. |
| `medical_km` | no | Infrastructure detail, nullable. |
| `school` | no | Infrastructure detail, preserve source type/meaning. |
| `sport` | no | Infrastructure detail, preserve source type/meaning. |
| `kindergarten` | no | Infrastructure detail, preserve source type/meaning. |
| `tomorqa_ha` | no | Nullable; inspected pilot files have null for all rows. |
| `infrastructure_metadata_json` | yes | Source path, source primitive type, unit, and null semantics for each infrastructure field. |
| `specialization_items_json` | no | Nested source items preserved as JSON or child table. |
| `subsidy_year` | no | Source metadata. |
| `subsidy_data_date` | no | Source metadata. |
| `ai_insights_status` | no | Metadata only. |
| `ai_insights_model` | no | Metadata only. |
| `ai_insights_generated_at` | no | Metadata only. |
| `ai_insights_quarantine_ref` | no | Reference to sidecar/quarantine storage for raw generated insight text. |
| `raw_record_hash` | yes | Deterministic hash of raw stats record payload. |

### KPI Extraction Rules

Extract KPI values from `mahallas[].overview.kpis[]` by KPI `key`.

For each supported KPI key:

- write the KPI numeric/value field into the named column when present,
- keep source null as null,
- preserve the KPI metadata in `kpi_metadata_json`,
- do not compute derived rates in the raw layer.

Supported pilot KPI keys:

| KPI key | Output value column | Metadata to preserve |
| --- | --- | --- |
| `population` | `population` | label, unit/format, direction, provenance, district average, compare scope, change percent. |
| `active_businesses` | `active_businesses` | label, unit/format, direction, provenance, district average, compare scope, change percent. |
| `poor_families` | `poor_families` | label, unit/format, direction, provenance, district average, compare scope, change percent. |
| `unemployed` | `unemployed` | label, unit/format, direction, provenance, district average, compare scope, change percent. |
| `problem_loans` | `problem_loans` | label, unit/format, direction, provenance, district average, compare scope, change percent. |
| `rating_score` | `rating_score_kpi` | label, unit/format, direction, provenance, district average, compare scope, change percent. |

If the KPI array contains unknown keys, preserve them in `kpi_metadata_json` and flag them in QA; do not silently drop them.

### Infrastructure Extraction Rules

Extract infrastructure fields from `mahallas[].overview.detail.infra` when present.

| Source field | Output column | Expected type/unit | Null semantics |
| --- | --- | --- | --- |
| `road_km` | `road_km` | decimal kilometers | Null means unknown/not provided. |
| `road_dirt_km` | `road_dirt_km` | decimal kilometers | Null means unknown/not provided. |
| `road_asphalt_km` | `road_asphalt_km` | decimal kilometers | Null means unknown/not provided. |
| `no_water` | `no_water` | source scalar preserved with metadata | Null means unknown/not provided. |
| `power_cuts` | `power_cuts` | source scalar/count preserved with metadata | Null means unknown/not provided. |
| `power_hrs` | `power_hrs` | decimal hours where source is numeric | Null means unknown/not provided. |
| `medical_km` | `medical_km` | decimal kilometers | Null means unknown/not provided. |
| `school` | `school` | source scalar preserved with metadata | Null means unknown/not provided. |
| `sport` | `sport` | source scalar preserved with metadata | Null means unknown/not provided. |
| `kindergarten` | `kindergarten` | source scalar preserved with metadata | Null means unknown/not provided. |
| `tomorqa_ha` | `tomorqa_ha` | decimal hectares | Null means unknown/not provided. |

`infrastructure_metadata_json` must preserve source primitive type and any unit/label metadata the source provides. If a source scalar's semantic meaning is unclear, keep it as raw context and exclude it from scoring until a later normalization decision.

### Row-Level Validation

Block the row if:

- `stir` is missing or duplicated within the pilot district.
- `district_code` conflicts with Yunusobod.
- the record cannot be parsed as one mahalla stats object.

Warn and keep the row if:

- optional KPI, appeal, infrastructure, specialization, subsidy, or AI metadata fields are missing.
- appeal fields are null. Null means unknown/not provided, not zero.
- `ai_insights` exists; store only a quarantine reference in `raw_social_mahalla_stats` and keep the text out of scorecard/evidence/report inputs by default.
- source names differ from `raw_mahallas` names after STIR join.

## Join QA Contract

After both raw tables are produced, run a STIR join QA:

| Check | Pilot expectation | Severity |
| --- | ---: | --- |
| `raw_mahallas` row count | 64 | block any Phase 0 deviation unless an explicit parent waiver exists. |
| `raw_social_mahalla_stats` row count | 64 | block any Phase 0 deviation unless an explicit parent waiver exists. |
| unique geometry STIRs | 64 | block any duplicate or missing STIR. |
| unique stats STIRs | 64 | block any duplicate or missing STIR. |
| geometry-to-stats STIR matches | 64/64 | block any Phase 0 mismatch unless an explicit parent waiver exists. |
| stats-to-geometry STIR matches | 64/64 | block any Phase 0 mismatch unless an explicit parent waiver exists. |
| name mismatches after STIR join | expected possible | warning only; never use names as join keys. |

Future non-pilot ingestion may use a lower warning threshold such as 95%, but the Yunusobod Phase 0 baseline has already proven 64/64 and should not silently regress.

## Dataset-Level QA Contract

### Geometry QA

Required checks:

- GeoJSON parses.
- all mahalla geometries are valid or repaired deterministically.
- all final geometries are polygonal and non-empty.
- coordinate ranges are plausible for Tashkent.
- area and centroid are computed in a documented projected CRS.
- no material mahalla-to-mahalla overlap is present.
- mahalla union is compared to the selected district boundary.
- any geometry repair event has an owner review note and area/topology delta audit.

Recommended pilot metrics to persist:

- feature count,
- valid geometry count,
- repaired geometry count,
- duplicate STIR count,
- union area in square meters,
- district boundary area in square meters,
- intersection area,
- union-inside-boundary ratio,
- boundary-covered-by-union ratio,
- symmetric-difference area.

### Social Stats QA

Required checks:

- stats payload parses.
- record count equals declared count where the source declares it.
- KPI extraction is deterministic.
- null counts are reported per optional field group.
- embedded source periods/dates are captured when available.
- `ai_insights` is explicitly marked as derived/untrusted.

### District Context Snapshot

`district.json` is a source input but should not be forced into `raw_mahallas` or `raw_social_mahalla_stats`.

Create a sidecar artifact named `official_geo_social_dataset_snapshot` or `district_context` when implementation begins. It should preserve:

- district code and region code,
- source snapshot ID,
- source generation timestamp,
- district-level KPI metadata,
- macro indicator definitions and peer points,
- declared mahalla count,
- known source periods/dates,
- QA summary for the source bundle.

This sidecar is context/provenance for normalization and confidence. It is not a scoring table by itself.

## Blocking Conditions For Phase 0

Official geo/social preprocessing blocks Phase 0 if:

- no district-level Yunusobod source can be identified,
- no mahalla geometry table can be produced,
- no mahalla stats table can be produced,
- raw mahalla row count is not 64 without explicit parent waiver,
- raw social stats row count is not 64 without explicit parent waiver,
- STIR join coverage is not 64/64 without explicit parent waiver,
- geometries are unusable for area/overlap context,
- CRS/coordinate ranges are implausible and cannot be corrected safely.

Non-blocking but confidence-reducing conditions:

- optional KPI or infrastructure fields are sparse,
- appeal fields are null or uneven,
- CERR mahalla union differs slightly from the selected district boundary,
- source freshness cannot be proven beyond scrape/generation timestamps and embedded period fields,
- area-weighted social-stat estimates are needed for catchments.

## Handoff To Geospatial Normalization

The official geo/social owner hands off:

- `raw_mahallas`
- `raw_social_mahalla_stats`
- `district_context` / `official_geo_social_dataset_snapshot`
- optional `ai_insights` quarantine sidecar reference
- STIR join QA summary
- geometry QA summary
- source freshness summary
- null/missingness summary
- source signatures and raw hashes

The geospatial normalization owner then decides:

- `analysis_boundary_v0`
- H3 candidate cells
- 500m catchments
- candidate-to-mahalla overlap
- catchment-to-mahalla social-stat enrichment
- boundary disagreement flags

## Implementation Timing Decision

For Phase 0 planning, this tightened contract is enough to move to the Yandex source-owner pass.

Do not implement a parser yet. The cleaner sequence is:

1. Finish contracts for all major source families.
2. Decide the shared local processing format/runtime.
3. Implement source parsers against these contracts.
4. Run cross-source QA before scorecard construction.

This avoids one-off parser code that bakes CERR/Yunusobod assumptions directly into scoring.

## Owner Critique Resolution

Owner-agent critique found the first draft too permissive for parser implementation. This version addresses the required fixes by:

- making Phase 0 row count and STIR join checks strict at 64/64,
- separating stable IDs from snapshot/version IDs,
- defining canonical raw hash rules,
- separating raw geometry from normalized geometry,
- treating geometry repair as a Phase 0 anomaly requiring review,
- adding KPI metadata extraction rules,
- adding infrastructure typing/null-semantics rules,
- adding a district context sidecar,
- moving generated `ai_insights` text to quarantine by default.

## Files Touched By This Contract

This document is the contract. It intentionally does not modify raw source files or create generated data artifacts.
