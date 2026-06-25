# Processing Tools

## Yandex Raw Handoff Wrapper

`yandex_raw_handoff.py` converts fresh capped Yandex JSON exports into Phase 0 raw-handoff artifacts:

- `raw_businesses.parquet`
- `raw_reviews.parquet`
- `manifest.json`
- `validation.json`

Sanitized example:

```bash
python tools/processing/yandex_raw_handoff.py \
  --summary local_yandex_scraper/scraper/runs/yandex/<run>.json \
  --businesses local_yandex_scraper/scraper/runs/yandex/<run>_restaurants.json \
  --reviews local_yandex_scraper/scraper/runs/yandex/<run>_restaurants_reviews.json \
  --output-dir <outside-repo-output-dir> \
  --max-reviewed-businesses-per-run 20
```

Do not commit generated raw handoff artifacts. Write them to a temporary or local data directory outside the repository unless the parent explicitly approves a tracked fixture.

The wrapper does not run the scraper, browser, or network. It only reads existing JSON exports, validates raw-handoff gates, sanitizes local paths, adds provenance/cap/date helper fields, and writes Parquet plus JSON metadata.

## Yunusobod H3 Candidate Layer

`yunusobod_h3_candidates.py` creates the Phase 0 H3 resolution 9 candidate layer for the Yunusobod pilot boundary and joins only capped inside-boundary Yandex business points as a prototype density signal.

Candidate inclusion uses the accepted geospatial owner policy `boundary_overlap_positive_area`: an H3 cell is included when its full cell polygon intersects the accepted boundary with positive projected area in `EPSG:32642`. The persisted anchor remains the real H3 center even when it is outside the district; clipped candidate geometry is used for inside-boundary business assignment.

Required local Python packages: `h3`, `geopandas`, `shapely`, `pandas`, and `pyarrow`.

Outputs:

- `yunusobod_h3_res9_candidates.geoparquet`
- `manifest.json`
- `validation.json`

Sanitized example:

```bash
python tools/processing/yunusobod_h3_candidates.py \
  --boundary-geojson "geo/toshkent shahri/yunusobod-tumani.geojson" \
  --businesses-parquet "<outside-repo-temp-output>/raw_businesses.parquet" \
  --cerr-comparison-geojson "cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/geo.geojson" \
  --output-dir "<outside-repo-temp-output>/yunusobod_h3_candidates" \
  --h3-resolution 9 \
  --print-json
```

The tool writes canonical geometry-bearing output as GeoParquet and refuses to call the output GeoParquet if geospatial metadata is missing. Business density fields are labeled as capped prototype signals, not exhaustive competitor density, scoring, or production ranking.

Validation blocks empty candidate output, included candidates with non-positive clipped projected area, unlabeled non-capped business rows, manifest path leaks, and any inside-boundary business point left unassigned after clipped-geometry assignment. Exact H3-edge coverage ties are assigned once to the lexicographically smallest `h3_index` and recorded as `candidate_assignment_tie_count`.

## OSM Road/Building Raw Handoff Wrapper

`osm_raw_handoff.py` converts the discovered local Tashkent OSM pipeline road/building GeoJSON outputs into Phase 0 raw-handoff artifacts:

- `raw_roads.geoparquet`
- `raw_buildings.geoparquet`
- `manifest.json`
- `validation.json`

Sanitized example:

```bash
python tools/processing/osm_raw_handoff.py \
  --roads-geojson "local_osm_pipeline/data/raw/osm_roads_tashkent.geojson" \
  --buildings-geojson "local_osm_pipeline/data/raw/osm_buildings_tashkent.geojson" \
  --output-dir "<outside-repo-output-dir>/osm_raw_handoff" \
  --source-freshness "2026-05-23T09:33:14Z" \
  --print-json
```

Do not commit generated OSM raw handoff artifacts. The wrapper does not run OSMnx, Overpass, scraping, downloads, or network access; it only reads existing GeoJSON outputs.

Current limitation: the discovered road/building GeoJSON files preserve simplified pipeline fields only, not full OSM tag payloads. The wrapper records `raw_tags_preserved=false` and blocks final access/building-use semantics until full tags are recovered or a parent/Data QA waiver accepts the limitation.

## OSM Missing-Layers Raw Handoff Wrapper

`osm_missing_layers_handoff.py` converts the six extracted full-tag OSM candidate GeoJSON layers into ADR-0004 GeoParquet raw-handoff artifacts:

- `raw_roads.geoparquet`
- `raw_buildings.geoparquet`
- `raw_pois.geoparquet`
- `raw_pedestrian_infrastructure.geoparquet`
- `raw_parking.geoparquet`
- `raw_road_intersections.geoparquet`
- `manifest.json`
- `validation.json`

Sanitized example:

```bash
python tools/processing/osm_missing_layers_handoff.py \
  --input-dir "local_osm_pipeline/data/raw" \
  --output-dir "<outside-repo-output-dir>/osm_missing_layers_handoff" \
  --print-json
```

