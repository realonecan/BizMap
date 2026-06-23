# Yandex Parser Logic Validation

Last updated: 2026-06-23

Owner role: Yandex Parser Validation Owner
Status: owner-owned validation note from read-only local scraper inspection. No real scrape/network job was run.

## Scope and Sanitized Inspected Signatures

Inspected sanitized source signature:

- `local_yandex_scraper/`

This note validates the current local Yandex scraper/export logic for BizMap Phase 0 readiness. It covers repository structure, entrypoints, parser/export flow, Yunusobod/Tashkent configuration, observed output schemas, sample artifact counts, QA utilities, dedupe logic, encoding risk, bbox vs polygon filtering, and config/secret risks.

Do not copy real absolute local paths from scraper metadata into shared docs or downstream raw records. Current exported payloads include absolute `config_file`, `businesses_file`, `reviews_file`, and output/checkpoint paths in summaries and dry-run output. Downstream handoff must sanitize those into `local_yandex_scraper/` plus relative artifact references.

Work classification: owner-owned source/domain validation output. This pass updated only this note and did not edit scraper code or shared memory.

## Files and Components Inspected

Static code/config/docs inspected under `local_yandex_scraper/`:

- `README.md`
- `docs/ARCHITECTURE.md` headings/flow references only; file is locally modified, so code/output were treated as stronger evidence.
- `.gitignore`
- `.env.example`
- `docker-compose.yml`
- `config/regions.json`
- `scraper/scraper.py`
- `scraper/runtime.py`
- `scraper/region_config.py`
- `scraper/settings.py`
- `scraper/search.py`
- `scraper/extract.py`
- `scraper/export.py`
- `scraper/mvp_outputs.py`
- `scraper/schema_validation.py`
- `scraper/identity.py`
- `scraper/dedupe.py`
- `scraper/quality.py`
- `scraper/quality_monitor.py`
- `scraper/classify.py`
- `scraper/tiling.py`
- `scraper/adaptive_tiling.py`
- `scraper/checkpoint.py`
- `scraper/reviews.py`
- `scraper/business_details.py`
- `scraper/json_detail.py`
- `scraper/encoding_repair.py`
- `scraper/reporting.py`
- `scheduler/supervisor.py` via environment/config search only.
- `scripts/validate_mvp_outputs.py`
- `scripts/repair_yandex_encoding.py`
- `scripts/backfill_exported_categories.py`
- relevant `tests/test_*.py` for config, tiling, identity, dedupe, quality, export, schema validation, reviews, attendance, encoding repair, reporting, and quality monitoring.

Observed local artifacts inspected read-only by metadata/schema/counts:

- `runs/yandex/yandex_maps_yunusobod_2026-06-02_15-31.json`
- `runs/yandex/yandex_maps_yunusobod_2026-06-02_15-31_restaurants.json`
- `runs/yandex/yandex_maps_yunusobod_2026-06-02_15-31_restaurants_reviews.json`
- `runs/yandex/yandex_maps_yunusobod_test_2026-06-04_14-31.json`
- `runs/yandex/yandex_maps_yunusobod_test_2026-06-04_14-31_restaurants.json`
- `runs/yandex/yandex_maps_yunusobod_test_2026-06-04_14-31_restaurants_reviews.json`
- `runs/yandex/checkpoint_yunusobod.json`
- `runs/yandex/checkpoint_yunusobod_test.json`
- `runs/yandex/checkpoint_yunusobod_mahalla.json`
- `runs/yandex/checkpoint_yunusobod_mahalla.json.reviews.jsonl`

Local scraper worktree note:

- The scraper repo has unrelated local modified/untracked files. They were not edited.
- The BizMap repo worktree was clean before this note update.

## Parser and Export Flow as Currently Implemented

Entrypoints:

1. `scraper/scraper.py` is the main CLI entrypoint.
2. `scheduler/supervisor.py` runs long supervised jobs by spawning the scraper CLI per region/category.
3. `scheduler/backfill_reviews.py` is a legacy one-off review backfill helper.
4. `scripts/validate_mvp_outputs.py` validates the Tashkent MVP output shape and writes a validation report if run.
5. `scripts/repair_yandex_encoding.py` writes repaired copies for hardcoded Tashkent MVP artifacts if run.
6. `scraper/live_canary.py` / `scripts/yandex_live_canary.py` are live/browser canary paths; they were not run.

