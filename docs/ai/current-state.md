# Current State

Last updated: 2026-06-25

## Compact Summary

BizMap is a location intelligence product for helping users compare micro-zones inside a selected district and generate evidence-backed opportunity reports for opening eateries. V1 is deliberately narrow: Tashkent, one selected district, eatery profiles, and ranked top 3-5 micro-zones. Current work is Phase 0: prove one Yunusobod quick-service pilot report from real/local data and explainable scoring logic.

## What Agents Must Know First

- This project expects long-running, multi-agent collaboration.
- Durable project context belongs in `docs/ai/`, not only in chat.
- Parent agents coordinate, resolve disagreements, and update shared memory. They must not write source-owner outputs directly.
- Before editing, every agent must classify the work as parent-owned shared memory, owner-owned source/domain output, or implementation-owned code.
- If work belongs to a source/data owner, the parent must assign that owner first instead of drafting the owner output itself.
- Parent agents should propose the next logical project step after completed work, while routing source-specific tasks to the correct owner. Subagents suggest next steps only when it is useful for their handoff.
- Parallel agents are allowed and encouraged for independent bounded tasks, especially parser validation plus separate research, as long as write scopes do not overlap.
- Delegated agents must not commit, spawn other agents, create threads, or widen scope unless the parent assignment explicitly grants that authority.
- Any proposed architecture that creates avoidable technical debt should be challenged before implementation.
- Do not frame BizMap as a tool that guarantees business success, predicts exact revenue, or finds a perfect location.
- Frame BizMap as a decision-support tool that narrows scouting to evidence-backed micro-zones and explains risks, opportunities, confidence, and offline validation steps.
- The LLM must not be the primary scoring engine. Deterministic scoring ranks zones; the LLM generates an evidence-bound structured report from computed metrics.

## Current Known Scope

- Product name: BizMap.
- Secondary positioning/internal concept: "Региональный стратег".
- V1 user: SMB entrepreneurs and business teams evaluating where to open an eatery.
- First geography: Tashkent only.
- User-selected boundary: city -> district.
- System-selected recommendation unit: top 3-5 micro-zones inside the selected district.
- First proof profile: quick-service / street-food style eateries.
- V1 report language: Russian first; Uzbek and English later.
- Application/product technical stack: not chosen yet; Phase 0 local data processing runtime is chosen in ADR-0004.
- Deployment model: not chosen yet.

## Accepted Decisions

- District is a search boundary, not the final recommendation unit.
- BizMap ranks several candidate micro-zones, not one absolute winner.
- Recommendations are relative within the selected district, not absolute "good/bad" claims.
- Suitability and confidence are separate. Confidence must not be blended into suitability.
- Missing or sparse non-critical data lowers confidence; user-facing wording should be neutral, for example "limited available signal" or "requires field verification."
- Critical blockers are missing district geometry, missing eatery/business locations, or inability to generate candidate micro-zones.
- Users must not configure score weights. Weights are internal system configuration and may only be calibrated later with reliable outcome data.
- Normal users should not see exact numeric scores in v1. Show rank, recommendation level, confidence label, reasons, risks, and component badges.
- Chain presence is a separate competition/demand signal.
- Review pain analysis is aggregated at zone level and must not shame individual competitors.
- Report output should be structured JSON first, rendered prose second.
- Every report must include offline validation steps before renting or committing.
- First pilot district is Yunusobod, Tashkent.
- Pilot geography uses a hybrid model: Yunusobod district GeoJSON as boundary, mahalla GeoJSONs for context/reporting, and H3/grid micro-zones for actual ranking.
- First quick-service pilot uses H3/grid candidate cells with a 500m catchment assumption; exact H3 resolution remains open.
- Final top 5 zones should be geographically distinct. Score all candidates, then deduplicate near-duplicate top candidates so the result is not five copies of the same cluster.
- Quick-service competition logic must separate food demand proof, direct saturation, chain pressure, and differentiation opportunity. Do not reduce it to "few competitors is good."
- Data work uses lightweight owner contracts, not heavy bureaucracy. Source owners own source-specific parsing/preprocessing designs; parent agents own shared project memory, ADRs, and cross-owner conflict resolution.
- Owner docs are role contracts, not automatically loaded system instructions. A new Codex thread must explicitly tell the agent which owner role to read.
- Do not add real local machine paths or sensitive data locations to shared docs without explicit approval.
- Phase 0 local processing uses Parquet for non-spatial canonical artifacts, GeoParquet for geometry-bearing canonical artifacts, JSON manifests for provenance, and Python plus DuckDB as the local analytical runtime.
- DuckDB `.duckdb` files are disposable query workspaces/caches, not canonical source-of-truth artifacts.
- CSV/GeoJSON/GeoPackage are allowed as inspection or exchange outputs only; PostGIS is deferred until production or multi-user serving needs justify it.
- The first normalized feature-layer dry run may use OSM/POI/access fields only as Data-QA-restricted proxy signals from accepted local artifacts. They remain blocked for final scoring and user-facing access/parking/walkability/commercial-frontage claims until scorecard gates are accepted.
- Phase 0F scorecard gates are accepted in ADR-0005. Gate/classification, formula, internal ranking/dedup, and internal evidence packet artifacts are implemented and Data-QA accepted with restrictions. Public top-5 recommendations, structured/prose report generation, exact public scores, recommendation levels, production/source-use-safe claims, and user-facing claims remain separate blocked later steps.

## Current V1 Workflow

1. User selects city. V1 city is Tashkent.
2. User selects district. District defines the analysis boundary.
3. User selects eatery profile.
4. System generates comparable micro-zones inside the district.
5. System scores micro-zones using a layered scorecard.
6. System ranks top 3-5 zones.
7. LLM receives a compact evidence packet and returns a structured report.
8. UI renders the map, ranked zones, report, confidence, risks, and offline checks.

## Eatery Profiles

- Quick-service / street food: first proof profile.
- Coffee / bakery / desserts.
- Cafe / casual dining.
- National / family / lunch-oriented eateries.

Secondary tags, not top-level profiles: pizza, chain, independent, delivery available, takeaway available, has seating, late-night / 24-7, budget / mid-market / premium, parking-sensitive, family-oriented.

## Data Direction

The intended v1 scorecard should use the full available data stack where possible: businesses, reviews, POIs, mahallas, mahalla social stats, Yandex attendance/activity, roads, road intersections, pedestrian infrastructure, buildings, and parking. Non-critical gaps lower confidence rather than blocking a report.

Accepted starting source families:

- Yandex-like source: businesses, reviews, ratings, opening hours, attendance/activity, delivery/takeaway signals where available.
- OpenStreetMap-like source: roads, buildings, pedestrian infrastructure, and useful POIs.
- Official/local geo-social source: Tashkent/Yunusobod boundaries, mahalla boundaries, mahalla social stats, STIR joins.
- Custom/enriched source: chain detection, subtype mapping, POI anchor taxonomy, review pain taxonomy.

Current data collaboration docs:

- `phase-0-pilot-plan.md`
- `data/source-registry.md`
- `data/pipeline-map.md`
- `data/local-data-inventory.template.md`
- `data/yandex-source-inventory-and-preprocessing-contract.md`
- `data/yandex-parser-logic-validation.md`
- `data/yandex-current-export-validation-report.md`
- `data/yandex-fresh-export-validation-report.md`
- `data/yandex-fresh-export-schema-check.md`
- `data/yandex-raw-handoff-provenance-contract.md`
- `data/yandex-wrapped-handoff-data-qa-report.md`
- `data/yandex-business-polygon-filter-qa.md`
- `data/yunusobod-h3-candidate-layer-qa.md`
- `data/h3-edge-assignment-policy.md`
- `data/osm-poi-access-source-inventory-and-preprocessing-contract.md`
- `data/osm-local-pipeline-discovery-report.md`
- `data/osm-road-building-wrapped-handoff-data-qa-report.md`
- `data/osm-missing-layers-extraction-report.md`
- `data/osm-missing-layers-wrapped-handoff-data-qa-report.md`
- `data/yunusobod-feature-layer-dry-run-data-qa-report.md`
- `data/yunusobod-scorecard-gates-design-critique.md`
- `data/yunusobod-scorecard-gates-data-qa-report.md`
- `data/yunusobod-scorecard-formulas-data-qa-report.md`
- `data/yunusobod-scorecard-ranking-dedup-data-qa-report.md`
- `data/yunusobod-scorecard-evidence-packets-data-qa-report.md`
- `data/yandex-controlled-run-plan.md`
- `data/official-geo-social-inventory.md`
- `data/official-geo-social-preprocessing-contract.md`
- `data/official-geo-social-wrapped-handoff-data-qa-report.md`
- `data/geospatial-normalization-plan.md`
- `owners/INDEX.md`

Current reporting docs:

- `reporting/yunusobod-structured-report-contract.md`
- `reporting/yunusobod-structured-report-contract-critique.md`
- `reporting/yunusobod-structured-report-contract-recritique.md`
- `reporting/yunusobod-structured-report-contract-final-review.md`
- `reporting/yunusobod-structured-review-data-qa-report.md`
- `reporting/yunusobod-report-stage-renderer-prompt-plan.md`
- `reporting/yunusobod-report-stage-renderer-prompt-plan-critique.md`
- `reporting/yunusobod-report-stage-preflight-data-qa-report.md`

Official geo/social owner pass completed by a bounded owner agent on 2026-06-23. The agent created `data/official-geo-social-inventory.md` and did not edit shared parent files.

Key official geo/social findings:

- Yunusobod CERR district code: `1726266`.
- CERR Yunusobod mahalla geometries: 64 valid `MultiPolygon` features.
- CERR Yunusobod mahalla stats: 64 records.
- Geometry/stat join key: `stir`.
- STIR join coverage: 64/64 exact matches, no duplicates.
- Mahalla names are not safe join keys because geometry and stats names differ by script/suffix.
- CERR mahalla union and Yandex-derived Yunusobod district boundary are close but not identical.
- Yandex-derived boundary is pilot-use only until source-use rights are clarified.

Geospatial normalization owner pass completed by a bounded owner agent on 2026-06-23. The agent created `data/geospatial-normalization-plan.md` and did not edit shared parent files.

Key geospatial recommendations:

- Pilot candidate boundary: normalized polygonal boundary anchored on the Yandex-derived Yunusobod district GeoJSON, pilot-only pending source-use decision.
- CERR mahalla union: QA comparison layer, disputed-edge flag, and fallback boundary only if parent decision later rejects Yandex-derived boundary use.
- Mahalla polygons: context/reporting/social-stat enrichment only, not final recommendation units.
- H3 resolution: use resolution 9 for pilot v0.
- Catchment: 500m projected/geodesic buffer around candidate anchor; never naive degree-distance.
- Measurement CRS: EPSG:32642 is acceptable for Tashkent pilot meter-based QA.
- Final top-5 deduplication: greedy non-maximum suppression with 800m minimum projected distance between accepted candidate anchors.
- Edge catchments may cross district boundaries; missing outside-district coverage should lower confidence, not be zero-filled.

Official geo/social preprocessing contract drafted and tightened after owner-agent critique on 2026-06-23.

Key contract decisions:

- `raw_mahallas` and `raw_social_mahalla_stats` use `stir` as the only trusted join key.
- Null social-stat/appeal fields remain null; missing values must not be converted into zeros.
- CERR `ai_insights` text is derived/untrusted, stored in quarantine/sidecar by default, and excluded from deterministic scoring, evidence packets, and report LLM inputs unless a later parent decision allows it.
- Yunusobod Phase 0 expects 64 `raw_mahallas`, 64 `raw_social_mahalla_stats`, and 64/64 STIR join coverage. Any deviation blocks the pilot unless there is an explicit parent waiver.
- Raw and normalized geometry must be preserved separately; geometry repair in Phase 0 is an anomaly requiring owner review.
- KPI metadata and infrastructure source metadata must be preserved so later parser agents do not invent incompatible mappings.
- Production parser implementation is deferred until the major source-family contracts are aligned and a shared local processing runtime/format is chosen.

Process note:

- Parent initially drafted the official geo/social preprocessing contract directly and updated shared memory before owner critique. Owner-agent critique found the draft acceptable only as a planning draft, not a parser-ready contract. The contract has since been tightened to address the critique.

Official geo/social wrapper and Data QA completed on 2026-06-25:

- Tool: `tools/processing/official_geo_social_handoff.py`
- Tests: `tests/test_official_geo_social_handoff.py`
- Data QA report: `data/official-geo-social-wrapped-handoff-data-qa-report.md`
- Wrapped canonical outputs: `raw_mahallas.geoparquet`, `raw_social_mahalla_stats.parquet`, `district_context.json`, `ai_insights_quarantine.json`, `manifest.json`, and `validation.json`.
- Parent smoke run against the local Yunusobod CERR files succeeded with 64 `raw_mahallas`, 64 `raw_social_mahalla_stats`, and 64 AI-insight quarantine records; wrapper validation had 0 blockers and 2 expected warnings.
- Data QA verdicts: canonical raw handoff `pass_with_restrictions`, limited normalized feature-layer dry-run `allowed_as_context_and_social_enrichment_with_caveats`, final scoring `blocked_until_normalized_feature_layer_and_source_use_decision`, user-facing claims `blocked`.
- Data QA independently confirmed GeoParquet metadata, EPSG:4326 CRS, 0 invalid/empty/non-polygonal mahalla geometries, 0 mahalla geometry repairs, unique/non-null STIRs in both raw datasets, 64/64 STIR join coverage in both directions, unique raw hashes, and path hygiene across manifest, validation, sidecars, and string columns.
- `ai_insights` generated text is preserved only in `ai_insights_quarantine.json`; `raw_social_mahalla_stats.parquet` keeps metadata/ref/flags and excludes generated text from scoring/evidence/report inputs.
- Remaining restrictions: production source-use is unresolved, selected district boundary source remains a pilot caveat, mahalla-level social stats are contextual proxies for 500m catchments, and null-heavy fields must remain null/unknown rather than zero.

Yandex source owner pass produced `data/yandex-source-inventory-and-preprocessing-contract.md` on 2026-06-23.

Status:

- This is a Phase 0C owner draft from observed scraper/export facts, not a parser-ready invariant.
- The owner output used sanitized source signature `local_yandex_scraper/`; no real absolute local scraper path should be committed.
- The owner report referenced prior observed scraper facts and says fresh current-version export validation is still required before implementation.

Yandex parser validation and source-backed QA research were added on 2026-06-23:

- `data/yandex-parser-logic-validation.md`
- `research/2026-06-23-poi-business-review-data-quality-validation.md`
- `research/2026-06-23-yandex-parser-output-validation.md`

Key Yandex draft findings:

- Existing local scraper/export appears to support business, review, quality/dedupe, scheduler/export, business detail, and possible activity/attendance modules.
- Observed Yunusobod-related export facts included 712 filtered businesses and 4694 reviews in one live export, but these counts are reference checks only, not invariants.
- Expected source fields include `business_id`, `review_id`, `yandex_org_id`, coordinates, ratings, review counts, categories/labels, business details, quality flags, and possible attendance/activity payloads.
- Bbox filtering is not enough for district inclusion; geospatial normalization must polygon-filter businesses against the accepted Yunusobod boundary.
- Review coverage/freshness and attendance/activity coverage are not yet stable enough for scoring.
- Static parser inspection found that the completed Yunusobod restaurants export is useful as a business/review sample but not as final Phase 0 evidence: newer review-coverage, attendance, aspect, and normalized freshness fields are absent or inconsistent.
- The current scraper can emit useful IDs and QA fields, but existing validation scripts are not yet a Yunusobod restaurants output validator.
- Some scraper/export metadata can include absolute local paths; downstream raw handoff must sanitize these to `local_yandex_scraper/` plus relative artifact references.

Yandex export validator added on 2026-06-23:

- Tool: `tools/validation/validate_yandex_export.py`
- Report: `data/yandex-current-export-validation-report.md`
- Validated sample: sanitized `local_yandex_scraper/runs/yandex/yandex_maps_yunusobod_2026-06-02_15-31*.json`
- Verdict: `not_ready`
- Blocker: sample has 13 total search queries, below the current expected 42-query Yunusobod restaurants plan.
- Warnings: missing `source_signature`, missing `raw_record_ref`, unknown `text_reviews_total`, unknown `review_coverage`, source-shaped review dates, 20 `scraped_review_count` mismatches, and absolute local paths in export metadata that must be sanitized before raw handoff.
- Useful positive checks: 712 businesses, 4694 reviews, no duplicate `business_id`, no duplicate `yandex_org_id`, no duplicate `review_id`, no unjoined reviews, coordinates plausible for Tashkent/export bbox.

Prior fresh Yandex export attempt on 2026-06-23, superseded by the 2026-06-24 capped handoff:

- Current 42-query `yunusobod/restaurants` plan was confirmed by dry run.
- Driver/browser smoke check passed.
- Two live attempts with isolated checkpoint/output tag were blocked during the first tiled `restaurants` query by scraper soft-block detection.
- No fresh summary/business/review JSON export files were generated.
- Validator verdict at that time was `not_run_blocked_no_export` because there were no fresh export files to validate.
- This history explains why the controlled run plan exists; the current accepted fresh status is the 2026-06-24 capped validation below.

Yandex controlled run plan added on 2026-06-23:

- Plan: `data/yandex-controlled-run-plan.md`
- It uses existing scraper capabilities only: dry-run, isolated `OUTPUT_RUN_TAG`, isolated `CHECKPOINT_FILE`, checkpoint resume, cooldowns, logs, conservative retries, capped review depth, attendance disabled.
- It explicitly does not weaken the 42-query requirement and does not allow old/test/staged exports as substitutes.
- It states that a future live retry needs separate approval and should stop after repeated soft-blocks instead of immediate retry loops.

Fresh capped Yandex export handoff validated on 2026-06-24:

- Report: `data/yandex-fresh-export-validation-report.md`
- Schema check: `data/yandex-fresh-export-schema-check.md`
- Raw-handoff/provenance contract: `data/yandex-raw-handoff-provenance-contract.md`
- Sanitized selected artifacts: `local_yandex_scraper/scraper/runs/yandex/yandex_maps_yunusobod_bizmap_yunusobod_food_20260624_capped01*.json`
- Validator verdict: `ready_with_warnings`.
- Query gate passed: 42 total, 42 completed, 0 failed, 0 pending.
- Rows: 604 businesses and 60 reviews.
- ID/join basics passed: no duplicate `business_id`, `yandex_org_id`, or `review_id`; no unjoined reviews; coordinates were plausible for the broad/export bbox checks.
- Operator cap settings: `MAX_RESULTS_PER_QUERY=10`, `MAX_REVIEWS_PER_BUSINESS=3`, `MAX_REVIEWED_BUSINESSES_PER_RUN=20`; attendance/activity was not collected.
- This is a fresh controlled capped export, not proof of exhaustive district coverage.
- Warnings remain: missing `source_signature`, missing `raw_record_ref`, source-shaped review dates, absolute local paths inside export metadata, no attendance/activity payload.
- Schema owner found the business/review/export shape stable enough for parser planning after raw-handoff blockers are handled.
- Raw-handoff contract now requires artifact-level `source_family`, `source_signature`, run/query/cap metadata, sanitized input artifact refs, `is_capped_export=true`, `coverage_semantics`, `boundary_mode=export_bbox_only`, and `district_membership_status=not_determined_in_raw_layer`.
- Record-level handoff must add `source_signature`, artifact-relative `raw_record_ref`, `raw_artifact_ref`, `raw_record_index`, deterministic `raw_record_hash`, cap context, collection scope, and date helper fields while preserving raw source fields.
- Raw-handoff blockers: implement the wrapper/sanitizer, choose canonical hash method, add reviewed-business cap metadata missing from source JSON, sanitize paths, and rerun validation against wrapped artifacts.
- Scoring blockers/warnings: bbox is not district membership, review dates are not normalized, review pain coverage is sparse/capped, Yandex attendance/activity is absent, chain hints are weak, and takeaway is not an explicit field.

Shared local processing format/runtime decided on 2026-06-24:

- ADR: `decisions/ADR-0004-shared-local-processing-format-and-runtime.md`
- Research: `research/2026-06-24-local-processing-format-runtime.md`
- Canonical non-spatial artifacts: Parquet.
- Canonical geometry-bearing artifacts: GeoParquet.
- Artifact metadata/provenance: JSON manifests.
- Runtime: Python scripts plus DuckDB SQL.
- Row hash policy: SHA-256 over deterministic canonical JSON of the source-shaped row before wrapper-added fields.
- Raw review date policy: preserve raw date text; normalize only safely parseable full dates; partial dates without year remain unresolved unless a later date policy explicitly allows inference.
- The next Yandex wrapper must target this pattern instead of producing a one-off JSON-only artifact.

Yandex raw-handoff wrapper implemented on 2026-06-24:

- Tool: `tools/processing/yandex_raw_handoff.py`
- README: `tools/processing/README.md`
- Tests: `tests/test_yandex_raw_handoff.py`
- Outputs when run: `raw_businesses.parquet`, `raw_reviews.parquet`, `manifest.json`, and `validation.json`.
- The wrapper validates run identity, 42/42 query completion, duplicate IDs, review joins, coordinate plausibility, cap metadata, and path hygiene before writing.
- It adds `source_signature`, artifact-relative `raw_record_ref`, `raw_artifact_ref`, `raw_record_index`, deterministic `raw_record_hash`, cap context, collection scope, coverage semantics, and conservative review date helper fields.
- It writes generated raw handoff artifacts outside the repository; generated raw artifacts should not be committed.
- Real capped export smoke run succeeded outside the repo with 604 business rows, 60 review rows, no wrapper issues, no path leaks in inspected manifest/Parquet rows, and cap metadata `10/3/20`.
- Current wrapper target is non-spatial Yandex business/review raw handoff; GeoParquet validation remains for geometry-bearing source wrappers later.

Yandex wrapped handoff Data QA accepted on 2026-06-24:

