# Критика report-stage renderer / prompt plan для Yunusobod

Status/verdict: `pass_with_required_fixes_before_implementation`

Role: bounded critique/review owner.

Scope: review of `docs/ai/reporting/yunusobod-report-stage-renderer-prompt-plan.md` before any deterministic report-stage preflight implementation. This note does not authorize LLM calls, report prose, public rendering, recommendation labels, exact public scores, production/source-use-safe claims, or user-facing claims.

## Findings Ordered By Severity

### F-001: No source-file encoding blocker after UTF-8 recheck

Parent review challenged the original F-001 finding and provided stronger evidence: UTF-8 reading renders the source plan correctly, rg marker checks over the source plan and this critique return no mojibake matches, and path hygiene checks pass.

I agree with the parent finding. The earlier mojibake view was an artifact of reading/displaying UTF-8 Russian through a non-UTF-8/default PowerShell path, not evidence of source-file corruption.

Result: remove the encoding repair requirement. Keep UTF-8/mojibake checks as required future output checks, but do not treat the source plan as corrupted.

### F-002: Required fix - immediate implementation scope must be narrowed to preflight-only

The plan mostly separates deterministic preflight, prompt envelope, LLM call, renderer, public display, and QA boundaries. It does not directly authorize LLM calls or rendering. The risk is that all these future boundaries live in one plan, so a broad implementation assignment could accidentally combine them into one tool.

Required fix: the implementation handoff must state that the first implementation may create only one deterministic internal preflight artifact. It must not create a prompt-envelope artifact, run an LLM, render report text, create public output, produce recommendation labels, or create any `*_ru` display/prose fields. Prompt and renderer sections should be treated only as constraints and negative gates for this implementation.

Current accepted inputs should produce a fail-closed preflight result for report/prose/public rendering, not a report-ready or prompt-ready state, unless a later parent/Data-QA transition explicitly changes the permission flags.

### F-003: Required fix - minimal output skeleton must not normalize empty blocked claims or an empty denylist

The minimal JSON skeleton uses empty examples for `blocked_claims.global`, `blocked_claims.by_zone`, and `prompt_boundary.forbidden_transforms`. Current accepted evidence packets and structured-review artifacts are expected to carry non-empty blocked claims, risk reasons, caveats, and report-stage block codes.

This is an implementation hazard: empty placeholders can become accepted output defaults, which would silently drop the safety state that upstream layers worked to preserve.

Required fix: the plan or implementation handoff must require non-empty copied blocked-claim/code paths for the current Yunusobod inputs and an explicit forbidden-transform denylist. Empty blocked-claim maps should be valid only when upstream accepted artifacts are explicitly empty, which is not the current case.

### F-004: Required fix - validator/test list is strong but not complete enough for implementation handoff

The proposed validators cover the main safety classes, but the next implementation-owner needs more explicit negative fixtures to avoid accidental exposure through state flags, provenance, or future display metadata.

Required added fixture coverage:

- `validation.ok=false`, validation blockers, or manifest/validation mismatch must block;
- missing or changed upstream guardrail booleans must block;
- any upstream or output report/public/user-facing flag set to true must block;
- optional evidence-packet audit mismatch in zone count, zone order, zone IDs, H3 IDs, or guardrail fields must block;
- any copied `internal_diagnostics`, exact score field, component score, weighted contribution, weight share, or score-like alias must block;
- hard-coded display metadata, display metadata marked available without accepted upstream provenance, or fallback city/district/profile/zone labels must block;
- prompt envelope creation, LLM output, renderer artifact, public display field, `*_ru` field, prose field, report text, or recommendation label must block in the first implementation;
- positive access, parking, walkability, visibility, crossing, travel-time, direct-saturation, chain-pressure, attendance, review-pain, production/source-use-safe, revenue, profit, customer-count, success-probability, exhaustive-demand, or exhaustive-competition claims must block;
- nested path leaks, web URL leaks, and mojibake in generated outputs must block.

### F-005: No architectural blocker found after required fixes

