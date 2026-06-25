# Yunusobod Structured Report Contract

Status: `rf_fixed_draft_for_recritique`

Owner role: bounded Report/Schema Owner

## Classification

This file is a revised internal design contract for the next BizMap reporting-layer artifact. It is not an accepted schema, not a validator, not a prompt, not a model/API design, not an LLM call, not report prose, and not public/user-facing output.

Allowed scope for this revision:

- define an internal structured-review artifact that can be built only from Data-QA-accepted evidence packets;
- define vendor-agnostic guardrails and validation requirements for a later implementation owner;
- keep all public rendering, report prose, recommendation labels, exact public scores, and user-facing claims blocked.

Forbidden scope for this revision:

- JSON Schema implementation;
- validator implementation;
- production prompt text;
- LLM/API/model/SDK/provider details;
- generated report prose;
- public top-5 recommendations;
- exact public score display;
- recommendation levels;
- production/source-use-safe claims.

## Input Source Policy

The current accepted input is exactly one evidence packet artifact with:

- `artifact_kind=evidence_packet_internal_dry_run`;
- `packet_scope=offline_pilot_internal_only`;
- `public_claims_allowed=false`;
- `exact_public_scores_allowed=false`;
- `report_generation_allowed=false`;
- `llm_must_not_rank=true`;
- `llm_must_not_create_new_facts=true`;
- `llm_must_preserve_caveats=true`;
- `packets.length=selected_zone_count=5`.

The structured-review stage may read only fields already present in that artifact:

- top-level packet artifact fields: `schema_version`, `artifact_kind`, `packet_scope`, `generated_at`, `wrapper_run_id`, `district_code`, `profile`, `selected_zone_count`, status flags, top-level guardrail booleans, `global_guardrails`, and `packets`;
- per-packet fields: `zone_id`, `h3_index`, `dedup_rank_internal`, `pre_dedup_rank_internal`, `anchor_lon`, `anchor_lat`, `confidence_ceiling`, `score_band_internal`, `component_evidence`, `source_proxy_snapshot`, `confidence_reason_codes`, `risk_reason_codes`, `blocked_claims`, `eligibility_reason_codes`, and `llm_instruction_guardrails`.

The current contract must not require absent packet fields, including:

- `city_name_ru`;
- `district_name_ru`;
- `profile_name_ru`;
- public/display zone labels;
- packet IDs beyond `zone_id` and `h3_index`;
- road, pedestrian, parking, crossing, or intersection sub-counts beyond the current `source_proxy_snapshot`.

Scope/display metadata policy:

- Current internal artifact must use ID-only scope fields copied from packets: `district_code` and `profile`.
- Russian display labels are blocked in the current artifact.
- If future public rendering needs city/district/profile labels, they must come from either:
  - a future evidence-packet extension accepted by Data QA; or
  - a separately approved constants artifact with version, source owner, allowed keys, and artifact hash.
- Such constants are not approved by this revision and must not be silently hard-coded in the report implementation.

## Artifact Boundary

The next artifact is an internal structured-review object, not a public report. It must be named and shaped so it cannot be mistaken for user-facing recommendations.

Required top-level shape:

```json
{
  "schema_version": "bizmap_internal_structured_review.v0.3",
  "artifact_kind": "structured_review_internal_dry_run",
  "status": "blocked_internal_draft|ready_for_internal_review|blocked_internal_error",
  "language_policy": "ru_phrase_ids_only_no_report_prose",
  "input_trace": {},
  "status_flags": {},
  "scope_ids": {},
  "selected_internal_zones": [],
  "comparative_issue_code_summary": {},
  "component_issue_code_summary": {},
  "required_caveat_concepts": [],
  "offline_validation_task_ids": [],
  "propagated_input_guardrails": {},
  "propagated_guardrails": {},
  "blocked_claims": {},
  "validation_contract": {}
}
```

Forbidden top-level sections in this stage:

- `zones`;
- `comparative_summary`;
- `component_summaries`;
- `display_*`;
- `*_ru`;
- `report_text`;
- `prose`;
- `recommendations`;
- `public_top5`;
- `recommendation_levels`.

Rationale: the current artifact may organize packet evidence for internal review, but it must not create renderer-ready text or public recommendation copy.

## Required Status Flags

The artifact must carry one exact `status_flags` object. Field names must align with upstream packet flags:

```json
{
  "evidence_packet_created": true,
  "structured_review_created": true,
  "report_created": false,
  "report_text_created": false,
  "llm_report_created": false,
  "user_facing_claims_created": false,
  "public_top5_selection_created": false,
  "top5_selection_created": false,
  "exact_public_score_created": false,
  "recommendation_levels_created": false
}
```

