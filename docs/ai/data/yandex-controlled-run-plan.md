# Yandex Controlled Run Plan

Last updated: 2026-06-23

Owner role: Yandex Controlled Run Planning Owner
Status: planning output only. No live scraper/export, browser, Selenium, network, canary, dependency install, config edit, or commit was run in this pass.

Sanitized scraper signature:

- `local_yandex_scraper/`

Do not copy real absolute local paths from scraper output, logs, dry-run output, summaries, or checkpoint metadata into BizMap docs or raw handoff artifacts.

## Scope and Current Blocker

This plan covers a controlled retry for producing a fresh/current `yunusobod/restaurants` Yandex-like export that preserves the current 42-query validation requirement while reducing live-source throttling risk.

Required fresh output, once a future live run is approved:

- summary JSON for one current `yunusobod/restaurants` run;
- restaurants business JSON for the same run;
- restaurants review JSON for the same run;
- validator result from `tools/validation/validate_yandex_export.py` with `--min-total-search-queries 42` and `--reject-test-runs`.

Current blocker:

- the existing completed district-scale export is stale relative to the current scraper plan because it contains 13 total search queries, not 42;
- the fresh 42-query attempt on 2026-06-23 confirmed the dry-run plan and driver setup, but both live attempts hit scraper soft-block detection during the first tiled `restaurants` query;
- no fresh summary/business/review JSON files were generated, so validator status remained `not_run_blocked_no_export`;
- the next step is a controlled retry, not scoring and not reuse of the old 13-query export.

## Existing Capabilities Usable Without Code or Config Changes

Observed read-only capabilities in `local_yandex_scraper/`:

- Main CLI: `python scraper/scraper.py --region yunusobod --categories restaurants`.
- Dry-run mode: `--dry-run` validates config and prints planned run details without starting Chrome or contacting Yandex.
- Category selection: `--categories restaurants` and env `ONLY_CATEGORIES`; no query-level CLI batching was found.
- Current config: `yunusobod/restaurants` has 42 queries; 13 dense queries use static 4x4 tiling at zoom 15.
- Isolated run naming: env `OUTPUT_RUN_TAG`, `PARSER_RUN_ID`, `OUTPUT_PREFIX`.
- Isolated checkpoint/resume: env `CHECKPOINT_FILE`; checkpoint JSON plus `.reviews.jsonl` sidecar; `.bak` recovery exists.
- Resume behavior: rerunning the same CLI with the same isolated checkpoint skips completed searches/businesses and continues from saved state.
- Search retry controls: `SEARCH_ATTEMPTS`, `MAX_QUERY_ATTEMPTS`, `SEARCH_RESULTS_WAIT_SECONDS`, `SEARCH_SCROLL_MAX_SECONDS`, `SEARCH_SCROLL_STAGNANT_ROUNDS`.
- Result cap: `MAX_RESULTS_PER_QUERY`; do not lower it for this run because that would trade coverage for lower load.
- Review load controls: `MAX_REVIEWS_PER_BUSINESS`, `REVIEW_DEPTH_CAP`, `REVIEW_FETCH_MAX_SECONDS`, `REVIEW_SCROLL_MAX_SECONDS`, `MAX_REVIEWED_BUSINESSES_PER_RUN`, `REVIEWS_SORT_BY_DATE`.
- Attendance control: `CAPTURE_ATTENDANCE`; leave disabled for controlled retry unless a separate attendance pass is approved.
- Soft-block detection: per dense-search low-yield streak and tile-collapse detection; scraper exits with soft-block code after saving checkpoint.
- Soft-block knobs: `SOFT_BLOCK_BACKOFF_SECONDS`, `SOFT_BLOCK_SNIPPET_THRESHOLD`, `SOFT_BLOCK_CONSECUTIVE`, `SOFT_BLOCK_TILE_HIGH_MARK`, `SOFT_BLOCK_TILE_MIN_RUN`, `SOFT_BLOCK_TILE_WINDOW`.
- Driver controls: `HEADLESS`, `DRIVER_ROTATE_EVERY`; visible/non-headless mode is preferable for an operator-controlled run because headless CAPTCHA cannot be solved.
- Supervisor/scheduler support exists, but it is not the recommended path for this one-off retry because it is broader than the single `yunusobod/restaurants` job and is easier to misconfigure around isolated checkpoints.

Unsupported without code/config changes:

