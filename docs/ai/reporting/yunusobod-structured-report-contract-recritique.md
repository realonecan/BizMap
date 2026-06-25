# Yunusobod Structured Report Contract Recritique

Status/verdict: `pass_with_required_fixes_before_implementation`

Owner role: bounded Critique/Review Owner for revised report contract

## Scope

Re-review the revised `docs/ai/reporting/yunusobod-structured-report-contract.md` after commit `d997756 Revise Yunusobod report contract draft`.

This note does not modify the contract. It checks whether the revision resolves prior findings F-001 through F-011 and whether the contract is ready for a JSON Schema / guardrail validator implementation.

Schema or validator implementation must not start until the required fixes below are addressed.

## Files/Context Inspected

- `AGENTS.md`
- `docs/ai/current-state.md`
- `docs/ai/INDEX.md`
- `docs/ai/reporting/yunusobod-structured-report-contract.md`
- `docs/ai/reporting/yunusobod-structured-report-contract-critique.md`
- `docs/ai/data/yunusobod-scorecard-evidence-packets-data-qa-report.md`
- `tools/processing/yunusobod_scorecard_evidence_packets.py`
- `tests/test_yunusobod_scorecard_evidence_packets.py`
- `docs/ai/project-brief.md`
- `docs/ai/domain-model.md`
- `docs/ai/phase-0-pilot-plan.md`
- `docs/ai/data/pipeline-map.md`
- `docs/ai/open-questions.md`
- `docs/ai/risks.md`
- `docs/ai/decisions/ADR-0001-v1-scope-and-analysis-boundary.md`
- `docs/ai/decisions/ADR-0002-quick-service-pilot-scorecard.md`
- `docs/ai/decisions/ADR-0005-scorecard-gates-before-ranking.md`
- Sanitized evidence-packet smoke output at `<outside-repo-temp-output>/bizmap_evidence_packets_parent_20260625_165615`

## Prior Critique Resolution Table

| Prior ID | Prior issue | Resolution status | Recritique note |
| --- | --- | --- | --- |
| F-001 | Contract required fields absent from packets. | Addressed | Revised contract now limits current scope/display metadata to `district_code` and `profile`, blocks Russian display labels, and marks future labels/constants as separate requirements. |
| F-002 | Internal JSON mixed with public/display output. | Mostly addressed | Display/prose/user-facing sections are removed and `selected_internal_zones` is internal-only. Remaining issue: `report_created=true` and `structured_report_*` naming still conflict with upstream `report_generation_allowed=false` unless explicitly scoped. |
| F-003 | Validation gates too vague. | Partially addressed | Gates are much more path-specific, but required top-level objects such as `comparative_issue_code_summary`, `component_issue_code_summary`, and `validation_contract` are still undefined, and the free-text/global-guardrail contradiction is not implementable as written. |
| F-004 | Blocked/risk code preservation incomplete. | Mostly addressed | Packet code propagation is now explicit. Remaining issue: top-level packet guardrail booleans `public_claims_allowed`, `exact_public_scores_allowed`, `report_generation_allowed`, and `llm_must_*` are not clearly losslessly propagated. |
| F-005 | Competition wording could overclaim disabled signals. | Addressed | Positive competition claims are explicitly forbidden while direct saturation, chain pressure, and competitor quality remain disabled. |
| F-006 | Access/convenience could overclaim proxy access. | Addressed | Positive access, parking, walkability, frontage, crossing, travel-time, and approach claims remain blocked until Q-0044 or accepted packet extension. |
| F-007 | Exact-score leakage rules lacked path enforcement. | Addressed | Contract now defines a recursive denylist and limits score-related paths to `score_band_internal`, the false public-score flag, and blocked-claim codes. |
| F-008 | Overall confidence rule ambiguous. | Addressed | Contract defines `very_low < low < medium < high` and requires report-level confidence to be no higher than the minimum packet ceiling. |
| F-009 | Failure/status flag names inconsistent. | Mostly addressed | Exact flag names now match upstream packet names. Remaining issue: whether this internal artifact may set `report_created=true` while input says `report_generation_allowed=false`. |
| F-010 | Top-5/public recommendation boundary weak. | Addressed | Contract uses `selected_internal_zones`, blocks `zones`, `recommendations`, `public_top5`, and recommendation levels, and forbids public top-5 framing. |
| F-011 | Russian wording not implementation-safe. | Addressed | Contract uses caveat concept IDs / future phrase IDs and requires UTF-8/mojibake checks for any later Russian renderer. |

## Findings Ordered By Severity

### RF-001 High: Free-text ban contradicts required deep copy of packet `global_guardrails`

The contract requires `propagated_guardrails.global_guardrails` to be a deep copy of `$.global_guardrails`, but the current evidence packet `global_guardrails` contains English caveat strings such as capped-Yandex and OSM proxy caveats. The same contract later says any free text field is forbidden in the current artifact.

A validator cannot both require lossless deep-copy propagation of those string fields and reject any free-text field. If implemented literally, one of the two gates must fail.

Required fix: either exempt packet-originated `global_guardrails` strings from the free-text ban as immutable copied evidence, or replace the deep-copy requirement with a code-only projection plus a separate lossless audit path that is explicitly allowed.

