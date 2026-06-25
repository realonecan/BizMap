# Phase 0 Pilot Plan

Last updated: 2026-06-25

## Objective

Prove that BizMap can generate one credible offline pilot report for Yunusobod, Tashkent, focused on quick-service / street-food eateries.

The pilot should rank top 5 micro-zones inside Yunusobod and explain the evidence, risks, confidence, and offline validation steps.

## Not The Goal

Phase 0 is not:

- interactive UI,
- SaaS product,
- production pipeline,
- all Tashkent districts,
- all eatery profiles,
- exact revenue prediction,
- perfect data coverage.

## Done Criteria

Phase 0 is done when we have:

- Yunusobod geo/social foundation normalized enough for scoring.
- Business/competitor data mapped into direct, indirect, chain, and other useful categories.
- Review pain themes aggregated enough for zone-level opportunity signals.
- POI/anchor/access/environment data mapped into useful feature inputs.
- H3 resolution 9 micro-zones and 500m catchments generated for Yunusobod.
- Feature table per micro-zone.
- Deterministic quick-service scorecard v0.
- Top 5 geographically distinct zones after 800m deduplication.
- Structured evidence packet.
- Russian readable offline pilot report.
- Manual validation checklist.

## Phase Sequence

### Phase 0A: Foundation Docs And Owner Model

Status: done.

Outputs:

- `AGENTS.md`
- `docs/ai/current-state.md`
- `docs/ai/project-brief.md`
- `docs/ai/domain-model.md`
- ADRs for v1 scope, quick-service pilot, and data ownership.
- Owner docs in `docs/ai/owners/`.

### Phase 0B: Geo/Social Foundation

Status: inventory, geospatial plan, preprocessing contract, ADR-0004 wrapper, and Data QA are complete. Canonical official geo/social raw handoff is accepted with restrictions for downstream normalized feature-layer work.

Purpose:

Establish district boundary, mahalla polygons, mahalla stats, H3 candidate strategy, 500m catchments, and geometry QA.

Current outputs:

- `docs/ai/data/official-geo-social-inventory.md`
- `docs/ai/data/geospatial-normalization-plan.md`
- `docs/ai/data/official-geo-social-preprocessing-contract.md`
- `tools/processing/official_geo_social_handoff.py`
- `tests/test_official_geo_social_handoff.py`
- `docs/ai/data/official-geo-social-wrapped-handoff-data-qa-report.md`

Current canonical outputs:

- `raw_mahallas.geoparquet`
- `raw_social_mahalla_stats.parquet`
- `district_context.json`
- `ai_insights_quarantine.json`
- `manifest.json`
- `validation.json`

Data QA result:

- 64 `raw_mahallas`, 64 `raw_social_mahalla_stats`, and 64 AI quarantine records.
- STIR join coverage: 64/64 both directions.
- 0 invalid/empty/non-polygonal mahalla geometries and 0 mahalla geometry repairs.
- Final scoring and user-facing claims remain blocked until normalized feature layer and source-use decisions.

Remaining outputs before ranking:

- Normalized feature-layer rules for mahalla context and area-weighted social-stat enrichment.
- Source-use decision for production.
- Boundary-source caveat handling in confidence and edge-candidate flags.

Decision:

- Use the accepted wrapper outputs as canonical raw official geo/social inputs for Phase 0 normalized feature-layer dry runs, not as direct score evidence.
- Parent-agent drafted the first preprocessing contract too early. Owner-agent critique required stricter Phase 0 gates and more precise source-fidelity rules; the contract has been tightened before moving on.

### Phase 0C: Yandex Business And Review Source

Status: owner draft, static parser validation, source-backed QA research, validator tool, controlled retry plan, fresh capped 42-query validation, fresh capped export schema check, raw-handoff/provenance contract, shared local processing format/runtime decision, Yandex raw-handoff wrapper implementation, wrapped handoff Data QA Gate A acceptance, and business polygon-filter QA complete. Capped coverage is accepted only for raw handoff and limited business point-density prototype using the 228 inside-boundary points, not final scoring.

Purpose:

Inventory and design preprocessing for businesses, reviews, ratings, opening hours, attendance/activity if available, and source IDs.

Expected outputs:

- Yandex source inventory draft: `docs/ai/data/yandex-source-inventory-and-preprocessing-contract.md`.
- Static parser/export validation note: `docs/ai/data/yandex-parser-logic-validation.md`.
- Validator tool: `tools/validation/validate_yandex_export.py`.
- Existing-export validation report: `docs/ai/data/yandex-current-export-validation-report.md`.
- Fresh capped export validation report: `docs/ai/data/yandex-fresh-export-validation-report.md`.
- Fresh capped export schema check: `docs/ai/data/yandex-fresh-export-schema-check.md`.
- Raw-handoff/provenance contract: `docs/ai/data/yandex-raw-handoff-provenance-contract.md`.
- Wrapped handoff Data QA report: `docs/ai/data/yandex-wrapped-handoff-data-qa-report.md`.
- Business polygon-filter QA report: `docs/ai/data/yandex-business-polygon-filter-qa.md`.
- Controlled retry plan: `docs/ai/data/yandex-controlled-run-plan.md`.
- Raw-handoff wrapper: `tools/processing/yandex_raw_handoff.py`.
- Wrapper tests: `tests/test_yandex_raw_handoff.py`.
- Source-backed output validation research: `docs/ai/research/2026-06-23-yandex-parser-output-validation.md`.
- Parser/preprocessing contract draft for `raw_businesses`.
- Parser/preprocessing contract draft for `raw_reviews`.
- Conditional parser/preprocessing contract draft for attendance/activity if available.
- Initial category/subtype mapping risks.
- Chain-detection candidates.
- Review coverage and freshness requirements.

Remaining outputs before feature/scoring use:

- H3 resolution 9 candidate-layer work must join only the 228 inside-boundary capped Yandex business points as a labeled prototype density signal.
- Fuller Yandex coverage or an explicit parent/Data QA waiver is still required before final scoring or competitor saturation claims.
- Review pain/freshness scoring remains disabled for this handoff; the 60 reviews are only parser/join evidence.
- Attendance/activity remains disabled for this handoff because it was not collected.
- Chain-pressure and takeaway features remain disabled until separate validated taxonomy/source-owner work exists.

### Phase 0D: OSM/POI/Access Source

Status: source-owner planning contract, local pipeline discovery, narrow road/building raw-handoff wrapper, road/building Data QA, missing-layer extraction, six-layer ADR-0004 wrapper, and Data QA are complete. Full-tag roads/buildings, POI/anchors, pedestrian infrastructure, parking, and derived road intersections now exist as canonical GeoParquet raw handoff artifacts accepted with restrictions.

Purpose:

Inventory and design preprocessing for roads, intersections, pedestrian infrastructure, buildings, parking, and POIs/anchors.

Expected outputs:

- OSM/access source inventory: `docs/ai/data/osm-poi-access-source-inventory-and-preprocessing-contract.md`.
- Local OSM pipeline discovery: `docs/ai/data/osm-local-pipeline-discovery-report.md`.
- POI/anchor classification draft in the same contract.
- Access/environment preprocessing contract in the same contract.
- Known coverage gaps in the same contract.

Current discovered local artifacts:

- Roads: `local_osm_pipeline/data/raw/osm_roads_tashkent.geojson` with 39,087 features.
- Buildings: `local_osm_pipeline/data/raw/osm_buildings_tashkent.geojson` with 11,111 features.
- Existing mahalla-level features: 585 rows citywide and 64 Yunusobod rows, useful for QA/context but not a replacement for H3/catchment features.
- Missing: explicit POI, pedestrian infrastructure, parking, and road-intersection outputs.

Current implementation:

- Wrapper: `tools/processing/osm_raw_handoff.py`.
- Tests: `tests/test_osm_raw_handoff.py`.
- Output shape: `raw_roads.geoparquet`, `raw_buildings.geoparquet`, `manifest.json`, `validation.json`.
- Real smoke result: 39,087 road rows and 11,111 building rows wrapped with 0 blockers and 2 expected warnings for simplified tags and missing OSM layers.
- Data QA report: `docs/ai/data/osm-road-building-wrapped-handoff-data-qa-report.md`.
- Data QA verdict: raw handoff `pass_with_restrictions`, feature dry-run `restricted_roads_buildings_proxy_only`, scoring `blocked`, missing layers `must_fetch_or_extract`.
- Missing-layer extraction report: `docs/ai/data/osm-missing-layers-extraction-report.md`.
- Extracted candidate GeoJSON counts: 39,384 full-tag roads, 289,536 full-tag buildings, 21,025 POI/anchor rows, 42,700 pedestrian infrastructure rows, 4,611 parking rows, and 40,331 derived road intersections.
- Missing-layer wrapper: `tools/processing/osm_missing_layers_handoff.py`.
- Missing-layer tests: `tests/test_osm_missing_layers_handoff.py`.
- Wrapped outputs: `raw_roads.geoparquet`, `raw_buildings.geoparquet`, `raw_pois.geoparquet`, `raw_pedestrian_infrastructure.geoparquet`, `raw_parking.geoparquet`, `raw_road_intersections.geoparquet`, `manifest.json`, `validation.json`.
- Data QA report: `docs/ai/data/osm-missing-layers-wrapped-handoff-data-qa-report.md`.
- Data QA verdict: canonical raw handoff `pass_with_restrictions`, limited feature dry-run `allowed_with_proxy_caveats`, final scoring `blocked`, user-facing claims `blocked`.

