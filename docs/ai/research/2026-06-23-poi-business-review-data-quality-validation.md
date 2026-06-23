# Research: POI, Business, Review, and Activity Data Quality Validation

Date: 2026-06-23
Owner: Research agent
Status: Draft for parent review

## Scope

This note covers data-quality and validation checks needed before BizMap uses scraped or API-like local business, POI, review, rating, opening-hours, and attendance/activity data in location intelligence scoring.

Focus is BizMap Phase 0: Yunusobod, Tashkent, quick-service pilot scoring with deterministic evidence and separate confidence reporting. This note does not cover source licensing/legal analysis, final score weights, scraper implementation, or parser code.

## Sources Used

- GOV.UK Government Data Quality Hub, "Meet the data quality dimensions": https://www.gov.uk/government/news/meet-the-data-quality-dimensions
- Statistics Canada, spatial data quality reference for lineage, positional accuracy, attribute accuracy, logical consistency, and completeness: https://www150.statcan.gc.ca/n1/pub/92-500-g/2012001/qual-eng.htm
- PostGIS `ST_IsValid` geometry validity documentation: https://postgis.net/docs/ST_IsValid.html
- H3 `polygonToCells` region documentation: https://h3geo.org/docs/api/regions/
- Overture Maps Places guide and schema, including source metadata, confidence, release paths, and update fields: https://docs.overturemaps.org/guides/places/ and https://docs.overturemaps.org/schema/reference/core/source_item/
- Overture Maps GERS documentation for cross-system geospatial entity matching: https://docs.overturemaps.org/gers/
- Overture Maps 2026-03-18 release notes showing schema/category deprecation and timestamp changes: https://docs.overturemaps.org/blog/2026/03/18/release-notes/
- Google Places API Place Details and migration documentation for place IDs, business status, ratings, reviews, opening hours, and field-name drift: https://developers.google.com/maps/documentation/places/web-service/place-details and https://developers.google.com/maps/documentation/places/web-service/legacy/migrate-response
- Google Maps user-generated content policy for fake engagement and rating manipulation risks: https://support.google.com/contributionpolicy/answer/7400114?hl=en
- OpenStreetMap `opening_hours` specification and Overture OpeningHours schema: https://wiki.openstreetmap.org/wiki/Key:opening_hours/specification and https://docs.overturemaps.org/schema/reference/core/scoping/opening_hours/
- SafeGraph Places schema for persistent POI IDs, monthly updates, open/closed dates, parent places, and polygon quality flags: https://docs.safegraph.com/docs/places
- Li et al. 2024, PLOS ONE, mobile-location-data bias across spatial, temporal, urbanization, demographic, and socioeconomic dimensions: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0294430
- Harvard Business School working paper "Fake It Till You Make It: Reputation, Competition, and Yelp Review Fraud" for review-manipulation incentives: https://www.hbs.edu/faculty/Pages/item.aspx?num=45151

## Findings

1. General data quality is not one check. The most reusable dimensions are accuracy, completeness, uniqueness, consistency, timeliness, and validity. For BizMap, a row can be valid JSON and still be unusable if it is stale, duplicated, outside the district, unjoinable, or biased.

2. Spatial data needs its own quality layer. Useful geospatial checks include lineage, positional accuracy, attribute accuracy, logical consistency, and completeness. For Phase 0 this means source/run lineage, coordinate plausibility, point-in-boundary checks, CRS discipline, topology validity for polygons, and explicit coverage gaps.

3. Schema drift is normal in API-like place data. Google renamed legacy fields such as `business_status` to `businessStatus`, `opening_hours` to `regularOpeningHours`, and `user_ratings_total` to `userRatingCount`. Overture is replacing `categories` with `basic_category` and `taxonomy`. BizMap should treat current export schema as an observed contract per run, not as a permanent invariant.

4. Provenance and update metadata are first-class fields, not audit extras. Overture source items include record IDs, update timestamps, and confidence; SafeGraph maintains persistent POI IDs and monthly update cadence. BizMap should preserve `extract_run_id`, `extracted_at`, source signature, source record IDs, raw payload references, and parser/schema version before normalizing.