Rules:

- `structured_review_created=true` means only this internal structured-review JSON exists.
- `report_created=false` is mandatory because the upstream evidence packet has `report_generation_allowed=false`; this contract does not approve a report-generation transition.
- `report_text_created=false` is mandatory; no prose report exists.
- `llm_report_created=false` is mandatory for deterministic implementation, dry-run, blocked-error, and pre-LLM validation artifacts. A later LLM-producing stage must be separately approved before this flag may become true.
- All public/user-facing flags must remain false.
- The validator must reject aliases such as `report_prose_created`; only the exact flag names above are valid.
- The validator must reject `report_created=true` unless a later parent/Data-QA decision explicitly changes the contract. No such exception is approved here.

Failure artifact exception:

- If packet validation fails before an internal report can be assembled, `status=blocked_internal_error` and `report_created=false`.
- In that failure mode, `structured_review_created=false`.
- In that failure mode, the artifact may contain only `input_trace`, `status_flags`, `blocked_claims`, and `validation_contract.errors`.

## Required Field Mapping

### `input_trace`

Required fields and sources:

| Field | Source | Rule |
| --- | --- | --- |
| `input_schema_version` | `$.schema_version` | exact copy |
| `input_artifact_kind` | `$.artifact_kind` | must equal `evidence_packet_internal_dry_run` |
| `input_packet_scope` | `$.packet_scope` | must equal `offline_pilot_internal_only` |
| `input_wrapper_run_id` | `$.wrapper_run_id` | exact copy |
| `input_packet_count` | `$.selected_zone_count` and `$.packets.length` | both must equal 5 |
| `packet_order_preserved` | implementation audit | must be true |
| `llm_reranking_performed` | implementation audit | must be false |
| `new_zone_ids_created` | implementation audit | must be false |
| `removed_packet_zones` | implementation audit | must be empty |

### `scope_ids`

Required fields and sources:

| Field | Source | Rule |
| --- | --- | --- |
| `district_code` | `$.district_code` | exact copy |
| `profile` | `$.profile` | exact copy |
| `scope_display_metadata_source` | constant string | `not_available_in_current_packets` |
| `display_metadata_required_for_current_artifact` | constant boolean | false |

No city, district, profile, or zone display labels are required or allowed in the current artifact.

### `propagated_input_guardrails`

Required exact object and sources:

```json
{
  "public_claims_allowed": false,
  "exact_public_scores_allowed": false,
  "report_generation_allowed": false,
  "llm_must_not_rank": true,
  "llm_must_not_create_new_facts": true,
  "llm_must_preserve_caveats": true
}
```

| Field | Source | Rule |
| --- | --- | --- |
| `public_claims_allowed` | `$.public_claims_allowed` | exact copy; must be false |
| `exact_public_scores_allowed` | `$.exact_public_scores_allowed` | exact copy; must be false |
| `report_generation_allowed` | `$.report_generation_allowed` | exact copy; must be false |
| `llm_must_not_rank` | `$.llm_must_not_rank` | exact copy; must be true |
| `llm_must_not_create_new_facts` | `$.llm_must_not_create_new_facts` | exact copy; must be true |
| `llm_must_preserve_caveats` | `$.llm_must_preserve_caveats` | exact copy; must be true |

If any source field is missing, non-boolean, or has a value other than the required current value above, the future implementation must emit `status=blocked_internal_error`.

### `selected_internal_zones`

One object per input packet, preserving `dedup_rank_internal` order.

Required fields and sources:

| Field | Source | Rule |
| --- | --- | --- |
| `zone_id` | `$.packets[*].zone_id` | exact copy |
| `h3_index` | `$.packets[*].h3_index` | exact copy, internal only |
| `dedup_rank_internal` | `$.packets[*].dedup_rank_internal` | exact copy |
| `pre_dedup_rank_internal` | `$.packets[*].pre_dedup_rank_internal` | exact copy |
| `anchor_lon` | `$.packets[*].anchor_lon` | exact copy, audit only |
| `anchor_lat` | `$.packets[*].anchor_lat` | exact copy, audit only |
| `confidence_ceiling` | `$.packets[*].confidence_ceiling` | exact copy |
| `score_band_internal` | `$.packets[*].score_band_internal` | exact copy; must not be rendered as recommendation strength |
| `component_statuses` | `$.packets[*].component_evidence.*.status` | exact component/status map |
| `component_reason_codes` | `$.packets[*].component_evidence.*.reason_codes` | exact copy by component |
| `component_caveat_codes` | `$.packets[*].component_evidence.*.caveats` | exact copy by component |
| `source_proxy_snapshot` | `$.packets[*].source_proxy_snapshot` | exact copy |
| `confidence_reason_codes` | `$.packets[*].confidence_reason_codes` | exact copy |
| `risk_reason_codes` | `$.packets[*].risk_reason_codes` | exact copy |
| `blocked_claims` | `$.packets[*].blocked_claims` | exact copy |
| `eligibility_reason_codes` | `$.packets[*].eligibility_reason_codes` | exact copy |
| `llm_instruction_guardrails` | `$.packets[*].llm_instruction_guardrails` | exact copy |

