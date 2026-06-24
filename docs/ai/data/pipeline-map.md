# Data Pipeline Map

Last updated: 2026-06-24

## Purpose

Define the high-level flow from source data to BizMap recommendations. This is not an implementation design yet; it is the ownership and transformation map.

## Pipeline

```text
source data
  -> source-specific parser/collector
  -> raw immutable layer
  -> source preprocessing layer
  -> normalized analytical entities
  -> geospatial enrichment
  -> micro-zone feature layer
  -> deterministic scorecard
  -> evidence packet
  -> structured LLM report
  -> rendered user report
```

## Layer Responsibilities

| Layer | Responsibility | Owner Type |
| --- | --- | --- |
| Source data | External/local files, APIs, scraped exports, official datasets. | Source owner |
| Parser/collector | Read/extract source data without losing provenance. | Source owner |
| Raw immutable layer | Store source-shaped records with minimal transformation. | Source owner + data QA |
| Source preprocessing | Deduplicate, clean, validate required fields, preserve raw references. | Source owner |
| Normalized analytical entities | Convert raw source-specific shapes into shared BizMap concepts. | Parent/geospatial/taxonomy owners |
| Geospatial enrichment | Geometry validation, point-in-polygon, H3/grid, catchments, spatial joins. | Geospatial normalization owner |
| Micro-zone feature layer | Compute zone-level features for scoring. | Parent + geospatial + data QA |
| Scorecard | Deterministic suitability ranking and confidence. | Parent/scoring owner, not source owners |
| Evidence packet | Compact structured facts passed to the LLM. | Parent/scoring/report owner |
| Structured report | LLM-generated JSON grounded in evidence packet. | Report owner |

## Invariants

- Raw data must remain traceable to its source.
- Source-specific parsing must not contain business recommendation logic.
- Scorecard logic must not depend on raw source quirks directly.
- Confidence must account for coverage, freshness, geometry quality, and source agreement.
- Missing non-critical data lowers confidence instead of creating false opportunity.

## Phase 0 Local Processing Standard

Accepted in `decisions/ADR-0004-shared-local-processing-format-and-runtime.md`:

- Canonical non-spatial artifacts: Parquet.
- Canonical geometry-bearing artifacts: GeoParquet.
- Artifact metadata/provenance: JSON manifests.
- Local analytical runtime: Python scripts plus DuckDB SQL.
- DuckDB `.duckdb` files are disposable query workspaces/caches, not canonical source-of-truth artifacts.
- CSV, GeoJSON, and GeoPackage are inspection/exchange outputs only unless a later ADR changes this.
- PostGIS is deferred until production or multi-user serving needs justify it.

All source wrappers should target this pattern before the normalized analytical layer consumes their outputs.
