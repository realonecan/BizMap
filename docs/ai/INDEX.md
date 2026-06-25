# AI Project Memory Index

This directory stores durable project context for Codex agents.

## Start Here

- `current-state.md`: compact summary every agent reads first.
- `phase-0-pilot-plan.md`: current execution plan for proving one Yunusobod quick-service pilot report.
- `project-brief.md`: goals, non-goals, constraints, and success criteria.
- `domain-model.md`: shared terminology, entities, workflows, and business rules.

## Working Memory

- `open-questions.md`: unresolved questions with owners and next actions.
- `risks.md`: known edge cases, code smells, anti-patterns, security concerns, and operational risks.

## Data Collaboration

Use `data/` for shared data-source and pipeline contracts:

- `data/source-registry.md`: source families, owners, raw datasets, and current status.
- `data/pipeline-map.md`: agreed raw -> normalized -> analytical -> scorecard -> report flow.
- `data/local-data-inventory.template.md`: template for local machine paths and available files. Do not put real local paths into shared docs unless intentionally approved.
- `data/yandex-source-inventory-and-preprocessing-contract.md`: Yandex-like business/review/activity source-owner draft contract from observed scraper/export facts; requires fresh export validation before parser implementation.
- `data/yandex-parser-logic-validation.md`: static validation of the current local Yandex scraper/export logic, observed Yunusobod artifacts, schema gaps, and validator requirements.
- `data/yandex-current-export-validation-report.md`: validator output for the best existing completed Yunusobod restaurants export sample; current verdict is `not_ready`.
- `data/yandex-fresh-export-validation-report.md`: fresh capped 42-query Yunusobod restaurants/eatery export validation report; current verdict is `ready_with_warnings`.
- `data/yandex-fresh-export-schema-check.md`: owner schema check for the fresh capped export against Yandex source contract/parser expectations.
- `data/yandex-raw-handoff-provenance-contract.md`: Yandex/Data QA contract for provenance fields, path sanitization, cap semantics, date helpers, and raw-handoff gates.
- `data/yandex-wrapped-handoff-data-qa-report.md`: Data QA acceptance report for wrapped Yandex Parquet/manifest outputs; Gate A passed for raw handoff and limited capped prototype use.
- `data/yandex-business-polygon-filter-qa.md`: geospatial owner QA report for filtering wrapped Yandex business points against the accepted Yunusobod pilot boundary.
- `data/yunusobod-h3-candidate-layer-qa.md`: implementation QA report for the H3 resolution 9 Yunusobod candidate layer and capped prototype business-density join.
- `data/h3-edge-assignment-policy.md`: geospatial owner decision replacing center-inside H3 candidate inclusion with boundary-overlap positive-area inclusion before scoring.
- `data/osm-poi-access-source-inventory-and-preprocessing-contract.md`: Phase 0D OSM/POI/access owner contract for roads, intersections, pedestrian infrastructure, buildings, parking, and OSM-like POIs; implementation remains blocked until local artifacts, freshness, coverage, and source-use status are recorded.
- `data/osm-local-pipeline-discovery-report.md`: OSM owner discovery report for the local Tashkent OSM pipeline; records the initial road/building-only discovery before later missing-layer extraction.
- `data/osm-road-building-wrapped-handoff-data-qa-report.md`: Data QA report accepting wrapped OSM roads/buildings raw handoff with restrictions and marking POI, pedestrian, parking, intersections, and full road/building tags as missing-data extraction tasks.
- `data/osm-missing-layers-extraction-report.md`: OSM owner extraction report for full-tag roads/buildings, POI/anchors, pedestrian infrastructure, parking, and derived road intersections.
- `data/osm-missing-layers-wrapped-handoff-data-qa-report.md`: Data QA report accepting the six wrapped OSM missing-layer GeoParquet raw handoff artifacts with proxy-use restrictions.
- `data/yunusobod-feature-layer-dry-run-data-qa-report.md`: Data QA report accepting the Yunusobod normalized feature-layer dry run with restrictions; scoring and user-facing claims remain blocked.
- `data/yunusobod-scorecard-gates-design-critique.md`: critique/Data QA review of ADR-0005 scorecard gates; required fixes were addressed before acceptance.
- `data/yunusobod-scorecard-gates-data-qa-report.md`: Data QA report accepting the implemented Yunusobod scorecard gate artifact with restrictions; formulas, ranking, top-5 selection, evidence packets, reports, and user-facing claims remain blocked.
- `data/yunusobod-scorecard-formulas-data-qa-report.md`: Data QA report accepting the implemented Yunusobod internal/offline scorecard formula artifact with restrictions; ranking, top-5 selection, 800m deduplication, evidence packets, reports, and user-facing claims remain blocked.
- `data/yunusobod-scorecard-ranking-dedup-data-qa-report.md`: Data QA report accepting the implemented Yunusobod internal/offline ranking and 800m dedup artifact with restrictions; public top-5 recommendations, evidence packets, reports, exact public scores, recommendation levels, and user-facing claims remain blocked.
- `data/yunusobod-scorecard-evidence-packets-data-qa-report.md`: Data QA report accepting the implemented Yunusobod internal/offline evidence packet JSON artifact with restrictions; LLM reports, report prose, public top-5 recommendations, exact public scores, recommendation levels, production/source-use-safe claims, and user-facing claims remain blocked.
- `data/yandex-controlled-run-plan.md`: controlled retry plan for producing a fresh 42-query Yunusobod restaurants export without weakening validation requirements.
- `data/official-geo-social-inventory.md`: official geo/social owner inventory and QA note for Yunusobod/Tashkent CERR and district-boundary files.
- `data/official-geo-social-preprocessing-contract.md`: raw-layer contract for `raw_mahallas`, `raw_social_mahalla_stats`, STIR joins, and source-level QA.
- `data/official-geo-social-wrapped-handoff-data-qa-report.md`: Data QA report accepting the official geo/social raw handoff artifacts with restrictions.
- `data/geospatial-normalization-plan.md`: geospatial normalization strategy for Yunusobod pilot boundaries, H3 candidates, 500m catchments, and top-5 deduplication.

