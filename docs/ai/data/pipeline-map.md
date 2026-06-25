# Data Pipeline Map

Last updated: 2026-06-25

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
  -> scorecard gates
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
| Scorecard gates | Classify artifact readiness, candidate eligibility, component availability, confidence ceilings, and blocked claims before formulas. | Parent/scoring owner + data QA |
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

## Current Phase 0E Status

`tools/processing/yunusobod_feature_layer_dry_run.py` now produces the first normalized micro-zone feature-layer dry run for Yunusobod:

- input families: H3 candidates, wrapped capped Yandex businesses, wrapped OSM/access proxy layers, and wrapped official geo/social context;
- output artifacts: `yunusobod_feature_layer_dry_run.geoparquet`, `manifest.json`, and `validation.json`;
- row grain: one row per H3 candidate, currently 389 rows;
- status: Data-QA accepted with restrictions for plumbing/QA only;
- next accepted layers: scorecard gate artifact from ADR-0005 and Data-QA-accepted internal/offline scorecard formula artifact;
- blocked later layers until separate report guardrails pass: public top-5 selection, LLM report, report prose, and user-facing claims.

The next pipeline transition is not automatic. The accepted gates classify eligibility and confidence only; they do not make any feature value a suitability score.

ADR-0005 defines the gate policy and `tools/processing/yunusobod_scorecard_gates.py` implements the first gate artifact. `data/yunusobod-scorecard-gates-data-qa-report.md` accepts that gate output with restrictions.

`tools/processing/yunusobod_scorecard_formulas.py` now implements the first deterministic formula artifact from the accepted feature layer and gate output. `data/yunusobod-scorecard-formulas-data-qa-report.md` accepts that output with restrictions for formula QA/regression, internal/offline diagnostics with caveats, and input to later ranking design.

`tools/processing/yunusobod_scorecard_ranking_dedup.py` implements deterministic ranking plus 800m geographic deduplication as a separate internal/offline artifact. `data/yunusobod-scorecard-ranking-dedup-data-qa-report.md` accepts that output with restrictions for ranking/dedup QA/regression, internal selected-zone audit, and input to later evidence packet design. The artifact preserves all formula rows, excludes `diagnostic_score_only_not_top5_eligible` rows from internal top-zone selection, and keeps public top-5, evidence packets, reports, exact public scores, recommendation levels, and user-facing claims false/blocked.

`tools/processing/yunusobod_scorecard_evidence_packets.py` implements the evidence packet schema and guardrails as a separate internal/offline JSON artifact. `data/yunusobod-scorecard-evidence-packets-data-qa-report.md` accepts that output with restrictions for evidence-packet QA/regression, internal packet review, and input to later structured report JSON plus prompt guardrail design. It creates evidence packets only, not report prose or LLM output, and preserves caveats, blocked claims, confidence ceilings, source/proxy restrictions, selected-zone audit fields, disabled customer-pain status, exact scores only under `internal_diagnostics`, and offline validation guardrails.

`reporting/yunusobod-structured-report-contract.md` now contains the RF-fixed structured report JSON contract and vendor-agnostic prompt guardrails. It is a design contract, not an implementation, prompt execution result, or generated report.

`reporting/yunusobod-structured-report-contract-critique.md` is retained as the first critique context. It found that the original draft required fields not present in current evidence packets, mixed internal JSON with display/user-facing fields before report-stage QA, and left several validation gates too vague to implement safely.

`reporting/yunusobod-structured-report-contract-recritique.md` reviewed the revised contract and gave `pass_with_required_fixes_before_implementation`; those RF fixes were then applied in commit `7e631e7`.

`reporting/yunusobod-structured-report-contract-final-review.md` gives `pass_for_schema_validator_implementation`.

`tools/processing/yunusobod_structured_review.py` now implements the next internal layer as a structured-review artifact builder plus procedural guardrail validator. It consumes evidence packet JSON, emits `yunusobod_structured_review.json` plus manifest/validation JSON, and blocks forbidden claims, exact score leakage, new facts, confidence upgrades, reranking, missing caveats, and forbidden free text before any prose report or user-facing output.

`reporting/yunusobod-structured-review-data-qa-report.md` accepts the structured-review implementation and smoke output with restrictions: `validation.ok=true`, 0 blockers, 2 expected warnings, 5 selected internal zones, no forbidden public/prose fields, no exact-score leakage, confidence not upgraded, and no real local path hits.

The next pipeline transition is not automatic report generation. First design a separately approved renderer/prompt/report-stage plan and resolve or explicitly preserve the blocks around access sub-counts, recommendation labels, and display metadata.
