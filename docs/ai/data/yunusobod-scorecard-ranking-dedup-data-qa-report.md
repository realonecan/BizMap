# Yunusobod Scorecard Ranking/Dedup Data QA Report

Date: 2026-06-25

Owner: Data QA Owner

## Scope

Independently QA the Phase 0F Yunusobod internal/offline ranking and 800m geographic dedup artifact produced after commit `970ae16 Add Yunusobod ranking dedup artifact`.

This report covers only the ranking/dedup QA artifact. It does not approve public top-5 recommendations, evidence packets, reports, exact public scores, recommendation levels, production/source-use-safe claims, or user-facing claims.

## Inputs Inspected

- Parent smoke output: `<outside-repo-temp-output>/bizmap_ranking_dedup_parent_20260625_163905`.
- Output artifacts inspected:
  - `yunusobod_scorecard_ranking_dedup.geoparquet`
  - `manifest.json`
  - `validation.json`
- Project/context files read:
  - `AGENTS.md`
  - `docs/ai/current-state.md`
  - `docs/ai/INDEX.md`
  - `docs/ai/owners/data-qa-owner.md`
  - `docs/ai/decisions/ADR-0002-quick-service-pilot-scorecard.md`
  - `docs/ai/decisions/ADR-0005-scorecard-gates-before-ranking.md`
  - `docs/ai/data/geospatial-normalization-plan.md`
  - `docs/ai/data/yunusobod-scorecard-formulas-data-qa-report.md`
  - `tools/processing/yunusobod_scorecard_ranking_dedup.py`
  - `tests/test_yunusobod_scorecard_ranking_dedup.py`

## Checks And Results

Readability and GeoParquet:

- All three expected smoke output files are present and readable.
- `yunusobod_scorecard_ranking_dedup.geoparquet` loads with GeoPandas.
- PyArrow metadata includes `geo`; metadata keys are `pandas`, `geo`, and `ARROW:schema`.
- Stored geometry CRS resolves to EPSG:4326.
- Row-level `measurement_crs` is EPSG:32642 for all 389 rows; row-level `stored_crs` is EPSG:4326 for all 389 rows.

Row grain and identifiers:

- Output row count: 389.
- `zone_id`: 389 unique, 0 null.
- `h3_index`: 389 unique, 0 null.
- The output preserves every formula row and does not collapse the artifact to only selected zones.

Manifest, validation, and count reconciliation:

- Manifest counts match actual output:
  - `input_formula_rows=389`
  - `output_ranking_rows=389`
  - `eligible_ranking_pool_rows=317`
  - `diagnostic_excluded_rows=72`
  - `blocked_rows=0`
  - `accepted_internal_top_zone_rows=5`
  - `suppressed_near_duplicate_rows=2`
  - `eligible_not_selected_after_limit_rows=310`
- Actual `dedup_selection_status` counts match the manifest: 5 accepted, 2 suppressed near-duplicates, 310 eligible after limit, and 72 diagnostic excluded.
- `validation.json` has `ok=true`, 0 blockers, 2 warnings, and 0 info issues.
- Warning codes are expected and non-blocking for this phase: `ranking_dedup_internal_only` and `later_stage_outputs_absent`.

Diagnostic exclusion:

- All 72 `diagnostic_score_only_not_top5_eligible` rows are excluded from the ranking pool.
- 0 diagnostic rows are selected as internal top zones.
- Diagnostic-excluded rows have no `pre_dedup_rank_internal`, which is coherent because they were not ranked.

Selected-zone distance and deduplication:

- Selected internal top-zone count: 5.
- Independent EPSG:32642 projected anchor-distance check confirms all selected zones are at least 800m apart.
- Minimum selected-zone pair distance: 1139.19714m, between `BIZMAP-1726266-H3R9-8920a52c22fffff` and `BIZMAP-1726266-H3R9-8920a52dcd7ffff`.
- The 2 suppressed near-duplicates have dedup references and nearest accepted distances below 800m.
- Rows not selected after the limit retain `pre_dedup_rank_internal`, preserving the audit trail.

