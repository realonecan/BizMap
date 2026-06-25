# Yunusobod Structured Report JSON Contract And LLM Guardrails

Status: `draft_contract_for_parent_review`

Owner role: Report/Schema Owner

## Classification

This file is an internal design contract for the next BizMap reporting artifact. It is not an accepted implementation, not a JSON Schema file, not a prompt execution result, not a production prompt, and not a generated report.

The next artifact boundary is limited to:

- structured report JSON contract after Data-QA-accepted evidence packets;
- vendor-agnostic LLM prompt guardrails for a future implementation.

Out of scope for this file:

- report prose generation;
- LLM/API calls;
- model, SDK, or provider selection;
- implementation code;
- public top-5 recommendation release;
- exact public score display;
- production/source-use-safe claims.

## Input Boundary

Allowed input is the Data-QA-accepted internal/offline evidence packet artifact with scope `offline_pilot_internal_only`.

The report stage may read only packet fields and upstream audit fields already present in those packets. It may not use raw source files, formula tables, ranking tables, chat history, local knowledge, web search, or inferred facts as additional evidence.

Evidence packet facts may be transformed only by:

- summarizing packet-provided reasons, caveats, and component evidence;
- rephrasing packet facts in Russian;
- comparing packet-provided zones in their existing deterministic order;
- converting internal reason codes into approved Russian caveat wording;
- grouping repeated caveats without dropping their meaning;
- copying trace/audit identifiers needed for validation.

## Blocked Uses Preserved

The report contract must preserve these blocked uses until a later implementation and Data QA explicitly lift them:

- no report prose generation yet;
- no public top-5 recommendations;
- no exact public suitability scores or display scores;
- no recommendation levels unless a later accepted mapping defines safe coarse labels;
- no production-ready, source-use-safe, license-safe, or validated-market-evidence claims;
- no revenue, profit, customer-count, footfall, rent, business-success, or probability-of-success prediction;
- no confidence upgrade beyond packet `confidence_ceiling`;
- no new facts outside evidence packets;
- no conversion of proxy/capped evidence into validated measured evidence;
- no claims that OSM absence means real-world absence;
- no direct saturation, chain pressure, competitor quality, attendance/activity, review pain, freshness, sentiment, parking, walkability, frontage, rent, vacancy, or travel-time claims when those signals are disabled or proxy-only.

## Proposed Structured Report JSON Shape

The future report artifact should be JSON first. All user-readable strings must be Russian-first. Field names may remain stable snake_case for implementation, but values intended for display must be Russian.

Required top-level sections:

```json
{
  "schema_version": "bizmap_structured_report.v0.1",
  "artifact_kind": "structured_report_contract_dry_run",
  "status": "blocked_internal_draft|ready_for_internal_review|blocked_internal_error",
  "language": "ru",
  "metadata": {},
  "scope": {},
  "zones": [],
  "comparative_summary": {},
  "component_summaries": {},
  "caveats": [],
  "confidence_explanation": {},
  "offline_validation_checklist": [],
  "blocked_claims": [],
  "audit_trace": {},
  "validation": {}
}
```

### `metadata`

Required fields:

- `report_contract_version`: contract/schema version string.
- `created_at`: generation timestamp from the report implementation, if generated later.
- `input_artifact_kind`: must equal the accepted evidence packet artifact kind.
- `input_packet_scope`: must equal `offline_pilot_internal_only`.
- `district_name_ru`: Russian display name from packet or approved scope metadata.
- `district_code`: district code from packet metadata.
- `profile_id`: quick-service pilot profile identifier.
- `profile_name_ru`: Russian display name for the profile.
- `report_stage`: `structured_json_internal_only`.
- `public_claims_allowed`: must be `false` for this contract stage.

### `scope`

Required fields:

- `city_name_ru`: `Ташкент` for the current pilot if present in accepted scope metadata.
- `district_name_ru`: Yunusobod Russian display label.
- `analysis_unit_ru`: Russian description of micro-zone/H3-grid candidate without exposing unnecessary H3 mechanics to normal users.
- `catchment_description_ru`: neutral 500m catchment wording, explicitly framed as pilot/proxy.
- `ranking_basis_ru`: states that ordering comes from deterministic scorecard/ranking packets, not the LLM.
- `source_limitations_ru`: short Russian list of capped/proxy/source-use limitations.
- `not_a_success_prediction_ru`: required disclaimer that BizMap is decision support, not a success/revenue guarantee.

### `zones`

