# Source Registry

Last updated: 2026-06-24

## Purpose

Track BizMap data source families, ownership, raw dataset expectations, preprocessing responsibilities, and current status. This file prevents source-specific agents from inventing overlapping schemas or unclear ownership.

## Source Families

| Source Family | Owner Doc | Primary Scope | Status |
| --- | --- | --- | --- |
| Yandex-like source | `../owners/yandex-data-owner.md` | Businesses, reviews, ratings, opening hours, attendance/activity, delivery/takeaway signals where available. | Fresh capped 42-query export validated/schema-checked; raw-handoff/provenance contract, wrapper implementation, Data QA Gate A acceptance, and polygon-filter QA complete; only 228 inside-boundary points accepted for limited prototype density, not final scoring |
| OpenStreetMap-like source | `../owners/osm-data-owner.md` | Roads, buildings, pedestrian infrastructure, and useful POIs. | Phase 0D owner contract complete; implementation blocked until approved local artifacts, extract scope, freshness, coverage, and source-use status are recorded; disabled for the first normalized feature-layer dry run unless source discovery and QA complete first |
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
| `raw_pois` | Mixed source / OSM / custom | OSM data owner + taxonomy decisions | Contract drafted; disabled for first feature-layer dry run unless QA completes | Requires preserved raw tags, approved POI source artifacts, and a duplicate/taxonomy policy before OSM-like food POIs can interact with Yandex businesses. |
| `raw_mahallas` | Official/local geo-social source | Official geo/social owner | Contract tightened | CERR sample has 64 valid mahalla `MultiPolygon` features; Phase 0 blocks any row-count/STIR regression without parent waiver; see `official-geo-social-preprocessing-contract.md`. |
| `raw_social_mahalla_stats` | Official/local geo-social source | Official geo/social owner | Contract tightened | CERR sample has 64 stat records; Phase 0 requires geometry/stat STIR join 64/64 without parent waiver; see `official-geo-social-preprocessing-contract.md`. |
| `raw_roads` | OpenStreetMap-like source | OSM data owner | Contract drafted; disabled for first feature-layer dry run unless QA completes | Road/access semantics are proxy-only until local extract coverage, access tags, and geometry QA pass. |
| `raw_road_intersections` | OpenStreetMap-like source | OSM data owner | Contract drafted; disabled until `raw_roads` exists and QA completes | Should be derived deterministically from validated `raw_roads` with algorithm/tolerance metadata, not treated as an independent source by default. |
| `raw_pedestrian_infrastructure` | OpenStreetMap-like source | OSM data owner | Contract drafted; disabled for first feature-layer dry run unless QA completes | Walkability signals are sparse-source proxies; missing sidewalks/crossings must remain unknown, not negative evidence. |
| `raw_buildings` | OpenStreetMap-like source | OSM data owner | Contract drafted; disabled for first feature-layer dry run unless QA completes | Building density/use and ground-floor retail remain weak proxies unless validated against actual source coverage. |
| `raw_parking` | Mixed source / OSM / custom | OSM data owner + source-specific owner if needed | Contract drafted; disabled for first feature-layer dry run unless QA completes | Parking presence/capacity/access are proxy-only; missing capacity/access/fee tags mean unknown, not zero/public/free. |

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