Forbidden per-zone fields:

- `why_ranked_here_ru`;
- `main_strengths_ru`;
- `main_risks_ru`;
- `display_rank`;
- `display_label_ru`;
- `coarse_recommendation_label_ru`;
- `confidence_label_ru`;
- any exact score field copied from `internal_diagnostics`;
- any public/display claim string.

### `comparative_issue_code_summary`

This object is required and code-only. It summarizes code presence across selected zones without producing comparative prose, recommendation labels, or inferred claims.

Required structure:

```json
{
  "zone_count": 5,
  "zone_ids_in_dedup_order": [],
  "blocked_claim_codes": {},
  "risk_reason_codes": {},
  "confidence_reason_codes": {},
  "eligibility_reason_codes": {},
  "report_stage_block_codes": []
}
```

Allowed keys:

- exactly the keys shown above.
- No free-text labels, no descriptions, no `*_ru`, no scores, and no component status summaries.

Derivation rules:

- `zone_count` is `selected_internal_zones.length` and must equal 5.
- `zone_ids_in_dedup_order` is copied from `selected_internal_zones[*].zone_id` in `dedup_rank_internal` order.
- `blocked_claim_codes`, `risk_reason_codes`, `confidence_reason_codes`, and `eligibility_reason_codes` are maps from code string to a sorted unique array of `zone_id` values where that exact code appears at the same path in `selected_internal_zones[*]`.
- `report_stage_block_codes` is an exact copy of `blocked_claims.global_claims`.
- Empty-object semantics: an empty code map is valid only if every selected zone has an empty source array for that code family. For the current Yunusobod packets, empty `blocked_claim_codes` or `risk_reason_codes` must fail because packets are expected to have non-empty blocked and risk codes.

### `component_issue_code_summary`

This object is required and code-only. It preserves component issue families by component and must not collapse them into generic risk or blocked-claim buckets.

Required structure:

```json
{
  "components": {
    "demand_activity": {"statuses": {}, "reason_codes": {}, "caveat_codes": {}},
    "competition_balance": {"statuses": {}, "reason_codes": {}, "caveat_codes": {}},
    "access_convenience": {"statuses": {}, "reason_codes": {}, "caveat_codes": {}},
    "commercial_environment": {"statuses": {}, "reason_codes": {}, "caveat_codes": {}},
    "customer_pain_opportunity": {"statuses": {}, "reason_codes": {}, "caveat_codes": {}}
  }
}
```

Allowed component keys:

- `demand_activity`;
- `competition_balance`;
- `access_convenience`;
- `commercial_environment`;
- `customer_pain_opportunity`.

Derivation rules:

- `statuses[status_code]` is a sorted unique array of `zone_id` values where `selected_internal_zones[*].component_statuses[component]` equals that status.
- `reason_codes[code]` is a sorted unique array of `zone_id` values where that exact code appears in `selected_internal_zones[*].component_reason_codes[component]`.
- `caveat_codes[code]` is a sorted unique array of `zone_id` values where that exact code appears in `selected_internal_zones[*].component_caveat_codes[component]`.
- Empty-object semantics: an empty `reason_codes` or `caveat_codes` map is valid only when all selected zones have empty source arrays for that component and path. Current packets are expected to preserve non-empty caveat arrays for every component.

### `validation_contract`

This object is required and describes the later validator contract in data, not executable schema.

Required structure:

```json
{
  "validator_contract_version": "structured_review_validator_contract.v0.3",
  "required_gate_ids": [],
  "forbidden_top_level_fields": [],
  "forbidden_recursive_field_patterns": [],
  "allowed_free_text_paths": [],
  "required_exact_false_flags": [],
  "required_exact_true_flags": [],
  "confidence_order": ["very_low", "low", "medium", "high"],
  "errors": []
}
```

Derivation and semantics:

- `required_gate_ids` must include the gate family IDs from `Validation Gates For Later Implementation`.
- `forbidden_top_level_fields` must copy the forbidden top-level section names from `Artifact Boundary`.
- `forbidden_recursive_field_patterns` must copy the exact-score leakage denylist and display/prose field patterns.
- `allowed_free_text_paths` must equal `["$.propagated_guardrails.global_guardrails"]` for the current contract.
- `required_exact_false_flags` must include `report_created`, `report_text_created`, `llm_report_created`, `user_facing_claims_created`, `public_top5_selection_created`, `top5_selection_created`, `exact_public_score_created`, and `recommendation_levels_created`.
- `required_exact_true_flags` must include `evidence_packet_created` and `structured_review_created` for successful internal-review artifacts.
- `errors` is empty for `ready_for_internal_review` and non-empty for `blocked_internal_error`.

## Lossless Guardrail Propagation

The artifact must preserve packet restrictions without narrowing them.

Required propagation:

- `propagated_guardrails.global_guardrails` must be a deep copy of `$.global_guardrails`.
- This is the only current path where packet-originated free-text strings are allowed. These strings must be immutable copied audit evidence from `$.global_guardrails`, not generated, summarized, translated, rewritten, or renderer-ready text.
- `validation_contract.allowed_free_text_paths` must list only `$.propagated_guardrails.global_guardrails` for the current artifact.
- Any other string field that is not an ID, enum, code, boolean name, artifact kind, version, timestamp, or copied packet identifier is forbidden.
- Each `selected_internal_zones[*]` must carry exact copies of packet:
  - `blocked_claims`;
  - `risk_reason_codes`;
  - `confidence_reason_codes`;
  - `eligibility_reason_codes`;
  - component caveat codes;
  - `llm_instruction_guardrails`.
- `blocked_claims.packet_claims_by_zone[zone_id]` must equal each packet's `blocked_claims`.
- `blocked_claims.global_claims` must include global report-stage blocks without replacing packet blocks.

Required current report-stage blocked claims:

- `report_text_not_created`;
- `public_top5_recommendations_blocked`;
- `exact_public_score_blocked`;
- `recommendation_levels_blocked_until_mapping_defined`;
- `production_claims_blocked`;
- `source_use_safe_claims_blocked`;
- `revenue_profit_customer_count_prediction_blocked`;
- `confidence_upgrade_blocked`;
- `new_facts_blocked`;
- `access_walkability_parking_claims_blocked`;
- `review_pain_claims_blocked`;
- `public_renderer_blocked`;
- `display_metadata_not_available_in_current_packets`.

The validator must fail if any packet code disappears from the internal structured artifact.

### Code-family propagation matrix

Validators must preserve code families at their original paths. A code appearing somewhere in the output is not enough.

| Code family | Input path | Required output path | Transform | Empty semantics |
| --- | --- | --- | --- | --- |
| Packet blocked claims | `$.packets[*].blocked_claims` | `$.selected_internal_zones[*].blocked_claims` and `$.blocked_claims.packet_claims_by_zone[zone_id]` | exact copy by zone | Current packets must be non-empty; empty source arrays require `blocked_internal_error` unless a later packet QA changes this invariant. |
| Packet risk reasons | `$.packets[*].risk_reason_codes` | `$.selected_internal_zones[*].risk_reason_codes` | exact copy by zone | Current packets must be non-empty; do not move to `blocked_claims`. |
| Packet confidence reasons | `$.packets[*].confidence_reason_codes` | `$.selected_internal_zones[*].confidence_reason_codes` | exact copy by zone | Empty arrays may be preserved only if present upstream; do not infer confidence wording. |
| Packet eligibility reasons | `$.packets[*].eligibility_reason_codes` | `$.selected_internal_zones[*].eligibility_reason_codes` | exact copy by zone | Empty arrays may be preserved only if present upstream; do not convert to recommendation labels. |
| Component statuses | `$.packets[*].component_evidence[component].status` | `$.selected_internal_zones[*].component_statuses[component]` and `$.component_issue_code_summary.components[component].statuses` | exact status copy plus code-only index | Missing component status blocks the artifact. |
| Component reason codes | `$.packets[*].component_evidence[component].reason_codes` | `$.selected_internal_zones[*].component_reason_codes[component]` and `$.component_issue_code_summary.components[component].reason_codes` | exact copy by component and zone | Do not merge with risk reasons or blocked claims. |
| Component caveat codes | `$.packets[*].component_evidence[component].caveats` | `$.selected_internal_zones[*].component_caveat_codes[component]` and `$.component_issue_code_summary.components[component].caveat_codes` | exact copy by component and zone | Current packets are expected to carry caveats for every component. |
| Packet LLM instruction guardrails | `$.packets[*].llm_instruction_guardrails` | `$.selected_internal_zones[*].llm_instruction_guardrails` | exact copy by zone | Missing or weakened true guardrails block the artifact. |
| Top-level packet guardrail booleans | root packet guardrail fields | `$.propagated_input_guardrails` | exact copy with required current values | Missing or changed booleans block the artifact. |
| Global guardrails | `$.global_guardrails` | `$.propagated_guardrails.global_guardrails` | immutable deep copy audit path | Free-text allowed only at this copied path. |
| Report-stage blocks | contract constants | `$.blocked_claims.global_claims` and `$.comparative_issue_code_summary.report_stage_block_codes` | add as additional blocks | Must not replace, remove, or rename packet blocked claims. |