Remaining outputs before feature/scoring use:

- Approved sanitized source artifact signatures for roads, intersections, pedestrian infrastructure, buildings, parking, and OSM-like POIs.
- Extract scope that covers Yunusobod plus enough surrounding area for 500m edge catchments, or explicit source-coverage penalties.
- Cross-source duplicate/taxonomy policy for OSM-like food POIs versus Yandex businesses.
- Feature-specific proxy rules for OSM/access signals, including which metrics are allowed in dry-run experiments and which stay disabled.
- Geometry/type cleanup policy for road polygons, non-polygon building rows, parking `nan` category values, and intersection vertex-cluster limitations before metric calculation.
- Coverage/freshness/confidence fields that prevent OSM sparsity from becoming fake negative evidence.

First dry-run rule:

- OSM/access features may be enabled in the first normalized feature-layer dry run only as proxy inputs under `docs/ai/data/osm-missing-layers-wrapped-handoff-data-qa-report.md`.
- The dry run must preserve blocked-claim boundaries: no final scoring, top-zone ranking from OSM/access features, or user-facing access/parking/walkability/commercial-frontage claims.
- Missing OSM/POI/access data must not be converted into zeros, negative evidence, or user-facing access/parking/walkability claims.
- The dry run may include explicit `source_unavailable`/confidence fields so downstream scoring knows the feature group is disabled, not observed as absent.

### Phase 0E: Normalized Feature Layer

Status: normalized multi-source feature-layer dry run implemented and Data-QA accepted with restrictions. It is accepted for Phase 0E plumbing/QA only; final scoring, ranking/top-5, recommendation levels, and user-facing claims remain blocked.

Purpose:

Define one table or artifact per H3 micro-zone containing all computed signals needed by scorecard v0.

Expected feature groups:

- demand/activity,
- competition balance,
- access/convenience,
- commercial environment,
- customer pain opportunity,
- risk penalties,
- confidence inputs.

Current candidate-layer status:

- Tool: `tools/processing/yunusobod_h3_candidates.py`.
- QA report: `docs/ai/data/yunusobod-h3-candidate-layer-qa.md`.
- Edge policy: `docs/ai/data/h3-edge-assignment-policy.md`.
- Current rule is `boundary_overlap_positive_area`, not center-inside only.
- Current real smoke produced 389 H3 resolution 9 candidate rows and assigned 228/228 inside-boundary capped Yandex business points.
- 119 candidates are boundary-edge/low clipped-area candidates; the normalized feature layer and later scoring must handle these explicitly instead of overinterpreting tiny clipped slivers.

Current normalized feature-layer status:

- Tool: `tools/processing/yunusobod_feature_layer_dry_run.py`.
- Tests: `tests/test_yunusobod_feature_layer_dry_run.py`.
- Data QA report: `docs/ai/data/yunusobod-feature-layer-dry-run-data-qa-report.md`.
- Parent smoke output produced 389 rows, one per H3 candidate, with GeoParquet metadata and WGS84 stored geometry.
- Yandex signals are capped/prototype/non-exhaustive and use 228 candidate-covered rows from 604 capped input rows.
- OSM/access signals are proxy-only, with road polygon, non-polygon building, parking unknown-helper, intersection proxy, and duplicate-policy caveats visible.
- Official geo/social context is area-weighted mahalla-level proxy enrichment; nulls are preserved and CERR AI insight text is not read.
- Data QA found 0 blockers and 7 expected warnings.

Superseded transition status:

- Ranking, 800m geographic deduplication, and internal evidence packets are implemented and Data-QA accepted with restrictions in Phase 0F.
- Public top-5 selection, report generation, exact public scores, recommendation levels, and user-facing claims remain blocked until report guardrails pass.
- OSM/Yandex duplicate/taxonomy policy before OSM food POIs influence competition or demand logic beyond restricted proxy context.

### Phase 0F: Quick-Service Scorecard V0