- query-level batching;
- running only selected dense/non-dense query subsets while still producing a validator-acceptable 42-query export;
- adaptive tiling in the production scraper flow.

## Staged Retry Plan

### Stage 0 - Preconditions

Before any future live run:

- Wait at least 12 hours after the last soft-blocked attempt. If another soft block occurs, wait at least 24 hours before the next resume.
- Run only one scraper process. Do not run supervisor, canary, another browser scraper, or parallel search jobs.
- Use a fresh, unique `<run_tag>` that has never been used before.
- Use a checkpoint path tied to that `<run_tag>`, not the default `checkpoint_yunusobod.json`.
- Keep `MAX_RESULTS_PER_QUERY` at default/high value to avoid intentional search truncation.
- Explicitly disable attendance capture for this retry.
- Cap review depth to reduce downstream page-load pressure after search succeeds.
- Treat a capped-review export as a coverage-risk tradeoff: acceptable for producing a fresh 42-query business/review artifact for validation, not automatically sufficient for review-pain scoring.

Recommended conservative runtime controls:

```powershell
cd local_yandex_scraper/

$tag = "<YYYY-MM-DD_HH-MM-SS_bizmap42_controlled>"
$env:OUTPUT_RUN_TAG = $tag
$env:PARSER_RUN_ID = "yandex_maps_yunusobod_$tag"
$env:CHECKPOINT_FILE = "runs/yandex/checkpoint_yunusobod_$tag.json"
$env:PYTHONUNBUFFERED = "1"

# Preserve search coverage.
$env:MAX_RESULTS_PER_QUERY = "999999"

# Reduce retry pressure.
$env:SEARCH_ATTEMPTS = "1"
$env:MAX_QUERY_ATTEMPTS = "1"
$env:SOFT_BLOCK_BACKOFF_SECONDS = "900"

# Reduce expensive detail/review pressure after search succeeds.
$env:CAPTURE_ATTENDANCE = "0"
$env:MAX_REVIEWS_PER_BUSINESS = "50"
$env:REVIEW_DEPTH_CAP = "50"
$env:REVIEW_FETCH_MAX_SECONDS = "90"
$env:REVIEW_SCROLL_MAX_SECONDS = "600"

# Prefer visible operator-controlled browser for CAPTCHA observability.
$env:HEADLESS = "0"
```

Do not set `MAX_REVIEWED_BUSINESSES_PER_RUN` for the first controlled retry unless the operator explicitly accepts biased review coverage. If later needed to avoid repeated review throttling, set it only in a separate follow-up plan and record the confidence impact.

### Stage 1 - Dry-Run Gate

Run the dry-run with the exact env block above:

```powershell
python scraper/scraper.py --dry-run --region yunusobod --categories restaurants
```

Required dry-run observations:

- `business_queries: 42`;
- category line shows `restaurants queries=42`;
- checkpoint path includes `<run_tag>`;
- output prefix includes `<run_tag>`;
- dry-run states browser and Yandex network are skipped.

Stop before live run if any required observation fails. Do not proceed with a default checkpoint, a reused tag, an unexpected region/category, or a query count other than 42.

### Stage 2 - Fresh Isolated Live Attempt

This command is for the future approved live retry, not for planning work:

```powershell
$logBase = "runs/yandex/bizmap_yunusobod_restaurants_$tag"
python -u scraper/scraper.py --region yunusobod --categories restaurants `
  1> "$logBase.stdout.log" `
  2> "$logBase.stderr.log"
$LASTEXITCODE
```

Run controls:

- Keep the same `<run_tag>` and `CHECKPOINT_FILE` for the whole controlled run.
- Do not delete or overwrite the isolated checkpoint.
- Do not switch to the default checkpoint.
- Do not change `OUTPUT_RUN_TAG` between initial run and resumes.
- Keep stdout/stderr logs for every attempt.
- Record the process exit code, start time, finish time, and cooldown decision.

Interpretation:

- exit code `0`: inspect output files and run validation gates;
- soft-block exit: stop, keep checkpoint/logs, cool down before resume;
- CAPTCHA exit: stop and report, do not keep hammering;
- language mismatch or Chrome incompatibility exit: stop and report environment issue;
- any other nonzero exit: stop, inspect logs/checkpoint, and do not immediately retry.

### Stage 3 - Cooldown Resume

Only resume after the cooldown rule has been satisfied, and only with the same env block, same `<run_tag>`, and same `CHECKPOINT_FILE`.

