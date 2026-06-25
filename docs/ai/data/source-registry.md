# Source Registry

Last updated: 2026-06-25

## Purpose

Track BizMap data source families, ownership, raw dataset expectations, preprocessing responsibilities, and current status. This file prevents source-specific agents from inventing overlapping schemas or unclear ownership.

## Source Families

| Source Family | Owner Doc | Primary Scope | Status |
| --- | --- | --- | --- |
| Yandex-like source | `../owners/yandex-data-owner.md` | Businesses, reviews, ratings, opening hours, attendance/activity, delivery/takeaway signals where available. | Fresh capped 42-query export validated/schema-checked; raw-handoff/provenance contract, wrapper implementation, Data QA Gate A acceptance, and polygon-filter QA complete; only 228 inside-boundary points accepted for limited prototype density, not final scoring |
| OpenStreetMap-like source | `../owners/osm-data-owner.md` | Roads, buildings, pedestrian infrastructure, and useful POIs. | Contract, discovery, road/building wrapper/Data QA, missing-layer extraction, six-layer ADR-0004 wrapper, and Data QA complete; raw handoff accepted with restrictions, limited feature dry-run allowed only with proxy caveats, scoring/user-facing claims blocked |
| Official/local geo-social source | `../owners/official-geo-social-owner.md` | Tashkent/Yunusobod boundaries, mahalla boundaries, mahalla social stats, STIR joins. | Inventory, contract, ADR-0004 wrapper, and Data QA complete; raw handoff accepted with restrictions for normalized feature-layer context/enrichment, scoring/user-facing claims blocked |
| Custom/enriched source | Parent plus specialist owners as needed | Chain detection, subtype mapping, POI anchor taxonomy, review pain taxonomy. | Planned |
| Geospatial normalization | `../owners/geospatial-normalization-owner.md` | Geometry validation, coordinate systems, spatial joins, H3/grid generation, catchments. | H3 candidate layer tool and edge-assignment policy complete for Yunusobod; low clipped-area handling remains before scoring |
| Data QA/provenance | `../owners/data-qa-owner.md` | Coverage, freshness, duplicates, source confidence, provenance, low-confidence flags. | Yandex, OSM, official geo/social, H3 candidate-layer, feature-layer dry-run, scorecard gate QA, formula-output QA, ranking/dedup QA, and evidence-packet QA complete with restrictions; public top-5, report generation, and user-facing claims remain blocked |

## Raw Dataset Inventory

| Dataset | Source Family | Expected Owner | Status | Notes |
| --- | --- | --- | --- | --- |
| `raw_businesses` | Yandex-like source | Yandex data owner | Wrapped handoff Gate A accepted; polygon-filter QA complete | 604 business rows from a fresh capped 42-query handoff; geospatial owner found 228 inside the accepted Yunusobod boundary and 376 outside. Use only the 228 inside-boundary points for limited H3/business-density prototype, not exhaustive competitor claims. |
| `raw_reviews` | Yandex-like source | Yandex data owner | Wrapped handoff Gate A accepted for raw/parser QA only | 60 review rows from 20 linked businesses; wrapper adds provenance, date helper fields, cap metadata, record refs/hashes, and explicit limited-review-coverage semantics. Do not use for pain/freshness/sentiment scoring. |
| `raw_yandex_attendance` | Yandex-like source | Yandex data owner | Conditional draft | Activity rhythm where technically usable; support exists in code/staged artifacts, but final export coverage, payload shape, and comparability are not confirmed stable. |
| `raw_pois` | Mixed source / OSM / custom | OSM data owner + taxonomy decisions | Wrapped raw handoff accepted with restrictions | Canonical `raw_pois.geoparquet` has 21,025 rows, full tags preserved, 0 empty/invalid geometries, 0 duplicate IDs/hashes, and path hygiene passed. Use only as OSM-mapped context/proxy until OSM POI/Yandex duplicate policy is resolved. |
| `raw_mahallas` | Official/local geo-social source | Official geo/social owner | Wrapped raw handoff accepted with restrictions | Canonical `raw_mahallas.geoparquet` has 64 valid/non-empty/polygonal mahalla geometries, EPSG:4326, 0 geometry repairs, unique/non-null `stir`, unique hashes, path hygiene passed, and 64/64 STIR join coverage to stats. |
| `raw_social_mahalla_stats` | Official/local geo-social source | Official geo/social owner | Wrapped raw handoff accepted with restrictions | Canonical `raw_social_mahalla_stats.parquet` has 64 rows, unique/non-null `stir`, unique hashes, KPI/infrastructure fields, preserved nulls, and quarantined CERR AI text stored only in `ai_insights_quarantine.json`. |
| `raw_roads` | OpenStreetMap-like source | OSM data owner | Wrapped raw handoff accepted with restrictions | Canonical `raw_roads.geoparquet` has 39,384 rows, full tags preserved, 0 empty/invalid geometries, 0 duplicate IDs/hashes, and path hygiene passed. Contains 3 polygon highway features; line-only feature logic must filter or explicitly handle them. |
| `raw_road_intersections` | OpenStreetMap-like source | OSM data owner | Wrapped derived raw handoff accepted with restrictions | Canonical `raw_road_intersections.geoparquet` has 40,331 rows with unique `intersection_id` and derivation metadata. It is a deterministic vertex-cluster proxy, not routing topology or travel-time graph evidence. |
| `raw_pedestrian_infrastructure` | OpenStreetMap-like source | OSM data owner | Wrapped raw handoff accepted with restrictions | Canonical `raw_pedestrian_infrastructure.geoparquet` has 42,700 rows, full tags preserved, 0 empty/invalid geometries, 0 duplicate IDs/hashes, and path hygiene passed. Completeness remains unknown; missing mapped features are unknown, not absence. |
| `raw_buildings` | OpenStreetMap-like source | OSM data owner | Wrapped raw handoff accepted with restrictions | Canonical `raw_buildings.geoparquet` has 289,536 rows, full tags preserved, 0 empty/invalid geometries, 0 duplicate IDs/hashes, and path hygiene passed. Contains 139 point and 7 line records; footprint features must filter or explicitly handle them. |
| `raw_parking` | Mixed source / OSM / custom | OSM data owner + source-specific owner if needed | Wrapped raw handoff accepted with restrictions | Canonical `raw_parking.geoparquet` has 4,611 rows, full tags preserved, 0 empty/invalid geometries, 0 duplicate IDs/hashes, and path hygiene passed. Has 44 `nan`/null category helper values that need cleanup before subtype features. |

