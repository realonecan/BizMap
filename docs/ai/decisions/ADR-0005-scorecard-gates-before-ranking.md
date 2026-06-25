# ADR-0005: Scorecard Gates Before Ranking

Status: Accepted

BizMap must not turn the Yunusobod feature-layer dry run directly into a ranked top-5 list. Before any deterministic quick-service score is computed, a scorecard gate pass must classify artifact readiness, candidate eligibility, component availability, confidence ceilings, and blocked claims. This keeps proxy/capped/missing data from becoming false opportunity or false precision.

## Context

The accepted Yunusobod feature-layer dry run has 389 H3 candidate rows and Data QA verdict `pass_with_restrictions`. It is explicitly non-scoring: `feature_layer_status=dry_run_not_scoring`, `scorecard_ready=false`, no ranking columns, and final user-facing claims blocked.

The dry run has useful signals, but several signals are restricted:

- Yandex business counts are capped search-output density, not exhaustive competitor coverage.
- OSM/access fields are proxy-only and source-use remains unresolved.
- OSM food POIs are not deduplicated or merged with Yandex businesses.
- Official geo/social fields are area-weighted mahalla-level proxy context.
- Review pain, sentiment, freshness, attendance/activity, chain pressure, and true direct competitor taxonomy are not available in the current feature layer.
- The layer includes 119 edge candidates and 128 low-social-coverage candidates.

## Decision

Phase 0F must add a scorecard gate stage before formulas or ranking.

The gate stage must produce row-level and artifact-level fields equivalent to:

- `scorecard_input_status`: `passed_with_restrictions` or `blocked`.
- `scorecard_scope`: `offline_pilot_internal_only` for Phase 0.
- `candidate_score_eligibility`: `score_eligible`, `score_only_not_top5_eligible`, or `blocked`.
- `top5_eligibility`: boolean.
- `confidence_ceiling`: `medium`, `low`, or `very_low`.
- `component_status_json`: per component `enabled`, `restricted_proxy`, or `disabled`.
- `eligibility_reason_codes_json`.
- `confidence_reason_codes_json`.
- `risk_reason_codes_json`.
- `blocked_claims_json`.

The gate output is not a score and must not include rank, recommendation level, or top-5 columns.

`blocked_claims_json` must include `source_use_unresolved`, `exact_public_score_blocked`, `production_claims_blocked`, `access_walkability_parking_claims_blocked`, `competitor_saturation_claims_blocked`, and `review_pain_claims_blocked` unless later ADRs explicitly lift those blocks.

## Artifact Gates

The scorecard gate stage must block the whole scoring run if any of these fail:

- feature-layer validation has blockers or is missing;
- row count no longer equals candidate count;
- `zone_id` or `h3_index` is missing or duplicated;
- stored geometry CRS is not EPSG:4326 or measurement CRS is not recorded as EPSG:32642;
- real local paths appear in manifest, validation, or string columns;
- Yandex capped/prototype flags are missing;
- OSM proxy flags are missing;
- social null-preservation and area-weighted proxy flags are missing;
- CERR `ai_insights` generated text appears in scorecard input;
- score/rank/recommendation columns already exist in the feature-layer input.

## Candidate Eligibility Gates

Each candidate row must be classified before scoring:

- `blocked`: missing geometry, missing anchor, invalid catchment radius, missing `zone_id`/`h3_index`, or impossible required gate fields.
- `score_only_not_top5_eligible`: can be inspected and scored internally, but cannot enter final top-5.
- `score_eligible`: can enter deterministic scoring and, if separately eligible, top-5 selection.

Top-5 eligibility requires:

- `candidate_clipped_area_ratio >= 0.50`;
- candidate geometry is valid and non-empty;
- 500m catchment can be computed in EPSG:32642;
- no artifact-level blocker;
- at least one local demand/activity proxy family is non-empty: capped Yandex candidate-covered businesses in the 500m catchment or OSM POI/anchor context in the 500m catchment.

Official geo/social context is not sufficient by itself for top-5 eligibility. It may support explanation and confidence, but a social-context-only row must not become a recommended zone.

Candidates with `candidate_clipped_area_ratio < 0.50` are `score_only_not_top5_eligible` by default because tiny clipped slivers can distort density and catchment interpretation. They may be shown in QA/debug views but must not be selected as top-5 pilot recommendations.

