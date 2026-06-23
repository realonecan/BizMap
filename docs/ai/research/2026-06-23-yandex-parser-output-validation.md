# Research Note: Yandex Parser Output Validation for Phase 0

Last updated: 2026-06-23
Owner role: Research Agent
Status: Source-backed research note for Phase 0 Yandex-like export QA

## Scope

This note defines practical QA and validation criteria for Yandex-like business, POI, review, and attendance scraper outputs before BizMap uses them in Yunusobod Phase 0.

It focuses on:

- identity stability;
- duplicates and entity resolution;
- coordinate plausibility and district-boundary fit;
- category and subtype mapping risk;
- review coverage, recency, and bias;
- temporal freshness;
- provenance and reproducibility;
- schema drift;
- text encoding and Unicode issues;
- confidence implications for downstream scoring.

It does not define final parser implementation, final taxonomy, or score formulas.

## Sources

- RFC 7946 GeoJSON: [IETF](https://datatracker.ietf.org/doc/html/rfc7946)
- RFC 8259 JSON: [IETF](https://datatracker.ietf.org/doc/html/rfc8259)
- RFC 8785 JSON Canonicalization Scheme: [RFC Editor](https://www.rfc-editor.org/info/rfc8785/)
- Place IDs guidance: [Google Maps Platform](https://developers.google.com/maps/documentation/places/web-service/place-id)
- Source freshness: [dbt docs](https://docs.getdbt.com/docs/deploy/source-freshness)
- JSON Schema object validation: [json-schema.org](https://json-schema.org/understanding-json-schema/reference/object)
- Provenance model primer: [W3C PROV](https://www.w3.org/TR/prov-primer/)
- Unicode normalization forms: [Unicode UAX #15](https://www.unicode.org/reports/tr15/)
- POI validation methods and metrics: [Yeow et al., 2021](https://www.mdpi.com/2220-9964/10/11/735)
- Review response bias: [Han and Anderson, 2020](https://journals.sagepub.com/doi/10.1177/1938965520902012)
- Self-selection bias in reviews over time: [Li and Hitt, 2007](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Self-selection.pdf)

## Findings

1. Raw geospatial QA must be framed as fitness-for-use, not just "parser succeeded."
   Statistics Canada and FGDC both treat lineage, positional accuracy, attribute accuracy, logical consistency, and completeness as core geospatial quality dimensions. For BizMap this means a Yandex export is not valid just because rows exist; it must be traceable, spatially plausible, and complete enough for district-level ranking. [StatCan](https://www150.statcan.gc.ca/n1/pub/92-500-g/2012001/qual-eng.htm), [FGDC](https://www.fgdc.gov/csdgmgraphical/dataq.htm)

2. POI/business datasets often have acceptable coordinates but weak completeness and thematic accuracy.
   Yeow et al. found POI datasets can show low spatial error while still having meaningful omission/commission problems and unstable place-type accuracy. They also note duplicates may remain when the same real-world POI receives different IDs. For BizMap, coordinate plausibility alone is not enough; category quality and duplicate checks are required. [Yeow et al., 2021](https://www.mdpi.com/2220-9964/10/11/735)

3. Source IDs should be treated as first-class raw keys, but not as eternal truth.
   Google documents place IDs as unique identifiers that can be stored and reused, but also says a place can have multiple IDs and IDs may change over time; old IDs should be refreshed. By analogy, `business_id`, `review_id`, and `yandex_org_id` should be preserved separately, with run-level validation for churn and aliasing rather than assuming perfect permanence. [Google Place IDs](https://developers.google.com/maps/documentation/places/web-service/place-id)

4. Freshness must be explicit and thresholded.
   dbt's source-freshness model is simple but useful: define acceptable staleness and fail when the latest record falls outside it. BizMap should do this separately for businesses, reviews, and attendance because these signals decay at different rates. [dbt source freshness](https://docs.getdbt.com/docs/deploy/source-freshness)

5. JSON interoperability and text correctness need hard checks.
   RFC 8259 requires UTF-8 for JSON exchanged between systems and warns that malformed Unicode content can produce unpredictable behavior. This is directly relevant to mojibake, broken Cyrillic/Uzbek text, and truncated surrogate pairs in names, categories, and reviews. [RFC 8259](https://datatracker.ietf.org/doc/html/rfc8259)

6. Unicode normalization is useful for matching, but raw text must still be preserved.
   UAX #15 says normalized strings give equivalent text a unique binary representation. That helps for dedupe, chain detection, and category matching. But RFC 8785 also warns that canonicalized hashing workflows must preserve parsed JSON strings as-is. Practical implication: keep raw strings untouched, and create separate normalized matching fields for comparisons. [UAX #15](https://www.unicode.org/reports/tr15/), [RFC 8785](https://www.rfc-editor.org/info/rfc8785/)

7. Provenance is part of trust, not just metadata garnish.
   W3C PROV frames provenance as the record of entities, activities, and agents involved in producing data, and explicitly ties it to trust and reproducibility. For BizMap, every export should carry enough run metadata to explain what was scraped, when, by which config/query set, and from which source signature. [W3C PROV](https://www.w3.org/TR/prov-primer/)

8. Schema drift should fail loudly.
   JSON Schema allows extra fields by default unless `additionalProperties` is constrained. For BizMap this means a permissive parser can silently accept export changes and degrade downstream logic. Required fields, types, and unknown-field policy need an explicit schema version and drift report per run. [JSON Schema](https://json-schema.org/understanding-json-schema/reference/object)

9. Review data is structurally biased and should affect confidence, not pretend to be ground truth.
   Han and Anderson show voluntary review systems self-select users with stronger opinions, with more motivation around extreme and negative ratings. Li and Hitt show early reviews can be systematically biased because early adopters are not representative of later customers. For BizMap, review sentiment is useful, but sparse or early-skewed review samples should lower confidence and must not dominate suitability scoring. [Han and Anderson, 2020](https://journals.sagepub.com/doi/10.1177/1938965520902012), [Li and Hitt, 2007](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Self-selection.pdf)

10. Boundary logic must respect GeoJSON/WGS84 semantics and final polygon filtering.
    RFC 7946 fixes GeoJSON coordinates to WGS84 longitude/latitude. Since the current Yandex owner draft already says bbox is insufficient, the validation pass should separately test coordinate plausibility, CRS assumptions, and post-export polygon inclusion against the accepted Yunusobod boundary. [RFC 7946](https://datatracker.ietf.org/doc/html/rfc7946)

## Practical Validation Checklist for BizMap

Use this checklist before accepting a fresh Yandex-like Phase 0 export.

### A. Provenance and reproducibility

- Every file has `source`, `source_signature`, `extract_run_id`, and `extracted_at`.
- Run metadata identifies query set, boundary mode, and export version.
- Raw payload reference or payload hash exists for each row.
- Hashes are produced from canonical JSON, not ad hoc serializer output. RFC 8785 is a suitable baseline for deterministic hashing.
- A rerun with the same config should produce explainable diffs, not opaque row churn.

Blocker:

- missing run identity or missing extraction timestamp;
- export mixes records from multiple runs without explicit run IDs.

### B. Identity stability and joins

- `business_id` is present and unique within a run.
- `yandex_org_id` is preserved separately from `business_id`.
- `review_id` is present and unique within a run.
- Review rows join to businesses through a documented key path with measured join coverage.
- Churn report exists: unchanged IDs, disappeared IDs, new IDs, changed coordinates, changed names.

Blocker:

- material share of review rows cannot join to businesses;
- duplicate IDs with conflicting coordinates or conflicting source objects.

### C. Duplicate and entity-resolution checks

- Measure exact duplicates by ID.
- Measure near-duplicates by normalized name plus short-distance threshold.
- Flag many-to-one cases where several business rows appear to point to one venue.
- Keep candidate duplicates as audit output; do not silently merge in raw layer.

Warning:

- same normalized name repeated at nearly identical coordinates with different IDs;
- same phone/url/address with different business rows.

### D. Coordinate plausibility and geometry

- Coordinates parse as numeric WGS84 lon/lat.
- Coordinates fall within plausible Tashkent extent before district filtering.
- No null-island, swapped-coordinate, or impossible-range values.
- Businesses are later polygon-filtered against the accepted Yunusobod boundary.
- Edge-of-boundary rows are retained with flags for confidence handling.

Blocker:

- invalid coordinate ranges;
- material share of points outside plausible city extent;
- CRS ambiguity or degree/meter confusion.

### E. Category, subtype, and text quality

- Preserve raw source category/label/query fields untouched.
- Generate normalized comparison fields separately.
- Detect mojibake and script corruption in names, categories, and addresses.
- Normalize Unicode for matching fields only; keep raw text for audit and reprocessing.
- Track unknown or unmapped category values, not just matched ones.

Blocker:

- no usable source category/type/query field;
- systematic encoding corruption that breaks matching.

### F. Review coverage, freshness, and bias

- Compute review join coverage: linked review rows / business rows with review totals.
- Compute text-review coverage when source review totals exist.
- Track business freshness and review freshness separately.
- Report review-age distribution, not just latest timestamp.
- Flag low-volume businesses where sentiment is too sparse to support pain extraction.
- Flag early-review concentration and extreme-rating concentration as confidence reducers.

Blocker:

- no reliable review-to-business join;
- no review export for pilot run and no explicit waiver.

### G. Attendance/activity validation

- Preserve original attendance payload or exact time-bucket representation.
- Measure join coverage to businesses.
- Measure coverage bias by category and by zone.
- Verify whether values are relative within-business only or comparable across businesses.
- Separate "missing attendance" from "attendance observed as zero/low".

Blocker:

- payload cannot be parsed reproducibly;
- cross-business comparability is assumed without validation.

### H. Schema drift controls

- Maintain explicit expected schemas for `raw_businesses`, `raw_reviews`, and `raw_yandex_attendance`.
- Fail on missing required fields or type changes.
- Produce warning report for unknown optional fields.
- Record schema version with each run.

Blocker:

- required fields removed or renamed without migration;
- parser accepts unknown structure silently and downstream columns become null.

## Implications for `raw_businesses`, `raw_reviews`, `raw_yandex_attendance`

### `raw_businesses`

- Must preserve both source identity fields and raw text/category fields.
- Should include normalized helper fields only as derived columns, never as replacements for raw values.
- Needs duplicate-audit fields and run-level churn reporting.
- Needs coordinate QA flags before polygon filtering.
- Confidence should decrease when business detail fields are sparse, category mapping is uncertain, or boundary-edge ambiguity is high.

### `raw_reviews`

- Must keep `review_id`, join key, `extracted_at`, raw text, raw date, and rating if present.
- Should report join coverage, text coverage, and recency metrics.
- Review sentiment/opportunity extraction should be gated by sample size and recency, not merely existence of any text.
- Sparse, skewed, or stale review sets should reduce confidence rather than force a hard negative business conclusion.

### `raw_yandex_attendance`

- Should remain optional for Phase 0 unless coverage and comparability pass validation.
- Must preserve original payload shape or an exact source-shaped normalized form.
- If attendance is only available for a biased subset, use it as a confidence-weighted feature, not as a universal demand proxy.
- If semantics remain opaque, BizMap should either quarantine the signal or use it only in low-weight exploratory scoring with explicit confidence penalties.

## Assumptions

- BizMap will validate a fresh Yandex-like export before parser implementation is treated as stable.
- The project wants raw-layer auditability more than aggressive early cleaning.
- Polygon filtering and final district membership remain downstream geospatial-normalization responsibilities.

## Risks and Unresolved Questions

- The current scraper/export may already drift from the owner draft contract.
- Attendance/activity semantics may be too opaque for cross-business comparison.
- Review bias cannot be "fixed" fully at raw layer; it can only be measured, bounded, and reflected in confidence.
- Source-use constraints are not analyzed here, but should remain a tracked risk if the source documents impose them.

## Checks Run

- Read required repository files only: `AGENTS.md`, `docs/ai/current-state.md`, `docs/ai/INDEX.md`, and `docs/ai/data/yandex-source-inventory-and-preprocessing-contract.md`.
- Used web research on standards, official docs, and technical literature listed above.
- Did not inspect or modify any local scraper path.
- Did not edit shared memory files.

## Files Touched

- `docs/ai/research/2026-06-23-yandex-parser-output-validation.md`

## Logical Next Step

Parent should assign a separate Yandex parser-validation or data-QA agent to run the current export against this checklist and produce a pilot-specific validation report with actual pass/fail counts.
