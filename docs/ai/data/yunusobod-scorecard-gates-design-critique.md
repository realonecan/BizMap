# Yunusobod Scorecard Gates Design Critique

Date: 2026-06-25

Owner: Data QA / Critique Agent

## Verdict

ADR-0005 is broadly aligned with the feature-layer dry-run Data QA restrictions and is acceptable as the basis for Phase 0F implementation after the required changes below are addressed.

The policy correctly rejects direct ranking from the dry-run layer, preserves capped/proxy semantics, disables review-pain scoring, blocks exact public scores and user-facing claims, and separates score eligibility from top-5 eligibility. It is not yet fully implementation-safe because a few rules are ambiguous enough to let a gate script produce false precision or fake opportunity.

Parent may integrate after addressing the required findings, without needing a full rewrite.

## Accepted Parts

- The artifact gates reflect the dry-run QA restrictions: validation blockers, row grain, unique `zone_id`/`h3_index`, GeoParquet CRS expectations, path hygiene, capped Yandex flags, OSM proxy flags, social null preservation, AI-insight quarantine, and absence of score/rank/recommendation columns.
- The policy keeps the dry-run layer non-scoring and requires a separate gate output before formulas or ranking.
- Disabled review pain is handled correctly. The current 60 capped reviews remain parser/join evidence only, and the 0.10 customer-pain weight is not redistributed.
- Missing Yandex attendance/activity is handled correctly as disabled input rather than inferred activity.
- Missing chain taxonomy is called out: true direct saturation, chain pressure, and competitor quality remain disabled until subtype/chain taxonomy is validated.
- Capped Yandex density is treated as restricted proxy evidence, not exhaustive business or competitor coverage.
- OSM/access fields are treated as restricted proxy evidence, with user-facing access, walkability, parking, frontage, and travel-time claims blocked.
- OSM/Yandex duplicate policy remains unresolved and visible; the ADR correctly forbids merging OSM food POIs with Yandex businesses.
- Low social coverage and edge-candidate caveats lower confidence rather than silently becoming negative evidence.
- The policy prevents exact public scores, recommendation levels, top-5 selection, and user-facing claims until later formula, deduplication, and QA stages pass.

## Required Changes

1. Tighten the top-5 evidence floor.

   The current rule allows top-5 eligibility when "at least one non-empty demand/context proxy family" is present among capped Yandex, OSM, or official geo/social context. This is too permissive because official geo/social context is area-weighted mahalla-level proxy data and may be present even when a candidate has no local Yandex business, no OSM POI/anchor, and weak access context. A social-context-only row must not become top-5 eligible.

   Required change: top-5 eligibility should require either a local demand/activity proxy family such as candidate-covered Yandex businesses or OSM POI/anchor context, or at least two independent proxy families where one is not official geo/social. Official geo/social context can support confidence/explanation but should not be sufficient alone for top-5 eligibility.

2. Make `active_weight_share` semantics explicit for `restricted_proxy` components.

   The ADR says ranking may proceed if `active_weight_share >= 0.80`, allowing customer-pain disabled. However, it does not define whether `restricted_proxy` components count at full configured weight, partial weight, or separately from truly enabled components. In the current Phase 0F layer, nearly every major component is restricted proxy, so counting restricted components as fully active can make a 0.90 active share look more complete than the evidence supports.

   Required change: define `active_weight_share` as an implementation formula. At minimum, record separate `enabled_weight_share`, `restricted_proxy_weight_share`, and `disabled_weight_share`, and state whether restricted proxy weight counts toward the 0.80 gate only for offline internal ranking. This prevents a future script from treating restricted proxy coverage as equivalent to validated evidence.

3. Fix the component status enum inconsistency.

   The decision defines component statuses as `enabled`, `restricted_proxy`, or `disabled`, but later assigns risk penalties `enabled_for_gate_reasons_only`. That fourth value will create ambiguity for implementation, validation, and downstream evidence packets.

   Required change: either formally extend the enum to include `enabled_for_gate_reasons_only`, or keep risk penalties outside `component_status_json` and represent them as gate/risk reason codes only. Do not leave an undeclared status value.

4. Prevent competition formulas from implying direct saturation or chain pressure before taxonomy validation.

   ADR-0005 says competition balance is `restricted_proxy`, while true direct saturation, chain pressure, and competitor quality are disabled. That is directionally right, but implementation needs a hard guard: Phase 0F competition may use food-business/food-POI density as cluster/context proxy only, not as direct competitor count, chain dominance, or saturation score.

   Required change: add reason-code expectations such as `direct_saturation_disabled_missing_taxonomy`, `chain_pressure_disabled_missing_taxonomy`, and `competition_proxy_not_exhaustive`, and require formula-stage tests to fail if those disabled sub-signals are emitted as scores.

## Recommended Changes

- For edge candidates with `0.50 <= candidate_clipped_area_ratio < 0.80`, require the formula stage to avoid clipped-cell area density artifacts or explicitly use catchment-normalized metrics. Low confidence alone may not prevent distorted ranking if densities are area-normalized against tiny clipped geometry.
- Add a gate reason for `source_use_unresolved` to `blocked_claims_json`, not only to confidence/risk flags, so report generation cannot accidentally phrase production-like claims.
- Add a row-level reason when OSM absence is used only as unknown/proxy, because missing OSM features must not become positive or negative real-world evidence.
- State that confidence ceilings are maximum labels, not additive penalties. This avoids accidental blending of confidence into suitability.
- Require the gate output to preserve the input `feature_layer_status=dry_run_not_scoring` lineage or equivalent provenance so later artifacts remain traceable to the restricted dry run.

## Residual Risks

- Even with gates, an offline top-5 may be directionally fragile because the current evidence stack is capped Yandex plus proxy OSM/access plus area-weighted mahalla context.
- The unresolved OSM/Yandex duplicate policy can still inflate apparent food activity if formula implementation combines the two sources too aggressively, even without merging records.
- Source-use status remains unresolved; Phase 0F can support internal/offline pilot work only.
- Low-confidence edge candidates may still look attractive in internal rankings unless formula QA inspects distribution outliers and map placement.
- Chain pressure and customer-pain opportunity remain unavailable, so the first scorecard cannot fully satisfy ADR-0002's intended quick-service competition model.

## Files Touched

- `docs/ai/data/yunusobod-scorecard-gates-design-critique.md`

## Assumptions

- ADR-0005 is a parent-drafted Phase 0F design draft, not yet an implementation contract.
- The Data QA report for the Yunusobod feature-layer dry run remains authoritative for source restrictions.
- Phase 0F output is internal/offline pilot work only; production and user-facing claims remain blocked.
- No source-use decision, duplicate/taxonomy policy, attendance acceptance, chain taxonomy, or review-pain acceptance has happened outside the files read for this task.

## Tests Run

- Read `AGENTS.md`: passed.
- Read `docs/ai/current-state.md`: passed.
- Read `docs/ai/INDEX.md`: passed.
- Read `docs/ai/domain-model.md`: passed.
- Read `docs/ai/decisions/ADR-0002-quick-service-pilot-scorecard.md`: passed.
- Read `docs/ai/decisions/ADR-0005-scorecard-gates-before-ranking.md`: passed.
- Read `docs/ai/data/yunusobod-feature-layer-dry-run-data-qa-report.md`: passed.
- Read `docs/ai/open-questions.md`: passed.
- Read `docs/ai/risks.md`: passed.
- No code tests run; this was a bounded markdown critique only.
- Did not commit, spawn/delegate, install dependencies, use network, change config, run migrations, edit generated outputs, or run destructive commands.