- Report: `data/yandex-wrapped-handoff-data-qa-report.md`
- Gate A verdict: `pass`.
- Accepted uses: raw-handoff archival/inspection, parser/schema QA, provenance/path-hygiene validation, and limited business point-density prototype work after downstream polygon filtering.
- Blocked uses: final scoring, review pain/freshness scoring, Yandex attendance/activity features, and production/user-facing claims.
- Checked wrapped outputs had 604 business rows, 60 review rows, 60/60 joined reviews, 0 wrapper blockers, 0 wrapper warnings, and 0 absolute local path hits in inspected manifest/validation/Parquet rows.
- Capped coverage must remain visible: the output is capped search-output density, not exhaustive competitor density.
- Reviews are parser/join test evidence only; they must not drive customer-pain, sentiment, freshness, or zone confidence conclusions.
- Attendance/activity remains disabled because it was not collected.
- Next data step is geospatial normalization owner work: polygon-filter wrapped Yandex business points against the accepted Yunusobod pilot boundary before H3/business-density prototype use.
- Parent follow-up fixed the test harness import path with `tests/conftest.py`; both `pytest -q` and `python -m pytest -q` pass.

Yandex business polygon-filter QA completed on 2026-06-24:

- Report: `data/yandex-business-polygon-filter-qa.md`
- Geospatial owner filtered the accepted wrapped Yandex business points against the accepted Yunusobod pilot boundary.
- Results: 604 total wrapped business rows, 604 valid/plausible coordinates, 228 points inside the accepted boundary, 376 outside, 0 invalid/missing coordinates, and 0 exact boundary/on-edge points.
- Accepted boundary geometry was a valid Polygon with no repair needed and measured 40.979379 km2 in EPSG:32642.
- CERR comparison union differed by 0.304072 km2, or 0.742011% of accepted boundary area; point-inclusion disagreement was 0 rows for this dataset.
- Accepted use: only the 228 inside-boundary points may feed a limited H3/business-density prototype, and they must stay labeled as capped search-output density.
- Blocked use: final scoring, exhaustive competitor saturation, demand/activity inference from business presence, review pain/freshness, attendance/activity, and production/user-facing claims.
- No disagreement with the prior Data QA report: the geospatial pass narrowed the usable subset and confirmed capped semantics rather than expanding scoring rights.

Yunusobod H3 candidate layer implemented on 2026-06-24:

- Tool: `tools/processing/yunusobod_h3_candidates.py`
- Tests: `tests/test_yunusobod_h3_candidates.py`
- QA report: `data/yunusobod-h3-candidate-layer-qa.md`
- Edge policy: `data/h3-edge-assignment-policy.md`
- Local dependency added with user approval: Python package `h3==4.5.0`.
- The accepted edge policy is `boundary_overlap_positive_area`: include every H3 resolution 9 cell whose polygon intersects the accepted boundary with positive projected area. Do not use nearest assignment and do not let capped business observations decide candidate existence.
- The tool uses real H3 resolution 9 cells, writes GeoParquet plus `manifest.json` and `validation.json`, verifies GeoParquet `geo` metadata, and labels business density as capped prototype density.
- Current real smoke run results after edge-policy implementation: 389 H3 candidate rows, 324 prior center-inside reference rows, 604 input wrapped business rows, 228 inside-boundary business rows, 228 assigned inside rows, 0 unassigned inside rows, 0 assignment ties, 119 boundary-edge candidates, 376 outside-boundary rows, and 0 invalid coordinate rows.
- Validation status: `ok=true`, 0 blockers, 2 warnings for increased candidate count and low clipped-area edge candidates, 0 manifest/validation absolute path hits.
- Accepted use: Phase 0 candidate-layer plumbing and limited capped business-density prototype.
- Blocked use: final scoring, top-zone ranking, or saturation claims until low clipped-area edge candidates are explicitly handled in confidence/eligibility rules and other scoring-critical source gaps are accepted or disabled.

OSM/POI/access source owner pass completed on 2026-06-24:

- Contract: `data/osm-poi-access-source-inventory-and-preprocessing-contract.md`
- The bounded owner agent created only the owner-owned contract file and did not edit shared memory or commit.
- Owned raw datasets: `raw_pois`, `raw_roads`, `raw_road_intersections`, `raw_pedestrian_infrastructure`, `raw_buildings`, and `raw_parking`.
- The contract targets ADR-0004 outputs: GeoParquet for geometry-bearing raw artifacts plus JSON manifests; DuckDB remains disposable.
- Draft tag/category mappings are contract assumptions only, not source-backed facts, because no local OSM/POI/access artifacts were named or inspected in this pass.
- `raw_road_intersections` should be derived from validated `raw_roads` by a deterministic documented method, not invented as an independent layer.
- Road, pedestrian, building-use, parking-capacity, and POI-anchor signals are proxy-only until source coverage and QA support stronger semantics.
- Blockers before implementation or scoring use: approved local artifact names, extract scope including 500m edge-catchment coverage, source freshness, source-use status, preserved raw tag payloads, CRS/geometry QA, and cross-source duplicate/taxonomy policy with Yandex businesses.
- Accepted use now: planning, parser design, and taxonomy review.
- Accepted use after artifact QA: raw inspection and limited feature-layer dry runs with explicit proxy labels and coverage caveats if parent/Data QA accepts the limitations.
- Blocked use: final scorecard scoring, user-facing access/parking/walkability/commercial-frontage claims, OSM-like POIs as exhaustive demand/competition coverage, and merging OSM food POIs with Yandex businesses without a duplicate policy.
- Parent follow-up decision: the first normalized feature-layer dry run must keep OSM/POI/access feature inputs disabled unless an OSM source discovery and QA pass completes first. This prevents absent roads/buildings/pedestrian/parking/POI data from becoming fake negative evidence.

OSM local pipeline discovery completed on 2026-06-24:

- Report: `data/osm-local-pipeline-discovery-report.md`
- Sanitized source signature: `local_osm_pipeline/`; do not commit the real local path.
- The local pipeline exists and appears to be a Python/GeoPandas/OSMnx project with source code, input boundaries, raw OSM-derived outputs, generated feature outputs, QA reports, docs, and cache files.
- Concrete candidate raw artifacts exist for roads and buildings: `local_osm_pipeline/data/raw/osm_roads_tashkent.geojson` and `local_osm_pipeline/data/raw/osm_buildings_tashkent.geojson`.
- Discovery counts: 39,087 road features, 6,434 main-road features, 11,111 building features, 9,943 residential buildings, and 590 commercial buildings.
- Existing mahalla-level feature output has 585 total mahalla rows, including 64 Yunusobod rows by code `1726266`.
- Existing pipeline uses EPSG:32642 for metric calculations, which aligns with the Phase 0 Tashkent measurement approach.
- At discovery time those outputs were useful evidence but not ADR-0004 BizMap raw artifacts: they were GeoJSON/JSON/CSV, lacked BizMap manifests, and some external generated reports contained real local paths.
- Road/building outputs are simplified and do not preserve full OSM tag payloads. This blocks contract-compliant raw handoff unless a wrapper can recover source-shaped tags from source/cache/rerun or the limitation is explicitly accepted for initial QA.
- No explicit outputs were discovered for `raw_pois`, `raw_road_intersections`, `raw_pedestrian_infrastructure`, or `raw_parking`.
- Mahalla-level accessibility/building features do not match BizMap's H3/catchment scoring unit; they may inform QA/context but should not replace H3 feature generation.
- Updated gate: OSM data is not rejected. Roads/buildings can proceed to a narrow raw-handoff wrapper/QA path; POI, pedestrian, parking, and intersections remain disabled until separate extraction artifacts exist.

OSM road/building raw-handoff wrapper implemented on 2026-06-24:

- Tool: `tools/processing/osm_raw_handoff.py`
- README: `tools/processing/README.md`
- Tests: `tests/test_osm_raw_handoff.py`
- Outputs when run: `raw_roads.geoparquet`, `raw_buildings.geoparquet`, `manifest.json`, and `validation.json`.
- The wrapper reads existing local OSM pipeline GeoJSON only. It does not run OSMnx, Overpass, scraping, downloads, network access, installs, migrations, or config changes.
- It writes GeoParquet geometry artifacts, verifies GeoParquet `geo` metadata, adds sanitized `local_osm_pipeline/` artifact refs, row-level refs, deterministic row hashes, source/provenance fields, CRS assumptions, and explicit disabled-layer metadata.
- It records `raw_tags_preserved=false` and `source_tag_payload_status=not_preserved_in_simplified_pipeline_output` on every row because the discovered road/building GeoJSON files already lost full OSM tags.
- Real smoke run against the discovered local artifacts succeeded outside the repository with 39,087 road rows, 11,111 building rows, 0 blockers, and 2 expected warnings: full tags not preserved, and POI/pedestrian/parking/intersection layers absent.
- Accepted use: raw-handoff wrapper QA, path/geometry/provenance QA, and Data QA review of road/building proxy readiness.
- Blocked use: final scoring, user-facing access/walkability/parking/commercial-frontage claims, road access semantics, building-use/ground-floor retail claims, and any POI/pedestrian/parking/intersection features.

OSM road/building wrapped handoff Data QA completed on 2026-06-24:

- Report: `data/osm-road-building-wrapped-handoff-data-qa-report.md`
- Raw handoff verdict: `pass_with_restrictions`.
- Feature dry-run verdict: `restricted_roads_buildings_proxy_only`.
- Scoring verdict: `blocked`.
- Missing-layer verdict: `must_fetch_or_extract` for POI/anchors, pedestrian infrastructure, parking, road intersections, and full road/building OSM tags if stronger semantics are needed.
- Independent QA found 39,087 road rows and 11,111 building rows, GeoParquet metadata present, CRS EPSG:4326, 0 empty geometries, 0 invalid geometries, 0 missing `osm_id`, 0 duplicate `osm_id`, 0 duplicate row hashes, and 0 absolute local path hits in inspected manifest/validation/GeoParquet string columns.
- Roads/buildings may be used only as weak geometry/proxy inputs after parent/Data QA accepts proxy semantics in the feature-layer design.
- Blocked uses remain: final scorecard scoring, top-zone ranking from OSM roads/buildings, user-facing access/walkability/parking/commercial-frontage claims, road access semantics without full tags, building-use/ground-floor retail claims, and all POI/pedestrian/parking/intersection features until missing layers are extracted.

OSM missing-layer extraction completed on 2026-06-24:

- Report: `data/osm-missing-layers-extraction-report.md`
- External script added: `local_osm_pipeline/src/extract_missing_osm_layers.py`.
- Candidate GeoJSON outputs were generated without overwriting the earlier simplified road/building files.
- Candidate output counts: 39,384 full-tag roads, 289,536 full-tag buildings, 21,025 POI/anchor rows, 42,700 pedestrian infrastructure rows, 4,611 parking rows, and 40,331 derived road intersections.
- Full source tags are preserved in `source_tags_json` for source-extracted layers. `raw_road_intersections` is derived and preserves contributing road refs, degree counts, road-class summaries, derivation algorithm, tolerance, and metric CRS.
- QA passed for generated outputs: readable GeoJSON, EPSG:4326, 0 empty geometries, 0 invalid geometries, required fields present, 0 missing/duplicate source IDs for source layers, 0 missing/duplicate intersection IDs, 0 duplicate row hashes, and 0 path-hygiene hits in inspected outputs/report.
- Important warnings: full-tag roads include 3 polygon highway features; full-tag buildings include 139 point and 7 line geometries; parking has 44 `raw_category_value` values reading as literal `nan` after GeoJSON round-trip; intersections are deterministic vertex-cluster proxies, not a routing topology model.
- At extraction time these were candidate artifacts only; the wrapper/Data QA step below is the current canonical raw handoff status.

OSM missing-layer wrapper and Data QA completed on 2026-06-24:

- Tool: `tools/processing/osm_missing_layers_handoff.py`
- Tests: `tests/test_osm_missing_layers_handoff.py`
- Data QA report: `data/osm-missing-layers-wrapped-handoff-data-qa-report.md`
- Wrapped canonical outputs: `raw_roads.geoparquet`, `raw_buildings.geoparquet`, `raw_pois.geoparquet`, `raw_pedestrian_infrastructure.geoparquet`, `raw_parking.geoparquet`, `raw_road_intersections.geoparquet`, `manifest.json`, and `validation.json`.
- Parent smoke run against the external extracted GeoJSONs succeeded with 39,384 roads, 289,536 buildings, 21,025 POI/anchor rows, 42,700 pedestrian infrastructure rows, 4,611 parking rows, and 40,331 derived road intersections; wrapper validation had 0 blockers and 4 expected warnings.
- Data QA verdicts: canonical raw handoff `pass_with_restrictions`, limited feature dry-run `allowed_with_proxy_caveats`, final scoring `blocked`, user-facing claims `blocked`.
- Data QA independently confirmed all six GeoParquet files are readable, include GeoParquet metadata, use EPSG:4326, match expected and manifest row counts, have 0 empty/invalid geometries, preserve required IDs and unique row hashes, and have no real local path hits in manifest, validation, or GeoParquet string columns.
- Source layers preserve full tags in `source_tags_json` and set `raw_tags_preserved=true`. `raw_road_intersections` is correctly marked as derived proxy data with `raw_tags_preserved=false`.
- Remaining restrictions: road polygons, non-polygon building rows, parking `nan`/null helper values, intersection proxy semantics, OSM completeness, source-use status, and OSM POI/Yandex duplicate policy must be handled before scoring or user-facing claims.

Yunusobod normalized feature-layer dry run implemented and Data-QA accepted on 2026-06-25:

- Tool: `tools/processing/yunusobod_feature_layer_dry_run.py`
- Tests: `tests/test_yunusobod_feature_layer_dry_run.py`
- Data QA report: `data/yunusobod-feature-layer-dry-run-data-qa-report.md`
- Output artifact: `yunusobod_feature_layer_dry_run.geoparquet` plus `manifest.json` and `validation.json`.
- Parent smoke run joined the accepted H3 candidate layer, wrapped capped Yandex businesses, six wrapped OSM/access layers, and wrapped official geo/social artifacts into 389 feature rows, one per H3 candidate.
- Data QA verdicts: normalized feature-layer dry run `pass_with_restrictions`, final scoring `blocked`, user-facing claims `blocked`.
- Data QA independently confirmed GeoParquet metadata, EPSG:4326 stored geometry, 389 valid geometries, unique/non-null `zone_id` and `h3_index`, 0 blockers, 7 expected warnings, 0 real local path hits, no score/rank/recommendation columns, `feature_layer_status=dry_run_not_scoring`, and `scorecard_ready=false`.
- Yandex feature counts remain capped/prototype/non-exhaustive: 604 input rows, 604 valid coordinate rows, 228 candidate-covered rows, and 376 outside-candidate-or-invalid rows. The 500m Yandex catchment counts are computed from candidate-covered points, not raw bbox rows.
- OSM/access fields are proxy-only and preserve caveats: 39,384 roads, 289,536 buildings, 21,025 POIs, 42,700 pedestrian infrastructure rows, 4,611 parking rows, and 40,331 derived intersections. Known exception counts remain visible: 3 road polygons skipped for road-length metrics, 146 non-polygon building rows skipped for footprint metrics, and 44 parking unknown-category helpers.
- Official geo/social context is area-weighted mahalla-level proxy enrichment: 64 mahallas, 64 social-stat rows, social nulls preserved, field coverage recorded, 128 low-social-coverage rows flagged, and CERR AI insight text not read.
- Remaining restrictions before scorecard: handle 119 edge candidates, 128 low-social-coverage candidates, OSM/Yandex duplicate policy, source-use status, scorecard eligibility thresholds, confidence labels, and final top-5 geographic deduplication.