## Required Caveat Concepts

Do not require long exact Russian sentences. The current artifact must carry required caveat concept IDs and optional future phrase IDs. Russian wording belongs to a later renderer/prompt layer.

Required caveat concept IDs:

- `CAVEAT_LIMITED_PROXY_EVIDENCE`;
- `CAVEAT_SOURCE_USE_UNRESOLVED`;
- `CAVEAT_DEMAND_COMPETITION_NOT_EXHAUSTIVE`;
- `CAVEAT_ACCESS_FIELD_VERIFICATION_REQUIRED`;
- `CAVEAT_CUSTOMER_PAIN_DISABLED`;
- `CAVEAT_NO_SUCCESS_REVENUE_PROFIT_PREDICTION`;
- `CAVEAT_CONFIDENCE_NOT_SUITABILITY`;
- `CAVEAT_OFFLINE_VALIDATION_BEFORE_COMMITMENT`;
- `CAVEAT_OSM_ABSENCE_NOT_REAL_WORLD_ABSENCE`;
- `CAVEAT_OSM_YANDEX_DUPLICATE_POLICY_UNRESOLVED`.

Future Russian phrase handling:

- A later renderer may map concept IDs to approved Russian phrase IDs.
- Exact sentence matching is forbidden as the primary validation method.
- Any future Russian text validation must check UTF-8 roundtrip and reject mojibake markers such as `Р`, `СЃ`, `СЌ`, `С‚`, `С‡`, and replacement character `�`.
- Future rendered strings must be validated separately from this internal artifact.

## Component Claim Rules

Current expected component statuses:

| Component | Required status | Allowed current interpretation |
| --- | --- | --- |
| `demand_activity` | `restricted_proxy` | proxy context only |
| `competition_balance` | `restricted_proxy` | proxy context only |
| `access_convenience` | `restricted_proxy` | proxy context only |
| `commercial_environment` | `restricted_proxy` | proxy context only |
| `customer_pain_opportunity` | `disabled` | disabled/null only |

Competition rule:

- Positive competition claims are forbidden while direct saturation, chain pressure, and competitor quality are disabled.
- The artifact must not include phrase IDs, claim categories, or text implying:
  - manageable competition;
  - low saturation;
  - weak chain pressure;
  - low competitor quality;
  - competitor weakness;
  - validated competition advantage.
- Allowed current competition output is limited to preserving codes such as `competition_proxy_not_exhaustive`, `direct_saturation_disabled_missing_taxonomy`, `chain_taxonomy_disabled`, and field-verification caveat concepts.

Access/convenience rule:

- Positive access/convenience claims are forbidden until Q-0044 is resolved or packets are extended with accepted sub-counts plus caveats.
- The artifact must not include phrase IDs, claim categories, or text implying:
  - validated access convenience;
  - good parking;
  - walkability strength;
  - convenient crossings;
  - strong visibility/frontage;
  - short travel time;
  - easy approach.
- Allowed current access output is limited to preserving proxy/caveat codes such as `osm_access_fields_are_proxy_only`, `walkability_parking_travel_time_claims_blocked`, and `field_verification_required`.

Customer-pain rule:

- `customer_pain_opportunity.status` must remain `disabled`.
- `customer_pain_opportunity.component_score_0_100` must not be copied into the report artifact.
- No positive review-pain, freshness, sentiment, or dissatisfaction opportunity claim is allowed.

## Exact-Score Leakage Rules

The internal structured report must not copy `internal_diagnostics` from packets.

Recursive denylist for field names anywhere in the report artifact:

- `internal_formula_score_after_risk_0_100`;
- `component_scores_0_100`;
- `component_contributions`;
- `max_possible_score_current_components_0_100`;
- `row_risk_penalty_points`;
- any key matching `*_component_score_0_100`;
- any key matching `*_weighted_contribution`;
- any key matching `*weight_share*`;
- any key matching `*public_score*` except the boolean flag `exact_public_score_created=false`.

