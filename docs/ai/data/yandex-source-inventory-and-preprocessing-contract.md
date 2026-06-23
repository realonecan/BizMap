# Yandex Source Inventory and Preprocessing Contract

Last updated: 2026-06-23

Owner role: Yandex Data Owner Synthesis
Status: Phase 0C owner contract draft from prior observed facts; no fresh scraper inspection in this pass.

## Scope

This contract covers Yandex-like source data for the Yunusobod quick-service pilot:

- `raw_businesses`
- `raw_reviews`
- `raw_yandex_attendance`, only if attendance/activity data is present and legally usable

It does not define final eatery taxonomy, H3/grid generation, geospatial joins, scorecard formulas, report prompts, or LLM wording.

Sanitized source signature:

- `local_yandex_scraper/`

Do not write real absolute scraper paths into shared docs.

## Fact Basis

Observed prior owner-pass facts, recorded here without re-inspecting the scraper:

- `local_yandex_scraper/` is a separate Python repository with tests plus export/runtime modules.
- Repository structure was observed to include scheduler, exports, quality checks, dedupe, reviews, business details, and activity-related modules or tests.
- Configuration was observed for Yunusobod, Yunusobod test, and staged dense corridor/district coverage with expanded food/eatery queries.
- Configuration labels/queries showed mojibake risk.
- Export/runtime support appeared to include stable `business_id`, `review_id`, `yandex_org_id`, coordinates, ratings, review data, business details, attendance blob, and quality flags.
- `runs/yandex`-style outputs were observed for Yunusobod/Yunusobod_test, including a restaurants dataset and reviews.
- One observed Yunusobod live export had 712 filtered businesses and 4694 reviews, with coordinates and org IDs filled.
- An older export had `review_coverage` null even though code may compute coverage via `text_reviews_total`.

Unknowns:

- Current export schema must be revalidated before parser implementation.
- Current source terms/use rights are not documented here.
- Attendance/activity field shape and coverage are not confirmed stable.

## Current Parser/Export Capabilities

Treat these as observed capabilities, not guaranteed API contracts:

- Business export with source identifiers, names, coordinates, categories/labels, ratings, review counts, business details, and quality flags.
- Review export with review identifiers, business linkage, text/rating/date-like fields where available, and source metadata.
- Possible attendance/activity export or blob attached to business detail output.
- Dedupe/quality-check support exists in the scraper repository, but downstream must not assume dedupe is complete without raw-layer QA.
- Scheduler/export modules suggest repeatable runs are possible, but exact run metadata requirements must be enforced downstream.

## Raw Dataset Contract: `raw_businesses`

Purpose: source-shaped Yandex business records for competitors, demand proof, chains, and downstream subtype mapping.

Required fields:

- `source`: constant source family value, e.g. `yandex_like`.
- `source_signature`: `local_yandex_scraper/`.
- `extract_run_id` or equivalent run identifier.
- `extracted_at` or scrape/export timestamp.
- `business_id`.
- `yandex_org_id`.
- `name`.
- `latitude`.
- `longitude`.
- At least one category/type/query/label field from the source export.
- `raw_record_ref` or preserved raw payload reference.

Required when available:

- `rating`.
- `review_count` / `text_reviews_total` / equivalent source review total.
- `address`.
- `opening_hours`.
- `phone` or contact presence flag.
- `url` or source URL.
- delivery/takeaway/seating signals.
- quality flags from the scraper.
- business detail fields.
- attendance/activity blob reference.

Blocking conditions:

- Missing `business_id` or `yandex_org_id` for most rows.
- Missing or invalid coordinates for most rows.
- Coordinates not plausibly in Tashkent/Yunusobod source extent.
- Missing run timestamp/provenance.
- No usable category/type/query/label field.
- Export cannot distinguish current Yunusobod run from older/test runs.

Warning conditions:

- Mojibake in category labels, search queries, names, or addresses.
- Duplicate `business_id` or duplicate `yandex_org_id` with conflicting coordinates.
- Bbox-only inclusion without downstream polygon filter.
- Very old `extracted_at` for businesses used in current pilot.
- Sparse detail fields, missing opening hours, or missing delivery/takeaway flags.

## Raw Dataset Contract: `raw_reviews`

Purpose: source-shaped review records linked to raw businesses for aggregate pain/opportunity analysis and confidence/freshness checks.

Required fields:

- `source`.
- `source_signature`: `local_yandex_scraper/`.
- `extract_run_id` or equivalent run identifier.
- `extracted_at` or scrape/export timestamp.
- `review_id`.
- `business_id` or `yandex_org_id` sufficient to join to `raw_businesses`.
- Review text field, or explicit empty/null text marker if the row represents a non-text review.
- Review date/timestamp if available.
- Rating if available.
- `raw_record_ref` or preserved raw payload reference.

Blocking conditions:

- Review rows cannot be joined to known raw businesses.
- Missing `review_id` for most rows.
- Missing provenance/run timestamp.
- Export mixes incompatible runs without run IDs.

Warning conditions:

- Review text/date/rating sparse or absent.
- Duplicate `review_id`.
- Review count materially inconsistent with business-level `text_reviews_total` / source review totals.
- Review language/script/encoding corruption.
- Reviews are stale relative to business export.

## Raw Dataset Contract: `raw_yandex_attendance`

