# Yunusobod Structured Report Contract Critique

Status/verdict: `block_until_revised`

Owner role: bounded Critique/Review Owner for report contract

## Scope

Critically review `docs/ai/reporting/yunusobod-structured-report-contract.md` before any JSON Schema, prompt, LLM call, or guardrail validator implementation.

This critique does not modify the contract. It covers contract correctness against current project boundaries, accepted ADRs, evidence-packet fields, blocked-use rules, and validator implementability.

## Files/Context Inspected

- `AGENTS.md`
- `docs/ai/current-state.md`
- `docs/ai/INDEX.md`
- `docs/ai/reporting/yunusobod-structured-report-contract.md`
- `docs/ai/project-brief.md`
- `docs/ai/domain-model.md`
- `docs/ai/phase-0-pilot-plan.md`
- `docs/ai/data/pipeline-map.md`
- `docs/ai/open-questions.md`
- `docs/ai/risks.md`
- `docs/ai/decisions/ADR-0001-v1-scope-and-analysis-boundary.md`
- `docs/ai/decisions/ADR-0002-quick-service-pilot-scorecard.md`
- `docs/ai/decisions/ADR-0005-scorecard-gates-before-ranking.md`
- `docs/ai/data/yunusobod-scorecard-evidence-packets-data-qa-report.md`
- `tools/processing/yunusobod_scorecard_evidence_packets.py`
- `tests/test_yunusobod_scorecard_evidence_packets.py`
- Sanitized evidence-packet smoke output at `<outside-repo-temp-output>/bizmap_evidence_packets_parent_20260625_165615`

## Findings Ordered By Severity

### F-001 Blocker: Proposed report shape requires fields not present in current evidence packets

The contract correctly says the report stage may read only accepted evidence packets, but the proposed JSON requires fields that the current packet artifact does not provide:

- `district_name_ru`
- `city_name_ru`
- `profile_name_ru`
- approved Russian district/profile labels
- packet IDs for `input_packet_ids`
- approved scope metadata beyond `district_code`, `profile`, and packet-level audit fields

The real evidence packet artifact provides top-level fields such as `schema_version`, `artifact_kind`, `packet_scope`, `district_code`, `profile`, guardrail flags, `global_guardrails`, and `packets`. Each packet provides `zone_id`, `h3_index`, deterministic ranks, confidence ceiling, component evidence, risk/blocked/eligibility codes, source proxy snapshot, and internal diagnostics. It does not provide Russian display metadata or packet IDs.

Implementing the current contract would force one of three bad outcomes: inventing facts outside packets, hard-coding scope facts in the report implementation, or silently weakening required fields. All three violate the contract boundary unless the contract explicitly defines an approved non-packet constants source or the evidence-packet schema is extended first.

### F-002 Blocker: Contract mixes internal structured JSON with public/display/user-readable output before report-stage QA

The contract says public top-5 recommendations, report prose, and user-facing claims remain blocked, but the shape requires many user-readable/display fields:

- `display_rank`
- `display_label_ru`
- `why_ranked_here_ru`
- `main_strengths_ru`
- `main_risks_ru`
- `summary_ru`
- `relative_positioning_ru`
- `tradeoffs_ru`
- public/display field language throughout `zones`, `scope`, and summaries

This makes it too easy for the first implementation to become a user-facing report artifact in practice while still claiming `public_claims_allowed=false`. The contract needs a sharper boundary: either this is an internal structured-review artifact with no renderer-facing/display fields, or it is a report artifact whose renderer remains blocked by explicit status flags and QA gates. Right now the naming encourages accidental public/user-facing use.

### F-003 Blocker: Validation gates are directionally right but not concrete enough to implement safely

Several gates are not yet machine-testable:

- "No forbidden claim scan" lacks exact prohibited term/regex inventories, language variants, and path scope.
- "Unsupported exactness" is not defined.
- "Russian language check" lacks acceptance criteria and a mojibake/encoding check.
- "Required caveat presence" lacks required issue-code preservation rules or approved phrase IDs.
- "Source-use-safe wording" is both required as an unresolved caveat and forbidden as safe wording, but no exact allowed/prohibited wording split is defined.
- "Disabled signal preservation" does not define exact field paths that must be null, disabled, or caveated in output.

Without path-specific allowlists/denylists and issue-code requirements, a validator will either be too weak to catch unsafe language or too brittle to useful Russian wording changes.

### F-004 High: Blocked claims and risk-code preservation is incomplete

