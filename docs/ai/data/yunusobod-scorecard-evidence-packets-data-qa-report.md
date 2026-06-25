# Yunusobod Scorecard Evidence Packets Data QA Report

Date: 2026-06-25

Owner: Data QA Owner

## Scope

Independently QA the Phase 0F Yunusobod internal/offline evidence packet artifact produced after commit `cb1096a Add Yunusobod evidence packet artifact`.

This report covers only the internal/offline evidence packet QA artifact. It does not approve LLM report generation, report prose, public top-5 recommendations, exact public scores, recommendation levels, production/source-use-safe claims, or user-facing claims.

## Inputs Inspected

- Parent smoke output: `<outside-repo-temp-output>/bizmap_evidence_packets_parent_20260625_165615`.
- Output artifacts inspected:
  - `yunusobod_scorecard_evidence_packets.json`
  - `manifest.json`
  - `validation.json`
- Upstream artifacts cross-checked from prior accepted smoke outputs:
  - Scorecard formula GeoParquet output from `<outside-repo-temp-output>/bizmap_scorecard_formulas_parent_20260625_145042`.
  - Ranking/dedup GeoParquet output from `<outside-repo-temp-output>/bizmap_ranking_dedup_parent_20260625_163905`.
- Project/context files read:
  - `AGENTS.md`
  - `docs/ai/current-state.md`
  - `docs/ai/INDEX.md`
  - `docs/ai/owners/data-qa-owner.md`
  - `docs/ai/decisions/ADR-0001-v1-scope-and-analysis-boundary.md`
  - `docs/ai/decisions/ADR-0002-quick-service-pilot-scorecard.md`
  - `docs/ai/decisions/ADR-0005-scorecard-gates-before-ranking.md`
  - `docs/ai/data/yunusobod-scorecard-formulas-data-qa-report.md`
  - `docs/ai/data/yunusobod-scorecard-ranking-dedup-data-qa-report.md`
  - `tools/processing/yunusobod_scorecard_evidence_packets.py`
  - `tests/test_yunusobod_scorecard_evidence_packets.py`

## Checks And Results

Readability and expected files:

- All three expected smoke output files are present and readable as JSON.
- `yunusobod_scorecard_evidence_packets.json` loads as a JSON object with 5 packet rows.
- `manifest.json` and `validation.json` load as JSON.

Artifact kind and scope:

- Artifact kind is `evidence_packet_internal_dry_run`.
- Packet scope is `offline_pilot_internal_only`.
- The artifact is an internal dry-run evidence packet, not a report.
- The scope remains internal/offline/pilot-only.

Counts and upstream reconciliation:

- Packet count: 5.
- Artifact `selected_zone_count`: 5.
- Manifest counts match expected upstream inputs:
  - `input_ranking_rows=389`
  - `input_formula_rows=389`
  - `selected_internal_top_zone_rows=5`
  - `output_packet_rows=5`
- Independent upstream readback confirmed 389 ranking/dedup rows, 389 formula rows, and 5 selected internal top-zone rows.
- `validation.json` confirms `selected_zone_count=5` and packet length equals selected-zone count.

Validation:

- `validation.json` has `ok=true`.
- Blockers: 0.
- Warnings: 2.
- Warning codes are expected and non-blocking for this stage:
  - `evidence_packet_internal_only`
  - `report_generation_not_created`

Boundary flags and output restrictions:

- `evidence_packet_created=true` in both artifact and manifest.
- Public/report/user-facing flags are false in both artifact and manifest:
  - `report_created=false`
  - `report_text_created=false`
  - `llm_report_created=false`
  - `user_facing_claims_created=false`
  - `public_top5_selection_created=false`
  - `top5_selection_created=false`
  - `exact_public_score_created=false`
  - `recommendation_levels_created=false`
- `public_claims_allowed=false`, `exact_public_scores_allowed=false`, and `report_generation_allowed=false`.
- LLM guardrails require no ranking, no new facts, caveat preservation, and offline validation if later rendered.

Exact score placement:

- Exact internal formula scores appear only under each packet's `internal_diagnostics`.
- No `internal_formula_score_after_risk_0_100` path was found outside `internal_diagnostics`.
- `exact_public_score_created=false` is preserved.

Packet content:

- Every packet includes non-empty `blocked_claims`.
- Every packet includes non-empty `risk_reason_codes`.
- Every packet includes confidence reasoning and eligibility reasoning.
- Every packet includes offline validation guardrails.
- Every packet includes source/proxy caveats for capped Yandex, OSM proxy-only fields, source-use unresolved, unresolved OSM/Yandex duplicate policy, disabled direct saturation, disabled chain taxonomy, disabled attendance/activity, and disabled review pain.
- Customer pain remains disabled/null in every packet:
  - `status=disabled`
  - `component_score_0_100=null`
  - `weighted_contribution=0.0`
  - `positive_evidence_claim_created=false`

Ordering and upstream alignment:

- Packet `dedup_rank_internal` values are sorted 1 through 5.
- Packet `zone_id`/`h3_index` pairs match the ranking/dedup selected internal top-zone rows in dedup-rank order.
- Each selected packet pair exists in the formula output by `zone_id`/`h3_index`.
- Packet internal scores match the formula output at inspected precision.
- Selected packet formula statuses are `formula_eligible_after_gates`; no diagnostic-only or blocked formula row is selected.

Selected packet summary:

| Dedup rank | Pre-dedup rank | Zone ID | H3 index | Internal score | Confidence |
| ---: | ---: | --- | --- | ---: | --- |
| 1 | 1 | `BIZMAP-1726266-H3R9-8920a52d3a7ffff` | `8920a52d3a7ffff` | 86.141544 | medium |
| 2 | 4 | `BIZMAP-1726266-H3R9-8920a52d1abffff` | `8920a52d1abffff` | 84.849398 | medium |
| 3 | 5 | `BIZMAP-1726266-H3R9-8920a52dc5bffff` | `8920a52dc5bffff` | 84.630361 | medium |
| 4 | 6 | `BIZMAP-1726266-H3R9-8920a52dcd7ffff` | `8920a52dcd7ffff` | 84.606573 | medium |
| 5 | 7 | `BIZMAP-1726266-H3R9-8920a52c22fffff` | `8920a52c22fffff` | 84.458873 | medium |

Source/proxy snapshots and guardrails:

- Every packet includes capped Yandex count, OSM POI count, OSM food POI count, local Yandex proxy boolean, local OSM POI/anchor proxy boolean, local demand/activity proxy boolean, social coverage ratio, clipped-area ratio, boundary-edge flag, and boundary-disagreement flag.
- Access/convenience is represented as a `restricted_proxy` component with OSM access caveats and field verification requirements.
- Global guardrails are present:
  - `source_use_unresolved=true`
  - capped Yandex caveat
  - OSM proxy caveat
  - disabled signals list
  - no revenue or success prediction
  - field verification required
  - offline validation required before any rendered report

Path hygiene:

- No real local path hits were found in the evidence packet JSON.
- No real local path hits were found in `manifest.json`.
- No real local path hits were found in `validation.json`.
- This report records only sanitized `<outside-repo-temp-output>/...` references.

## Verdict

Phase 0F evidence packet artifact verdict: `pass_with_restrictions`.

The artifact passes Data QA for internal/offline evidence packet QA and regression use. It correctly packages the 5 accepted internal ranking/dedup zones, preserves formula evidence and guardrails, keeps exact scores internal-only, and does not create report prose, LLM output, public top-5 recommendations, exact public scores, recommendation levels, production/source-use-safe claims, or user-facing claims.

## Allowed Use

- Evidence-packet QA and regression.
- Internal packet review.
- Input to later structured report JSON and prompt guardrails design after parent reviews and accepts this QA report.

## Blocked Use

- LLM report generation.
- Report prose.
- Public top-5 recommendations.
- Exact public scores.
- Recommendation levels.
- Production/source-use-safe claims.
- User-facing claims.
- Treating capped/proxy evidence as validated production evidence.

## Risks And Unresolved Questions

- Source-use status remains unresolved and continues to block production or user-facing claims.
- Capped Yandex counts are not exhaustive measured demand or competition coverage.
- OSM/access fields remain proxy-only; OSM absence must not be interpreted as real-world absence.
- OSM/Yandex duplicate and taxonomy policy remains unresolved.
- Direct saturation, chain pressure, competitor quality, attendance/activity, review pain, review freshness, and sentiment remain disabled or restricted.
- The packet carries access/convenience status and caveats, but not separate raw road, pedestrian, parking, or intersection sub-counts. This is acceptable for the current internal packet QA boundary, but the later structured report schema should decide whether those sub-counts are required evidence fields or intentionally remain component-level diagnostics.
- All selected packets have `medium` confidence ceilings, but confidence remains capped by the restricted proxy evidence stack and must not be upgraded downstream.

## Tests And Commands Run

- Read required project instructions and memory files: passed.
- Read relevant owner, ADR, prior QA, implementation, and test files: passed.
- Inspected commit `cb1096a` stat: passed.
- Checked working tree before edits with `git status --short`: no pre-existing changes reported.
- Checked that the target report file did not already exist: passed.
- Listed parent smoke output and found the three required files: passed.
- Loaded `manifest.json`, `validation.json`, and `yunusobod_scorecard_evidence_packets.json`: passed.
- Loaded upstream formula and ranking/dedup GeoParquet outputs with GeoPandas for cross-checks: passed.
- Recomputed file presence, artifact kind/scope, counts, validation warnings, public/report/user-facing flags, exact-score placement, packet ordering, selected-zone alignment, formula-score alignment, blocked/risk/confidence/eligibility reason presence, customer-pain disabled behavior, source/proxy snapshot fields, global guardrails, and path hygiene: passed.
- Ran `python -m pytest -q tests/test_yunusobod_scorecard_evidence_packets.py -p no:cacheprovider`: passed, 7 tests.

## Files Touched

- `docs/ai/data/yunusobod-scorecard-evidence-packets-data-qa-report.md`

## Assumptions

- The parent smoke output at `<outside-repo-temp-output>/bizmap_evidence_packets_parent_20260625_165615` corresponds to commit `cb1096a Add Yunusobod evidence packet artifact`.
- The accepted formula and ranking/dedup QA reports remain authoritative for upstream restrictions.
- GeoPandas readback of upstream GeoParquet artifacts plus JSON readback of the evidence packet artifacts is sufficient for this bounded Data QA pass.
- Sanitized `<outside-repo-temp-output>/...` references are intentional and safe to record.

## Parent Integration Note

Parent may update shared memory after reviewing and accepting this owner report. Parent should keep LLM reports, report prose, public top-5 recommendations, exact public scores, recommendation levels, production/source-use-safe claims, and user-facing claims blocked until the later structured report and prompt guardrails artifacts are separately designed, implemented, and QA-accepted.