```powershell
$attempt = "<resume01>"
$logBase = "runs/yandex/bizmap_yunusobod_restaurants_${tag}_$attempt"
python -u scraper/scraper.py --region yunusobod --categories restaurants `
  1> "$logBase.stdout.log" `
  2> "$logBase.stderr.log"
$LASTEXITCODE
```

Cooldown and max-attempt rules:

- After first soft-block exit, wait at least 12 hours before one resume.
- After second soft-block exit on the same `<run_tag>`, wait at least 24 hours before one final resume.
- Stop after 3 total soft-block exits for the same `<run_tag>`.
- Stop immediately if the first dense query still cannot complete after the second live attempt.
- Stop if logs show repeated tile-collapse signatures, constant low tile yields after an initial peak, or CAPTCHA.
- Stop if no new `done_searches`, `all_data`, or export files appear across two consecutive attempts.
- Stop if failed query state accumulates; do not raise `MAX_QUERY_ATTEMPTS` to push through throttling.

Because the current CLI has no query-level batching, do not attempt partial query subsets. The controlled substitute is checkpointed resume with long cooldowns while preserving the full 42-query category plan.

### Stage 4 - Post-Run Artifact Gate

Before running the BizMap validator, these files must exist for the same `<run_tag>`:

- `local_yandex_scraper/runs/yandex/yandex_maps_yunusobod_<run_tag>.json`
- `local_yandex_scraper/runs/yandex/yandex_maps_yunusobod_<run_tag>_restaurants.json`
- `local_yandex_scraper/runs/yandex/yandex_maps_yunusobod_<run_tag>_restaurants_reviews.json`

Also keep for audit:

- `local_yandex_scraper/runs/yandex/checkpoint_yunusobod_<run_tag>.json`
- `local_yandex_scraper/runs/yandex/checkpoint_yunusobod_<run_tag>.json.reviews.jsonl`, if present
- all stdout/stderr logs for the same `<run_tag>`

Do not run the validator against missing files. Do not substitute old, test, staged, or 13-query exports.

Manual log/summary checks before validator:

- no soft-block warning in the successful attempt logs;
- no CAPTCHA;
- no broad tile failure pattern;
- no evidence that the run skipped the category because of an old exported-category checkpoint;
- summary/business/review files all share the same parser run ID;
- the summary reports total/completed query counts consistent with 42 and no failed or pending queries.

## Validator Rerun Command

Run from the BizMap project workspace after the fresh files exist:

```powershell
$tag = "<YYYY-MM-DD_HH-MM-SS_bizmap42_controlled>"
python tools/validation/validate_yandex_export.py `
  --summary "local_yandex_scraper/runs/yandex/yandex_maps_yunusobod_$tag.json" `
  --businesses "local_yandex_scraper/runs/yandex/yandex_maps_yunusobod_${tag}_restaurants.json" `
  --reviews "local_yandex_scraper/runs/yandex/yandex_maps_yunusobod_${tag}_restaurants_reviews.json" `
  --expected-region-key yunusobod `
  --expected-category restaurants `
  --min-total-search-queries 42 `
  --reject-test-runs `
  --selection-note "Fresh controlled 42-query yunusobod/restaurants retry using isolated checkpoint/output tag." `
  --json-output "docs/ai/data/yandex-fresh-export-validation-result_$tag.json" `
  --markdown-report "docs/ai/data/yandex-fresh-export-validation-report.md" `
  --fail-on-blockers
