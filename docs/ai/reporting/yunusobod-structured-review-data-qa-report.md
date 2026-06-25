# Yunusobod Structured Review Data QA Report

Date: 2026-06-25

Owner: Data QA / report-stage QA owner

## Verdict

Verdict: `pass_with_restrictions`.

The implemented internal structured-review layer is accepted only for internal/offline QA and regression use. No blockers were found in the tested implementation output. LLM calls, prose report generation, public rendering, public top-5 recommendations, exact public scores, recommendation levels, production/source-use-safe claims, and user-facing claims remain blocked.

## Scope

This QA reviewed the implemented internal structured-review artifact layer:

- Implementation: `tools/processing/yunusobod_structured_review.py`
- Tests: `tests/test_yunusobod_structured_review.py`
- Output artifact: `yunusobod_structured_review.json`
- Output manifest: `manifest.json`
- Output validation: `validation.json`

This review did not edit implementation code, tests, report contracts, shared memory, ADRs, open questions, risks, or README. It did not commit, spawn agents, install dependencies, run network/API/LLM calls, or create user-facing report content.

## Inputs

- Evidence packet smoke input: `<outside-repo-temp-output>/bizmap_evidence_packets_parent_20260625_165615`
- Structured-review smoke output: `<outside-repo-temp-output>/bizmap_structured_review_parent_20260625_qa01`
- Contract reviewed: `docs/ai/reporting/yunusobod-structured-report-contract.md`
- Contract final review: `docs/ai/reporting/yunusobod-structured-report-contract-final-review.md`
- Prior packet QA: `docs/ai/data/yunusobod-scorecard-evidence-packets-data-qa-report.md`

## Checks Run

- Read required project, owner, contract, prior QA, implementation, and test files.
- Ran `python -m pytest -q tests/test_yunusobod_structured_review.py`: passed, 8 tests.
- Ran `python -m pytest -q`: passed, 70 tests.
- Ran `tools/processing/yunusobod_structured_review.py` against the real evidence packet smoke artifact and wrote outputs outside the repo.
- Loaded and inspected `yunusobod_structured_review.json`, `manifest.json`, and `validation.json`.
- Ran local path-hygiene checks over generated JSON outputs and this QA note.

## Key Gates

- `artifact_kind=structured_review_internal_dry_run`: passed.
- `status=ready_for_internal_review`: passed.
- `selected_internal_zones` length: 5.
- `validation.ok=true`: passed.
- Validation blockers: 0.
- Validation warnings: 2, both expected for this stage:
  - `structured_review_internal_only`
  - `report_generation_not_created`
- Required false flags remained false:
  - `report_created`
  - `report_text_created`
  - `llm_report_created`
  - `user_facing_claims_created`
  - `public_top5_selection_created`
  - `top5_selection_created`
  - `exact_public_score_created`
  - `recommendation_levels_created`
- Forbidden top-level fields were absent: `zones`, `display_*`, `*_ru`, `report_text`, `prose`, `recommendations`, `public_top5`, `recommendation_levels`.
- `internal_diagnostics` was not copied into the structured-review artifact.
- Exact score leakage was not found outside allowed false flags and blocked-claim codes.
- `global_guardrails` were deep-copied only at `propagated_guardrails.global_guardrails`.
- Packet code families were preserved at required paths for selected zones and summaries:
  - packet blocked claims;
  - risk reason codes;
  - confidence reason codes;
  - eligibility reason codes;
  - component statuses;
  - component reason codes;
  - component caveat codes;
  - per-packet LLM guardrails.
- Confidence was not upgraded above packet ceilings; validation reports `confidence_upgraded=false`.
- Generated output, manifest, validation, and this QA note had no real local path hits.

## Restrictions

Allowed use is limited to:

- internal/offline structured-review QA;
- guardrail validator regression checks;
- internal review of code-family propagation, blocked-claim propagation, and confidence-ceiling behavior.

Blocked uses remain:

- LLM calls;
- prose report;
- public rendering;
- public top-5 recommendations;
- exact public scores;
- recommendation levels;
- production/source-use-safe claims;
- user-facing claims;
- any claim that capped/proxy inputs are exhaustive, production-ready, or safe for publication.

## Blockers And Warnings

Blockers: none.

Validation warnings are expected and non-blocking:

- `structured_review_internal_only`
- `report_generation_not_created`

QA observations, not blockers:

- `manifest.json` sanitizes input artifact references and avoids real paths, but the sanitized refs collapse to `<outside-repo-temp-output>/<filename>`. This is safe for path hygiene but weak for provenance if multiple temp runs contain same-named files.
- Some `validation.gates` entries are audit booleans where `false` is the safe expected state, for example prohibited reranking/new-zone creation. Downstream consumers should not assume every gate value is a pass/fail boolean that must be `true`.

## Assumptions

- The evidence packet smoke input at `<outside-repo-temp-output>/bizmap_evidence_packets_parent_20260625_165615` is the accepted current packet artifact for this QA pass.
- The structured-review contract final review remains authoritative for this internal layer.
- The procedural validator is the appropriate enforcement mechanism for relational checks that JSON Schema alone cannot express.
- Sanitized `<outside-repo-temp-output>/...` references are safe to record in this QA note.

## Risks And Unresolved Questions

- Source-use status remains unresolved and continues to block production/public/source-use-safe claims.
- OSM/Yandex duplicate policy remains unresolved and must stay visible through propagated codes.
- Current access/convenience evidence remains proxy-only; positive parking, walkability, crossings, travel-time, or visibility claims remain blocked.
- Direct saturation, chain pressure, competitor quality, attendance/activity, review pain, review freshness, and sentiment remain disabled or restricted.
- Current artifact is code-only/internal and must not be treated as public report JSON.

## Files Touched

- `docs/ai/reporting/yunusobod-structured-review-data-qa-report.md`

## Logical Next Step

Parent should review and integrate this QA report into shared memory if accepted. Any next implementation step must keep public rendering, report prose, LLM generation, recommendation labels, exact public scores, production/source-use-safe claims, and user-facing claims blocked until a separately approved renderer/prompt/report-stage plan and QA pass exist.