5. Entity resolution is a scoring risk. A persistent source ID is preferred, but duplicates can still occur through repeated runs, alternate IDs, moved places, brand branches, kiosks inside malls, and scraper query overlap. Name-only dedupe can merge separate chain branches or split one place because of transliteration, branch suffixes, or mojibake.

6. Geospatial inclusion must not rely on bbox filtering. H3 `polygonToCells` uses centroid containment, so cells at district edges need explicit edge/catchment flags. Candidate cells and 500m catchments should use meter-based measurement, and raw businesses near the boundary should be preserved until downstream polygon filtering and edge-confidence logic run.

7. Reviews and ratings are weak signals unless volume, recency, coverage, and manipulation risk are measured. Google policy explicitly treats fake engagement, incentivized/biased reviews, unusual contribution patterns, and competitor attacks as quality threats. Research on review fraud shows businesses can have incentives to manipulate reviews, especially where reputation affects demand.

8. Star ratings should not be interpreted without review count and recency. A 4.8 rating from 5 reviews is not comparable to a 4.2 rating from 500 reviews. For Phase 0, ratings should be converted into zone-level evidence with volume and freshness flags, not treated as direct proof of customer satisfaction.

9. Opening hours are semantically complex. OSM `opening_hours` supports multiple rules, date ranges, holidays, modifiers, 24/7, and overnight ranges. API-like sources may expose current hours, regular hours, secondary hours, or text blobs. Missing hours must mean unknown, not closed.

10. Attendance/activity data is not a direct population count. Mobile/location-derived activity data can be biased by space, time, urbanization, demographics, and socioeconomic adoption. If a Yandex-like attendance payload is opaque or sparse, it can support a relative activity indicator only after coverage, time-window, and comparability checks.

11. Coverage bias is likely in query-driven scraping. Expanded food/eatery queries increase recall but also increase false positives. Narrow queries can miss indirect competitors, delivery-only kitchens, kiosks, bakeries, cafes, and local-language/transliterated names. Coverage should be reported by query, category candidate, H3 cell, and district edge status.

12. Confidence must report data quality separately from suitability. Missing reviews, missing attendance, stale opening hours, or weak category certainty should lower component confidence. They should not be silently imputed into the suitability score or converted into zeros.

## Recommended Validation Checks for BizMap Phase 0

### Run-Level Gates

- Require one explicit run manifest per source export: `source`, `source_signature`, `extract_run_id`, `extracted_at`, scraper/export version if available, query/config label, geography target, and raw output file references.
- Block scoring if a dataset mixes old/test/current runs without run IDs.
- Diff current export columns against the Yandex owner draft contract. New fields may be preserved, but missing critical fields require a parser-owner review.
- Record row counts as anomaly baselines only. Do not treat the prior 712 businesses / 4694 reviews as invariants.

### Business and POI Checks

- Required for any business row used in scoring: source, run ID, extracted timestamp, source record ID or stable business ID, name, latitude, longitude, at least one source category/query/label, and raw record reference.
- Validate latitude/longitude are numeric WGS84 coordinates and plausible for Tashkent before any district-specific filtering.
- Polygon-filter candidate businesses against the accepted Yunusobod boundary. Preserve outside/edge rows in a quarantine or edge layer; do not delete them before coverage analysis.
- Flag rows with missing, mojibake-corrupted, or low-information names/categories/addresses.
- Preserve raw source categories and emit only subtype candidates plus uncertainty. Raw Yandex-like categories are not the BizMap taxonomy.
- If business status/open/closed/moved fields exist, normalize them into explicit status and freshness flags. Closed or moved businesses should not count as active competitors unless parent explicitly approves a historical signal.

### Dedupe and Entity Resolution Checks