After the required fixes above, the plan is acceptable as a basis for deterministic report-stage preflight implementation. It keeps the current layer internal-only, preserves upstream false flags, and does not permit report generation.

The plan does not materially violate the evidence-packet/structured-review input boundary. It correctly treats the structured-review artifact as the primary runtime input and allows evidence packets only for trace/audit checks. It also forbids raw sources, feature layers, formula tables, ranking artifacts, code, tests, project docs, chat history, web search, local knowledge, and manually supplied labels as fact sources for report-stage runtime or LLM.

### F-006: Q-0044, Q-0045, and Q-0046 are preserved, not resolved

Q-0044 is handled correctly for the immediate preflight stage: access/convenience caveats and offline verification task IDs may be preserved, but positive access, parking, walkability, visibility, crossing, travel-time, and easy-approach claims remain blocked until accepted packet extensions and QA gates exist.

Q-0045 is handled correctly: recommendation labels remain blocked and must not be inferred from internal score bands, internal rank, confidence ceilings, or selected-zone order.

Q-0046 is handled correctly for current inputs: display metadata must be propagated through accepted upstream artifacts before public rendering. Report-stage runtime must not hard-code or infer city, district, profile, or zone labels.

## Required Fixes Before Implementation

1. Scope the first implementation to deterministic preflight only, with no prompt envelope artifact, LLM call, renderer, public output, report prose, display labels, recommendation labels, or `*_ru` fields.
2. Replace empty skeleton placeholders for blocked claims and forbidden transforms with explicit required propagation and denylist semantics.
3. Add the missing negative fixtures listed in F-004 to the implementation handoff and tests.
4. Require the first implementation to fail closed when current upstream permission flags remain false.

## Residual Risks

- A future broad assignment could still merge preflight, prompt envelope, LLM call, and renderer into one implementation unless the parent handoff is strict.
- Internal rank, H3 IDs, score bands, and confidence ceilings are safe for audit/preflight, but remain unsafe as public display fields.
- Display metadata remains unresolved until upstream propagation is implemented and accepted.
- Source-use status and OSM/Yandex duplicate policy remain unresolved and continue to block public/source-use-safe claims.
- Access/convenience evidence remains proxy-only; positive access claims must stay blocked.

## Implementation Gate Recommendation

Do not assign implementation until the required fixes are handled. After that, assign only a deterministic report-stage preflight artifact and validator tests. The expected current-stage outcome should be an internal fail-closed preflight artifact that preserves guardrails and blocks report/prose/public rendering.

## Files touched

- `docs/ai/reporting/yunusobod-report-stage-renderer-prompt-plan-critique.md`

## Assumptions

- The Data-QA-accepted evidence packet and structured-review artifacts remain the only accepted upstream report-stage inputs.
- Current report-generation, public-claim, exact-public-score, recommendation-level, and user-facing flags remain false.
- The first implementation task will be assigned separately by the parent and can be constrained to preflight-only.
- The source plan encoding is clean when read as UTF-8; the previous mojibake observation was a display-path artifact.

## Risks / unresolved questions

- Q-0044 remains open for positive access/convenience claims.
- Q-0045 remains open for recommendation label mapping.
- Q-0046 remains open for display metadata propagation.
- Source-use and OSM/Yandex duplicate-policy questions remain unresolved.
- No generated report text or user-facing report content is approved by this critique.

## Tests / checks run

- Read the required project instructions, shared memory, reporting contracts, report-stage plan, structured-review QA report, and evidence-packet QA report.
- Checked that the target critique file did not exist before writing.
- Checked `git status --short` before writing; no pre-existing changes were reported.
- Rechecked F-001 only after parent challenge: UTF-8 read found expected Russian words and no checked mojibake substrings in the source plan.
- Ran rg mojibake-marker check over source plan and critique file; no matches.
- No code tests, LLM/API calls, web search, dependency installs, migrations, or destructive commands were run.

## Suggested next step

Parent/report owner should assign an implementation-owner only for deterministic report-stage preflight and the validator fixtures listed above.
