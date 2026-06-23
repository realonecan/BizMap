# Official Geo/Social Inventory and QA Note

Last updated: 2026-06-23

## Scope

Inspected only the project-owner-provided local CERR archive root and district boundary GeoJSON root. Local machine paths are intentionally omitted. Source signatures below are sanitized relative signatures.

## Located Source Files

| Dataset | Sanitized signature | Format | Count / size note |
| --- | --- | --- | --- |
| CERR Tashkent city run | `cerr_runs/1726_toshkent-shahri/` | JSON + GeoJSON | 38 files: 26 JSON, 12 GeoJSON. Summary declares 12 districts and 585 scraped mahallas. |
| CERR Tashkent summary | `cerr_runs/1726_toshkent-shahri/summary.json` | JSON | Generated at `2026-05-06T16:01:05.780667`. |
| CERR Yunusobod metadata | `cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/district.json` | JSON | District metadata, overview KPIs, macro indicators. |
| CERR Yunusobod mahalla geometry | `cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/geo.geojson` | GeoJSON | 64 mahalla features. |
| CERR Yunusobod mahalla stats | `cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/mahallas.json` | JSON | 64 mahalla records. |
| District boundary tree | `geo/toshkent shahri/` | GeoJSON + HTML index | 12 single-district GeoJSON files plus `index.html`. |
| Yunusobod district boundary | `geo/toshkent shahri/yunusobod-tumani.geojson` | GeoJSON | 1 feature, `GeometryCollection`. |

Broader inventory notes:

- The CERR archive root contains 657 files: 443 JSON, 198 GeoJSON, 3 ZIP, 5 Python, 6 TXT, 1 HTML, and 1 PNG.
- `cerr_runs/` contains 13 structured region directories, 201 district directories, and 14 aggregated `cerr_region_*.json` files. Do not assume a perfect one-to-one region directory to aggregate JSON mapping without checking.
- The district boundary root contains 221 files: 206 GeoJSON, 14 HTML, and 1 JSON. The Tashkent city subtree has 12 district boundary GeoJSONs.

## Likely Source Signatures

- CERR archive files match a scraper output shape for `https://ai.cerr.uz`, including calls to `/api/regions`, `/api/districts`, `/api/mahallas`, `/api/entity/{region|district|mahalla}/...`, and `/geo/{code}.json`.
- CERR district GeoJSON files appear to have been reprojected to WGS84 by the local scraper when source coordinates looked like Web Mercator.
- District boundary GeoJSON properties explicitly identify `source = yandex.uz/maps displayGeometry` and include `yandex_geo_id`. Yunusobod uses `yandex_geo_id = 1563339912`.
- No license grant or source-use approval was found in the inspected files.

## Yunusobod District Metadata

`district.json` identifies:

- `code`: `1726266`
- `region_code`: `1726`
- `mahalla_count`: `64`
- `overview.level`: `district`
- `overview.code`: `1726266`
- `overview.ai_insights_status`: `unavailable`
- `macro.district_oktmo`: `1726266`
- `macro.period`: 2026 Q1 source period

District overview fields:

- Header/breadcrumb metadata.
- 6 KPI records: `population`, `active_businesses`, `unemployed`, `rating_score`, `problem_loans`, `poor_families`.
- KPI metadata includes `table`, `column`, `format`, `direction`, `provenance`, `district_avg`, `compare_scope`, and `change_pct`.
- 5-bucket rating histogram.

District macro fields:

- 17 indicator definitions with `key`, `label`, `unit`, `direction`, and peer `points` across the 12 Tashkent city districts.
- Three macro indicators had zero peer points in this file: `investment_growth_pct`, `agriculture_volume_bln`, and `agriculture_growth_pct`.

## Yunusobod Mahalla Geometry

`geo.geojson`:

- Parses as `FeatureCollection`.
- Feature count: 64.
- Geometry type: 64 `MultiPolygon` features.
- CRS is not declared in the file; coordinate ranges look like WGS84 lon/lat.
- Feature property fields: `district_oktmo`, `mahalla_name`, `rating_score`, `stir`.
- `district_oktmo` is always `1726266`.
- No null or empty geometry property values found.

## Yunusobod Mahalla Stats

`mahallas.json`:

- Top-level fields: `district_code`, `district_name`, `region_code`, `count`, `mahallas`.
- Declared count: 64.
- Record count: 64.
- Per-record fields: `stir`, `name`, `rating_score`, `overview`, `ai_insights`.

Nested `overview` contains:

- Header metadata, category, district rank, and region rank.
- 6 KPI records with the same KPI keys as district overview.
- Appeal counts: `crime`, `divorce`, `aid`, `employment`, `gas`, `registry`, `year`, `period`.
- Infrastructure detail: `road_km`, `road_dirt_km`, `road_asphalt_km`, `no_water`, `power_cuts`, `power_hrs`, `medical_km`, `school`, `sport`, `kindergarten`, `tomorqa_ha`.
- Specialization items and residual percentages.
- Subsidy metadata.
- Peer-profile strengths and weaknesses.