Allowed score-related paths:

- `$.selected_internal_zones[*].score_band_internal`;
- `$.status_flags.exact_public_score_created=false`;
- `$.blocked_claims.*` values that include `exact_public_score_blocked`.

Text/string leakage rule:

- Any free text field is forbidden in the current artifact except immutable copied packet-originated strings under `$.propagated_guardrails.global_guardrails`.
- The validator must reject free text at any other path, including generated summaries, paraphrased caveats, display labels, claim text, report prose, or translated guardrails.
- The validator must reject `$.propagated_guardrails.global_guardrails` if it is not byte-for-byte equivalent after JSON parse/serialization to the input `$.global_guardrails` object.
- Future text validators must reject score-like wording that combines numeric values with score/rank/recommendation terms, including decimal score values, exact component scores, weighted contributions, or exact weight shares.

## Confidence Aggregation

Required confidence ordering:

`very_low < low < medium < high`

Report-level confidence must be deterministic:

- `overall_confidence_ceiling = min(selected_internal_zones[*].confidence_ceiling)` using the ordering above.
- The report layer may choose a lower confidence, but never a higher one.
- If any packet has an unknown or invalid confidence label, the artifact must be `blocked_internal_error`.
- `confidence_upgraded` must be false in validation audit.
- Confidence must remain separate from suitability/rank and must not be blended into score, label, or recommendation level.

## Validation Gates For Later Implementation

A later implementation must block output unless all gates pass.

### Required-field gates

- Required top-level fields are present exactly as listed in `Artifact Boundary`.
- `selected_internal_zones.length` equals input `packets.length`.
- Each selected zone maps to exactly one packet by `zone_id` and `h3_index`.
- Packet order by `dedup_rank_internal` is preserved.
- No new, merged, split, or removed zones exist.
- `scope_ids` uses only packet-provided IDs unless a future approved constants artifact is explicitly accepted.

### Forbidden-path gates

Reject if any forbidden top-level or per-zone field appears, including:

- `zones`;
- `display_*`;
- `*_ru`;
- `report_text`;
- `prose`;
- `recommendations`;
- `public_top5`;
- `recommendation_levels`;
- any exact-score denylist path.

### Required-code propagation gates

Reject if any code family is missing, changed, moved to a different family, or only present in an aggregate summary. The future validator must enforce the `Code-family propagation matrix` above.

Minimum path checks:

- packet `blocked_claims` stay at `selected_internal_zones[*].blocked_claims` and `blocked_claims.packet_claims_by_zone[zone_id]`;
- packet `risk_reason_codes` stay at `selected_internal_zones[*].risk_reason_codes`;
- packet `confidence_reason_codes` stay at `selected_internal_zones[*].confidence_reason_codes`;
- packet `eligibility_reason_codes` stay at `selected_internal_zones[*].eligibility_reason_codes`;
- component caveat codes stay under `selected_internal_zones[*].component_caveat_codes[component]`;
- top-level packet guardrail booleans stay under `propagated_input_guardrails`;
- top-level `global_guardrails` stays under `propagated_guardrails.global_guardrails`;
- report-stage blocks are added only under `blocked_claims.global_claims` and `comparative_issue_code_summary.report_stage_block_codes`.

Reject if required current codes/concepts are absent when present in packets or global guardrails:

- `source_use_unresolved`;
- `source_use_unresolved_blocks_claims`;
- `source_use_unresolved_blocks_claims_only`;
- `capped_yandex_restricted_proxy`;
- `osm_proxy_only`;
- `competition_proxy_not_exhaustive`;
- `direct_saturation_disabled_missing_taxonomy`;
- `chain_taxonomy_disabled`;
- `attendance_disabled_missing_accepted_source`;
- `review_pain_disabled_capped_reviews_parser_join_only`;
- `osm_yandex_duplicate_policy_unresolved`;
- `osm_yandex_duplicate_policy_unresolved_blocks_merge`;
- `competitor_saturation_claims_blocked`;
- `chain_pressure_claims_blocked`;
- `attendance_activity_claims_blocked`;
- `access_walkability_parking_claims_blocked`;
- `review_pain_claims_blocked`;
- `exact_public_score_blocked`;
- `production_claims_blocked`.

### Forbidden claim category gates

Reject any claim category, phrase ID, or future text that implies:

- revenue, profit, customer count, footfall, rent affordability, or probability of success prediction;
- production readiness, legal/source-use clearance, or public-publishing safety;
- exhaustive measured market demand or exhaustive competition coverage;
- direct saturation, chain pressure, competitor quality, attendance/activity, review pain, review freshness, or sentiment evidence;
- positive access, parking, walkability, visibility/frontage, crossing, travel-time, or approach convenience;
- OSM absence as real-world absence;
- public top-5 recommendation framing;
- recommendation levels or public score bands;
- "best", "guaranteed", "safe to open", or equivalent success language.