Runtime/config flow:

1. `configure_runtime()` loads `config/regions.json`.
2. It resolves the active region, bbox, search city, search plan, POI plan, parser run ID, output prefix, and checkpoint file.
3. `--dry-run` validates config/imports/output planning without starting Chrome or contacting Yandex.
4. Non-dry runs load checkpoint state, create a Selenium/undetected-chromedriver driver, run searches, enrich org pages, scrape reviews, save checkpoints, and export JSON.

Collection flow:

1. Search queries come from the configured region/category.
2. Dense queries may use configured static tiling over the region bbox.
3. Search snippets produce preliminary rows with category/query/name/address/rating/review count/href.
4. Detail enrichment opens each org page and fills coordinates, contact fields, website/social links, opening status/hours, services/products/features, price/menu, photos, branch count, chain candidate, and optional attendance.
5. Review capture opens the review URL, tries JSON/XHR capture plus DOM fallback, records review rows, and updates business-level review totals/aspects/rating distribution when available.
6. Checkpoints store business rows in `all_data`; reviews are persisted through a JSONL sidecar to avoid rewriting the full review list.

Export flow:

1. `export_results()` filters raw rows/reviews to selected export categories.
2. `dedupe_rows()` merges business rows.
3. `dedupe_reviews()` deduplicates review rows.
4. `apply_city_filter()` keeps rows with `city_status == in_town_bbox` by default.
5. `build_business_records()` and `build_review_records()` shape source records into exported JSON.
6. Per-category business/review JSON files are written atomically.
7. A combined summary JSON is written separately.
8. After successful category export, `export_and_prune_category()` removes that category's rows from checkpoint. A completed checkpoint can therefore have `all_data: 0` even though exported files contain the data.

Boundary behavior:

- Current inclusion is bbox-based, not polygon-based.
- `city_status == in_town_bbox` means inside configured rectangular bbox, not inside the accepted Yunusobod district polygon.
- BizMap Phase 0 must polygon-filter exported points in geospatial normalization before H3/micro-zone scoring.

## Current Configuration Observations

Current `yunusobod` restaurants config:

- `search_city`: `Ташкент`
- bbox is a rectangular Yunusobod search extent, not a district polygon.
- category: `restaurants`
- current query count: 42
- static tiling: 4x4 grid at zoom 15 for 13 dense queries.
- dense queries: `ресторан`, `кафе`, `кофейня`, `пиццерия`, `фастфуд`, `быстрое питание`, `столовая`, `restaurant`, `cafe`, `coffee`, `restoran`, `kafe`, `pizza`.
- broader non-dense queries include `чайхана`, `ошхона`, `плов`, `шашлык`, `шашлычная`, `бургер`, `бургерная`, `пекарня`, `кондитерская`, `выпечка`, `десерты`, `суши`, `роллы`, `бар`, `доставка еды`, `национальная кухня`, and English/Uzbek/Latin variants such as `bakery`, `pastry`, `dessert`, `sushi`, `bar`, `fast food`, `oshxona`, `choyxona`, `milliy taomlar`, `qandolat`, `shirinliklar`, `nonvoyxona`, `pitsa`.

Current `yunusobod_test` config:

- smaller bbox around a test area.
- 3 restaurant queries.
- 2x2 static tiling at zoom 16 for `cafe` and `restaurant`.

Current `yunusobod_mahalla` staged config:

- small dense corridor bbox, not a mahalla/district polygon.
- same 42-query restaurant list as `yunusobod`.
- 2x2 static tiling at zoom 16 for the same 13 dense queries.

Current `tashkent` config:

- city-level Tashkent bbox.
- default business categories still include restaurants with only 2 restaurant/cafe queries.
- Tashkent MVP stable output paths are hardcoded only for `educational_centers`; they do not generalize to Yunusobod restaurants.
- Tashkent POI plan exists for schools, kindergartens, universities, transport stops, markets/malls, banks/ATMs, healthcare, hotels, restaurants/cafes, government offices, parks, gyms, entertainment, and parking.

Important drift:

- The inspected completed Yunusobod export from 2026-06-02 used 13 restaurant queries.
- Current dry-run for `yunusobod/restaurants` plans 42 business queries.
- The completed 712-business export is therefore not a current-version full-plan export and must not be treated as the current Phase 0 parser invariant.

## Current Observed Output Schemas and Sample Datasets