Boundary-edge candidates with `candidate_clipped_area_ratio >= 0.50` may remain top-5 eligible, but they must receive an edge-candidate confidence downgrade. If `candidate_clipped_area_ratio < 0.80`, they cannot receive a confidence label above `low`.

For edge candidates with `0.50 <= candidate_clipped_area_ratio < 0.80`, the later formula stage must avoid using clipped-cell area density as a positive ranking shortcut unless the feature is explicitly catchment-normalized. Low confidence alone is not enough if a formula can still over-rank a tiny clipped geometry.

Boundary-disagreement rows do not automatically block scoring, but `boundary_disagreement_flag=true` or `boundary_disagreement_area_ratio >= 0.02` must add a confidence downgrade. `boundary_disagreement_area_ratio >= 0.10` must block high/medium confidence and cap the row at `low`.

Low social coverage does not automatically make a row ineligible, because missing non-critical data must lower confidence rather than create fake negative evidence. However, `social_context_coverage_ratio < 0.80` must lower confidence, and `social_context_coverage_ratio < 0.50` must cap confidence at `low`.

If fewer than five rows pass top-5 eligibility after gates and geographic deduplication, the pilot must return fewer zones rather than silently weakening gates.

## Component Availability Gates

The Phase 0F scorecard must treat each component as enabled, restricted, or disabled before applying formulas.

Demand and activity:

- Status: `restricted_proxy`.
- Allowed inputs: capped Yandex candidate-covered business density/counts, OSM POI context, official area-weighted population and active-business proxies.
- Disabled inputs: Yandex attendance/activity until a separate owner/Data QA pass accepts it.
- User-facing wording must call this demand/activity proxy evidence, not measured demand.

Competition balance:

- Status: `restricted_proxy`.
- Allowed inputs: capped Yandex food-business counts and OSM food POI context as separate signals.
- Disabled inputs: true direct saturation, chain pressure, and competitor quality until subtype/chain taxonomy is validated.
- OSM food POIs must not be merged with Yandex businesses until duplicate/taxonomy policy is accepted.
- Low competition cannot increase suitability unless demand/access context is credible.
- Required disabled-subsignal reason codes: `direct_saturation_disabled_missing_taxonomy`, `chain_pressure_disabled_missing_taxonomy`, `competitor_quality_disabled_missing_taxonomy`, and `competition_proxy_not_exhaustive`.
- Formula-stage tests must fail if disabled sub-signals are emitted as numeric scores or if OSM food POIs are merged with Yandex businesses before duplicate/taxonomy acceptance.

Access and convenience:

- Status: `restricted_proxy`.
- Allowed inputs: road-line length/counts, major-road proxy, pedestrian infrastructure proxy, crossing proxy, parking object proxy, derived intersection proxy.
- User-facing access, walkability, parking, frontage, or travel-time claims remain blocked.
- OSM absence must never be interpreted as real-world absence.
- Rows with zero OSM/access observations must carry an unknown/proxy reason code rather than a positive or negative real-world access claim.

Commercial environment:

- Status: `restricted_proxy`.
- Allowed inputs: building footprint proxy, OSM POI/anchor context, active-business social proxy.
- Disabled inputs: ground-floor retail, entrance count, rent, storefront frontage, and verified commercial vacancies until validated sources exist.

Customer pain opportunity:

- Status: `disabled` for the current feature layer.
- Reason: current Yandex reviews are capped parser/join evidence only; review pain/freshness/sentiment scoring is blocked.
- The 0.10 accepted component weight must not be silently redistributed as if pain evidence exists.

Risk penalties:

- Risk penalties stay outside `component_status_json` until formulas are implemented.
- Required risk flags: edge candidate, low social coverage, capped Yandex, OSM proxy-only, OSM/Yandex duplicate unresolved, source-use unresolved, missing attendance, missing review pain, missing chain taxonomy, parking unknown helpers, road/building geometry exceptions.

Confidence:

- Status: `enabled`.
- Confidence must remain separate from suitability and must include source coverage, proxy status, null/coverage status, geometry edge status, and unresolved duplicate/source-use status.
- Confidence ceilings are maximum labels, not additive penalties and not inputs to the suitability formula.

## Confidence Ceilings

