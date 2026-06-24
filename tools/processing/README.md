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