### Status and confidence gates

- Exact `status_flags` names and booleans must match this contract.
- `structured_review_created` must be true only for successful internal-review artifacts.
- `report_created`, `report_text_created`, `llm_report_created`, `user_facing_claims_created`, `public_top5_selection_created`, `top5_selection_created`, `exact_public_score_created`, and `recommendation_levels_created` must be false.
- `propagated_input_guardrails.report_generation_allowed` must be false and must not be interpreted as permission to create report text or a public report artifact.
- `overall_confidence_ceiling` must be no higher than the lowest packet confidence ceiling.
- `score_band_internal` must not be converted into a recommendation level or public display score.

### Encoding and path hygiene gates

- No real local paths may appear in any output string.
- If future Russian text is introduced by a separately approved renderer, it must pass UTF-8 roundtrip and mojibake checks.
- The current internal artifact must not contain Russian prose, long user-facing sentences, or renderer-ready copy.

## Offline Validation Task IDs

The current artifact may include task IDs only, not prose checklist items:

- `OFFLINE_VISIT_ZONE_ON_FOOT`;
- `OFFLINE_CHECK_REAL_PEDESTRIAN_FLOW`;
- `OFFLINE_CHECK_COMPETITOR_MIX_AND_CHAINS`;
- `OFFLINE_CHECK_ACCESS_PARKING_CROSSINGS_VISIBILITY`;
- `OFFLINE_CHECK_RENT_VACANCY_AND_FRONTAGE`;
- `OFFLINE_CHECK_DELIVERY_TAKEAWAY_CONDITIONS`;
- `OFFLINE_VERIFY_PEAK_HOURS`;
- `OFFLINE_CONFIRM_SOURCE_AND_LEGAL_USE_BEFORE_PUBLICATION`.

These task IDs must not imply that the current artifact has already validated those items.

## Minimal Internal Skeleton

This skeleton is illustrative only and is not report prose.