Because the current feature layer depends on capped Yandex data and proxy OSM/access fields, no Phase 0F scorecard row can receive `high` confidence.

Default ceiling for rows that pass gates is `medium`.

Cap at `low` when any of these are true:

- `candidate_clipped_area_ratio < 0.80`;
- `social_context_coverage_ratio < 0.50`;
- `boundary_disagreement_area_ratio >= 0.10`;
- no candidate-covered Yandex businesses in the 500m catchment and no OSM POI context in the 500m catchment;
- required component availability falls below the minimum active-weight share described below.

Cap at `very_low` when a row is score-only/not-top5-eligible, has severe geometry coverage problems, or lacks both demand/context proxy families and social coverage.

## Weight Handling

Accepted starting weights from ADR-0002 remain the target v0 weights:

- Demand and activity: 0.30.
- Competition balance: 0.25.
- Access and convenience: 0.25.
- Commercial environment: 0.10.
- Customer pain opportunity: 0.10.

Disabled or restricted components must not be silently reweighted to make the score look complete.

The scorecard output must record:

- configured component weights;
- enabled component weights;
- restricted-proxy component weights;
- disabled component weights;
- `enabled_weight_share`;
- `restricted_proxy_weight_share`;
- `disabled_weight_share`;
- `rank_countable_weight_share`;
- component status and reason codes.

For Phase 0F:

- `enabled_weight_share` counts only validated, non-proxy components.
- `restricted_proxy_weight_share` counts components allowed for internal/offline pilot ranking but not validated as production evidence.
- `disabled_weight_share` counts unavailable components and contributes zero to rank-countable evidence.
- `rank_countable_weight_share = enabled_weight_share + restricted_proxy_weight_share` for internal/offline Phase 0 only.

Deterministic internal ranking may proceed only if `rank_countable_weight_share >= 0.80`, `disabled_weight_share <= 0.20`, and no major required component besides customer pain is disabled. This allows the current layer to proceed with customer-pain disabled, but prevents a ranking if another major component is unavailable.

The scorecard must not present `rank_countable_weight_share` as evidence completeness. Because most current evidence is restricted proxy, confidence remains capped at `medium` even when rank-countable share is high. If `rank_countable_weight_share < 0.80`, the run may produce diagnostics but no top-5.

## Top-5 Gates

Top-5 selection is allowed only after:

- artifact gates pass;
- row-level gates produce top-5-eligible rows;
- deterministic formulas are implemented in a separate scorecard stage;
- confidence is computed separately from suitability;
- scorecard output has no exact public-score display contract;
- scorecard output preserves lineage to the restricted dry-run feature layer and records the input `feature_layer_status=dry_run_not_scoring` or equivalent provenance;
- 800m projected geographic deduplication is applied after scoring;
- Data QA or critique reviews the scorecard output before report generation.

The top-5 list must never include `score_only_not_top5_eligible` rows. If fewer than five rows remain after gates and 800m deduplication, return fewer zones.

## Rejected Options

- Directly rank the dry-run feature layer: rejected because the dry run is explicitly not scorecard-ready.
- Treat OSM/access proxy fields as final access/walkability/parking evidence: rejected because Data QA blocks those user-facing claims.
- Treat capped Yandex density as exhaustive competitor density: rejected because the source was capped and bbox leakage was removed.
- Merge OSM food POIs with Yandex businesses now: rejected because duplicate/taxonomy policy is unresolved.
- Redistribute disabled component weight automatically: rejected because it hides missing evidence and creates false precision.
- Let official geo/social context alone qualify a row for top-5: rejected because area-weighted mahalla context is not local demand/activity evidence.
- Exclude every edge candidate: rejected because some edge candidates have meaningful clipped area and may be valid alternatives with lower confidence.
- Let low social coverage block every row: rejected because missing non-critical data should lower confidence, not become hard negative evidence.

## Consequences

The next implementation step is a scorecard gate artifact or script, not a ranking script. That implementation should consume the accepted feature-layer dry run and emit gate/classification fields only. Formula implementation and top-5 generation remain separate follow-up steps.

This decision keeps Phase 0 moving while preserving the Data QA restrictions: scoring can be prototyped internally, but final/user-facing recommendations remain blocked until gates, formulas, deduplication, and report guardrails all pass.
