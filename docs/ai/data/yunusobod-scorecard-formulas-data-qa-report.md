# Yunusobod Scorecard Formulas Data QA Report

Date: 2026-06-25

Owner: Data QA Owner

## Scope

Independently QA the Phase 0F Yunusobod scorecard formula artifact produced after commit `13c5835 Add Yunusobod scorecard formula artifact`.

This report covers only the internal/offline deterministic formula output. It does not approve ranking, top-5 selection, 800m geographic deduplication, evidence packets, report generation, recommendation levels, exact public scores, or user-facing claims.

## Inputs Inspected

- Parent smoke output: `<outside-repo-temp-output>/bizmap_scorecard_formulas_parent_20260625_145042`.
- Output artifacts inspected:
  - `yunusobod_scorecard_formulas.geoparquet`
  - `manifest.json`
  - `validation.json`
- Project/context files read:
  - `AGENTS.md`
  - `docs/ai/current-state.md`
  - `docs/ai/INDEX.md`
  - `docs/ai/owners/data-qa-owner.md`
  - `docs/ai/decisions/ADR-0002-quick-service-pilot-scorecard.md`
  - `docs/ai/decisions/ADR-0005-scorecard-gates-before-ranking.md`
  - `docs/ai/data/yunusobod-feature-layer-dry-run-data-qa-report.md`
  - `docs/ai/data/yunusobod-scorecard-gates-data-qa-report.md`
  - `tools/processing/yunusobod_scorecard_formulas.py`
  - `tests/test_yunusobod_scorecard_formulas.py`

## Checks And Results

Readability and GeoParquet:

- All three expected output files are present and readable.
- `yunusobod_scorecard_formulas.geoparquet` loads with GeoPandas.
- PyArrow metadata includes `geo`; metadata keys are `pandas`, `geo`, and `ARROW:schema`.
- Stored geometry CRS resolves to EPSG:4326.

Row grain and identifiers:

- Output row count: 389.
- Manifest counts match: `input_feature_layer_rows=389`, `input_gate_rows=389`, and `output_formula_rows=389`.
- Validation readback matches: `scorecard_formula_row_count=389`.
- `zone_id`: 389 unique, 0 null.
- `h3_index`: 389 unique, 0 null.

Internal/offline formula boundary:

- Manifest artifact kind is `scorecard_formula_internal_dry_run`.
- Formula scores are present for all 389 rows.
- No later-stage output columns were found for rank, top-5 selection, recommendation level, evidence packet, report, public score, display score, or user-facing score.
- Guard flags are false for all rows: `ranking_created`, `top5_selection_created`, `recommendation_levels_created`, `evidence_packet_created`, `report_created`, `user_facing_claims_created`, and `exact_public_score_created`.
- Manifest status also records formula scores created and later stages blocked.

Summary counts:

- `formula_eligible_after_gates`: 317 rows.
- `diagnostic_score_only_not_top5_eligible`: 72 rows.
- `blocked_no_formula`: 0 rows.
- Formula-score rows: 389.
- Ranking rows: 0.
- Top-5 selection rows: 0.
- User-facing claim rows: 0.
- Recomputed counts match `manifest.json` and `validation.json`.

Formula score range:

- Internal score count: 389.
- Minimum: 0.0.
- Median: 42.582745.
- Maximum: 86.141544.
- All non-null `internal_formula_score_after_risk_0_100` values are within 0..90.
- The observed min/median/max match the expected smoke values exactly at the inspected precision.

Customer pain disabled:

- `customer_pain_opportunity_component_score_0_100` is null for all 389 rows.
- `customer_pain_opportunity_weighted_contribution=0.0` for all rows.
- `disabled_component_weight_not_redistributed=true` for all rows.
- `max_possible_score_current_components_0_100=90.0` for all rows.

Disabled sub-signals:

- No numeric score columns were emitted for direct saturation, chain pressure, competitor quality, Yandex attendance/activity, review pain, review freshness, or sentiment.
- Required disabled-reason codes remain visible through component/reason-code JSON fields.

Confidence separation:

- `confidence_blended_into_suitability=false` for all rows.
- `confidence_ceiling` is inherited and present: 292 `medium`, 25 `low`, and 72 `very_low`.
- Formula config component terms do not include confidence fields as scoring inputs.

Gate continuity:

- Output preserves `candidate_score_eligibility`, `top5_eligibility`, `confidence_ceiling`, `component_status_json`, `eligibility_reason_codes_json`, `confidence_reason_codes_json`, `risk_reason_codes_json`, and `blocked_claims_json`.
- Component statuses remain aligned with ADR-0005: demand/activity, competition balance, access/convenience, and commercial environment are `restricted_proxy`; customer pain is `disabled`; confidence is `enabled` but excluded from suitability.
- Blocked claims include source-use, exact public score, production claims, access/walkability/parking, competitor saturation, review pain, chain pressure, attendance/activity, and top-5 claims until later QA.