### Completed Yunusobod Restaurants Export

Observed sample run:

- `parser_run_id`: `yandex_maps_yunusobod_2026-06-02_15-31`
- status: `completed`
- category: `restaurants`
- total search queries: 13
- completed search queries: 13
- raw business count: 1197
- deduped business count: 1082
- duplicates removed: 115
- filtered out by bbox/city filter: 370
- exported businesses: 712
- exported reviews: 4694

Business record fields observed:

- Identity/provenance: `business_id`, `source`, `yandex_org_id`, `region_key`, `region_name`, `city`, `category`, `category_label`, `search_query`, `matched_queries`, `duplicate_sources`, `first_seen_query`, `last_seen_query`, `parser_run_id`, `scraped_at`, `source_url`.
- Location/page: `name`, `normalized_name`, `address`, `lat`, `lon`, `city_status`, `href`, `reviews_page_url`.
- Rating/reviews: `rating`, `rating_raw`, `rating_count`, `rating_count_raw`, `review_count`, `review_count_raw`, `scraped_review_count`.
- Details: `subcategory`, `phone`, `phone_raw`, `phone_display`, `phone_display_values`, `phones`, `website`, `social_links`, `photos_count`, `photos_count_raw`, `business_status`, `is_open_now`, `is_temporarily_closed`, `is_permanently_closed`, `working_hours_raw`, `is_24_7`, `weekend_open`, `services_raw`, `products_raw`, `features_raw`, `price_raw`, `menu_url`, `has_delivery`, `branch_count`, `brand_name`, `is_chain`.
- QA: `data_quality_flags`.

Business field fill in completed export:

- `business_id`: 712/712; duplicate count 0.
- `yandex_org_id`: 712/712; duplicate count 0.
- coordinates: 712/712.
- `city_status`: 712/712 `in_town_bbox`.
- `rating`: 682/712.
- `review_count`: 692/712.
- `reviews_page_url`: 712/712.
- `working_hours_raw`: 712/712.
- `phone`: 534/712.
- `website`: 264/712.
- `data_quality_flags`: non-empty for 478/712.
- `subcategory`: 0/712.
- `text_reviews_total`: 0/712.
- `review_coverage`: 0/712.
- `attendance`: 0/712.
- `aspect_tags`: 0/712.
- `rating_distribution`: 0/712.

Review record fields observed:

- `review_id`, `business_id`, `source`, `yandex_org_id`, `region_key`, `region_name`, `city`, `category`, `category_label`, `search_query`.
- `business_name`, `business_address`, `business_href`, `business_lat`, `business_lon`, `reviews_page_url`.
- `review_index`, `review_author`, `review_date`, `review_rating`, `review_rating_raw`, `review_text`, `review_language`, `scraped_at`, `parser_run_id`.

Review field fill in completed export:

- `review_id`: 4694/4694; duplicate count 0.
- `business_id`: 4694/4694.
- `yandex_org_id`: 4694/4694.
- `business_lat`/`business_lon`: 4694/4694.
- `review_date`: 4694/4694.
- `review_rating`: 4694/4694.
- `review_text`: 4694/4694.
- `parser_run_id`: 4694/4694.
- linked exported businesses: reviews cover 671 distinct business IDs.
- `yandex_review_id`: not exported.
- `review_capture_method`: not exported.
- `review_language`: 0/4694.

Completed-export caveats:

- The export lacks newer review-coverage/aspect/attendance fields.
- Review dates are source-shaped strings, not normalized dates.
- `source_signature` is absent.
- `raw_record_ref` is absent.
- `config_file` and category output path metadata contain absolute local paths.

### Newer Yunusobod Test Export

Observed sample run:

- `parser_run_id`: `yandex_maps_yunusobod_test_2026-06-04_14-31`
- status: `completed`
- category: `restaurants`
- total search queries: 3
- exported businesses: 18
- exported reviews: 850

Newer business fields present and populated in this small test export:

- `text_reviews_total`: 18/18.
- `review_coverage`: 18/18.
- `subcategory`: 18/18.
- `aspect_tags`: 18/18.
- `rating_distribution`: 17/18.
- `reviews_sorted_by_date`: present.
- `attendance`: 0/18.

This proves current code can emit newer review/aspect fields in some runs, but it does not prove district-scale coverage because the sample is a small test bbox.

### Staged Yunusobod Corridor Checkpoint

Observed staged checkpoint:

- `checkpoint_yunusobod_mahalla.json`
- `done_searches`: 2
- `all_data`: 45 rows
- `failed_searches`: 0
- `enriched_org_ids`: 45
- review sidecar lines: 340

Schema support observed in staged rows:

- 45/45 rows have `business_id`, `yandex_org_id`, coordinates, and nonzero `scraped_review_count`.
- 42/45 rows have `attendance`.
- 8/45 rows have `ratings_total`.
- 8/45 rows have `text_reviews_total`.
- 7/45 rows have `aspect_tags`.
- 8/45 rows have `rating_distribution`.
- 8/45 rows have `reviews_sorted_by_date`.

This checkpoint is not a district export:

- only 2 searches completed;
- no category export was produced;
- 35/45 rows are `outside_town_bbox` for the staged corridor bbox;
- it is useful to validate emerging schema support, not to score Yunusobod.

## Logic Risks, Bugs, and Code Smells

1. Bbox inclusion is not district inclusion.
   - Current scraper filtering is rectangular bbox plus address hints/exclusions.
   - Yunusobod Phase 0 needs polygon filtering against the accepted district boundary.

2. Current config and existing full export are out of sync.
   - Current `yunusobod/restaurants` plan has 42 queries.
   - The completed 712-business export has 13 completed queries.
   - Treating the old export as current would understate current query scope and duplicate/coverage behavior.

3. Export schema is not stable across samples.
   - Older completed export lacks `text_reviews_total`, `review_coverage`, `subcategory`, `aspect_tags`, `rating_distribution`, and `attendance`.
   - Newer small test export has several of these fields.
   - Phase 0 needs fresh schema validation on the exact export used for scoring.

4. Source-owner contract fields are not exported yet.
   - Current output has `source`, but not `source_signature`.
   - Current output has `scraped_at`/`generated_at`, but not a clearly named `extracted_at`.
   - Current output does not preserve `raw_record_ref`.
   - These gaps weaken raw-layer provenance unless filled by a downstream wrapper or exporter update.

5. Review provenance is partially lost at export.
   - `review_row_from_json()` can create `yandex_review_id` and `review_capture_method`.
   - `build_review_records()` does not export those fields.
   - Without them, downstream cannot audit JSON/XHR vs DOM fallback or source review IDs.

6. Review coverage is not ready from the completed district sample.
   - `review_coverage` and `text_reviews_total` are absent for 712/712 completed-export businesses.
   - Business-level `scraped_review_count` must be reconciled with review JSON row counts before confidence logic uses it.

7. Review dates are source-shaped.
   - Exported dates include relative labels and non-normalized date strings.
   - Freshness scoring needs a separate date-normalization layer with explicit unknown/relative-date handling.

8. Attendance/activity is conditional and uneven.
   - Attendance capture is gated by environment and widget availability.
   - Completed district export has none; staged corridor checkpoint has many attendance blobs but is not representative.
   - Attendance should be optional evidence until coverage and comparability are proven.

9. Chain detection is too weak for chain pressure.
   - `is_chain` is derived mainly from visible branch count.
   - `brand_name` is generally absent in inspected exports.
   - Chain pressure should be computed by a separate chain/taxonomy pass, not trusted directly from scraper detail fields.

10. Static tiling is used; adaptive tiling is not wired into production flow.
   - `adaptive_tiling.py` exists and has tests.
   - No production caller references `adaptive_leaves`, `plan_jobs`, or `JobLedger`.
   - Completeness still depends on configured static grids and cap warnings.

11. QA utilities are partial and not fully integrated.
   - `schema_validation.py` and `validate_mvp_outputs.py` are Tashkent MVP-oriented.
   - `quality_monitor.py` is pure and tested but not called by the main scraper/export path.
   - Yunusobod restaurant validation needs a dedicated harness or parameterized validator.

12. Encoding is not corrupted in inspected config/samples, but manual tooling can mislead.
   - Python JSON/codepoint checks and `encoding_repair` dry scan found zero changes in inspected config and sample JSONs.
   - PowerShell display showed mojibake-like text because of console/output encoding.
   - Manual QA should use UTF-8-aware checks rather than visual console output alone.

13. Export metadata leaks local path shape.
   - Payload metadata includes absolute local config/output paths.
   - This is not a secret by itself, but it violates project memory hygiene if copied into docs/raw handoff unchanged.

