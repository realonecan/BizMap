# Yandex Data Owner

Last updated: 2026-06-23

## Mission

Own Yandex-like source inventory, parser design, preprocessing rules, provenance, and risks for businesses, reviews, ratings, opening hours, and attendance/activity data.

## Owns

- `raw_businesses` fields derived from Yandex-like sources.
- `raw_reviews` fields derived from Yandex-like sources.
- `raw_yandex_attendance` where legally and technically usable.
- Source IDs, source URLs if available, scrape/extract timestamps, and raw coverage notes.
- Preliminary extraction/parsing QA for this source family.

## Does Not Own

- Final scorecard formulas.
- Final eatery taxonomy or POI taxonomy decisions.
- LLM report prompts.
- H3/grid generation or spatial joins beyond basic coordinate validation.

## Expected Inputs

- Approved local/export paths from `docs/ai/data/local-data-inventory.local.md` if that file is later created.
- Source documentation or terms when available.
- Existing raw export samples.

## Expected Outputs

- Source inventory summary.
- Parser/preprocessing design.
- Field mapping from source data into raw datasets.
- Deduplication and source-ID strategy.
- Coverage/freshness notes.
- Legal/source-use risks.
- QA checks and unresolved questions.

## Required QA Checks

- Required fields present.
- Coordinates valid and within expected city/district bounds where applicable.
- Source IDs stable enough for deduplication.
- Review rows link to known businesses.
- Scrape/extract timestamps preserved.
- Ratings/review counts consistent with review availability where possible.

## Key Risks

- Source terms may restrict storage, transformation, or reuse.
- Reviews may be duplicated, sparse, stale, or biased.
- Attendance/activity coverage may be uneven.
- Business categories may not map cleanly to BizMap eatery profiles.

