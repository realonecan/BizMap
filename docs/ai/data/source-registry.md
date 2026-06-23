# Source Registry

Last updated: 2026-06-23

## Purpose

Track BizMap data source families, ownership, raw dataset expectations, preprocessing responsibilities, and current status. This file prevents source-specific agents from inventing overlapping schemas or unclear ownership.

## Source Families

| Source Family | Owner Doc | Primary Scope | Status |
| --- | --- | --- | --- |
| Yandex-like source | `../owners/yandex-data-owner.md` | Businesses, reviews, ratings, opening hours, attendance/activity, delivery/takeaway signals where available. | Owner draft contract exists; fresh export validation needed |
| OpenStreetMap-like source | `../owners/osm-data-owner.md` | Roads, buildings, pedestrian infrastructure, and useful POIs. | Planned |
| Official/local geo-social source | `../owners/official-geo-social-owner.md` | Tashkent/Yunusobod boundaries, mahalla boundaries, mahalla social stats, STIR joins. | Inspected for Yunusobod/Tashkent; preprocessing contract tightened after owner critique |
| Custom/enriched source | Parent plus specialist owners as needed | Chain detection, subtype mapping, POI anchor taxonomy, review pain taxonomy. | Planned |
| Geospatial normalization | `../owners/geospatial-normalization-owner.md` | Geometry validation, coordinate systems, spatial joins, H3/grid generation, catchments. | Planned |
| Data QA/provenance | `../owners/data-qa-owner.md` | Coverage, freshness, duplicates, source confidence, provenance, low-confidence flags. | Planned |

## Raw Dataset Inventory

| Dataset | Source Family | Expected Owner | Status | Notes |
| --- | --- | --- | --- | --- |
| `raw_businesses` | Yandex-like source | Yandex data owner | Draft contract | Direct/indirect competitors, chains, ratings, source metadata; see `yandex-source-inventory-and-preprocessing-contract.md`; current export schema still needs validation. |
| `raw_reviews` | Yandex-like source | Yandex data owner | Draft contract | Review text, rating, date, source metadata; see `yandex-source-inventory-and-preprocessing-contract.md`; coverage/freshness validation still needed. |
| `raw_yandex_attendance` | Yandex-like source | Yandex data owner | Conditional draft | Activity rhythm where technically usable; support/coverage/schema not confirmed stable. |
| `raw_pois` | Mixed source / OSM / custom | OSM data owner + taxonomy decisions | Planned | Requires anchor classification. |
| `raw_mahallas` | Official/local geo-social source | Official geo/social owner | Contract tightened | CERR sample has 64 valid mahalla `MultiPolygon` features; Phase 0 blocks any row-count/STIR regression without parent waiver; see `official-geo-social-preprocessing-contract.md`. |
| `raw_social_mahalla_stats` | Official/local geo-social source | Official geo/social owner | Contract tightened | CERR sample has 64 stat records; Phase 0 requires geometry/stat STIR join 64/64 without parent waiver; see `official-geo-social-preprocessing-contract.md`. |
| `raw_roads` | OpenStreetMap-like source | OSM data owner | Planned | Access and road-type signals. |
| `raw_road_intersections` | OpenStreetMap-like source | OSM data owner | Planned | Accessibility and crossing/visibility proxy. |
| `raw_pedestrian_infrastructure` | OpenStreetMap-like source | OSM data owner | Planned | Walkability and pedestrian friction. |
| `raw_buildings` | OpenStreetMap-like source | OSM data owner | Planned | Building density/use and ground-floor retail proxy. |
| `raw_parking` | Mixed source / OSM / custom | OSM data owner + source-specific owner if needed | Planned | Parking availability/risk. |

## Shared Rules

- Raw source data is not the domain model.
- Every raw row must preserve source, source ID where available, scrape/extract time where available, and provenance.
- Source owners do not write scorecard formulas or report prompts.
- Source owners must document coverage gaps and legal/source restrictions.
- Category names should not be invented independently by each owner. Shared taxonomy decisions must be recorded centrally.