Do not commit generated raw handoff artifacts. The wrapper reads existing extracted GeoJSON files only; it does not run OSMnx, Overpass, scraping, downloads, dependency installs, or external pipeline generation.

The wrapper preserves `source_tags_json` for source-extracted layers and records road intersections as a derived vertex-cluster proxy, not routing topology evidence. It emits warnings, not blockers, for known extraction edge cases: road polygon highway features, non-polygon building records, parking `nan` category helpers, and intersection proxy semantics. These artifacts remain blocked for scoring and user-facing claims until Data QA and parent acceptance define allowed proxy use.

## Official Geo/Social Raw Handoff Wrapper

`official_geo_social_handoff.py` converts the Yunusobod CERR geo/social files into ADR-0004 raw-handoff artifacts:

- `raw_mahallas.geoparquet`
- `raw_social_mahalla_stats.parquet`
- `district_context.json`
- `ai_insights_quarantine.json`
- `manifest.json`
- `validation.json`

Sanitized example:

```bash
python tools/processing/official_geo_social_handoff.py \
  --summary-json "cerr_runs/1726_toshkent-shahri/summary.json" \
  --district-json "cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/district.json" \
  --mahalla-geojson "cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/geo.geojson" \
  --mahalla-stats-json "cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/mahallas.json" \
  --district-boundary-geojson "geo/toshkent shahri/yunusobod-tumani.geojson" \
  --output-dir "<outside-repo-output-dir>/official_geo_social_handoff" \
  --print-json
```

Do not commit generated raw handoff artifacts. The wrapper reads existing JSON/GeoJSON files only; it does not scrape, download, install dependencies, migrate data, or modify source files.

Strict gates for the Yunusobod Phase 0 baseline: 64 mahalla geometries, 64 social-stat records, unique non-null `stir` in both datasets, and 64/64 STIR join coverage. Source names are preserved as labels but never used as join keys. CERR `ai_insights` generated text is excluded from `raw_social_mahalla_stats.parquet` and preserved only in `ai_insights_quarantine.json`.

Mahalla geometries must already be valid, non-empty, polygonal WGS84 shapes. The wrapper does not silently repair mahalla geometry; repair need is a blocker. The optional district-boundary comparison uses tolerant JSON-based polygonal normalization for comparison only, so a malformed optional boundary can warn without blocking the core raw handoff.

## Yunusobod Feature-Layer Dry Run

`yunusobod_feature_layer_dry_run.py` joins accepted Phase 0 raw/candidate artifacts into one normalized dry-run row per Yunusobod H3 candidate zone. It writes:

- `yunusobod_feature_layer_dry_run.geoparquet`
- `manifest.json`
- `validation.json`

Sanitized example:

```bash
python tools/processing/yunusobod_feature_layer_dry_run.py \
  --h3-candidates-geoparquet "<outside-repo-temp-output>/yunusobod_h3_res9_candidates.geoparquet" \
  --yandex-businesses-parquet "<outside-repo-temp-output>/raw_businesses.parquet" \
  --osm-roads-geoparquet "<outside-repo-temp-output>/raw_roads.geoparquet" \
  --osm-buildings-geoparquet "<outside-repo-temp-output>/raw_buildings.geoparquet" \
  --osm-pois-geoparquet "<outside-repo-temp-output>/raw_pois.geoparquet" \
  --osm-pedestrian-geoparquet "<outside-repo-temp-output>/raw_pedestrian_infrastructure.geoparquet" \
  --osm-parking-geoparquet "<outside-repo-temp-output>/raw_parking.geoparquet" \
  --osm-intersections-geoparquet "<outside-repo-temp-output>/raw_road_intersections.geoparquet" \
  --raw-mahallas-geoparquet "<outside-repo-temp-output>/raw_mahallas.geoparquet" \
  --raw-social-stats-parquet "<outside-repo-temp-output>/raw_social_mahalla_stats.parquet" \
  --output-dir "<outside-repo-output-dir>/yunusobod_feature_layer_dry_run" \
  --print-json
```

This tool does not score, rank, recommend, create a top-5 list, or generate user-facing claims. It uses `EPSG:32642` internally for 500m buffers, line lengths, polygon areas, and mahalla overlaps, while persisting the candidate geometry in WGS84 GeoParquet.

Yandex fields remain labeled as capped/prototype/non-exhaustive and are computed only from candidate-covered business points. OSM/access fields remain proxy-only, keep geometry exception counts visible, and do not merge OSM food POIs with Yandex competitors. Official social stats are area-weighted mahalla-level proxy estimates; source nulls stay null and CERR `ai_insights` text is not read.

## Yunusobod Scorecard Gates

`yunusobod_scorecard_gates.py` applies ADR-0005 gates to the accepted Yunusobod feature-layer dry run. It writes:

- `yunusobod_scorecard_gates.geoparquet`
- `manifest.json`
- `validation.json`

Sanitized example:

```bash
python tools/processing/yunusobod_scorecard_gates.py \
  --feature-layer-geoparquet "<outside-repo-temp-output>/yunusobod_feature_layer_dry_run.geoparquet" \
  --feature-layer-manifest-json "<outside-repo-temp-output>/manifest.json" \
  --feature-layer-validation-json "<outside-repo-temp-output>/validation.json" \
  --output-dir "<outside-repo-output-dir>/yunusobod_scorecard_gates" \
  --print-json
```

This tool does not calculate suitability, rank zones, create recommendation levels, select top-5 zones, or generate user-facing claims. It only classifies artifact readiness, candidate score eligibility, top-5 eligibility, confidence ceilings, component status, risk reason codes, and blocked claims. Official geo/social context alone is not sufficient for top-5 eligibility; a local demand/activity proxy from capped Yandex candidate-covered businesses or OSM POI/anchor context is required.

## Yunusobod Scorecard Formulas

`yunusobod_scorecard_formulas.py` consumes the accepted Yunusobod feature-layer dry run plus the Data-QA-accepted scorecard gate artifact. It writes:

- `yunusobod_scorecard_formulas.geoparquet`
- `manifest.json`
- `validation.json`

Sanitized example:

```bash
python tools/processing/yunusobod_scorecard_formulas.py \
  --feature-layer-geoparquet "<outside-repo-temp-output>/yunusobod_feature_layer_dry_run.geoparquet" \
  --feature-layer-manifest-json "<outside-repo-temp-output>/feature_manifest.json" \
  --feature-layer-validation-json "<outside-repo-temp-output>/feature_validation.json" \
  --scorecard-gates-geoparquet "<outside-repo-temp-output>/yunusobod_scorecard_gates.geoparquet" \
  --scorecard-gates-manifest-json "<outside-repo-temp-output>/gates_manifest.json" \
  --scorecard-gates-validation-json "<outside-repo-temp-output>/gates_validation.json" \
  --output-dir "<outside-repo-output-dir>/yunusobod_scorecard_formulas" \
  --print-json
```

This tool creates internal/offline deterministic formula scores only. It does not rank zones, create top-5 selection, apply 800m geographic deduplication, create recommendation levels, build evidence packets, generate reports, or create user-facing claims. Customer pain remains disabled and its 0.10 weight is not redistributed; disabled direct saturation, chain pressure, competitor quality, attendance/activity, review pain, freshness, and sentiment sub-signals are not emitted as scores. Formula output requires Data QA or critique before ranking or top-5 selection.

## Yunusobod Structured Review

`yunusobod_structured_review.py` consumes the internal evidence packet JSON artifact and emits an internal structured-review artifact plus manifest and validation JSON:

- `yunusobod_structured_review.json`
- `manifest.json`
- `validation.json`

Sanitized example:

```bash
python tools/processing/yunusobod_structured_review.py \
  --evidence-packets-json "<outside-repo-temp-output>/yunusobod_scorecard_evidence_packets.json" \
  --evidence-packets-manifest-json "<outside-repo-temp-output>/manifest.json" \
  --evidence-packets-validation-json "<outside-repo-temp-output>/validation.json" \
  --output-dir "<outside-repo-output-dir>/yunusobod_structured_review" \
  --print-json
```

This tool does not call an LLM, write report prose, create public top-5 recommendations, expose exact public scores, create recommendation levels, or generate user-facing claims. It validates relational guardrails that plain JSON Schema cannot enforce: global guardrail deep copy, packet-order preservation, code-family path propagation, exact-score leakage denial, free-text path denial, confidence no-upgrade, blocked-claim propagation, and failure-artifact safety.

## Yunusobod Report-Stage Preflight

`yunusobod_report_stage_preflight.py` consumes the accepted internal structured-review JSON artifact and emits a fail-closed internal report-stage preflight artifact plus manifest and validation JSON:

- `yunusobod_report_stage_preflight.json`
- `manifest.json`
- `validation.json`

Sanitized example:

```bash
python tools/processing/yunusobod_report_stage_preflight.py \
  --structured-review-json "<outside-repo-temp-output>/yunusobod_structured_review.json" \
  --structured-review-manifest-json "<outside-repo-temp-output>/manifest.json" \
  --structured-review-validation-json "<outside-repo-temp-output>/validation.json" \
  --output-dir "<outside-repo-output-dir>/yunusobod_report_stage_preflight" \
  --print-json
```

Optional evidence-packet audit inputs may be supplied to verify zone order, IDs, H3 IDs, guardrails, and blocked-claim propagation against the upstream evidence packet artifact. This tool creates no prompt envelope, LLM output, renderer output, report prose, public top-5, exact public score, recommendation label, display label, or user-facing claim. A valid current run remains fail-closed with `status=blocked_until_report_stage_qa`.