## Normalized/Analytical Prototype Artifacts

| Artifact | Owner | Status | Notes |
| --- | --- | --- | --- |
| `microzone_candidates` | Geospatial normalization / implementation owner | Tool implemented for Phase 0 candidate plumbing | `tools/processing/yunusobod_h3_candidates.py` now uses `boundary_overlap_positive_area`; real smoke produced 389 H3 res 9 candidates and assigned 228/228 inside-boundary capped Yandex business points. Scoring must explicitly handle 119 boundary-edge/low clipped-area candidates. |
| `yunusobod_feature_layer_dry_run` | Parent / implementation owner / data QA | Data-QA accepted with restrictions for Phase 0E plumbing only | `tools/processing/yunusobod_feature_layer_dry_run.py` writes 389 feature rows, one per H3 candidate. It joins accepted capped Yandex, OSM/access proxy, and official geo/social artifacts, preserves dry-run/scoring-blocked flags, and has 0 Data QA blockers. Final scoring, ranking/top-5, and user-facing claims remain blocked. |
| `yunusobod_scorecard_gates` | Parent/scoring owner / implementation owner / data QA | Data-QA accepted with restrictions | `tools/processing/yunusobod_scorecard_gates.py` classifies candidates and components only. Data QA accepted 389 rows with 317 top-5-eligible, 72 score-only/not-top5, 0 blocked rows, 0 high-confidence rows, 0 social-only top-5 rows, clean path hygiene, and no suitability scores, ranks, recommendation levels, top-5 selection, or report prose. Use only as gate QA/regression and formula precondition input. |
| `yunusobod_scorecard_formulas` | Parent/scoring owner / implementation owner / data QA | Data-QA accepted with restrictions | `tools/processing/yunusobod_scorecard_formulas.py` emits internal/offline deterministic formula scores from the accepted feature layer and gate artifact. Data QA accepted 389 formula rows with 317 formula-eligible, 72 diagnostic score-only/not-top5, 0 blocked, 0 rank/top-5/user-facing rows, clean path hygiene, disabled customer-pain weight not redistributed, disabled direct saturation/chain/review/attendance sub-signals absent, and confidence separate from suitability. Use only for formula QA/regression, internal/offline diagnostics with caveats, and input to later ranking design. |
| `yunusobod_scorecard_ranking_dedup` | Parent/scoring owner / implementation owner / data QA | Data-QA accepted with restrictions | `tools/processing/yunusobod_scorecard_ranking_dedup.py` emits internal/offline ranking and 800m geographic dedup audit rows from the accepted formula artifact. Data QA accepted 389 rows with 317 eligible ranking-pool rows, 72 diagnostic-excluded rows, 5 accepted internal top-zone rows, 2 suppressed near-duplicate rows, 0 blockers, minimum selected-zone distance 1139.19714m, clean path hygiene, and no public top-5/evidence/report/user-facing outputs. Use only for ranking/dedup QA/regression, internal selected-zone audit, and input to later evidence packet design. |
| `yunusobod_scorecard_evidence_packets` | Parent/scoring owner / implementation owner / data QA | Data-QA accepted with restrictions | `tools/processing/yunusobod_scorecard_evidence_packets.py` emits internal/offline JSON evidence packets for the 5 selected internal zones from accepted formula and ranking/dedup artifacts. Data QA accepted 5 packets with matching upstream counts, guardrails, blocked claims, risk codes, component evidence, source/proxy snapshots, disabled customer-pain handling, exact internal scores only under `internal_diagnostics`, clean path hygiene, 0 blockers, and 2 expected warnings. LLM report generation, public top-5 recommendations, exact public scores, recommendation levels, production/source-use-safe claims, and user-facing claims remain blocked until separate report schema/prompt guardrails are designed and QA-accepted. |

## Shared Rules

- Raw source data is not the domain model.
- Every raw row must preserve source, source ID where available, scrape/extract time where available, and provenance.
- Source owners do not write scorecard formulas or report prompts.
- Source owners must document coverage gaps and legal/source restrictions.
- Category names should not be invented independently by each owner. Shared taxonomy decisions must be recorded centrally.