Edge and social-only safeguards:

- All 72 score-only/not-top5 rows remain diagnostic: 0 are top-5 eligible and 0 are top-5 selected.
- 66 rows with `candidate_clipped_area_ratio < 0.50` all carry `low_clipped_area_below_0_50_formula_guard_applied`.
- 23 rows with `0.50 <= candidate_clipped_area_ratio < 0.80` all carry `edge_candidate_formula_guard_applied`.
- 7 rows without local demand/activity proxy evidence all carry `no_local_demand_activity_proxy_formula_guard_applied`.
- 0 no-local-demand rows are top-5 eligible.

Manifest and validation:

- `validation.json` has `ok=true`, 0 blockers, 5 warnings, and 0 info issues.
- Warning codes are expected and non-blocking for this phase: `formula_output_internal_only`, `ranking_not_created`, `restricted_proxy_formula_inputs`, `customer_pain_disabled`, and `formula_output_qa_required`.
- Validation gates confirm row count, EPSG:4326 stored geometry, ranking absence, top-5 absence, recommendation absence, user-facing claim absence, exact public score absence, disabled sub-signal absence, customer-pain disabled status, score range, and path hygiene.

Path hygiene:

- No real local path hits were found in `manifest.json`.
- No real local path hits were found in `validation.json`.
- No real local path hits were found in GeoParquet string columns.
- The report records only the sanitized parent smoke reference.

## Verdict

Phase 0F formula artifact verdict: `pass_with_restrictions`.

The formula artifact passes Data QA for internal/offline formula QA and regression use. It correctly preserves the boundary between formula scoring and later ranking/reporting phases. Ranking, top-5 selection, deduplication, evidence packets, report generation, recommendation levels, exact public scores, and user-facing claims remain blocked.

## Allowed Use

- Formula QA and regression checks.
- Internal/offline Phase 0 diagnostics that preserve capped/proxy/source-use caveats.
- Input to later ranking design after parent reviews and accepts this QA report.
- Formula precondition verification for the next deterministic ranking/deduplication phase.

## Blocked Use

- Ranking or ordered recommendations.
- Top-5 selection or 800m geographic deduplication output.
- Evidence packets for report generation.
- Structured or prose reports.
- User-facing claims, exact public scores, recommendation levels, competitor saturation claims, access/walkability/parking claims, review-pain claims, attendance/activity claims, production claims, or source-use-safe claims.
- Treating restricted proxy evidence as validated production evidence.
- Redistributing disabled customer-pain weight.

## Risks And Unresolved Questions

- Source-use status remains unresolved and continues to block production or user-facing claims.
- Most rank-countable evidence is restricted proxy evidence, not validated production evidence.
- Capped Yandex rows are not exhaustive demand or competitor coverage.
- OSM/access fields remain proxy-only; OSM absence must not be interpreted as real-world absence.
- OSM/Yandex duplicate and taxonomy policy remains unresolved.
- Direct saturation, chain pressure, competitor quality, attendance/activity, review pain, review freshness, and sentiment remain disabled.
- Later ranking must keep `diagnostic_score_only_not_top5_eligible` rows out of final recommendations and must apply geographic deduplication after scoring.

## Tests And Commands Run

- Read required project instructions and memory files: passed.
- Read relevant owner, ADR, prior QA, implementation, and test files: passed.
- Inspected commit `13c5835` stat: passed.
- Listed parent smoke output and found the three required files: passed.
- Loaded `manifest.json` and `validation.json`: passed.
- Loaded `yunusobod_scorecard_formulas.geoparquet` with GeoPandas and checked PyArrow metadata: passed.
- Recomputed row counts, unique identifiers, formula status counts, score range, customer-pain disabled behavior, disabled sub-signal absence, confidence separation, gate continuity fields, edge/social-only safeguards, warning codes, and path hygiene: passed.
- Ran `python -m pytest -q tests/test_yunusobod_scorecard_formulas.py -p no:cacheprovider`: passed, 6 tests.

## Files Touched

- `docs/ai/data/yunusobod-scorecard-formulas-data-qa-report.md`

## Assumptions

- The parent smoke output at `<outside-repo-temp-output>/bizmap_scorecard_formulas_parent_20260625_145042` corresponds to commit `13c5835 Add Yunusobod scorecard formula artifact`.
- The accepted feature-layer and scorecard-gate QA reports remain authoritative for upstream restrictions.
- GeoPandas and PyArrow readback are sufficient for this bounded Data QA pass.
- Sanitized `<outside-repo-temp-output>/...` references are intentional and safe to record.

## Parent Integration Note

Parent may update shared memory after reviewing and accepting this owner report. Parent must keep ranking, top-5 selection, geographic deduplication, evidence packets, reports, and user-facing claims blocked until the later phases are implemented and QA-accepted.