Processing/validation tooling:

- `tools/validation/validate_yandex_export.py`: read-only validator for source-shaped Yandex JSON exports.
- `tools/processing/yandex_raw_handoff.py`: wrapper/sanitizer that converts validated Yandex JSON exports into Parquet raw artifacts plus JSON manifest.
- `tools/processing/yunusobod_h3_candidates.py`: generates the Yunusobod H3 resolution 9 candidate GeoParquet layer and capped prototype density manifest.
- `tools/processing/osm_raw_handoff.py`: wrapper/sanitizer that converts discovered local OSM road/building GeoJSON outputs into GeoParquet raw artifacts plus JSON manifest, with simplified-tag limitations explicit.
- `tools/processing/osm_missing_layers_handoff.py`: wrapper/sanitizer that converts six extracted full-tag OSM GeoJSON layers into ADR-0004 GeoParquet raw artifacts plus JSON manifest.
- `tools/processing/official_geo_social_handoff.py`: wrapper/sanitizer that converts Yunusobod CERR geo/social files into ADR-0004 raw artifacts plus quarantine/context sidecars.
- `tools/processing/yunusobod_feature_layer_dry_run.py`: joins accepted Phase 0 H3, capped Yandex, OSM proxy, and official geo/social artifacts into one non-scoring dry-run feature row per H3 candidate.
- `tools/processing/yunusobod_scorecard_gates.py`: applies ADR-0005 to the accepted Yunusobod feature-layer dry run and emits gate/classification rows without scores, ranks, top-5 selection, or user-facing claims.
- `tools/processing/yunusobod_scorecard_formulas.py`: consumes the accepted feature layer and Data-QA-accepted gate artifact to emit internal/offline deterministic formula scores without ranking, top-5 selection, recommendation levels, evidence packets, reports, or user-facing claims.
- `tools/processing/yunusobod_scorecard_ranking_dedup.py`: consumes the Data-QA-accepted internal formula artifact and emits internal/offline deterministic ranking plus 800m geographic dedup audit rows without public top-5, evidence packets, reports, recommendation levels, exact public scores, or user-facing claims.
- `tools/processing/yunusobod_scorecard_evidence_packets.py`: consumes Data-QA-accepted formula and ranking/dedup artifacts and emits internal/offline JSON evidence packets with guardrails; it creates no report text, LLM report, public top-5, exact public scores, recommendation levels, or user-facing claims.
- `tools/processing/yunusobod_structured_review.py`: consumes internal evidence packet JSON and emits an internal structured-review JSON artifact plus procedural guardrail validation; it creates no LLM report, prose report, public top-5, exact public scores, recommendation levels, or user-facing claims.
- `tools/processing/yunusobod_report_stage_preflight.py`: consumes the accepted internal structured-review artifact and emits a fail-closed internal report-stage preflight artifact plus validation; it creates no prompt envelope, LLM output, renderer output, report prose, public labels, public top-5, exact public scores, recommendation levels, or user-facing claims.

Use `owners/` for lightweight role contracts:

- `owners/INDEX.md`: owner-role map and handoff rules.
- `owners/yandex-data-owner.md`: Yandex-like business/review/activity source owner.
- `owners/osm-data-owner.md`: OpenStreetMap-like roads/buildings/pedestrian/POI source owner.
- `owners/official-geo-social-owner.md`: district, mahalla, and social-stat source owner.
- `owners/geospatial-normalization-owner.md`: geometry validation, spatial joins, H3/grid, and catchment owner.
- `owners/data-qa-owner.md`: provenance, freshness, coverage, duplicate, and confidence-audit owner.