Greedy ranking/dedup audit fields:

- Required audit fields are present: `pre_dedup_rank_internal`, `dedup_rank_internal`, `selected_internal_top_zone`, `dedup_selection_status`, `nearest_accepted_zone_id`, `nearest_accepted_distance_m`, `deduped_by_zone_id`, `deduped_by_pre_dedup_rank`, `min_distance_to_any_higher_scored_candidate_m`, `suppression_reason_codes_json`, and `rank_tie_breaker_trace_json`.
- Selected rows have dedup ranks 1 through 5 and status `accepted_internal_top_zone`.
- Suppressed near-duplicates have `deduped_by_zone_id`, `deduped_by_pre_dedup_rank`, and `nearest_accepted_distance_m` populated.
- `suppression_reason_codes_json`, `rank_tie_breaker_trace_json`, `risk_reason_codes_json`, and `blocked_claims_json` parse as JSON in the sampled rows.

Selected-zone summary:

| Dedup rank | Pre-dedup rank | Zone ID | H3 index | Internal score | Confidence | Nearest accepted distance |
| ---: | ---: | --- | --- | ---: | --- | ---: |
| 1 | 1 | `BIZMAP-1726266-H3R9-8920a52d3a7ffff` | `8920a52d3a7ffff` | 86.141544 | medium | null |
| 2 | 4 | `BIZMAP-1726266-H3R9-8920a52d1abffff` | `8920a52d1abffff` | 84.849398 | medium | 2115.092597 |
| 3 | 5 | `BIZMAP-1726266-H3R9-8920a52dc5bffff` | `8920a52dc5bffff` | 84.630361 | medium | 1378.561381 |
| 4 | 6 | `BIZMAP-1726266-H3R9-8920a52dcd7ffff` | `8920a52dcd7ffff` | 84.606573 | medium | 1370.264876 |
| 5 | 7 | `BIZMAP-1726266-H3R9-8920a52c22fffff` | `8920a52c22fffff` | 84.458873 | medium | 1139.19714 |

Later-stage and public/user-facing boundaries:

- Row-level flags are true for all 389 rows where this stage is intentionally created: `ranking_created`, `deduplication_created`, and `internal_top_zone_selection_created`.
- Row-level flags are false for all 389 rows: `top5_selection_created`, `public_top5_selection_created`, `evidence_packet_created`, `report_created`, `recommendation_levels_created`, `exact_public_score_created`, and `user_facing_claims_created`.
- Manifest status matches the same boundary: internal ranking/dedup created; public top-5, evidence packets, reports, recommendation levels, exact public scores, and user-facing claims not created.
- `ranking_scope=offline_pilot_internal_only` for all rows.

Formula QA restrictions preserved:

- `blocked_claims_json` preserves blocking codes on all rows for source-use unresolved, exact public score, production claims, access/walkability/parking claims, competitor saturation claims, review pain claims, chain pressure claims, attendance/activity claims, and top-5 claims until formula/dedup QA.
- `risk_reason_codes_json` preserves proxy/caveat codes on all rows for unresolved source use, non-exhaustive competition proxy, disabled direct saturation, disabled chain taxonomy, disabled attendance/activity, capped review-pain parser limitations, and unresolved OSM/Yandex duplicate policy.
- Confidence distribution remains capped: 292 medium, 25 low, 72 very low, and 0 high.
- No exact public score, report, evidence packet, recommendation level, or user-facing claim output was created.

Path hygiene:

- No real local path hits were found in `manifest.json`.
- No real local path hits were found in `validation.json`.
- No real local path hits were found in GeoParquet string columns.
- This report records only the sanitized parent smoke reference.

## Verdict

Phase 0F ranking/dedup artifact verdict: `pass_with_restrictions`.