- Enforce uniqueness reports for `business_id`, `yandex_org_id`, and source URL where available.
- Flag duplicate IDs with conflicting names, coordinates, status, or categories.
- Create candidate duplicate groups using normalized name, coordinates, phone/url/address, source IDs, and distance. Do not auto-merge solely by name.
- Protect chain branches from over-merge: repeated normalized names at distinct coordinates should be chain candidates, not duplicates by default.
- Emit dedupe status per row: `unique`, `duplicate_candidate`, `conflict`, `merged_by_rule`, or `quarantined`.

### Review Checks

- Required for review rows used in analysis: source, run ID, extracted timestamp, `review_id`, joinable `business_id` or `yandex_org_id`, rating if available, date if available, text or explicit null-text marker, and raw record reference.
- Block review-derived pain analysis if reviews cannot be joined back to current-run businesses.
- Report duplicate `review_id`s and duplicated text/rating/date patterns per business.
- Validate rating range, date parseability, language/script/encoding, and text presence.
- Compare scraped review rows to business-level source review totals when available. Preserve null coverage when totals are absent; do not convert null to zero.
- Compute review freshness bands per business and zone, such as reviews in last 3, 6, 12, and 24 months where dates exist.
- Flag suspicious review bursts, repeated text, abrupt rating shifts, high review totals with missing rows, and businesses whose review data is much older than the business export.
- Aggregate review pain only at zone level. Do not create report language that shames individual competitors.

### Rating Checks

- Validate rating is within the source's known scale, expected to be 1-5 for most local review platforms, and review count is a nonnegative integer.
- Treat rating without count as low-confidence.
- Use volume-adjusted or confidence-banded rating evidence. Do not rank zones by raw average rating alone.
- Separate "competitor quality signal" from "customer pain opportunity"; weak ratings are useful only when there is enough review volume and credible demand/access signal.

### Opening-Hours Checks

- Preserve original opening-hours payload before parsing.
- Normalize into a local-time weekly representation only after parse validation.
- Flag unparseable hours, ambiguous text, current-only hours, secondary hours, holidays/exceptions, overnight ranges, and 24/7 claims.
- Missing opening hours means unknown. It must not be interpreted as closed or low activity.
- If source exposes both current and regular hours, keep both and report which one was used for scoring evidence.

### Attendance and Activity Checks

- Treat Yandex-like attendance/activity as optional until a stable payload shape and coverage are confirmed.
- Required if materialized: run ID, extracted timestamp, joinable business ID, raw payload reference, bucket definitions, and coverage flag.
- Block use of attendance as a score feature if payload shape cannot be preserved, time buckets are not comparable, or rows cannot join to businesses.
- Report coverage by category candidate, H3 cell, and business status. Sparse or biased coverage should lower confidence, not zero-fill activity.
- Use only relative, within-run comparisons unless the owner validates that buckets are comparable across runs and dates.

### Geospatial and H3 Checks

- Validate polygon inputs with topology checks before spatial joins. Invalid boundary or mahalla geometry should block or require owner review.
- Use EPSG:32642 or another approved projected CRS for meter-based buffers and distance QA in Tashkent. Avoid degree-distance buffers.
- Generate H3 resolution 9 candidates from the accepted pilot boundary and record centroid-containment behavior at edges.
- For each candidate zone, calculate coverage gaps caused by district-edge catchments crossing outside the available source area.
- Enforce top-5 geographic distinctness after scoring using the accepted non-maximum suppression rule, not by altering source data.

### Coverage, Bias, and Confidence Checks

- Produce a QA summary per source and per H3 cell: business count, direct competitor count, review count, review freshness, opening-hours coverage, attendance coverage, category-certainty distribution, and edge-coverage flag.
- Compare source coverage against any available independent reference layer when available, such as OSM POIs or official/local anchors. Mismatches should become confidence evidence, not silent corrections.
- Emit component-level confidence inputs separately for demand/activity, competition, access, commercial environment, and review pain.
- Block only critical failures: missing accepted district boundary, no usable business coordinates, no joinable businesses for candidate zones, or inability to generate candidate micro-zones.
- Lower confidence for non-critical sparsity: missing reviews, missing attendance, sparse opening hours, uncertain subtype mapping, stale exports, or edge catchment gaps.