## Reporting

Use `reporting/` for structured report contracts, prompt guardrails, and report-stage QA notes. These files must not contain generated report prose unless a later accepted phase explicitly allows it.

- `reporting/yunusobod-structured-report-contract.md`: RF-fixed internal structured-review JSON contract and vendor-agnostic guardrails for the Yunusobod quick-service pilot; ready only for schema/validator implementation, not report generation or user-facing output.
- `reporting/yunusobod-structured-report-contract-critique.md`: first critique of the draft report contract; historical verdict `block_until_revised`, retained as context for the revisions.
- `reporting/yunusobod-structured-report-contract-recritique.md`: recritique of the revised report contract; historical verdict `pass_with_required_fixes_before_implementation`, with RF fixes applied in the current contract.
- `reporting/yunusobod-structured-report-contract-final-review.md`: final review of the RF-fixed report contract; verdict `pass_for_schema_validator_implementation`, enabling only JSON Schema/equivalent contract plus procedural guardrail validator implementation for the internal structured-review artifact.
- `reporting/yunusobod-structured-review-data-qa-report.md`: Data QA/report-stage QA acceptance report for the implemented internal structured-review artifact and procedural validator; verdict `pass_with_restrictions`, with report generation and user-facing output still blocked.
- `reporting/yunusobod-report-stage-renderer-prompt-plan.md`: report-owner draft plan for the next renderer/prompt/report-stage layer; it keeps LLM calls, report prose, public rendering, recommendation labels, exact public scores, and user-facing claims blocked pending critique, implementation, and report-stage QA.
- `reporting/yunusobod-report-stage-renderer-prompt-plan-critique.md`: critique/review owner note for the report-stage plan; verdict `pass_with_required_fixes_before_implementation`, requiring a preflight-only implementation scope, explicit blocked-claim/denylist propagation, expanded negative fixtures, and fail-closed behavior while report/prose/public flags remain false.
- `reporting/yunusobod-report-stage-preflight-data-qa-report.md`: Data QA/report-stage QA acceptance report for the implemented deterministic fail-closed report-stage preflight artifact; verdict `pass_with_restrictions`, with prompt envelope, LLM calls, report prose, public rendering, recommendation labels, exact public scores, production/source-use-safe claims, user-facing claims, and confidence upgrades still blocked.

## Research

Use `research/` for source-backed findings.

Current research notes:

- `research/2026-06-23-location-intelligence-and-eatery-taxonomy.md`: market/category research for location intelligence, Uzbekistan geospatial-data context, data licensing risks, and Tashkent eatery taxonomy.
- `research/2026-06-23-food-cluster-and-competition-scoring.md`: source-backed reasoning for food clusters, competition, saturation, and differentiation in quick-service scoring.
- `research/2026-06-23-poi-business-review-data-quality-validation.md`: broad data-quality validation guidance for business, POI, review, opening-hours, and attendance/activity outputs.
- `research/2026-06-23-yandex-parser-output-validation.md`: Yandex-like parser/export QA checklist for identity, duplicates, coordinates, schema drift, review coverage/freshness, provenance, encoding, and confidence.
- `research/2026-06-24-local-processing-format-runtime.md`: source-backed notes supporting the Parquet/GeoParquet + DuckDB local processing decision.

Expected format:

- One topic per file.
- Prefer filenames like `YYYY-MM-DD-topic-name.md`.
- Include sources, assumptions, findings, implications, and open gaps.
- Do not paste raw chat transcripts.

## Decisions

Use `decisions/` for Architecture Decision Records.

Current ADRs:

- `decisions/ADR-0001-v1-scope-and-analysis-boundary.md`: accepted v1 scope, geography, eatery profiles, scoring/reporting boundaries, and post-proof roadmap.
- `decisions/ADR-0002-quick-service-pilot-scorecard.md`: accepted Yunusobod pilot assumptions, hybrid geography, scorecard v0, starting weights, and cluster/saturation rule.
- `decisions/ADR-0003-data-ownership-and-codex-collaboration.md`: accepted lightweight source-owner docs and Codex collaboration model.
- `decisions/ADR-0004-shared-local-processing-format-and-runtime.md`: accepted Parquet/GeoParquet artifacts, JSON manifests, and DuckDB + Python local runtime for Phase 0.
- `decisions/ADR-0005-scorecard-gates-before-ranking.md`: accepted Phase 0F scorecard gate policy before formulas, ranking, top-5, and user-facing report work.

Expected format:

- Filenames: `ADR-0001-short-title.md`, `ADR-0002-short-title.md`, etc.
- Include status, context, decision, rationale, rejected options, consequences, and review date if useful.

## Agent Workflow

1. Read `current-state.md`.
2. Check this index for relevant supporting files.
3. Read only the files relevant to the bounded task.
4. Write results back to the appropriate memory file.
5. Update `current-state.md` when the project state changes.