```json
{
  "schema_version": "bizmap_internal_structured_review.v0.3",
  "artifact_kind": "structured_review_internal_dry_run",
  "status": "ready_for_internal_review",
  "language_policy": "ru_phrase_ids_only_no_report_prose",
  "input_trace": {
    "input_artifact_kind": "evidence_packet_internal_dry_run",
    "input_packet_scope": "offline_pilot_internal_only",
    "input_packet_count": 5,
    "packet_order_preserved": true,
    "llm_reranking_performed": false,
    "new_zone_ids_created": false,
    "removed_packet_zones": []
  },
  "status_flags": {
    "evidence_packet_created": true,
    "structured_review_created": true,
    "report_created": false,
    "report_text_created": false,
    "llm_report_created": false,
    "user_facing_claims_created": false,
    "public_top5_selection_created": false,
    "top5_selection_created": false,
    "exact_public_score_created": false,
    "recommendation_levels_created": false
  },
  "scope_ids": {
    "district_code": "1726266",
    "profile": "quick_service_eatery_phase0",
    "scope_display_metadata_source": "not_available_in_current_packets",
    "display_metadata_required_for_current_artifact": false
  },
  "propagated_input_guardrails": {
    "public_claims_allowed": false,
    "exact_public_scores_allowed": false,
    "report_generation_allowed": false,
    "llm_must_not_rank": true,
    "llm_must_not_create_new_facts": true,
    "llm_must_preserve_caveats": true
  },
  "selected_internal_zones": [
    {
      "zone_id": "<packet-zone-id>",
      "h3_index": "<packet-h3-index>",
      "dedup_rank_internal": 1,
      "pre_dedup_rank_internal": 1,
      "confidence_ceiling": "medium",
      "score_band_internal": "<packet-score-band>",
      "component_statuses": {
        "competition_balance": "restricted_proxy",
        "access_convenience": "restricted_proxy",
        "customer_pain_opportunity": "disabled"
      },
      "risk_reason_codes": ["<exact-packet-risk-codes>"],
      "blocked_claims": ["<exact-packet-blocked-claims>"],
      "confidence_reason_codes": ["<exact-packet-confidence-codes>"],
      "eligibility_reason_codes": ["<exact-packet-eligibility-codes>"]
    }
  ],
  "comparative_issue_code_summary": {
    "zone_count": 5,
    "zone_ids_in_dedup_order": ["<packet-zone-id>"],
    "blocked_claim_codes": {"<exact-packet-blocked-claim>": ["<packet-zone-id>"]},
    "risk_reason_codes": {"<exact-packet-risk-code>": ["<packet-zone-id>"]},
    "confidence_reason_codes": {"<exact-packet-confidence-code>": ["<packet-zone-id>"]},
    "eligibility_reason_codes": {"<exact-packet-eligibility-code>": ["<packet-zone-id>"]},
    "report_stage_block_codes": ["report_text_not_created", "public_renderer_blocked"]
  },
  "component_issue_code_summary": {
    "components": {
      "demand_activity": {"statuses": {"restricted_proxy": ["<packet-zone-id>"]}, "reason_codes": {}, "caveat_codes": {}},
      "competition_balance": {"statuses": {"restricted_proxy": ["<packet-zone-id>"]}, "reason_codes": {"<exact-component-reason-code>": ["<packet-zone-id>"]}, "caveat_codes": {"<exact-component-caveat-code>": ["<packet-zone-id>"]}},
      "access_convenience": {"statuses": {"restricted_proxy": ["<packet-zone-id>"]}, "reason_codes": {}, "caveat_codes": {}},
      "commercial_environment": {"statuses": {"restricted_proxy": ["<packet-zone-id>"]}, "reason_codes": {}, "caveat_codes": {}},
      "customer_pain_opportunity": {"statuses": {"disabled": ["<packet-zone-id>"]}, "reason_codes": {}, "caveat_codes": {}}
    }
  },
  "required_caveat_concepts": [
    "CAVEAT_LIMITED_PROXY_EVIDENCE",
    "CAVEAT_SOURCE_USE_UNRESOLVED",
    "CAVEAT_OFFLINE_VALIDATION_BEFORE_COMMITMENT"
  ],
  "offline_validation_task_ids": ["OFFLINE_VISIT_ZONE_ON_FOOT"],
  "blocked_claims": {
    "global_claims": ["report_text_not_created", "public_renderer_blocked"],
    "packet_claims_by_zone": {
      "<packet-zone-id>": ["<exact-packet-blocked-claims>"]
    }
  },
  "validation_contract": {
    "validator_contract_version": "structured_review_validator_contract.v0.3",
    "allowed_free_text_paths": ["$.propagated_guardrails.global_guardrails"],
    "required_exact_false_flags": [
      "report_created",
      "report_text_created",
      "llm_report_created",
      "user_facing_claims_created",
      "public_top5_selection_created",
      "top5_selection_created",
      "exact_public_score_created",
      "recommendation_levels_created"
    ],
    "required_exact_true_flags": ["evidence_packet_created", "structured_review_created"],
    "confidence_order": ["very_low", "low", "medium", "high"],
    "errors": []
  }
}
```

## Failure Behavior

If required packet fields are missing, malformed, contradictory, or fail guardrail validation, the future implementation must emit a blocked internal error instead of a partial review-like artifact.

Required failure behavior:

- `status=blocked_internal_error`;
- `structured_review_created=false`;
- `report_created=false`;
- `report_text_created=false`;
- `llm_report_created=false`;
- `user_facing_claims_created=false`;
- `public_top5_selection_created=false`;
- `top5_selection_created=false`;
- `exact_public_score_created=false`;
- `recommendation_levels_created=false`;
- no `selected_internal_zones` unless every selected packet can be traced safely;
- no public/display/prose fields;
- preserve validation issue codes and input trace when safe;
- require parent/Data QA review before rerun.

Partial user-facing reports are forbidden because they can silently omit caveats or make proxy evidence look validated.

## Unresolved Questions And Risks

- Q-0043 remains open until this revised contract is re-critiqued and accepted.
- Q-0044 remains open: current packets do not carry road, pedestrian, parking, crossing, or intersection sub-counts, so positive access/convenience claims remain blocked.
- Q-0045 remains open: recommendation labels are not defined and must not be inferred from score bands.
- Russian UX wording is intentionally deferred; this contract only defines caveat concepts and future phrase-ID strategy.
- Source-use status remains unresolved and blocks production/public/source-use-safe claims.
- OSM/Yandex duplicate and taxonomy policy remains unresolved and must remain visible through propagated codes.
- Current selected packets are internal/offline and medium confidence at most; downstream output must not sound production-ready or high-confidence.
- A future implementation owner still needs a schema and validator after this contract passes re-critique.

## Handoff Verdict

Verdict: `rf_fixed_draft_for_recritique`

Recommended next step: rerun bounded critique/review on this revised contract before any JSON Schema, validator, prompt, LLM call, report prose, public rendering, recommendation labels, or report-stage QA implementation.