One object per packet, preserving packet order. The zone object exposes rank/label/confidence/reasons without exact internal score.

Required per-zone fields:

- `zone_ref`: packet `zone_id`.
- `h3_ref`: packet `h3_index`, internal/audit only; renderer may hide it.
- `display_rank`: integer copied from packet deterministic rank/order.
- `display_label_ru`: neutral Russian placeholder such as `Зона 1`; may include accepted mahalla/context label only if packet provides it.
- `coarse_recommendation_label_ru`: nullable. Must remain `null` until a later accepted label mapping exists. It must not be invented by the LLM.
- `confidence_label`: copied from packet `confidence_ceiling`; must not be higher than packet confidence.
- `confidence_label_ru`: Russian rendering of the same or lower confidence.
- `score_band_label_internal`: optional internal score-band label copied from packet if present; must not expose exact score or imply calibrated public score.
- `why_ranked_here_ru`: Russian bullet strings grounded in packet component evidence and reason codes.
- `main_strengths_ru`: Russian list, only from packet-positive/restricted-proxy evidence.
- `main_risks_ru`: Russian list from packet risk and caveat codes.
- `missing_or_disabled_signals_ru`: Russian list for disabled or missing signals.
- `component_badges`: component-level status summary; no exact component scores in public/display fields.
- `offline_checks_ru`: zone-specific field checks derived from packet guardrails.
- `trace`: packet lineage and validation references.

Excluded from per-zone public/display fields:

- `internal_formula_score_after_risk_0_100`;
- exact component scores;
- exact weighted contributions;
- exact rank-countable weight shares;
- raw competitor/customer/revenue claims not present and approved in packets.

### `comparative_summary`

Required fields:

- `summary_ru`: short Russian comparison of the provided zones, not a general market essay.
- `relative_positioning_ru`: compares packet-provided strengths/risks between zones in existing rank order.
- `tradeoffs_ru`: explicit tradeoffs such as proxy demand vs. source uncertainty, access proxy vs. field verification.
- `no_reranking_statement_ru`: states that the report explains deterministic order and does not re-rank zones.

### `component_summaries`

Required component keys:

- `demand_activity`
- `competition_balance`
- `access_convenience`
- `commercial_environment`
- `customer_pain_opportunity`
- `confidence`

Each component summary must include:

- `status`: `enabled`, `restricted_proxy`, or `disabled`, copied/derived from packets.
- `summary_ru`: Russian summary of available packet evidence.
- `allowed_claim_level`: `proxy_context_only`, `disabled`, or later accepted value.
- `caveats_ru`: Russian caveats that preserve source restrictions.
- `missing_or_disabled_inputs`: packet-derived disabled inputs.

Current expected statuses:

- demand/activity: `restricted_proxy`;
- competition balance: `restricted_proxy`;
- access/convenience: `restricted_proxy`;
- commercial environment: `restricted_proxy`;
- customer pain opportunity: `disabled`;
- confidence: `enabled`.

### `caveats`

Required caveats must include Russian wording equivalent to:

- Signals are preliminary and based on capped/proxy Phase 0 evidence.
- Source-use status is unresolved; this is not production/source-use-safe output.
- Demand/activity and competition are proxy signals, not exhaustive measured market demand.
- Access, walkability, parking, frontage, rent, vacancy, and travel time require field validation.
- Customer pain opportunity is disabled until accepted review-pain evidence exists.
- Offline validation is required before renting, buying, signing, financing, or opening.

### `confidence_explanation`

Required fields:

- `overall_confidence_label`: maximum of the packet confidence ceilings only if all packets support it; otherwise the lower conservative label.
- `overall_confidence_label_ru`.
- `why_not_high_confidence_ru`: must explain capped Yandex, OSM proxy-only fields, source-use unresolved, disabled review/attendance/chain signals, and unresolved duplicate/taxonomy policy where present.
- `per_zone_confidence`: list keyed by `zone_ref`, copied from packet ceilings and reasons.
- `confidence_not_suitability_ru`: required statement that confidence is separate from suitability/rank.

### `offline_validation_checklist`

Required checklist categories:

- `visit_zone_on_foot_ru`
- `check_real_pedestrian_flow_ru`
- `check_competitor_mix_and_chains_ru`
- `check_access_parking_crossings_visibility_ru`
- `check_rent_vacancy_and_frontage_ru`
- `check_delivery_takeaway_conditions_ru`
- `verify_peak_hours_ru`
- `confirm_source_and_legal_use_before_publication_ru`

