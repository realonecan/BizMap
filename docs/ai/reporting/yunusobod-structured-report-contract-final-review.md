# Yunusobod Structured Report Contract Final Review

Status/verdict: `pass_for_schema_validator_implementation`

Owner role: bounded Critique/Review Owner for RF-fixed report contract

## Scope

Review `docs/ai/reporting/yunusobod-structured-report-contract.md` after commit `7e631e7 Apply Yunusobod report contract RF fixes`.

This review checks whether RF-001 through RF-005 from `docs/ai/reporting/yunusobod-structured-report-contract-recritique.md` are resolved enough to allow a JSON Schema plus guardrail validator implementation. This note does not modify the contract and does not authorize report prose, LLM calls, public rendering, public top-5 recommendations, exact public scores, recommendation levels, production/source-use-safe claims, or user-facing claims.

## Files/Context Inspected

- `AGENTS.md`
- `docs/ai/current-state.md`
- `docs/ai/INDEX.md`
- `docs/ai/phase-0-pilot-plan.md`
- `docs/ai/data/pipeline-map.md`
- `docs/ai/open-questions.md`
- `docs/ai/risks.md`
- `docs/ai/reporting/yunusobod-structured-report-contract.md`
- `docs/ai/reporting/yunusobod-structured-report-contract-critique.md`
- `docs/ai/reporting/yunusobod-structured-report-contract-recritique.md`
- `docs/ai/data/yunusobod-scorecard-evidence-packets-data-qa-report.md`
- `tools/processing/yunusobod_scorecard_evidence_packets.py`
- `tests/test_yunusobod_scorecard_evidence_packets.py`
- Sanitized evidence-packet smoke output at `<outside-repo-temp-output>/bizmap_evidence_packets_parent_20260625_165615`

## RF Resolution Table

| RF ID | Recritique issue | Resolution status | Final review note |
| --- | --- | --- | --- |
| RF-001 | `global_guardrails` deep-copy requirement contradicted free-text ban. | Resolved | Contract now allows free text only at `$.propagated_guardrails.global_guardrails`, requires immutable deep copy from `$.global_guardrails`, and lists that path in `validation_contract.allowed_free_text_paths`. This is validator-friendly. |
| RF-002 | Top-level guardrail booleans were not propagated exactly. | Resolved | Contract now defines `propagated_input_guardrails` with exact copies and required current values for `public_claims_allowed=false`, `exact_public_scores_allowed=false`, `report_generation_allowed=false`, and `llm_must_*` booleans. Missing, non-boolean, or changed values must block the artifact. |
| RF-003 | `report_created=true` conflicted with upstream `report_generation_allowed=false`. | Resolved | Contract now separates `structured_review_created=true` from `report_created=false`, keeps `report_text_created=false` and `llm_report_created=false`, and explicitly rejects `report_created=true` unless a later approved decision changes the contract. |
| RF-004 | `comparative_issue_code_summary`, `component_issue_code_summary`, and `validation_contract` were required but undefined. | Resolved | All three objects now have required structures, allowed keys, derivation rules, and empty-object semantics sufficient for implementation. |
| RF-005 | Code-family propagation needed path-specific rules and no new blockers. | Resolved | Contract now includes a path-specific propagation matrix for packet blocked claims, risks, confidence reasons, eligibility reasons, component statuses/reasons/caveats, per-packet LLM guardrails, top-level guardrail booleans, global guardrails, and report-stage blocks. No new implementation blocker was found. |

## Findings Ordered By Severity

No blocker or required-fix finding remains.

### Minor: JSON Schema alone cannot enforce all accepted gates

The contract is ready for schema and validator implementation, but several required checks are relational and must live in procedural guardrail validation, not only JSON Schema:

- output/input deep equality for `global_guardrails`;
- exact copy of top-level guardrail booleans from the input packet artifact;
- code-family preservation from each packet path to each required output path;
- selected-zone order preservation by `dedup_rank_internal`;
- report-level confidence ceiling no higher than the minimum packet ceiling.

This is not a contract blocker because the task is explicitly schema plus guardrail validator implementation.

### Minor: Failure-artifact shape needs a separate schema branch

The contract has a full successful top-level shape and a narrower `blocked_internal_error` exception. Implementation should model this as separate success/error schema variants rather than making success-only fields globally required for all statuses.

## Required Fixes Before Implementation

None.

## Optional Improvements

- Define a canonical JSON comparison rule for `global_guardrails`, for example parsed-object deep equality or deterministic sorted-key serialization, so "byte-for-byte equivalent after JSON parse/serialization" cannot be interpreted inconsistently.
- Add invalid fixture examples for moved risk codes, missing `llm_must_not_create_new_facts`, copied exact scores outside `internal_diagnostics`, and generated free text outside `$.propagated_guardrails.global_guardrails`.
- In the implementation plan, split work into schema-shape validation and procedural guardrail validation; do not pretend JSON Schema can compare against the input artifact by itself.

## Risks/Unresolved Questions

- Q-0043 can move from blocked-by-contract-fixes to implementation-ready after parent accepts this review.
- Q-0044 remains open; current packets still do not carry road, pedestrian, parking, crossing, or intersection sub-counts, so positive access/convenience claims must remain blocked.
- Q-0045 remains open; recommendation labels must not be inferred from `score_band_internal`.
- Q-0046 remains open for future public display metadata; current internal artifact correctly uses ID-only scope.
- Source-use status and OSM/Yandex duplicate policy remain unresolved and must stay visible through propagated codes.
- Current selected packets are internal/offline with medium confidence ceilings at most; downstream artifacts must not upgrade confidence or sound production-ready.

## Checks/Tests Run

- Read mandatory project instructions and memory files.
- Read required report contract, critique, recritique, phase plan, pipeline map, open questions, risks, evidence-packet QA report, evidence-packet implementation, and tests.
- Confirmed HEAD includes `7e631e7 Apply Yunusobod report contract RF fixes`.
- Inspected sanitized real evidence-packet smoke output at `<outside-repo-temp-output>/bizmap_evidence_packets_parent_20260625_165615`.
- Compared RF-fixed contract requirements against actual evidence-packet top-level keys, packet keys, component keys, status flags, guardrails, and code families.
- Ran `python -m pytest -q tests/test_yunusobod_scorecard_evidence_packets.py -p no:cacheprovider`: passed, 7 tests.
- One auxiliary PowerShell inspection command failed due to a local syntax error, then was rerun successfully; it did not modify files.
- Checked working tree with `git status --short` before writing the review note: no pre-existing changes reported.

## Files Touched

- `docs/ai/reporting/yunusobod-structured-report-contract-final-review.md`

## Assumptions

- The Data-QA-accepted evidence packet artifact remains the only allowed input for the next report-stage implementation.
- The inspected smoke output at `<outside-repo-temp-output>/bizmap_evidence_packets_parent_20260625_165615` is representative of the accepted current packet schema.
- The next implementation is limited to JSON Schema or equivalent structured validation plus guardrail validation for an internal structured-review artifact, not report generation or public rendering.