### RF-002 High: Upstream report-generation prohibition is not propagated cleanly

Current evidence packets include `public_claims_allowed=false`, `exact_public_scores_allowed=false`, `report_generation_allowed=false`, `llm_must_not_rank=true`, `llm_must_not_create_new_facts=true`, and `llm_must_preserve_caveats=true`.

The revised contract lists these input facts, but the required output mapping does not clearly preserve them. It also requires `status_flags.report_created=true`, redefining it as this internal structured-review JSON. That is risky because the accepted input still says report generation is not allowed.

Required fix: define an explicit `propagated_input_guardrails` or equivalent object that copies those top-level booleans exactly. Then either keep `report_created=false` and add a new internal flag such as `structured_review_created=true`, or record an explicit parent/Data-QA-approved transition that allows this internal non-prose artifact to set `report_created=true` without weakening `report_generation_allowed=false`.

### RF-003 Medium: Required top-level summary and validation objects are not schema-ready

The required top-level shape includes `comparative_issue_code_summary`, `component_issue_code_summary`, and `validation_contract`, but the contract does not define their required fields, allowed keys, source paths, transforms, or empty-object semantics.

This is not just documentation polish. A schema/validator owner cannot know whether these objects are required populated summaries, optional audit placeholders, or forbidden-to-infer aggregations.

Required fix: define each object's exact structure and derivation from packet codes, or mark them optional/deferred and remove them from the required skeleton for the current implementation.

### RF-004 Medium: Current-code propagation list mixes packet locations without exact path rules

The contract correctly requires preservation of packet `blocked_claims`, `risk_reason_codes`, `confidence_reason_codes`, `eligibility_reason_codes`, component caveats, and global guardrails. However, the required current code list combines codes from different packet paths without requiring exact path preservation for each code family.

This is less severe than the first draft because lossless per-field propagation is stated elsewhere, but schema tests should not only assert "code appears somewhere." They should assert that blocked claims remain blocked claims, risk reason codes remain risk reason codes, and report-stage blocks are additional, not replacements.

Required fix: add a path-specific propagation matrix for required code families.

## Required Fixes Before Implementation

1. Resolve the `global_guardrails` deep-copy versus free-text-forbidden contradiction.
2. Define exact propagation and semantics for packet top-level guardrail booleans, especially `report_generation_allowed=false` and the `llm_must_*` fields.
3. Resolve `report_created=true` semantics before schema work, preferably by using a separate internal artifact-created flag or by recording an explicit approved exception.
4. Define or remove `comparative_issue_code_summary`, `component_issue_code_summary`, and `validation_contract` from the required current artifact shape.
5. Add a path-specific code-propagation matrix so validators preserve code families without moving risk codes into blocked claims or vice versa.

## Optional Improvements

- Add an appendix with `output_path`, `input_path`, `transform`, `allowed_values`, and `validator_rule` for every current output field.
- Add invalid examples for the remaining hard cases: copied guardrail text rejected as free text, missing `llm_must_not_create_new_facts`, `report_created=true` without transition approval, and risk codes moved to the wrong path.
- Rename the artifact to avoid `report` if this stage remains strictly pre-report, for example `structured_review_internal_dry_run`.

## Risks/Unresolved Questions

- Q-0043 remains open until the revised contract is accepted after these fixes.
- Q-0044 remains open; access/convenience sub-counts are absent from packets, so positive access claims must remain blocked.
- Q-0045 remains open; recommendation labels must not be inferred from `score_band_internal`.
- Q-0046 remains open; future display metadata needs packet extension or an approved constants artifact.
- Source-use status and OSM/Yandex duplicate policy remain unresolved and must stay visible in propagated codes.
- Current selected packets are internal/offline with medium confidence ceilings at most; downstream artifacts must not upgrade confidence or sound production-ready.

## Checks/Tests Run

- Read mandatory project instructions and memory files.
- Read required report, critique, project, domain, phase plan, pipeline, open-question, risk, ADR, evidence-packet QA, implementation, and test files.
- Inspected commit `d997756` stat.
- Checked working tree before edits with `git status --short`: no pre-existing changes reported.
- Confirmed target recritique file did not already exist.
- Inspected sanitized real evidence-packet smoke output at `<outside-repo-temp-output>/bizmap_evidence_packets_parent_20260625_165615`.
- Compared revised contract field requirements against actual evidence-packet top-level keys, packet keys, component keys, source-proxy snapshot keys, status flags, guardrails, and code families.
- One auxiliary PowerShell formatting command for component keys failed due to a local pipeline syntax error; it was rerun successfully and did not modify files.
- No code tests were required or run for this critique-only document.

## Files Touched

- `docs/ai/reporting/yunusobod-structured-report-contract-recritique.md`

## Assumptions

- The Data-QA-accepted evidence packet artifact remains the only allowed report-stage input for the next implementation.
- The smoke output at `<outside-repo-temp-output>/bizmap_evidence_packets_parent_20260625_165615` is representative of the current accepted packet schema.
- This recritique is an owner-owned review note and does not authorize JSON Schema implementation, guardrail validator implementation, LLM calls, report prose, public rendering, public top-5 recommendations, exact public scores, recommendation levels, production/source-use-safe claims, or user-facing claims.