Purpose: preserve Yandex-like attendance/activity rhythm for demand/activity features if available and usable.

Status: conditional. Attendance/activity support was observed as a possible blob/module capability, but stable schema and coverage are Unknown.

Required fields if materialized:

- `source`.
- `source_signature`: `local_yandex_scraper/`.
- `extract_run_id`.
- `extracted_at`.
- `business_id` or `yandex_org_id`.
- Original attendance/activity payload or normalized source-shaped time buckets.
- Coverage/availability flag.
- `raw_record_ref` or preserved raw payload reference.

Blocking conditions:

- Attendance rows cannot join to raw businesses.
- Payload shape cannot be preserved.
- Source-use rights or technical provenance are unclear for intended use.

Warning conditions:

- Attendance exists for only a biased subset of businesses.
- Activity buckets are relative/opaque and cannot be compared across businesses without validation.
- Activity data is stale or captured across inconsistent time windows.

## Category and Subtype Mapping Risks

Yandex-like categories, search queries, and labels must not be treated as the final BizMap eatery taxonomy.

Risks for quick-service / street-food / eatery detection:

- Restaurants, cafes, fast food, bakeries, coffee shops, delivery-only kitchens, canteens, and national-food venues may overlap.
- Expanded food/eatery queries improve recall but can pull in indirect competitors and non-eatery POIs.
- Mojibake can break category matching and create silent false negatives.
- Chain names and generic business names can be confused.
- Source categories may not reveal seating, takeaway, price level, or service model.

Preprocessing should emit source-level subtype candidates and uncertainty flags only. Final profile mapping belongs to the shared taxonomy/normalization layer.

## Chain Detection Candidates and Limits

Candidate signals:

- Repeated normalized business names.
- Shared brand tokens across multiple `yandex_org_id` values.
- Source categories plus name patterns.
- Multiple locations with similar details/contact/url where available.

Limits:

- Name matching alone is not enough for chain classification.
- Transliteration, abbreviations, branch names, and mojibake can split one brand into many forms.
- Generic names can create false chain positives.
- Chain presence should be passed downstream as candidate evidence with confidence, not as a hard label unless later validated.

## Review Coverage and Freshness Requirements

Before Phase 0 scoring/report generation:

- Rerun or validate against the current scraper/export version because an older export had `review_coverage` null.
- Confirm business-level source review total fields, especially `text_reviews_total` or equivalent.
- Compute review coverage as review rows available divided by source text-review total where both sides exist.
- Preserve null coverage when required totals are unavailable; do not convert null to zero.
- Flag businesses with high source review totals but missing review rows.
- Record export freshness for businesses and reviews separately.

Blocking conditions:

- No reliable way to link reviews to businesses.
- No review export for the selected pilot run and no parent waiver.

Warning conditions:

- Coverage cannot be computed for a material share of businesses.
- Reviews are older than business export by an unexplained interval.
- Review text volume is too sparse for zone-level pain analysis.

## Boundary and Geometry Rules

- Bbox filtering is not sufficient for Yunusobod pilot inclusion.
- Downstream geospatial normalization must polygon-filter businesses against the accepted Yunusobod boundary.
- Source preprocessing may validate coordinate plausibility but must not decide final district membership.
- Preserve businesses near the district edge with flags; edge effects should lower confidence where outside-district catchment coverage is missing.

## Handoff to Normalization and Scorecard

The Yandex source owner hands off:

- Source-shaped raw business, review, and attendance/activity records.
- Provenance and run metadata.
- Deduplication candidates and quality flags.
- Subtype/category candidate fields with uncertainty.
- Chain candidate signals with limitations.
- Review coverage/freshness metrics or nulls with reasons.

Do not include:

- Suitability formulas.
- Final score weights.
- LLM report prompts.
- Claims that missing competitors imply opportunity.
- Final district membership before polygon filtering.

## Assumptions

- The observed Yunusobod live export count, 712 filtered businesses and 4694 reviews, is useful as a reference check but not a parser invariant.
- The current scraper can produce a fresh Yunusobod export with comparable provenance fields.
- `business_id`, `review_id`, and `yandex_org_id` are stable enough for raw-layer linking after validation.
- Attendance/activity data may be optional; absence should lower confidence only if the scorecard expects that signal.

## Risks and Unresolved Questions

- Source-use/legal restrictions for Yandex-like data remain unresolved.
- Current export schema may differ from prior observed facts.
- Mojibake can corrupt category and subtype mapping.
- Bbox-based scraper coverage can include outside-district businesses and miss edge cases.
- Review coverage may be stale/null until rerun on current scraper version.
- Attendance/activity may be too sparse or opaque for reliable comparison.
- Category mapping and chain detection require shared taxonomy decisions outside this owner contract.

## Checks Run

- Read required project docs only: `AGENTS.md`, `docs/ai/current-state.md`, `docs/ai/INDEX.md`, `docs/ai/data/source-registry.md`, `docs/ai/data/pipeline-map.md`, and `docs/ai/owners/yandex-data-owner.md`.
- Confirmed this contract file did not already exist before creation.
- Did not inspect `local_yandex_scraper/` or any real local scraper path.
- Did not run parser, scraper, schema, or data validation tests.

## Logical Next Step

Parent should review this owner contract, then assign a parser/implementation agent only after deciding the shared local processing format/runtime and approving a fresh current-version Yandex export validation plan.
