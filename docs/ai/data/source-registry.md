# Source Registry

Last updated: 2026-06-24

## Purpose

Track BizMap data source families, ownership, raw dataset expectations, preprocessing responsibilities, and current status. This file prevents source-specific agents from inventing overlapping schemas or unclear ownership.

## Source Families

| Source Family | Owner Doc | Primary Scope | Status |
| --- | --- | --- | --- |
| Yandex-like source | `../owners/yandex-data-owner.md` | Businesses, reviews, ratings, opening hours, attendance/activity, delivery/takeaway signals where available. | Fresh capped 42-query export validated/schema-checked; raw-handoff/provenance contract, wrapper implementation, Data QA Gate A acceptance, and polygon-filter QA complete; only 228 inside-boundary points accepted for limited prototype density, not final scoring |
| OpenStreetMap-like source | `../owners/osm-data-owner.md` | Roads, buildings, pedestrian infrastructure, and useful POIs. | Contract, discovery, road/building wrapper/Data QA, and missing-layer extraction complete; six extracted candidate GeoJSON layers need ADR-0004 wrappers and Data QA before feature use |
| Official/local geo-social source | `../owners/official-geo-social-owner.md` | Tashkent/Yunusobod boundaries, mahalla boundaries, mahalla social stats, STIR joins. | Inspected for Yunusobod/Tashkent; preprocessing contract tightened after owner critique |
| Custom/enriched source | Parent plus specialist owners as needed | Chain detection, subtype mapping, POI anchor taxonomy, review pain taxonomy. | Planned |
| Geospatial normalization | `../owners/geospatial-normalization-owner.md` | Geometry validation, coordinate systems, spatial joins, H3/grid generation, catchments. | H3 candidate layer tool and edge-assignment policy complete for Yunusobod; low clipped-area handling remains before scoring |
| Data QA/provenance | `../owners/data-qa-owner.md` | Coverage, freshness, duplicates, source confidence, provenance, low-confidence flags. | Yandex wrapped handoff Gate A accepted; next QA work should follow source-specific handoffs |

## Raw Dataset Inventory

| Dataset | Source Family | Expected Owner | Status | Notes |
| --- | --- | --- | --- | --- |
| `raw_businesses` | Yandex-like source | Yandex data owner | Wrapped handoff Gate A accepted; polygon-filter QA complete | 604 business rows from a fresh capped 42-query handoff; geospatial owner found 228 inside the accepted Yunusobod boundary and 376 outside. Use only the 228 inside-boundary points for limited H3/business-density prototype, not exhaustive competitor claims. |
| `raw_reviews` | Yandex-like source | Yandex data owner | Wrapped handoff Gate A accepted for raw/parser QA only | 60 review rows from 20 linked businesses; wrapper adds provenance, date helper fields, cap metadata, record refs/hashes, and explicit limited-review-coverage semantics. Do not use for pain/freshness/sentiment scoring. |
| `raw_yandex_attendance` | Yandex-like source | Yandex data owner | Conditional draft | Activity rhythm where technically usable; support exists in code/staged artifacts, but final export coverage, payload shape, and comparability are not confirmed stable. |
| `raw_pois` | Mixed source / OSM / custom | OSM data owner + taxonomy decisions | Candidate GeoJSON extracted; wrapper/Data QA needed | `local_osm_pipeline/data/raw/osm_pois_tashkent.geojson` has 21,025 rows with full tags preserved; OSM POI/Yandex duplicate policy remains unresolved. |
| `raw_mahallas` | Official/local geo-social source | Official geo/social owner | Contract tightened | CERR sample has 64 valid mahalla `MultiPolygon` features; Phase 0 blocks any row-count/STIR regression without parent waiver; see `official-geo-social-preprocessing-contract.md`. |
| `raw_social_mahalla_stats` | Official/local geo-social source | Official geo/social owner | Contract tightened | CERR sample has 64 stat records; Phase 0 requires geometry/stat STIR join 64/64 without parent waiver; see `official-geo-social-preprocessing-contract.md`. |
| `raw_roads` | OpenStreetMap-like source | OSM data owner | Existing simplified wrapper passed with restrictions; full-tag candidate extracted | Full-tag candidate `local_osm_pipeline/data/raw/osm_roads_full_tags_tashkent.geojson` has 39,384 rows with full tags preserved, including 3 polygon highway features that need wrapper policy. |
| `raw_road_intersections` | OpenStreetMap-like source | OSM data owner | Candidate GeoJSON derived; wrapper/Data QA needed | `local_osm_pipeline/data/raw/osm_road_intersections_tashkent.geojson` has 40,331 rows from deterministic 1m projected vertex clustering; not a full routing/topology model. |
| `raw_pedestrian_infrastructure` | OpenStreetMap-like source | OSM data owner | Candidate GeoJSON extracted; wrapper/Data QA needed | `local_osm_pipeline/data/raw/osm_pedestrian_infrastructure_tashkent.geojson` has 42,700 rows with full tags preserved; completeness remains unknown. |
| `raw_buildings` | OpenStreetMap-like source | OSM data owner | Existing simplified wrapper passed with restrictions; full-tag candidate extracted | Full-tag candidate `local_osm_pipeline/data/raw/osm_buildings_full_tags_tashkent.geojson` has 289,536 rows with full tags preserved, including point/line geometry exceptions that need wrapper policy. |
| `raw_parking` | Mixed source / OSM / custom | OSM data owner + source-specific owner if needed | Candidate GeoJSON extracted; wrapper/Data QA needed | `local_osm_pipeline/data/raw/osm_parking_tashkent.geojson` has 4,611 rows with full tags preserved; 44 category helper values read as literal `nan` and need cleanup. |

## Normalized/Analytical Prototype Artifacts

| Artifact | Owner | Status | Notes |
| --- | --- | --- | --- |
| `microzone_candidates` | Geospatial normalization / implementation owner | Tool implemented for Phase 0 candidate plumbing | `tools/processing/yunusobod_h3_candidates.py` now uses `boundary_overlap_positive_area`; real smoke produced 389 H3 res 9 candidates and assigned 228/228 inside-boundary capped Yandex business points. Scoring must explicitly handle 119 boundary-edge/low clipped-area candidates. |

## Shared Rules

- Raw source data is not the domain model.
- Every raw row must preserve source, source ID where available, scrape/extract time where available, and provenance.
- Source owners do not write scorecard formulas or report prompts.
- Source owners must document coverage gaps and legal/source restrictions.
- Category names should not be invented independently by each owner. Shared taxonomy decisions must be recorded centrally.

