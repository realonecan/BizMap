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

The current center-inside H3 rule can leave inside-boundary edge points unassigned when their H3 cell center falls outside the accepted boundary. Treat `unassigned_inside_business_rows` in `validation.json` as a scoring blocker until a parent/geospatial edge-assignment policy is accepted.