Each item must be actionable and must not imply that the current artifact already validated the item.

### `blocked_claims`

Must preserve packet/global blocked claims and add report-stage blocked claims:

- `report_prose_not_generated`
- `public_top5_recommendations_blocked`
- `exact_public_score_blocked`
- `recommendation_levels_blocked_until_mapping_defined`
- `production_claims_blocked`
- `source_use_safe_claims_blocked`
- `revenue_profit_customer_count_prediction_blocked`
- `confidence_upgrade_blocked`
- `new_facts_blocked`
- `access_walkability_parking_claims_blocked`
- `review_pain_claims_blocked`

### `audit_trace`

Required fields:

- `input_schema_version`
- `input_artifact_kind`
- `input_packet_scope`
- `input_packet_count`
- `input_packet_ids`
- `zone_ids`
- `h3_indexes`
- `packet_order_preserved`: boolean.
- `llm_reranking_performed`: must be `false`.
- `new_zone_ids_created`: must be `false`.
- `exact_score_public_fields_present`: must be `false`.
- `confidence_upgraded`: must be `false`.
- `source_use_safe_wording_present`: must be `false`.
- `guardrail_validation_passed`: boolean.
- `validation_issue_codes`: list.

## Minimal Illustrative Skeleton

This skeleton uses placeholders only and must not be treated as selected-zone prose.

```json
{
  "schema_version": "bizmap_structured_report.v0.1",
  "artifact_kind": "structured_report_contract_dry_run",
  "status": "blocked_internal_draft",
  "language": "ru",
  "metadata": {
    "report_contract_version": "v0.1",
    "input_packet_scope": "offline_pilot_internal_only",
    "report_stage": "structured_json_internal_only",
    "public_claims_allowed": false
  },
  "scope": {
    "ranking_basis_ru": "Порядок зон взят из детерминированного скоринга; текстовый этап его не меняет.",
    "not_a_success_prediction_ru": "Это вспомогательный анализ для отбора зон, а не прогноз выручки или гарантия успеха."
  },
  "zones": [
    {
      "zone_ref": "<packet-zone-id>",
      "h3_ref": "<packet-h3-index>",
      "display_rank": 1,
      "display_label_ru": "Зона 1",
      "coarse_recommendation_label_ru": null,
      "confidence_label": "<packet-confidence-ceiling>",
      "confidence_label_ru": "<russian-confidence-label>",
      "why_ranked_here_ru": ["<packet-grounded-reason>"],
      "main_strengths_ru": ["<packet-grounded-strength>"],
      "main_risks_ru": ["<packet-grounded-risk>"],
      "missing_or_disabled_signals_ru": ["<packet-grounded-disabled-signal>"],
      "component_badges": {
        "demand_activity": {"status": "restricted_proxy"},
        "customer_pain_opportunity": {"status": "disabled"}
      },
      "offline_checks_ru": ["<packet-derived-field-check>"],
      "trace": {"packet_order_preserved": true}
    }
  ],
  "blocked_claims": ["exact_public_score_blocked", "new_facts_blocked"],
  "audit_trace": {
    "llm_reranking_performed": false,
    "new_zone_ids_created": false,
    "exact_score_public_fields_present": false,
    "confidence_upgraded": false
  }
}
```

## Prompt Guardrails For Future Implementation

These are rules and constraints, not a final production prompt.

### Allowed Transformations

- Write all display text in Russian.
- Explain deterministic packet order without changing it.
- Summarize each zone using only packet-provided component evidence, reason codes, risk codes, confidence codes, blocked claims, and guardrails.
- Translate internal reason codes into approved neutral Russian wording.
- Collapse repeated caveats if the same meaning remains visible.
- Produce concise comparative summaries across packet zones.
- Produce offline validation checklist items derived from packet caveats.

### Forbidden Transformations

- Do not re-rank zones or change packet order.
- Do not create new zone IDs, merge zones, split zones, or add extra zones.
- Do not invent missing metrics, counts, places, streets, competitors, customer behavior, rent, frontage, parking, traffic, footfall, revenue, profit, or demand.
- Do not expose exact internal scores or exact component scores in public/display fields.
- Do not convert score bands into calibrated public scores.
- Do not upgrade confidence.
- Do not claim high confidence when packets cap confidence at medium/low/very-low.
- Do not convert capped Yandex counts into exhaustive market coverage.
- Do not convert OSM/access proxy fields into validated access, walkability, parking, frontage, travel-time, or commercial-street claims.
- Do not convert disabled customer-pain, review freshness, sentiment, attendance/activity, direct saturation, chain pressure, or competitor-quality signals into evidence.
- Do not name or shame individual competitors unless a later accepted contract explicitly allows it.
- Do not claim source-use safety, legal clearance, production readiness, or public-publishing safety.
- Do not add vendor/API/model details.