Phase 0F scorecard gates accepted on 2026-06-25:

- ADR: `decisions/ADR-0005-scorecard-gates-before-ranking.md`
- Critique report: `data/yunusobod-scorecard-gates-design-critique.md`
- The gate stage must run before formulas or ranking and must emit eligibility, top-5 eligibility, confidence ceiling, component status, risk reason codes, and blocked-claim fields.
- Artifact-level gates block scoring if validation, row grain, CRS/measurement metadata, path hygiene, required caveat flags, social null-preservation flags, AI-insight exclusion, or score/rank-column absence fail.
- Top-5 eligibility requires `candidate_clipped_area_ratio >= 0.50`, valid geometry, computable 500m catchment, no artifact blocker, and at least one local demand/activity proxy family from capped Yandex candidate-covered businesses or OSM POI/anchor context. Official geo/social context alone is not enough.
- Edge candidates with `candidate_clipped_area_ratio < 0.80`, low social coverage, boundary disagreement, capped Yandex, OSM proxy-only, OSM/Yandex duplicate unresolved, and source-use unresolved all lower confidence or block claims rather than silently becoming suitability evidence.
- Current component status for Phase 0F: demand/activity `restricted_proxy`, competition balance `restricted_proxy`, access/convenience `restricted_proxy`, commercial environment `restricted_proxy`, customer pain opportunity `disabled`, confidence `enabled`.
- True direct saturation, chain pressure, competitor quality, Yandex attendance/activity, review pain/freshness/sentiment, and OSM/Yandex merged food counts remain disabled until separate owner/Data QA decisions accept those inputs.
- Weight handling must record enabled, restricted-proxy, disabled, and rank-countable weight shares separately. Restricted proxy weight can count only for internal/offline Phase 0 ranking, not as validated evidence completeness.
- No Phase 0F row can receive `high` confidence under the current capped/proxy evidence stack.

Yunusobod scorecard gate artifact implemented and Data-QA accepted on 2026-06-25:

- Tool: `tools/processing/yunusobod_scorecard_gates.py`
- Tests: `tests/test_yunusobod_scorecard_gates.py`
- Data QA report: `data/yunusobod-scorecard-gates-data-qa-report.md`
- Output artifact: `yunusobod_scorecard_gates.geoparquet` plus `manifest.json` and `validation.json`.
- The tool consumes the accepted feature-layer GeoParquet plus its manifest/validation and writes gate/classification fields only. It does not create suitability scores, formula outputs, ranks, recommendation levels, top-5 selection, or user-facing claims.
- Parent smoke run against the accepted feature-layer output produced 389 gate rows, 0 blockers, and 4 expected warnings.
- Smoke summary: 317 `score_eligible`/top-5-eligible rows, 72 `score_only_not_top5_eligible` rows, 0 blocked rows, 292 medium confidence ceilings, 25 low confidence ceilings, and 72 very-low confidence ceilings.
- Guard checks passed: 0 high-confidence rows, 0 social-context-only top-5 rows, 0 forbidden score/rank columns, 0 formula/ranking/top-5/user-facing claim flags, GeoParquet metadata present, EPSG:4326 stored geometry, and 0 real local path hits in manifest/validation/output string columns.
- Data QA independently confirmed all three output files are readable, row counts and manifest/validation counts match, `zone_id` and `h3_index` are unique/non-null, required blocked-claim and disabled-reason codes are present, and warning codes are expected/non-blocking.
- Component weight shares are explicit: `enabled_weight_share=0.0`, `restricted_proxy_weight_share=0.9`, `disabled_weight_share=0.1`, and `rank_countable_weight_share=0.9` for internal/offline Phase 0 only.
- Allowed use: gate QA, regression checks, and formula precondition checks only.
- Superseded next step: deterministic formula, ranking/dedup, and evidence packet artifacts are now implemented and Data-QA accepted with restrictions; report schema/prompt guardrails are the next blocked layer.

Yunusobod scorecard formula artifact implemented and Data-QA accepted on 2026-06-25:

- Tool: `tools/processing/yunusobod_scorecard_formulas.py`
- Tests: `tests/test_yunusobod_scorecard_formulas.py`
- Data QA report: `data/yunusobod-scorecard-formulas-data-qa-report.md`
- Output artifact: `yunusobod_scorecard_formulas.geoparquet` plus `manifest.json` and `validation.json`.
- The tool consumes the accepted feature-layer dry run and the Data-QA-accepted gate artifact, validates one-to-one `zone_id`/`h3_index` alignment, and emits internal/offline deterministic formula scores only.
- Formula design preserves accepted v0 weights without redistributing disabled customer-pain weight: max possible current-component score is 90.0 because `customer_pain_opportunity` remains disabled.
- Disabled sub-signals remain disabled: direct saturation, chain pressure, competitor quality, Yandex attendance/activity, review pain, review freshness, and sentiment are not emitted as numeric scores.
- Confidence remains separate from suitability: `confidence_blended_into_suitability=false`, and confidence ceilings are inherited from gates rather than used as formula inputs.
- Parent real smoke run against the accepted feature layer and gate outputs produced 389 formula rows: 317 `formula_eligible_after_gates`, 72 `diagnostic_score_only_not_top5_eligible`, and 0 blocked rows.
- Real smoke summary: 389 formula scores created, 0 ranking rows, 0 top-5 selection rows, 0 user-facing claim rows, internal post-risk formula score min 0.0, median 42.582745, max 86.141544, 0 blockers, and 5 expected warnings.
- Data QA verdict: `pass_with_restrictions` for internal/offline formula QA and regression use.
- Data QA independently confirmed readable GeoParquet/manifest/validation outputs, EPSG:4326 geometry metadata, 389 unique/non-null `zone_id` and `h3_index` values, 317 formula-eligible rows, 72 diagnostic score-only/not-top5 rows, 0 blocked rows, expected score range 0.0/42.582745/86.141544, disabled customer-pain weight not redistributed, disabled direct saturation/chain/review/attendance sub-signals absent, confidence separate from suitability, gate continuity preserved, edge/no-demand safeguards preserved, clean path hygiene, and expected non-blocking warnings.
- Allowed use: formula QA/regression, internal/offline Phase 0 diagnostics that preserve capped/proxy/source-use caveats, and input to later ranking design.
- Superseded next step: deterministic ranking/dedup and evidence packet artifacts are now implemented and Data-QA accepted with restrictions; report schema/prompt guardrails are the next blocked layer.

Yunusobod ranking/dedup artifact implemented and Data-QA accepted on 2026-06-25:

- Tool: `tools/processing/yunusobod_scorecard_ranking_dedup.py`
- Tests: `tests/test_yunusobod_scorecard_ranking_dedup.py`
- Data QA report: `data/yunusobod-scorecard-ranking-dedup-data-qa-report.md`
- Output artifact: `yunusobod_scorecard_ranking_dedup.geoparquet` plus `manifest.json` and `validation.json`.
- The tool consumes the Data-QA-accepted formula artifact, preserves all input rows, filters the ranking pool to `formula_eligible_after_gates` plus `top5_eligibility=true`, excludes all `diagnostic_score_only_not_top5_eligible` rows, sorts deterministically, and applies greedy 800m distance-constrained deduplication using `anchor_lon`/`anchor_lat` projected to EPSG:32642.
- It creates internal ranking and internal top-zone selection audit fields only. It keeps `top5_selection_created=false`, `public_top5_selection_created=false`, `evidence_packet_created=false`, `report_created=false`, `recommendation_levels_created=false`, `exact_public_score_created=false`, and `user_facing_claims_created=false`.
- Parent real smoke run against the accepted formula output produced 389 output rows: 317 eligible ranking-pool rows, 72 diagnostic-excluded rows, 0 blocked rows, 5 accepted internal top-zone rows, 2 suppressed near-duplicate rows, and 310 eligible-not-selected-after-limit rows.
- Smoke selected zones are at least 1139.19714m apart under the EPSG:32642 projected anchor-distance check; 0 diagnostic rows were selected, 0 public top-5/user-facing flags were true, validation had 0 blockers and 2 expected warnings.
- Data QA verdict: `pass_with_restrictions` for internal/offline ranking/dedup QA and regression use.
- Data QA independently confirmed readable GeoParquet/manifest/validation outputs, EPSG:4326 stored geometry, EPSG:32642 measurement metadata, 389 unique/non-null `zone_id` and `h3_index` values, manifest/validation count reconciliation, 5 selected internal zones, 72 diagnostic rows excluded, 0 diagnostic rows selected, 2 near-duplicates suppressed, minimum selected-zone distance 1139.19714m, required audit fields present, clean path hygiene, and expected non-blocking warnings.
- Allowed use: ranking/dedup QA/regression, internal/offline selected-zone audit, internal review of ordering/suppression behavior, and input to later evidence packet design.
- Superseded next step: evidence packet schema and guardrails are now implemented and Data-QA accepted with restrictions; report schema/prompt guardrails are the next blocked layer.

Yunusobod evidence packet artifact implemented and Data-QA accepted on 2026-06-25:

- Tool: `tools/processing/yunusobod_scorecard_evidence_packets.py`
- Tests: `tests/test_yunusobod_scorecard_evidence_packets.py`
- Data QA report: `data/yunusobod-scorecard-evidence-packets-data-qa-report.md`
- Output artifact: `yunusobod_scorecard_evidence_packets.json` plus `manifest.json` and `validation.json`.
- The tool consumes the Data-QA-accepted formula artifact and Data-QA-accepted ranking/dedup artifact, joins the 5 selected internal zones back to formula component evidence by `zone_id`/`h3_index`, and emits compact internal/offline JSON packets.
- It creates `evidence_packet_created=true` only for this internal artifact. It keeps `report_created=false`, `report_text_created=false`, `llm_report_created=false`, `user_facing_claims_created=false`, `public_top5_selection_created=false`, `exact_public_score_created=false`, and `recommendation_levels_created=false`.
- Packets include selected-zone identity, internal dedup rank, anchor, confidence ceiling, score band, internal diagnostics, component evidence, source/proxy snapshot, confidence/risk/blocked/eligibility reason codes, and per-packet LLM guardrails.
- Exact internal formula score is allowed only under `internal_diagnostics`; no exact public score/display score is emitted.
- Customer pain remains disabled/null and is not converted into a positive evidence claim.
- Parent real smoke run against accepted formula and ranking/dedup outputs produced 5 packets from 389 formula rows and 389 ranking rows, with 0 blockers and 2 expected warnings: `evidence_packet_internal_only` and `report_generation_not_created`.
- Smoke validation confirmed packet count, public/report/user-facing flags false, exact score placement, non-empty blocked/risk codes, offline verification guardrails, customer pain disabled, and output path hygiene.
- Data QA verdict: `pass_with_restrictions` for internal/offline evidence packet QA and regression use.
- Data QA independently confirmed readable JSON outputs, artifact kind `evidence_packet_internal_dry_run`, scope `offline_pilot_internal_only`, 5 packets, matching upstream counts, `validation.ok=true`, 0 blockers, 2 expected warnings, public/report/user-facing flags false, exact score placement only under `internal_diagnostics`, selected-zone ordering/alignment, blocked/risk/confidence/eligibility reasons, source/proxy snapshots, disabled customer-pain behavior, global guardrails, and clean path hygiene.
- Allowed use: evidence-packet QA/regression, internal packet review, and input to later structured report JSON plus prompt guardrail design after parent acceptance.
- Still blocked: LLM report generation, report prose, public top-5 recommendations, exact public scores, recommendation levels, production/source-use-safe claims, and all public/user-facing claims remain blocked until structured report and prompt guardrail artifacts are separately designed, implemented, and QA-accepted.
- Superseded next step: structured report JSON contract and prompt guardrails now exist as a draft internal design contract; report implementation and report prose remain blocked.

Yunusobod structured report contract drafted on 2026-06-25:

- Report/schema owner output: `reporting/yunusobod-structured-report-contract.md`
- Status: `rf_fixed_passed_for_schema_validator_implementation`.
- The contract is vendor-agnostic and does not select an LLM provider, model, SDK, API endpoint, or production prompt.
- It defines the structured JSON report boundary, allowed transformations from evidence packets, forbidden transformations, required caveats, failure behavior, and future validation gates.
- Evidence packets remain the only allowed report input. Raw source files, formula tables, ranking tables, chat history, web search, and local knowledge are not allowed as additional report evidence.
- The proposed report JSON supports metadata, scope, zones, comparative summary, component summaries, caveats, confidence explanation, offline validation checklist, blocked claims, audit trace, and validation status.
- Public/display fields must not expose exact internal scores, exact component scores, exact weighted contributions, or exact rank-countable weight shares.
- Current unresolved report-design issues: whether access/convenience raw sub-counts should be added to packets before reporting, safe coarse recommendation label mapping, final Russian UX wording for caveats/confidence, source-use status, OSM/Yandex duplicate policy, and report-stage validator implementation.
- Still blocked: actual LLM report generation, report prose, public top-5 recommendations, exact public scores, recommendation levels, production/source-use-safe claims, and all user-facing claims remain blocked until the report schema/validator and report-stage QA pass.
- Critique owner output: `reporting/yunusobod-structured-report-contract-critique.md`
- Critique verdict: `block_until_revised`.
- Critique blockers: the draft requires report fields not present in current evidence packets, mixes internal JSON with display/user-facing fields before report-stage QA, and leaves several validation gates too vague for safe implementation.
- Required revision themes: define how scope/display metadata is sourced without breaking the evidence-packet boundary, split internal structured output from public/display rendering, make validation gates path-specific and testable, require lossless propagation of packet reason/block codes, forbid positive competition/access claims from restricted-proxy evidence, define exact-score leakage allow/deny paths, align report-stage status flags with upstream packet flags, and use approved caveat concepts/phrase IDs plus encoding checks for Russian text.
- Revised contract commit: `d997756 Revise Yunusobod report contract draft`.
- Recritique owner output: `reporting/yunusobod-structured-report-contract-recritique.md`
- Recritique verdict before RF fixes: `pass_with_required_fixes_before_implementation`.
- RF-fixed contract commit: `7e631e7 Apply Yunusobod report contract RF fixes`.
- Final review owner output: `reporting/yunusobod-structured-report-contract-final-review.md`.
- Final review verdict: `pass_for_schema_validator_implementation`.
- Implementation owner output: `tools/processing/yunusobod_structured_review.py`.
- Tests: `tests/test_yunusobod_structured_review.py`.
- The implementation consumes the internal evidence packet JSON plus optional manifest/validation JSON and emits `yunusobod_structured_review.json`, `manifest.json`, and `validation.json`.
- It implements the schema/equivalent contract procedurally because required gates are relational: global-guardrail deep copy, top-level guardrail propagation, code-family path preservation, packet-order preservation, exact-score leakage denial, free-text path denial, confidence no-upgrade, and blocked failure artifacts.
- Parent test run after owner handoff: `python -m pytest -q tests/test_yunusobod_structured_review.py` passed 8 tests; `python -m pytest -q` passed 70 tests.
- Data QA/report-stage QA report: `reporting/yunusobod-structured-review-data-qa-report.md`.
- Data QA verdict: `pass_with_restrictions`.
- Data QA smoke run against the accepted evidence packet artifact produced `yunusobod_structured_review.json`, `manifest.json`, and `validation.json` with `validation.ok=true`, 0 blockers, 2 expected warnings, `artifact_kind=structured_review_internal_dry_run`, `status=ready_for_internal_review`, 5 selected internal zones, required false report/public flags preserved, no forbidden top-level fields, no copied `internal_diagnostics`, no exact-score leakage, code-family propagation preserved, confidence not upgraded, and no real local path hits.
- Allowed use: internal/offline structured-review QA, guardrail regression checks, and internal review of code-family propagation, blocked-claim propagation, and confidence-ceiling behavior.
- Report owner draft plan: `reporting/yunusobod-report-stage-renderer-prompt-plan.md`.
- The plan keeps LLM calls, report prose, public rendering, recommendation labels, exact public scores, and user-facing claims blocked. It proposes a deterministic report-stage preflight first, plus explicit continued blocks for Q-0044/Q-0045/Q-0046 unless later owner/Data-QA work extends accepted artifacts.
- Critique/review owner output: `reporting/yunusobod-report-stage-renderer-prompt-plan-critique.md`.
- Critique verdict: `pass_with_required_fixes_before_implementation`.
- Parent/critique resolution: the initial encoding concern was rechecked and is not a source-file blocker; the plan and critique pass UTF-8/mojibake marker checks when read as UTF-8.
- Required fixes for the next implementation handoff: scope the first implementation to deterministic preflight only; do not create prompt envelope, LLM output, renderer output, public output, report prose, display labels, recommendation labels, or `*_ru` fields; require non-empty blocked-claim/code propagation and an explicit forbidden-transform denylist for current Yunusobod inputs; add negative fixtures for validation/manifest mismatch, guardrail boolean changes, true report/public flags, evidence-packet audit mismatches, copied exact/internal score fields, hard-coded display metadata, prompt/renderer/prose artifacts, unsafe claims, path leaks, URLs, and mojibake; require fail-closed output while upstream permission flags remain false.
- Implementation owner output: `tools/processing/yunusobod_report_stage_preflight.py`.
- Tests: `tests/test_yunusobod_report_stage_preflight.py`.
- The implementation consumes the accepted internal structured-review JSON plus required validation JSON, optional manifest JSON, and optional evidence-packet audit inputs. It emits `yunusobod_report_stage_preflight.json`, `manifest.json`, and `validation.json`.
- A valid current preflight artifact remains fail-closed with `status=blocked_until_report_stage_qa`; it creates no prompt envelope, LLM output, renderer output, report prose, public output, display labels, recommendation labels, exact public scores, or user-facing claims.
- Parent test run after owner handoff: `python -m pytest -q tests/test_yunusobod_report_stage_preflight.py` passed 42 tests; `python -m pytest -q` passed 112 tests. Scoped path/mojibake checks over the new tool and test files had no hits.
- Data QA/report-stage QA report: `reporting/yunusobod-report-stage-preflight-data-qa-report.md`.
- Data QA verdict: `pass_with_restrictions`.
- Data QA smoke run against the accepted real structured-review artifact plus accepted evidence-packet audit inputs produced `artifact_kind=report_stage_preflight_internal`, `status=blocked_until_report_stage_qa`, `validation.ok=true`, 0 blockers, and 2 expected warnings: `report_stage_preflight_internal_only` and `later_stage_generation_not_created`.
- Data QA independently confirmed 5 locked zone refs preserve structured-review and evidence-packet order, false report/public/prose/LLM/recommendation/exact-public/user-facing flags remain false, blocked claims and risk/confidence/eligibility/report-stage codes propagate non-empty, the forbidden-transform denylist is explicit and non-empty, display metadata remains unavailable, public rendering stays blocked, and no score, local-path, URL, or mojibake leakage was found in inspected outputs.
- Allowed use: internal/offline report-stage preflight QA and regression only.
- Next allowed step: resolve or explicitly preserve blocks for Q-0044 access sub-counts, Q-0045 recommendation labels, and Q-0046 display metadata before any prompt envelope, report prose, public rendering, or user-facing claims.
- Still blocked: prompt-envelope generation, LLM calls, report prose, public rendering/top-5, exact public scores, recommendation levels, production/source-use-safe claims, user-facing claims, and any confidence upgrade beyond packet ceilings.

Process note:

- The Yandex owner-agent committed its bounded owner output directly even though the parent prompt requested no commit. Parent reviewed the output afterward and is integrating only shared-memory references/status in a separate commit.

## Yunusobod Pilot

Accepted pilot output:

- Top 5 micro-zones inside Yunusobod.
- Evidence table per zone.
- Structured AI report JSON.
- Readable Russian report.
- Validation checklist for manual/local review.

Accepted quick-service v0 starting weights:

- Demand and activity: 0.30.
- Competition balance: 0.25.
- Access and convenience: 0.25.
- Commercial environment: 0.10.
- Customer pain opportunity: 0.10.
- Risk penalties apply separately.
- Confidence is separate and must not be blended into suitability.

## Latest Decisions

- `decisions/ADR-0001-v1-scope-and-analysis-boundary.md`
- `decisions/ADR-0002-quick-service-pilot-scorecard.md`
- `decisions/ADR-0003-data-ownership-and-codex-collaboration.md`
- `decisions/ADR-0004-shared-local-processing-format-and-runtime.md`
- `decisions/ADR-0005-scorecard-gates-before-ranking.md`

## Relevant Research

- `research/2026-06-23-location-intelligence-and-eatery-taxonomy.md`
- `research/2026-06-23-food-cluster-and-competition-scoring.md`
- `research/2026-06-23-poi-business-review-data-quality-validation.md`
- `research/2026-06-23-yandex-parser-output-validation.md`
- `research/2026-06-24-local-processing-format-runtime.md`

## Next Recommended Steps

1. Use `phase-0-pilot-plan.md` as the current roadmap.
2. Keep current accepted inputs fail-closed for prompt-envelope generation, report/prose/public rendering, labels, confidence upgrades, and user-facing claims unless a later parent/Data-QA transition explicitly changes upstream permission flags.
3. Resolve or explicitly preserve blocks for Q-0044 access sub-counts, Q-0045 recommendation labels, and Q-0046 display metadata before any report prose or public rendering.
4. Assign the next report-owner task only after that decision boundary is clear; any prompt-envelope or renderer work must remain separately scoped, implemented, and QA-accepted before use.
5. Generate one offline Yunusobod quick-service pilot report only after prompt envelope, renderer, LLM/prose output, and report-stage QA are separately implemented and accepted.

## Active Risks

See `risks.md`.