14. Secret/config handling is mostly contained, but alert secrets are environment-driven.
   - Only `.env.example` was present; no real `.env` file was read.
   - `.env`/`.env.*` are gitignored.
   - Telegram alert token/chat config exists via environment variables; do not copy values if present in a local runtime.

## Validation Checks Needed Before Using Outputs for Phase 0

Blocking checks for a fresh current-version Yunusobod restaurants export:

- Run identity:
  - one `parser_run_id` across summary, business export, review export, and optional report;
  - export generated timestamp present;
  - no mixed old/test/staged runs.
- Config/run scope:
  - confirm current query count and query list in the summary;
  - confirm dense query tiling plan was applied where expected;
  - record failed/pending queries and do not call the run complete if critical query groups failed.
- Required files:
  - summary JSON present;
  - restaurants business JSON present;
  - restaurants review JSON present;
  - optional checkpoint/report/attendance artifacts documented if used.
- Business schema:
  - required fields present for every row: `business_id`, `source`, `yandex_org_id`, `region_key`, `category`, `name`, `lat`, `lon`, `href`, `parser_run_id`, `scraped_at`, `source_url`;
  - add or downstream-wrap `source_signature: local_yandex_scraper/`;
  - add `raw_record_ref` or equivalent artifact row reference before raw-layer ingestion;
  - `business_id` and `yandex_org_id` unique or duplicates explicitly explained;
  - coordinates numeric and plausibly in Tashkent;
  - bbox filter count recorded but not treated as final district membership.
- Review schema:
  - `review_id` present and unique for most/all rows;
  - every review joins to an exported business by `business_id` or `yandex_org_id`;
  - export preserves `yandex_review_id` and `review_capture_method` when available, or records why absent;
  - review text/rating/date coverage measured;
  - date strings classified into normalized, relative, unknown, or invalid.
- Review coverage:
  - preserve `text_reviews_total` where available;
  - compute `review_coverage` against text-review totals, not rating totals;
  - keep null when denominator is unavailable;
  - reconcile business-level `scraped_review_count` with review export row count.
- Attendance/activity:
  - record whether `CAPTURE_ATTENDANCE` was enabled;
  - measure count with `attendance.has_data == true`;
  - validate payload shape and 24-slot arrays;
  - exclude or downweight when sparse/biased.
- Category/profile coverage:
  - preserve `search_query`, `matched_queries`, Yandex `subcategory`, and source category label;
  - flag records pulled by broad/indirect queries for taxonomy review;
  - do not map source categories directly to final BizMap eatery profile without taxonomy review.
- Encoding:
  - run UTF-8/codepoint-aware mojibake checks over config labels, names, addresses, subcategories, service fields, and review text;
  - repair only through an explicit reproducible step;
  - preserve raw text separately if repair is applied.
- Geospatial handoff:
  - produce raw points first;
  - polygon-filter against accepted Yunusobod boundary downstream;
  - flag edge businesses and bbox-only false positives;
  - do not use scraper bbox as H3/micro-zone inclusion truth.
- Path/provenance hygiene:
  - sanitize absolute local paths before committing docs or sharing raw metadata;
  - preserve source signature, source IDs, source URLs, scrape timestamps, and artifact-relative references.
- Source-use:
  - source-use/legal status must be resolved before storage/transformation beyond local validation.

## What Is Parser-Ready vs Still Draft

Parser-ready enough for raw-layer draft use after fresh validation:

- Business identity candidates: `business_id`, `yandex_org_id`, `href`, `source_url`.
- Business coordinates and bbox plausibility checks.
- Query/category provenance: `category`, `category_label`, `search_query`, `matched_queries`.
- Review identity and join fields: `review_id`, `business_id`, `yandex_org_id`.
- Basic source-level dedupe as a preprocessing candidate.
- Basic quality flags as raw QA hints.
- Opening-hours raw text as source-shaped detail, not normalized schedule.
- Rating/review-count fields as source-shaped metrics, subject to coverage checks.

Still draft / not parser-ready for Phase 0 scoring:

- District membership: bbox only; requires polygon filtering.
- Current district-scale output: existing full export is old 13-query schema, while current config is 42 queries.
- Review coverage: absent from completed district export and needs reconciliation on fresh output.
- Attendance/activity: optional and unproven at district scale.
- Review freshness: source-shaped dates need normalization.
- Aspect/pain tags: present in newer small test/staged artifacts, absent from completed district export.
- Chain pressure: scraper fields are too sparse for final chain signal.
- Category-to-eatery-profile mapping: broad query recall needs taxonomy review.
- Source-use/legal status: unresolved.
- Raw-layer provenance fields: `source_signature` and `raw_record_ref` need to be added or wrapped.