Freshness indicators found in stats:

- Appeals period: 2026 Q1 for all 64 records.
- Appeals year: 2026 for all 64 records.
- Subsidy data date: `2026-04-08` for all 64 records.
- AI insight generation timestamps range from `2026-04-23T09:21:03Z` to `2026-04-23T13:36:53Z`.
- AI insight model field is `Qwen 397B` for all 64 records.

Null / incomplete fields:

- `overview.detail.infra.tomorqa_ha` is null for all 64 records.
- Appeal fields are partially null: `registry` null in 53 records, `divorce` in 40, `employment` in 15, `aid` in 12, `gas` in 3, and `crime` in 1.
- `ai_insights` are generated explanatory text, not primary official metrics. They should be stored separately or clearly marked as derived/untrusted for scoring.

## Join QA

STIR join quality between CERR mahalla geometry and CERR mahalla stats:

- Geometry features: 64.
- Stats records: 64.
- Unique geometry STIRs: 64.
- Unique stats STIRs: 64.
- Exact STIR matches: 64 / 64.
- Missing geometry-to-stats STIRs: 0.
- Missing stats-to-geometry STIRs: 0.
- Duplicate STIRs: 0 in both datasets.

Name join is unsafe:

- Geometry names are Latin-style names with `MFY` suffixes.
- Stats names are in another script and omit the `MFY` suffix.
- Name mismatch after STIR join: 64 / 64.
- Use `stir` as the primary join key; keep source names as labels only.

## Geometry QA

Checks used Shapely and pyproj; no dependency installation was performed. Areas were projected to EPSG:32642 for approximate meter-based calculations.

Validation results:

- 64 / 64 CERR mahalla geometries are valid and non-empty.
- Yunusobod district boundary geometry is valid and non-empty.
- No mahalla-to-mahalla pair overlaps above 100 m2 were found.
- CERR mahalla union area: about 41.0317 km2.
- District boundary area from `geo/toshkent shahri/yunusobod-tumani.geojson`: about 40.9794 km2.
- Intersection area: about 40.8535 km2.
- Mahalla union inside district boundary: about 99.57%.
- District boundary covered by mahalla union: about 99.69%.
- Symmetric difference: about 0.3041 km2.

Interpretation:

- The two boundary sources are close enough for pilot context, but they are not identical.
- The district boundary file uses `GeometryCollection`, so preprocessing should extract polygonal parts and normalize to `MultiPolygon`.
- CRS must be recorded explicitly as assumed WGS84 because neither GeoJSON declares CRS.

## Proposed Preprocessing Outputs

### `raw_mahallas`

One row per CERR mahalla geometry feature:

- `source_family`: `official_geo_social`
- `source_signature`: `cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/geo.geojson`
- `source_system`: CERR archive
- `source_generated_at`: from Tashkent summary
- `region_code`
- `district_code`
- `district_oktmo`
- `stir`
- `mahalla_name_source`
- `mahalla_name_normalized`
- `rating_score_source`
- `geometry_wgs84`
- `geometry_type`
- `geometry_valid`
- `area_m2_projected`
- `centroid_wgs84`
- `bounds_wgs84`
- `source_crs_assumption`
- `raw_feature_hash`

### `raw_social_mahalla_stats`

One row per CERR mahalla stats record:

- `source_family`: `official_geo_social`
- `source_signature`: `cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/mahallas.json`
- `source_system`: CERR archive
- `source_generated_at`: from Tashkent summary
- `region_code`
- `district_code`
- `stir`
- `mahalla_name_source`
- `rating_score_source`
- KPI columns extracted from `overview.kpis`
- Appeal columns and appeal period/year
- Infrastructure columns
- Specialization items as nested JSON or child rows
- Subsidy year and data date
- `ai_insights_status`
- `ai_insights_raw` stored as derived text, excluded from deterministic scoring unless a later decision explicitly allows it
- `raw_record_hash`

## Risks and Unresolved Questions

- CERR source licensing, credentialed access terms, and downstream product-use rights are not documented.
- Yandex-derived district boundary display geometry may have source-use restrictions.
- CERR KPIs claim `provenance = live`, but operational freshness is not proven beyond local scrape/generation timestamps and embedded 2026 Q1 dates.
- CERR and Yandex boundary sources disagree slightly; downstream H3/grid generation should pick one authoritative district boundary and record the choice.
- CRS is implicit, not declared.
- AI-generated CERR insight text is mixed into the stats payload; treating it as official social data would be a data quality error.
- Global CERR archive inventory has minor shape anomalies, so future all-region ingestion should not assume every region/district has complete parallel files.

## Checks Run

- Parsed relevant JSON and GeoJSON files.
- Counted root, Tashkent city, Yunusobod district, mahalla geometry, and mahalla stats files.
- Inspected field schemas without copying raw coordinate payloads.
- Checked STIR uniqueness, duplicates, and exact geometry-to-stats join coverage.
- Checked name mismatch after STIR join.
- Checked geometry validity with Shapely.
- Compared CERR mahalla union to Yunusobod district boundary using pyproj projected area calculations.