The artifact passes Data QA for internal/offline ranking/dedup QA and regression use. It correctly preserves all formula rows, excludes diagnostic-only rows from selection, applies 800m projected greedy deduplication after scoring, and keeps public/user-facing downstream outputs blocked.

## Allowed Use

- Ranking/dedup QA and regression checks.
- Internal/offline selected-zone audit.
- Internal review of the selected-zone ordering and near-duplicate suppression behavior.
- Input to later evidence packet design after parent reviews and accepts this QA report.

## Blocked Use

- Public top-5 recommendations.
- Evidence packets.
- Structured or prose reports.
- Exact public scores.
- Recommendation levels.
- User-facing claims.
- Production/source-use-safe claims.
- Treating restricted proxy evidence as validated production evidence.

## Risks And Unresolved Questions

- Only 2 near-duplicates were suppressed. That may be correct for the current ranking distribution, but dense commercial corridors could still need visual QA before any public-facing report.
- The 800m rule uses straight-line projected anchor distance in EPSG:32642, not pedestrian-network distance or travel-time distance.
- Anchor choice matters: deduplication is based on `anchor_lon`/`anchor_lat`, not storefront entrances, street frontage, catchment overlap, or reachable walking routes.
- The selected zones all have `medium` confidence ceilings, but the underlying evidence stack remains capped/proxy-heavy and source-use restricted.
- The ranking still depends on deterministic tie-breakers: score, confidence ceiling, clipped-area ratio, optional source coverage proxy, then `zone_id`. These tie-breakers are auditable but can still affect close-score ordering.
- Source-use rights remain unresolved and continue to block production or public claims.
- Capped Yandex data is not exhaustive demand or competitor coverage.
- OSM/access fields remain proxy-only; OSM absence must not be interpreted as real-world absence.
- OSM/Yandex duplicate policy remains unresolved.
- Direct saturation, chain pressure, competitor quality, attendance/activity, review pain, review freshness, and sentiment remain disabled or restricted.
- Low/medium confidence distribution must remain visible downstream; no later report should upgrade these to high-confidence production claims.

## Tests And Commands Run

- Read required project instructions and memory files: passed.
- Read relevant owner, ADR, geospatial, prior QA, implementation, and test files: passed.
- Inspected commit `970ae16` stat: passed.
- Checked working tree before edits with `git status --short`: no pre-existing changes reported.
- Checked that the target report file did not already exist: passed.
- Listed parent smoke output and found the three required files: passed.
- Loaded `manifest.json` and `validation.json`: passed.
- Loaded `yunusobod_scorecard_ranking_dedup.geoparquet` with GeoPandas and checked PyArrow metadata: passed.
- Recomputed row counts, unique identifiers, status counts, selected-zone count, diagnostic exclusion, later-stage flag boundaries, blocked/risk caveats, path hygiene, and selected-zone projected distances: passed.
- Ran `python -m pytest -q tests/test_yunusobod_scorecard_ranking_dedup.py -p no:cacheprovider`: passed, 7 tests.

## Files Touched

- `docs/ai/data/yunusobod-scorecard-ranking-dedup-data-qa-report.md`

## Assumptions

- The parent smoke output at `<outside-repo-temp-output>/bizmap_ranking_dedup_parent_20260625_163905` corresponds to commit `970ae16 Add Yunusobod ranking dedup artifact`.
- The accepted formula QA report remains authoritative for upstream scorecard restrictions.
- GeoPandas, PyArrow, and PyProj readback are sufficient for this bounded Data QA pass.
- Sanitized `<outside-repo-temp-output>/...` references are intentional and safe to record.

## Parent Integration Note

Parent may update shared memory after reviewing and accepting this owner report. Parent should keep public top-5, evidence packets, reports, exact public scores, recommendation levels, production/source-use-safe claims, and user-facing claims blocked until those later artifacts are separately designed, implemented, and QA-accepted.
