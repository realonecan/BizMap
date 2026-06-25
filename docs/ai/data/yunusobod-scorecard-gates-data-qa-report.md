# Yunusobod Scorecard Gates Data QA Report

Date: 2026-06-25

Owner: Data QA Owner

## Scope

Independently QA the Phase 0F Yunusobod scorecard gate artifact produced after commit `5503602 Add Yunusobod scorecard gate artifact`.

This report covers only the gate/classification output. It does not approve deterministic formulas, ranking, top-5 selection, evidence packets, report generation, or user-facing claims.

## Inputs Inspected

- Parent smoke output: `<outside-repo-temp-output>/bizmap_scorecard_gates_parent_20260625_142750`.
- Output artifacts inspected:
  - `yunusobod_scorecard_gates.geoparquet`
  - `manifest.json`
  - `validation.json`
- Project/context files read:
  - `AGENTS.md`
  - `docs/ai/current-state.md`
  - `docs/ai/INDEX.md`
  - `docs/ai/owners/data-qa-owner.md`
  - `docs/ai/decisions/ADR-0005-scorecard-gates-before-ranking.md`
  - `docs/ai/data/yunusobod-feature-layer-dry-run-data-qa-report.md`
  - `docs/ai/data/yunusobod-scorecard-gates-design-critique.md`
  - `tools/processing/yunusobod_scorecard_gates.py`
  - `tests/test_yunusobod_scorecard_gates.py`

## Checks And Results

Readability and GeoParquet:

- All three expected output files are present and readable.
- `yunusobod_scorecard_gates.geoparquet` loads with GeoPandas.
- PyArrow metadata includes `geo`; metadata keys are `pandas`, `geo`, and `ARROW:schema`.
- Stored geometry CRS resolves to EPSG:4326.

Row grain and identifiers:

- Output row count: 389.
- Manifest counts match: `input_feature_layer_rows=389`, `output_gate_rows=389`.
- Validation readback matches: `scorecard_gate_row_count=389`.
- `zone_id`: 389 unique, 0 null.
- `h3_index`: 389 unique, 0 null.

Non-scoring guardrails:

- No exact public score, suitability score, rank, recommendation level, or top-5 selection columns were found: `suitability_score`, `score`, `rank`, `recommendation_level`, `top5_rank`, `top_zone_rank`, and `top5_selected` are absent.
- Guard flags are present and false for all rows: `formula_scores_created`, `ranking_created`, `recommendation_levels_created`, `top5_selection_created`, and `user_facing_claims_created`.
- `validation.json` confirms `formula_scores_absent=true`, `ranking_absent=true`, `top5_selection_absent=true`, and `user_facing_claims_absent=true`.

Gate counts:

- `score_eligible`: 317 rows.
- `top5_eligible`: 317 rows.
- `score_only_not_top5_eligible`: 72 rows.
- `blocked`: 0 rows.
- Manifest summary counts match these recomputed counts.

Confidence ceilings:

- `medium`: 292 rows.
- `low`: 25 rows.
- `very_low`: 72 rows.
- `high`: 0 rows.
- Validation confirms `high_confidence_absent=true`.

Top-5 evidence floor:

- Top-5 eligibility requires local demand/activity proxy evidence.
- Social-context-only top-5 rows: 0.
- Validation confirms `top5_requires_local_demand_proxy=true` and `official_social_not_top5_sufficient=true`.

Component status and weight shares:

- Component statuses are explicit:
  - `confidence`: `enabled`
  - `demand_activity`: `restricted_proxy`
  - `competition_balance`: `restricted_proxy`
  - `access_convenience`: `restricted_proxy`
  - `commercial_environment`: `restricted_proxy`
  - `customer_pain_opportunity`: `disabled`
- Weight shares are explicit and constant across rows:
  - `enabled_weight_share=0.0`
  - `restricted_proxy_weight_share=0.9`
  - `disabled_weight_share=0.1`
  - `rank_countable_weight_share=0.9`

Blocked claim and disabled sub-signal reasons:

- Required blocked claim values are present in `blocked_claims_json`: `source_use_unresolved`, `exact_public_score_blocked`, `production_claims_blocked`, `access_walkability_parking_claims_blocked`, `competitor_saturation_claims_blocked`, and `review_pain_claims_blocked`.
- Required disabled competition sub-signal reason codes are visible: `direct_saturation_disabled_missing_taxonomy`, `chain_pressure_disabled_missing_taxonomy`, `competitor_quality_disabled_missing_taxonomy`, and `competition_proxy_not_exhaustive`.

Path hygiene:

- No real local path hits were found in `manifest.json`.
- No real local path hits were found in `validation.json`.
- No real local path hits were found in GeoParquet string columns.
- Manifest input references use sanitized `<outside-repo-temp-output>/...` labels.

Validation warnings:

- `validation.json` has `ok=true`, 0 blockers, 4 warnings, and 0 info issues.
- Warning codes are expected and non-blocking for Phase 0F: `gate_output_not_scoring`, `source_use_unresolved`, `restricted_proxy_evidence`, and `customer_pain_disabled`.

## Verdict

Phase 0F gate artifact verdict: `pass_with_restrictions`.

The gate artifact passes Data QA for gate/classification use. It preserves the required non-scoring boundary and does not create formulas, ranks, top-5 selections, recommendation levels, or user-facing claims.

## Allowed Use

- Gate QA and regression checks.
- Formula precondition checks for a later deterministic scoring phase.
- Internal/offline Phase 0 diagnostics that preserve capped/proxy/source-use caveats.

## Blocked Use

- Deterministic suitability formulas.
- Ranking.
- Geographic top-5 selection or 800m deduped recommendations.
- Evidence packets for report generation.
- Public/user-facing claims, exact scores, recommendation levels, competitor saturation claims, access/walkability/parking claims, review-pain claims, attendance/activity claims, production claims, or source-use-safe claims.

## Risks And Unresolved Questions

- Source-use status remains unresolved and continues to block production or user-facing claims.
- Most rank-countable evidence is restricted proxy evidence, not validated production evidence.
- Capped Yandex rows are not exhaustive demand or competitor coverage.
- OSM/access fields remain proxy-only; OSM absence must not be interpreted as real-world absence.
- OSM/Yandex duplicate and taxonomy policy remains unresolved.
- Direct saturation, chain pressure, competitor quality, attendance/activity, review pain, review freshness, and sentiment remain disabled.
- Formula QA still needs to guard against clipped-area artifacts and over-ranking low-confidence edge candidates.

## Tests And Commands Run

- Read required project instructions and memory files: passed.
- Read relevant owner, ADR, prior QA, critique, implementation, and test files: passed.
- Listed parent smoke output and found the three required files: passed.
- Loaded `manifest.json` and `validation.json`: passed.
- Loaded `yunusobod_scorecard_gates.geoparquet` with GeoPandas and checked PyArrow metadata: passed.
- Recomputed row counts, unique identifiers, eligibility counts, confidence counts, social-only top-5 count, blocked-claim values, disabled reason codes, guard flags, weight shares, and path hygiene: passed.
- Ran `python -m pytest -q tests/test_yunusobod_scorecard_gates.py -p no:cacheprovider`: passed, 7 tests.

## Files Touched

- `docs/ai/data/yunusobod-scorecard-gates-data-qa-report.md`

## Assumptions

- The parent smoke output at `<outside-repo-temp-output>/bizmap_scorecard_gates_parent_20260625_142750` corresponds to commit `5503602 Add Yunusobod scorecard gate artifact`.
- The accepted feature-layer dry-run QA report and ADR-0005 remain authoritative for Phase 0F restrictions.
- GeoPandas and PyArrow readback are sufficient for this bounded Data QA pass.
- Sanitized `<outside-repo-temp-output>/...` references are intentional and safe to record.

## Parent Integration Note

Parent may update shared memory after reviewing and accepting this owner report. Parent must still keep deterministic formulas, ranking, top-5 selection, evidence packets, and report generation blocked until their later implementation and QA phases pass.