### Required Caveat Language

Future prompt rules must force Russian caveat language equivalent to:

- "Сигналы спроса, конкуренции и окружения на этом этапе являются ограниченными прокси-сигналами, а не полной рыночной проверкой."
- "Источник и право production/public использования данных требуют отдельного подтверждения."
- "Уровень уверенности не повышается текстовым этапом и остаётся ограничен качеством входных evidence packets."
- "Перед арендой, покупкой, финансированием или открытием нужна офлайн-проверка на месте."
- "Отсутствие наблюдений в прокси-источниках не означает отсутствие объектов или спроса в реальности."

### Missing Or Disabled Signals

If a signal is missing, disabled, capped, or proxy-only:

- state it as a limitation or field-check item;
- do not treat it as zero;
- do not use it as positive opportunity;
- do not use it as negative real-world absence;
- do not fill it from general knowledge or assumptions.

Current disabled/restricted examples:

- customer pain opportunity: disabled;
- direct saturation, chain pressure, competitor quality: disabled;
- attendance/activity: disabled;
- review pain, freshness, sentiment: disabled;
- access/parking/walkability/frontage: proxy-only and user-facing claims blocked;
- OSM/Yandex duplicate/taxonomy policy: unresolved;
- source-use status: unresolved.

## Validation Gates For Future Implementation

A future implementation must block output unless all gates pass:

- JSON schema validation against the accepted report schema.
- Packet-to-report traceability: every zone in the report maps to exactly one input packet; packet order is preserved.
- No forbidden claim scan: revenue/profit/customer count/success prediction, production/source-use-safe wording, validated-demand wording, public top-5 wording, and unsupported exactness are absent.
- No exact score leakage outside explicitly internal/audit-only fields; public/display sections contain no exact internal score or exact component score.
- No new zone IDs, no removed selected packet zones, no merged/split zones.
- No LLM re-ranking; `display_rank` must match packet order/rank.
- No confidence upgrade; report confidence cannot exceed packet `confidence_ceiling`.
- No source-use-safe wording.
- Russian language check for all display strings.
- Offline checklist presence and non-empty actionable items.
- Required caveat presence.
- Disabled signal preservation: disabled fields remain described as disabled/missing, not as evidence.
- Missing/proxy evidence handling: no zero-fill or absence-as-real-world-absence claims.
- Audit/trace fields present and internally consistent.

## Failure Behavior

If required evidence packet fields are missing, malformed, contradictory, or fail guardrail validation, the future report generator must return an internal blocked status instead of a partial user-facing report.

Required blocked behavior:

- set `status` to `blocked_internal_error`;
- emit no prose report;
- emit no public/display recommendation output;
- preserve only validation errors, trace metadata, and blocked-claim fields;
- keep `public_claims_allowed=false`;
- keep `report_prose_created=false`;
- keep `exact_public_score_created=false`;
- require parent/Data QA review before rerun.

Partial reports are not allowed because they can silently omit caveats or make proxy evidence look validated.

## Unresolved Questions And Risks

- Q-0043 remains open until parent review accepts or revises this contract.
- The evidence packets carry component-level access/convenience caveats, but not separate raw road, pedestrian, parking, crossing, or intersection sub-counts. The parent/report owner must decide whether those sub-counts are required before report generation or intentionally excluded to avoid overclaiming.
- A safe mapping for coarse recommendation labels is not defined. Keep `coarse_recommendation_label_ru=null` until accepted.
- Russian wording for confidence, caveats, and sparse signals needs UX/project-owner review before user-facing rendering.
- Source-use status remains unresolved and blocks production/public claims.
- OSM/Yandex duplicate and taxonomy policy remains unresolved.
- Current packets are all internal/offline and medium confidence at most; the report layer must not make them sound production-ready.
- Guardrail validation needs implementation and Data QA before any LLM-generated structured report is accepted.

## Handoff Verdict

Verdict: `draft_contract_for_parent_review`

Recommended next step: parent review, then a bounded implementation/design follow-up may turn this into an actual JSON Schema and guardrail validator. That later step must remain vendor-agnostic unless a separate API implementation decision is explicitly assigned.