Status: scorecard gates accepted in ADR-0005, gate artifact implemented, gate-output Data QA passed with restrictions, deterministic formula artifact implemented, formula-output Data QA passed with restrictions, internal ranking/geographic deduplication artifact implemented and Data-QA accepted with restrictions, and evidence packet artifact implemented and Data-QA accepted with restrictions. Reports and user-facing claims are not yet complete.

Purpose:

Convert the feature layer into deterministic ranking.

Accepted starting weights:

- demand/activity: `0.30`
- competition balance: `0.25`
- access/convenience: `0.25`
- commercial environment: `0.10`
- customer pain opportunity: `0.10`

Rules:

- risk penalties apply separately,
- confidence is separate,
- exact public numeric score is not shown,
- LLM does not rank zones.

Accepted gate policy before formulas:

- A scorecard gate artifact/script must run before any formula or rank.
- Gate output must include artifact status, candidate score eligibility, top-5 eligibility, confidence ceiling, component status, reason codes, and blocked claims.
- The gate output must not include suitability scores, ranks, recommendation levels, top-5 selection, or user-facing claims.
- Top-5 eligibility requires a meaningful clipped candidate (`candidate_clipped_area_ratio >= 0.50`) and at least one local demand/activity proxy family from capped Yandex candidate-covered businesses or OSM POI/anchor context; official geo/social context alone is not enough.
- Current broad component statuses are restricted or disabled: demand/activity `restricted_proxy`, competition `restricted_proxy`, access/convenience `restricted_proxy`, commercial environment `restricted_proxy`, customer pain `disabled`, confidence `enabled`.
- No current row can receive `high` confidence because the evidence stack is capped/proxy.

Current gate implementation:

- Tool: `tools/processing/yunusobod_scorecard_gates.py`.
- Tests: `tests/test_yunusobod_scorecard_gates.py`.
- Data QA report: `docs/ai/data/yunusobod-scorecard-gates-data-qa-report.md`.
- Parent smoke output produced 389 gate rows, 317 top-5-eligible rows, 72 score-only/not-top5 rows, and 0 blocked rows.
- Data QA verdict: `pass_with_restrictions`.
- The output has no formula scores, ranks, recommendation levels, top-5 selection, or user-facing claims.
- Allowed use: gate QA, regression checks, and formula precondition checks.
- Blocked use after gate QA: ranking, 800m-deduped top-5 selection, evidence packets, reports, and public/user-facing claims.

Current formula implementation:

- Tool: `tools/processing/yunusobod_scorecard_formulas.py`.
- Tests: `tests/test_yunusobod_scorecard_formulas.py`.
- Data QA report: `docs/ai/data/yunusobod-scorecard-formulas-data-qa-report.md`.
- Parent smoke output produced 389 formula rows, 317 formula-eligible rows, 72 diagnostic score-only/not-top5 rows, and 0 blocked rows.
- The output creates internal/offline formula scores only. It does not create ranks, recommendation levels, top-5 selection, evidence packets, reports, or user-facing claims.
- Customer pain remains disabled and its 0.10 weight is not redistributed; current max possible configured-weight score is 90.0.
- Disabled sub-signals remain disabled: direct saturation, chain pressure, competitor quality, attendance/activity, review pain, freshness, and sentiment are not emitted as numeric scores.
- Confidence ceilings are inherited from gates but not blended into suitability.
- Data QA verdict: `pass_with_restrictions`; allowed use is formula QA/regression, internal/offline diagnostics with caveats, and input to later ranking design.

Current ranking/dedup implementation:

- Tool: `tools/processing/yunusobod_scorecard_ranking_dedup.py`.
- Tests: `tests/test_yunusobod_scorecard_ranking_dedup.py`.
- Data QA report: `docs/ai/data/yunusobod-scorecard-ranking-dedup-data-qa-report.md`.
- Parent smoke output produced 389 rows, 317 eligible ranking-pool rows, 72 diagnostic-excluded rows, 5 accepted internal top-zone rows, 2 suppressed near-duplicate rows, and 0 blockers.
- The tool uses greedy 800m projected-distance deduplication on formula anchors in EPSG:32642.
- It creates internal ranking/dedup audit fields only. Public top-5 selection, evidence packets, reports, exact public scores, recommendation levels, and user-facing claims remain false/blocked.
- Data QA verdict: `pass_with_restrictions`; allowed use is ranking/dedup QA/regression, internal/offline selected-zone audit, and input to later evidence packet design.

Current evidence packet implementation:

- Tool: `tools/processing/yunusobod_scorecard_evidence_packets.py`.
- Tests: `tests/test_yunusobod_scorecard_evidence_packets.py`.
- Data QA report: `docs/ai/data/yunusobod-scorecard-evidence-packets-data-qa-report.md`.
- Parent smoke output produced 5 internal evidence packets from accepted formula and ranking/dedup outputs, with 0 blockers and 2 expected warnings.
- The artifact creates `evidence_packet_created=true` and keeps report text, LLM report, public top-5 selection, exact public scores, recommendation levels, and user-facing claims false/blocked.
- Packets preserve selected-zone audit, formula component evidence, source/proxy caveats, blocked claims, confidence/risk codes, disabled customer-pain status, and offline verification guardrails.
- Data QA verdict: `pass_with_restrictions`; allowed use is evidence-packet QA/regression, internal packet review, and input to later structured report JSON plus prompt guardrail design.

Remaining before report work:

- Design the next renderer/prompt/report-stage plan without executing LLM calls yet.
- Resolve or explicitly preserve blocks for access sub-counts, recommendation labels, and display metadata before any report prose or public rendering.
- Keep public top-5 recommendations, reports, exact public scores, recommendation levels, and user-facing claims blocked until later report guardrails and report-stage QA pass.

### Phase 0G: Offline Pilot Report

Status: RF-fixed report contract passed final review, the internal structured-review schema/equivalent plus procedural guardrail validator is implemented, and Data QA/report-stage QA accepted it with restrictions. The deterministic report-stage preflight tool is implemented, unit-tested, and Data-QA accepted with restrictions against the accepted real structured-review artifact plus evidence-packet audit inputs. Report generation and user-facing claims remain blocked.

Purpose:

Generate one offline report package for Yunusobod quick-service.

Current output:

- `docs/ai/reporting/yunusobod-structured-report-contract.md`: RF-fixed internal structured-review JSON contract and vendor-agnostic prompt guardrails.
- `docs/ai/reporting/yunusobod-structured-report-contract-critique.md`: first critique report, retained as revision context.
- `docs/ai/reporting/yunusobod-structured-report-contract-recritique.md`: recritique report whose required fixes were applied.
- `docs/ai/reporting/yunusobod-structured-report-contract-final-review.md`: final review with verdict `pass_for_schema_validator_implementation`.
- `tools/processing/yunusobod_structured_review.py`: internal structured-review artifact builder plus procedural guardrail validator.
- `tests/test_yunusobod_structured_review.py`: focused tests for successful propagation and invalid guardrail/claim/score/path cases.
- `docs/ai/reporting/yunusobod-structured-review-data-qa-report.md`: Data QA/report-stage QA acceptance report with verdict `pass_with_restrictions`.
- `docs/ai/reporting/yunusobod-report-stage-renderer-prompt-plan.md`: report-owner draft plan for deterministic report-stage preflight, prompt boundary, renderer boundary, and continued blocks for unsafe claims.
- `docs/ai/reporting/yunusobod-report-stage-renderer-prompt-plan-critique.md`: critique/review note with required fixes before implementation.
- `tools/processing/yunusobod_report_stage_preflight.py`: deterministic fail-closed report-stage preflight builder and validator.
- `tests/test_yunusobod_report_stage_preflight.py`: focused tests for preflight guardrails and negative cases.
- `docs/ai/reporting/yunusobod-report-stage-preflight-data-qa-report.md`: Data QA/report-stage QA acceptance report for deterministic preflight with verdict `pass_with_restrictions`.

Expected final outputs:

- top 5 micro-zones,
- evidence table per zone,
- structured report JSON,
- Russian readable report,
- offline validation checklist.

Remaining before any report generation:

- Decision or explicit continued block for access sub-counts, recommendation labels, and display metadata.
- Separate prompt-envelope and renderer implementation/QA if the parent later authorizes those layers.
- Separate QA pass for any LLM/report-prose output before it becomes accepted pilot report content.

## Owner Order

Recommended owner-agent order:

1. Official geo/social owner.
2. Geospatial normalization owner.
3. Yandex data owner.
4. OSM data owner.
5. Data QA owner.
6. Parent/scoring owner.
7. Report owner.

The parent agent updates shared memory only after owner reports are returned.

## Current Open Risks

- Source coverage may be uneven across data sources.
- Missing data must lower confidence, not create fake opportunity.
- H3 resolution 9 and 800m deduplication must be validated after business/POI density data is available.
- Euclidean 500m catchment is a pilot proxy; pedestrian-network catchments may be needed later.
- Raw source categories may not map cleanly to BizMap eatery profiles.