The contract says packet/global blocked claims must be preserved, but its explicit blocked-claims list is narrower than the actual packet restrictions. Current packets include or carry risk/blocked semantics for:

- `competitor_saturation_claims_blocked`
- `chain_pressure_claims_blocked`
- `attendance_activity_claims_blocked`
- `top5_claims_blocked_until_formula_and_dedup_qa`
- `osm_yandex_duplicate_policy_unresolved`
- `osm_yandex_duplicate_policy_unresolved_blocks_merge`
- `direct_saturation_disabled_missing_taxonomy`
- `chain_taxonomy_disabled`
- `competition_proxy_not_exhaustive`
- `source_use_unresolved_blocks_claims`

The report contract should require lossless propagation of packet `blocked_claims`, `risk_reason_codes`, `confidence_reason_codes`, and `eligibility_reason_codes`, then allow additional report-stage blocks. A hand-maintained partial list creates omission risk, especially for chain pressure, attendance/activity, duplicate-policy, and top-5/public recommendation boundaries.

### F-005 High: Competition wording can overclaim disabled direct-saturation and chain-pressure signals

The contract blocks direct saturation, chain pressure, and competitor quality claims, but it also lets report text derive `why_ranked_here_ru`, `main_strengths_ru`, and `component_badges` from high `competition_balance` component evidence. Current packets contain high internal `competition_balance` scores while direct saturation, chain taxonomy, chain pressure, and competitor quality are disabled.

The contract must explicitly forbid translating a high restricted-proxy competition score into user-facing language like "manageable competition", "low saturation", "weak chain pressure", or "competitors are not strong." The only safe wording is restricted-proxy competition context plus field-verification caveats unless later taxonomy/Data QA lifts the disabled signals.

### F-006 High: Access/convenience fields can overclaim proxy access

The contract generally blocks access, walkability, parking, frontage, rent, vacancy, and travel-time claims. However, the proposed shape still asks for `main_strengths_ru`, `component_badges`, and access-related offline checks, while current packets include an `access_convenience` restricted-proxy component score and caveats but do not include separate raw road, pedestrian, parking, crossing, or intersection sub-counts in the packet.

Until Q-0044 is resolved, the report contract should require access/convenience output to stay at "proxy context only; verify on foot" level and should prohibit positive phrases that imply validated access, parking, visibility, crossings, walkability, commercial frontage, travel time, or approach convenience.

### F-007 High: Exact-score leakage rules need path-level enforcement

The contract excludes exact internal scores from public/display fields, but it does not define a complete recursive path allowlist/denylist. Current packets contain exact numeric values in `internal_diagnostics`, including component scores and weighted contributions. A future report generator must not copy these into `zones`, `component_summaries`, `comparative_summary`, caveats, badges, or display text.

The validator should reject report output containing fields or text derived from:

- `internal_formula_score_after_risk_0_100`
- `*_component_score_0_100`
- `*_weighted_contribution`
- `component_contributions`
- exact `max_possible_score_current_components_0_100`
- exact rank-countable/restricted/disabled weight shares if later present

The contract currently says this in prose but does not define enforceable field-path rules.

### F-008 Medium: Overall confidence rule is ambiguous

`overall_confidence_label` is described as the "maximum of the packet confidence ceilings only if all packets support it; otherwise the lower conservative label." This is ambiguous. Confidence ceilings are maximum allowed labels, so the report-level confidence should be no higher than the lowest packet ceiling unless a stricter policy is defined.

The schema/validator needs a deterministic ordering, for example `very_low < low < medium < high`, and an explicit rule such as `overall_confidence_label <= min(packet.confidence_ceiling)`. Current Yunusobod packets are all `medium`, but the rule must be correct before implementation.

### F-009 Medium: Failure behavior flag names are inconsistent with packet flags

The contract uses `report_prose_created=false` in failure behavior, while current evidence packet artifacts use `report_text_created=false`, `llm_report_created=false`, `report_created=false`, and related public/user-facing flags.

The next schema should define one exact report-stage status-flag vocabulary and align it with upstream packet flags. Otherwise validators and downstream QA may pass different names while missing the actual artifact state.

### F-010 Medium: Top-5/public recommendation boundary needs stronger wording

The contract preserves "no public top-5 recommendations", but `zones`, `display_rank`, and comparative summaries may read as a top-5 recommendation list. This is especially risky because the packets are the five selected internal zones.

The contract should rename or clearly scope these as `selected_internal_zones` / `deterministic_internal_order` for this stage, and require a validation flag that no public recommendation copy or public top-5 framing exists.