```

Pass/fail interpretation:

- `ready_for_raw_handoff`: no blockers or warnings. Proceed only after path sanitation and source-use review.
- `ready_with_warnings`: no blockers, but warnings remain. Parent must decide whether warnings are acceptable for raw handoff; do not use warnings-heavy review/attendance signals for scoring without explicit waiver.
- `not_ready` or validator exit code `2`: blockers exist. Do not use the export for raw handoff, scoring, or report generation.
- Missing files: validator should not be run; report `not_run_blocked_no_export`.

The validator protects 42-query coverage by checking minimum total search queries, failed/pending query counts, total/completed mismatch, region/category, test-run rejection, ID uniqueness, joins, coordinate plausibility, schema coverage, and path hygiene warnings.

## What Not To Do

- Do not run any live scraper/export during planning work.
- Do not reuse `checkpoint_yunusobod.json` for the fresh controlled run.
- Do not reuse the old 13-query export as current Phase 0 evidence.
- Do not lower `--min-total-search-queries 42`.
- Do not edit scraper code, config, selectors, secrets, or dependencies to force a run through.
- Do not delete checkpoints/logs/old artifacts as part of this plan.
- Do not run live canary, browser smoke, Selenium, or network checks from this planning task.
- Do not use `yunusobod_test`, `yunusobod_mahalla`, or staged corridor artifacts as substitutes for district-scale `yunusobod/restaurants`.
- Do not reduce `MAX_RESULTS_PER_QUERY` to make the run lighter; that weakens search coverage.
- Do not immediately retry after a soft block.
- Do not run supervisor for this one-off controlled retry unless a separate supervisor-specific plan sets isolated checkpoint/output behavior.
- Do not copy absolute local path strings from scraper summaries/logs into committed docs or raw handoff.
- Do not copy any secret/config values.
- Do not commit this planning output unless the user separately asks for commit work.

## Assumptions

- Future live execution will be separately approved by the parent/user because this pass is planning only.
- Runtime env overrides are acceptable because they do not edit scraper code or config and are already supported by the scraper.
- A fresh 42-query export can be valid even with capped per-business review depth, but review coverage warnings may reduce confidence for review-pain analysis.
- Query-level batching is not available without config/code changes, so checkpointed resume plus cooldown is the cleanest no-code way to preserve 42-query coverage.
- Attendance is optional for this retry and should stay disabled unless a later owner plan validates its cost and coverage.
- The BizMap validator is the authority for current export readiness, but it does not fully prove live-source legal usability or final district polygon membership.

## Risks and Unresolved Questions

- Live Yandex throttling may persist despite long cooldowns.
- The first dense tiled query may remain blocked, preventing any fresh export.
- Tile-level failures can weaken coverage even when the summary reaches 42 completed queries; logs/search_stats must still be reviewed.
- Capped review depth may create review-coverage warnings or bias zone-level pain analysis.
- Attendance/activity remains unproven at district scale.
- Export metadata may still contain absolute local paths and must be sanitized before raw handoff.
- Source-use/legal status for Yandex-like data remains unresolved outside this run plan.
- Current scraper output still lacks some desired raw-layer provenance fields such as `source_signature` and `raw_record_ref`; downstream wrapper or exporter changes may be needed later.

## Checks Run

Project context read:

- `AGENTS.md`
- `docs/ai/current-state.md`
- `docs/ai/INDEX.md`
- `docs/ai/data/yandex-source-inventory-and-preprocessing-contract.md`
- `docs/ai/data/yandex-parser-logic-validation.md`
- `docs/ai/data/yandex-current-export-validation-report.md`
- `docs/ai/data/yandex-fresh-export-validation-report.md`
- `tools/validation/README.md`

Read-only scraper inspection:

- Listed `local_yandex_scraper/` files.
- Checked scraper worktree status read-only; pre-existing modified/untracked files were not touched.
- Ran `python scraper/scraper.py --help`.
- Ran `python scraper/scraper.py --dry-run --region yunusobod --categories restaurants`; result confirmed 42 business queries and skipped browser/network.
- Inspected scraper CLI, runtime config, settings/env knobs, region config, tiling, checkpoint, export, search, review capture, soft-block, pacing, driver rotation, scheduler/supervisor, and run-next-category code.
- Inspected current `yunusobod/restaurants` config summary: 42 queries, 13 dense queries, 4x4 tiling, zoom 15.
- Ran non-live pure tests:

```text
python -m pytest -q tests/test_scraper_cli.py tests/test_region_config.py tests/test_tiling.py tests/test_soft_block.py tests/test_pacing.py tests/test_checkpoint_jsonl.py tests/test_checkpoint_durability.py tests/test_supervisor.py
```

Result: 75 passed.

Validator inspection:

- Ran `python tools/validation/validate_yandex_export.py --help`.
- Inspected validator readiness verdicts and blocker checks for total/failed/pending/completed query counts.

Not run:

- no live scraper/export;
- no browser/Selenium;
- no network/live canary;
- no dependency install;
- no migration;
- no destructive command;
- no commit.

## Files Touched

- Created `docs/ai/data/yandex-controlled-run-plan.md`.

## Logical Next Step

After a sufficient cooldown and explicit approval for live source access, the Yandex run operator should execute Stage 1 dry-run with a new isolated `<run_tag>`. Only if the dry-run confirms 42 queries, custom checkpoint, and custom output prefix should the operator proceed to the controlled live attempt and then run the BizMap validator after all three fresh export JSON files exist.