## Anti-Patterns to Avoid

- Treating bbox-filtered scraper output as district truth.
- Treating a previous row count as a parser invariant.
- Blending confidence into suitability score.
- Converting null or unavailable signals into zero.
- Ranking by raw rating averages without review count and recency.
- Treating missing opening hours as closed.
- Letting the LLM infer missing categories, footfall, customer pain, or competitor quality.
- Auto-merging records by normalized name only.
- Treating repeated chain names as duplicates.
- Letting raw source categories become the final BizMap taxonomy.
- Mixing exports from different runs without run IDs.
- Dropping raw payload references before QA and parser validation are complete.
- Using attendance/activity data as absolute footfall when source scale and sampling frame are opaque.

## Implications for Yandex Parser Validation Owner

- The next Yandex validation pass should produce a fresh current-version export validation report before parser implementation.
- That report should include schema diff, run manifest, row counts, required-field completeness, ID uniqueness, coordinate plausibility, bbox leakage estimate, polygon-filter-ready fields, review join coverage, review freshness, rating/count consistency, opening-hours parseability, mojibake checks, dedupe candidate counts, and attendance payload coverage/shape.
- The parser owner should emit raw-layer QA flags alongside raw records instead of hiding anomalies in parser logs.
- Attendance/activity should remain conditional. It should not enter Phase 0 scoring unless the parser owner confirms joinability, coverage, payload stability, and within-run comparability.
- Review pain analysis should be blocked or lowered to low confidence if review rows cannot be joined, dated, or covered against source review totals.
- The Yandex owner should not decide final district membership, final eatery taxonomy, score weights, or report wording. Those belong to geospatial normalization, shared taxonomy, scorecard, and report layers.

## Assumptions

- Phase 0 uses the accepted Yunusobod boundary strategy, H3 resolution 9 candidates, and 500m catchments.
- The Yandex-like scraper/export can produce a fresh run with enough provenance to distinguish current data from old/test runs.
- Local review platforms use 1-5 style ratings unless the parser owner finds otherwise.
- The initial thresholds above are pilot validation defaults. They should be calibrated after a fresh export profile and parent review.

## Risks and Unresolved Questions

- There may be no independent local truth set for Yunusobod businesses, so validation can detect many defects but cannot prove full recall.
- Source terms/use restrictions remain outside this note and still need parent/legal/source-owner treatment.
- Attendance/activity data may be too sparse, opaque, or biased for Phase 0 scoring.
- Review manipulation and self-selection cannot be fully solved with raw data checks; they can only be flagged and confidence-weighted.
- Exact low-confidence thresholds for review volume, freshness, category certainty, and attendance coverage need calibration from the fresh Yunusobod export.
- Schema drift may require parser contracts to preserve unknown fields and versioned mappings instead of strict column-only ingestion.

## Checks Run

- Read required project docs: `AGENTS.md`, `docs/ai/current-state.md`, `docs/ai/INDEX.md`, `docs/ai/data/source-registry.md`, and `docs/ai/data/yandex-source-inventory-and-preprocessing-contract.md`.
- Reviewed existing research-note style in `docs/ai/research/2026-06-23-location-intelligence-and-eatery-taxonomy.md` and `docs/ai/research/2026-06-23-food-cluster-and-competition-scoring.md`.
- Used web research for current external source-backed validation guidance and cited links above.
- Confirmed this research note did not exist before creation.
- Did not inspect local scraper code.
- Did not run scraper, parser, network scrape jobs, dependency installs, migrations, destructive commands, or commits.

## Files Touched

- `docs/ai/research/2026-06-23-poi-business-review-data-quality-validation.md`

## Logical Next Step

Parent should review this note, then assign the Yandex parser validation owner to produce a fresh export validation report using the recommended checks that belong to the Yandex source boundary.