### F-011 Medium: Russian-first wording is not yet implementation-safe

Targeted reads show the contract includes usable Russian strings, but the wording is not yet a stable UX or validation contract. The future validator should not rely on long exact Russian sentences as hard-coded required text. It should use approved phrase IDs, required caveat concepts, and a UTF-8/mojibake roundtrip check.

This is not primarily a file-encoding blocker for the contract, but it is an implementation risk: exact sentence matching would be brittle, while loose language checks would miss unsafe wording.

## Required Fixes Before Implementation

1. Decide how required display/scope metadata is sourced. Either extend evidence packets with approved `city_name_ru`, `district_name_ru`, `profile_name_ru`, and packet IDs, or define a separate approved constants artifact that is explicitly allowed despite the "packets only" boundary.
2. Split internal structured report output from public/display rendering. Rename fields or add hard status gates so this artifact cannot be mistaken for user-facing recommendations before report-stage QA.
3. Replace vague validation gates with path-specific rules: required fields, forbidden field paths, forbidden terms, required issue-code propagation, confidence ordering, and exact status flags.
4. Require lossless propagation of packet `blocked_claims`, `risk_reason_codes`, `confidence_reason_codes`, `eligibility_reason_codes`, and `global_guardrails`, with report-stage claims added but not replacing packet codes.
5. Add explicit rules forbidding positive competition claims from restricted-proxy competition scores while direct saturation, chain pressure, and competitor quality are disabled.
6. Add explicit rules forbidding positive access/convenience claims until Q-0044 is resolved or packet evidence is extended with accepted sub-counts and caveats.
7. Define exact-score leakage denylist/allowlist recursively across JSON paths and rendered/display strings.
8. Define deterministic report-level confidence aggregation and enforce no confidence upgrade.
9. Align report-stage status flags with upstream packet flags, including `report_text_created`, `llm_report_created`, `user_facing_claims_created`, `public_top5_selection_created`, `exact_public_score_created`, and `recommendation_levels_created`.
10. Add a Russian text validation strategy based on approved caveat concepts or phrase IDs plus UTF-8/mojibake checks, not only free-form prose requirements.

## Optional Improvements

- Add a compact appendix mapping current packet fields to each proposed report field, with `source_path`, `transform`, and `validator_rule`.
- Add example invalid outputs for exact-score leakage, confidence upgrade, reranking, missing caveats, and unsafe access/competition wording.
- Add a schema variant for `blocked_internal_error` output so partial reports cannot accidentally include `zones` or display text.
- Add a contract note that `score_band_internal` must not be translated into public recommendation strength.
- Add a renderer contract later, separate from the structured JSON contract, so UI/public report decisions remain blocked until QA.

## Risks/Unresolved Questions

- Q-0043 remains open until the report contract is revised and accepted.
- Q-0044 blocks detailed access/convenience reporting because current packets do not carry road, pedestrian, parking, crossing, or intersection sub-counts.
- Q-0045 blocks recommendation labels; `coarse_recommendation_label_ru` must remain null.
- Source-use status remains unresolved and blocks production/public/source-use-safe claims.
- OSM/Yandex duplicate and taxonomy policy remains unresolved and must remain visible in report output.
- Current packets are internal/offline and all selected zones are capped at `medium` confidence; report output must not sound production-ready or high-confidence.

## Checks/Tests Run

- Read mandatory project instructions and memory files.
- Read required report, project, ADR, pipeline, risk, open-question, evidence-packet QA, implementation, and test files.
- Inspected sanitized real evidence-packet smoke output at `<outside-repo-temp-output>/bizmap_evidence_packets_parent_20260625_165615`.
- Compared proposed report fields against actual evidence-packet top-level keys, packet keys, component keys, and source-proxy snapshot keys.
- Checked working tree scope with `git status --short`: only this new critique note is untracked.
- Checked critique note path hygiene for real local path patterns: no real local path recorded; only the approved sanitized `<outside-repo-temp-output>/...` placeholder appears.
- No code tests were required for this critique note.

## Files Touched

- `docs/ai/reporting/yunusobod-structured-report-contract-critique.md`

## Assumptions

- The Data-QA-accepted evidence packet artifact remains the only allowed report input for the next report-contract implementation.
- The smoke output inspected is representative of the accepted current evidence-packet schema.
- This critique is owner-owned report review output and does not authorize implementation, report generation, public top-5 recommendations, exact public scores, recommendation levels, production/source-use-safe claims, or user-facing claims.