## Assumptions

- Local artifacts are useful evidence of recent scraper behavior but are not immutable parser contracts.
- The completed Yunusobod restaurants export is a sample dataset, not a final Phase 0 evidence source.
- A fresh controlled export can be produced later by a parent-approved workflow without changing scraper code in this owner pass.
- Selected pure tests validate helper behavior only; they do not prove scrape completeness, source legal usability, or live Yandex selector health.
- No real local secret values were present in inspected files; real `.env` files, if later added, must not be read into docs.

## Risks and Unresolved Questions

- Source-use/legal restrictions for Yandex-like data remain unresolved.
- Current scraper writes absolute local paths into exported metadata; BizMap docs/raw handoff must sanitize them.
- Existing completed Yunusobod export is stale relative to current 42-query config.
- Bbox filtering can include outside-district businesses and miss/keep edge cases incorrectly.
- Fresh current-version Yunusobod export may differ from both the completed 2026-06-02 export and staged/test artifacts.
- Review coverage and freshness are not ready for scoring until text-review totals and date normalization are validated.
- Attendance/activity may be unavailable, sparse, or biased by Yandex widget visibility.
- Existing validation scripts are Tashkent MVP-specific and need parameterization or a new Yunusobod restaurants validator.
- Checkpoint pruning after export can confuse validators that inspect only checkpoint state.
- JSON/XHR review provenance fields are generated in code but not exported by the current review export builder.
- Static tiling may still miss dense clusters if tiles hit source result caps; adaptive tiling is not integrated.

## Checks Run

Read required BizMap docs:

- `AGENTS.md`
- `docs/ai/current-state.md`
- `docs/ai/INDEX.md`
- `docs/ai/data/source-registry.md`
- `docs/ai/data/pipeline-map.md`
- `docs/ai/owners/yandex-data-owner.md`
- `docs/ai/data/yandex-source-inventory-and-preprocessing-contract.md`

Static/local scraper checks:

- Listed `local_yandex_scraper/` repository structure.
- Checked scraper git status read-only.
- Listed current ignored `runs/` artifacts.
- Read relevant scraper config/code/tests listed above.
- Parsed current `config/regions.json` with Python and checked actual Unicode codepoints for Tashkent/Yunusobod labels and queries.
- Loaded local JSON artifacts read-only and computed schema/count/linkage/fill summaries.
- Counted checkpoint rows and JSONL sidecar lines for relevant Yunusobod artifacts.
- Checked for local `.env*` files by name only; only `.env.example` was present.
- Searched code/config for environment-driven secret/config variables without copying secret values.
- Ran `encoding_repair` dry scan in memory over inspected config and sample JSONs; zero strings changed.

Dry-run smoke check:

```text
python scraper/scraper.py --dry-run --region yunusobod --categories restaurants
```

Result:

- exit code 0;
- business categories: 1;
- business queries: 42;
- browser skipped;
- Yandex network skipped.

Selected pure unit tests run under `local_yandex_scraper/`:

```text
python -m pytest -q tests/test_region_config.py tests/test_tiling.py tests/test_adaptive_tiling.py tests/test_identity.py tests/test_dedupe.py tests/test_quality.py tests/test_export.py tests/test_schema_validation.py tests/test_reviews.py tests/test_reviews_json.py tests/test_business_details.py tests/test_attendance_aspects.py tests/test_encoding_repair.py tests/test_reporting.py
```

Result:

- 111 passed.

Additional QA utility test:

```text
python -m pytest -q tests/test_quality_monitor.py
```

Result:

- 6 passed.

Not run:

- no real scrape;
- no Yandex/network job;
- no browser job;
- no live canary;
- no dependency install;
- no migration;
- no destructive command;
- no commit.

## Files Touched

- Updated `docs/ai/data/yandex-parser-logic-validation.md`.

## Logical Next Step

Parent should review this note, then assign a bounded implementation/validation task to create a Yunusobod restaurants export validator that runs on existing or fresh JSON exports without starting the scraper. After that validator exists, parent can approve a fresh controlled export plan if source-use constraints are acceptable.
