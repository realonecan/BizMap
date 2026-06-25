# Yunusobod Feature-Layer Dry-Run Data QA Report

Date: 2026-06-25

Owner: Data QA Owner

## Verdict

Raw normalized feature-layer dry run verdict: `pass_with_restrictions`.

Final scoring verdict: `blocked`.

User-facing claims verdict: `blocked`.

The artifact is acceptable for Phase 0E normalized feature-layer plumbing and QA only. It preserves the required non-scoring status: `feature_layer_status=dry_run_not_scoring`, `scorecard_ready=false`, `ranking_created=false`, and `user_facing_claims_created=false`. Final scorecard rules, ranking, recommendation levels, top-5 selection, and public claims remain blocked until scorecard rules/gates and source-use/confidence handling are defined and accepted.

## Inputs Inspected

- Parent smoke output: `<outside-repo-temp-output>/bizmap_feature_layer_parent_20260625_135652`.
- Output artifacts inspected: `yunusobod_feature_layer_dry_run.geoparquet`, `manifest.json`, and `validation.json`.
- Implementation commit inspected: `aef8c8c Add Yunusobod feature layer dry run`.
- Accepted upstream reports read:
  - `docs/ai/data/yunusobod-h3-candidate-layer-qa.md`
  - `docs/ai/data/yandex-business-polygon-filter-qa.md`
  - `docs/ai/data/yandex-wrapped-handoff-data-qa-report.md`
  - `docs/ai/data/osm-missing-layers-wrapped-handoff-data-qa-report.md`
  - `docs/ai/data/official-geo-social-wrapped-handoff-data-qa-report.md`

## Checks

GeoParquet/readability:

- `yunusobod_feature_layer_dry_run.geoparquet` is readable with GeoPandas.
- PyArrow metadata includes `geo`; metadata keys are `ARROW:schema`, `geo`, and `pandas`.
- Stored geometry CRS resolves to EPSG:4326.
- Geometry rows: 389 total; 385 `Polygon`, 4 `MultiPolygon`; 0 missing, 0 empty, 389 valid.

Candidate row integrity:

- Output rows: 389.
- Manifest `candidate_rows=389` and `output_rows=389`.
- `zone_id`: 389 unique, 0 null.
- `h3_index`: 389 unique, 0 null.
- Boundary/edge caveats are visible: 119 `boundary_edge_flag=true`, 119 `edge_candidate=true`, and 63 `boundary_disagreement_flag=true`.

Scoring/ranking/user-facing claims:

- Forbidden score/rank/recommendation columns are absent: no `suitability_score`, `score`, `rank`, `recommendation_level`, `top5_rank`, or `top_zone_rank`.
- `feature_layer_status=dry_run_not_scoring` for all 389 rows.
- `scorecard_ready=false` for all 389 rows.
- `user_facing_claims_blocked=true` for all 389 rows.
- Claim-blocking status is explicit; no top-5 or recommendation artifact was created.

Yandex capped prototype signals:

- Manifest counts: 604 input Yandex rows, 604 valid coordinate rows, 228 candidate-covered rows, and 376 outside-candidate-or-invalid rows.
- `yandex_fields_are_capped_prototype_non_exhaustive=true` for all 389 rows.
- `yandex_signal_semantics=capped_search_output_density_prototype_not_exhaustive_competitor_density`.
- `yandex_candidate_filter_semantics=only_candidate_covered_points_used_bbox_leakage_excluded`.
- Recomputed per-candidate cell counts sum to 228, matching candidate-covered rows.
- Plausible bbox leakage check passed from output/code inspection: 500m Yandex catchment counts are computed from assigned candidate-covered points, not the 604 raw bbox rows. The unit test for this behavior passed.

OSM/access proxy signals:

- Manifest source row counts are visible and aligned with accepted raw handoff counts: roads 39,384; buildings 289,536; POIs 21,025; pedestrian infrastructure 42,700; parking 4,611; derived road intersections 40,331.
- `osm_fields_are_proxy_only=true` for all 389 rows.
- `osm_proxy_semantics=mapped_osm_proxy_not_final_scoring_or_user_facing_claim`.
- Road polygon exception is visible: manifest `road_polygon_rows_total=3`; output `osm_road_polygon_skipped_count_500m` is present and non-null for all rows.
- Building exception is visible: manifest `building_non_polygon_rows_total=146`; output `osm_building_non_polygon_skipped_count_500m` is present and non-null for all rows.
- Parking unknown helper exception is visible: manifest `parking_unknown_category_rows_total=44`; output `osm_parking_unknown_category_helper_count_500m` is present and non-null for all rows.
- Intersection proxy semantics are visible through `osm_intersection_semantics=derived_vertex_cluster_proxy_not_routing_topology`.
- Duplicate policy remains unresolved and visible: `osm_poi_yandex_duplicate_policy_unresolved=true` for all 389 rows and `osm_poi_yandex_duplicate_policy_status=unresolved`.

Official geo/social context:

- Manifest counts: 64 `raw_mahallas` and 64 `raw_social_stats`.
- Candidate primary mahalla STIRs cover 64 unique mahallas across the feature layer.
- `official_geo_social_semantics=mahalla_level_area_weighted_context_proxy`.
- `social_area_weighted_proxy_estimate=true` and `social_nulls_preserved=true` for all 389 rows.
- `social_area_weighted_field_coverage_json` is present and records field-level coverage ratios.
- `low_social_coverage_flag=true` for 128 rows.
- `ai_insights_required_or_read=false` for all 389 rows; no generated AI insight text column is present.

Manifest/validation gates:

- `validation.json` has `ok=true`, 0 blockers, 7 warnings, and all validation gates true.
- Gates explicitly pass for output row count, EPSG:4326 stored geometry, EPSG:32642 measurement CRS, dry-run status, `scorecard_ready=false`, scoring-column absence, path hygiene, capped Yandex flags, OSM proxy flags, unresolved source-use visibility, unresolved duplicate-policy visibility, social area-weighting visibility, and null-preservation visibility.

Path hygiene:

- No real local path hits were found in `manifest.json`.
- No real local path hits were found in `validation.json`.
- No real local path hits were found in GeoParquet string columns.
- Manifest input refs use sanitized `<outside-repo-temp-output>/...` labels only.

## Warnings/Risks

Expected non-blocking warnings in `validation.json`:

- `dry_run_not_scoring`
- `source_use_unresolved`
- `osm_poi_yandex_duplicate_policy_unresolved`
- `osm_road_polygon_rows_skipped` with example `3`
- `osm_building_non_polygon_rows_skipped` with example `146`
- `osm_parking_unknown_category_helpers` with example `44`
- `edge_candidates_present` with example `119`

Residual risks:

- Capped Yandex search output is not exhaustive competitor coverage.
- OSM/access layers are proxy-only and can be unevenly mapped or tagged.
- OSM food POIs are not deduplicated or merged with Yandex businesses.
- Intersection counts are vertex-cluster proxies, not routing topology.
- 119 edge candidates and 128 low-social-coverage candidates require confidence/eligibility rules before scoring.
- Source-use status remains unresolved for production.

No blocker was found for restricted Phase 0E dry-run use.

## Allowed Uses

- Phase 0E normalized feature-layer plumbing and QA.
- Schema/readback/path-hygiene regression checks.
- Dry-run feature inspection per H3 candidate.
- Limited capped Yandex candidate-covered business-density prototype, explicitly labeled non-exhaustive.
- OSM/access metric experiments only as proxy fields with the caveats preserved.
- Official geo/social area-weighted context enrichment with null and low-coverage caveats preserved.
- Input to later scorecard design discussions as a feature availability/provenance artifact, not as scored evidence.

## Blocked Uses

- Final scorecard scoring.
- Ranking, recommendation levels, or top-5 zone selection.
- User-facing claims about best locations, demand, competitor saturation, access, walkability, parking, commercial frontage, deprivation, risk, or opportunity.
- Treating 228 candidate-covered Yandex rows as all Yunusobod businesses.
- Review pain, sentiment, freshness, attendance, or activity scoring.
- Treating OSM absence as real-world absence.
- Treating OSM intersections as a routing graph.
- Merging OSM food POIs with Yandex businesses before a duplicate/taxonomy policy is accepted.
- Production use before source-use status is resolved.

## Files Touched

- `docs/ai/data/yunusobod-feature-layer-dry-run-data-qa-report.md`

## Assumptions

- The parent smoke output directory corresponds to commit `aef8c8c Add Yunusobod feature layer dry run`.
- The upstream accepted QA reports listed above remain authoritative for source restrictions.
- GeoPandas/PyArrow reads are sufficient for this bounded Data QA pass.
- The sanitized `<outside-repo-temp-output>/...` labels in the manifest are intentional and should remain the only committed path references.
- Social null preservation is represented through source QA, row-level `social_nulls_preserved=true`, and field-coverage metadata; the area-weighted proxy output fields may still be non-null after overlay where covered source fields exist.

## Tests Run

- Read required project instructions and memory files: passed.
- Read accepted upstream QA reports: passed.
- Inspected commit `aef8c8c` stat, implementation shape, and feature-layer tests: passed.
- Listed parent smoke output: found `manifest.json`, `validation.json`, and `yunusobod_feature_layer_dry_run.geoparquet`.
- Loaded `manifest.json` and `validation.json`: passed; validation `ok=true`, 0 blockers, 7 warnings.
- Loaded GeoParquet with GeoPandas and checked PyArrow metadata: passed; `geo` metadata present and CRS EPSG:4326.
- Checked row count, unique `zone_id`, unique `h3_index`, geometry health, scoring-column absence, dry-run flags, Yandex capped flags, OSM proxy flags, official geo/social proxy flags, AI-insight exclusion, source-use/duplicate-policy flags, and path hygiene: passed.
- Ran `python -m pytest -q tests/test_yunusobod_feature_layer_dry_run.py -p no:cacheprovider`: passed, 7 tests.
- Did not edit generated outputs, shared memory, code, tests, configs, or other docs.
- Did not commit, install dependencies, run migrations, use network, spawn/delegate, or run destructive commands.
