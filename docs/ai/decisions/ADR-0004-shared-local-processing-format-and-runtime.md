# Shared Local Processing Format And Runtime

Status: accepted

BizMap Phase 0 will use Parquet and GeoParquet as the canonical local processing artifacts, with JSON manifests for provenance and DuckDB plus Python as the local analytical runtime. A DuckDB database file may be used as a disposable query workspace or cache, but it is not the canonical source of truth. This keeps source parsers, raw handoff, geospatial normalization, and scorecard feature work aligned without prematurely committing to a production database.

## Context

The project now has source-owner contracts for official geo/social data and Yandex-like business/review data. The Yandex raw-handoff contract requires provenance, path sanitization, cap metadata, row references, row hashes, and date helper fields before parser/scoring work can use the fresh capped export.

If each source owner writes a different artifact shape, BizMap will create one-off parsers that bake source quirks into scoring. The shared local format must support:

- source-shaped raw rows with provenance;
- tabular analytical queries over businesses, reviews, POIs, roads, buildings, and social stats;
- geometry-bearing datasets for district/mahalla polygons, roads, buildings, parking, POIs, and H3/grid cells;
- local Windows development without a running database server;
- later migration to a production database or data lake.

## Decision

Use this Phase 0 local processing standard:

- Canonical non-spatial artifacts: Parquet files.
- Canonical geometry-bearing artifacts: GeoParquet files.
- Artifact metadata/provenance: JSON manifest files adjacent to artifacts.
- Local analytical runtime: Python scripts plus DuckDB SQL.
- DuckDB `.duckdb` files: allowed only as reproducible, disposable query workspaces/caches.
- CSV/GeoJSON: allowed only as human inspection or exchange exports, not canonical processing artifacts.
- GeoPackage: allowed only as optional GIS exchange output, not canonical internal storage.
- PostGIS: deferred until production or multi-user serving needs justify it.

## Required Artifact Rules

- Every artifact must have a manifest with schema version, source family, source signature, run IDs, artifact refs, row counts, generation time, contract refs, and validation status.
- Raw source rows must preserve source-shaped fields and add provenance/helper fields required by the source contract.
- Every raw row that came from a source artifact must have an artifact-relative `raw_record_ref`.
- Every raw row must have `raw_record_hash`, computed as SHA-256 over deterministic canonical JSON of the source-shaped row before wrapper-added fields.
- The canonical JSON hash input must use UTF-8, sorted object keys, compact separators, stable list order, and must reject NaN/Infinity values.
- Nested source blobs should be stored as typed Parquet nested values when stable. If the nested shape is unstable, store the canonical JSON string in a clearly named `_json` field and preserve the raw value semantics in the manifest.
- Geometry artifacts must record CRS metadata. Raw latitude/longitude remains preserved; geometry-bearing normalized artifacts should use WGS84/EPSG:4326 unless a contract says otherwise.
- Meter-based computations for Tashkent pilot may use EPSG:32642 inside transformations, but persisted distance/buffer outputs must record the CRS and method that produced them.
- Review date normalization is conservative in raw handoff: preserve raw date text; normalize only safely parseable full dates; partial dates without a year remain unresolved unless a later date policy explicitly allows inference.

## Rejected Options

- CSV as canonical format: rejected because it loses types, nested values, geometry metadata, and null semantics too easily.
- GeoJSON as canonical format: rejected because it is useful for exchange/inspection but weak for large mixed tabular analysis and schema stability.
- GeoPackage as primary internal storage: rejected for Phase 0 because it is a good portable GIS container but not the best canonical analytical table format for mixed source layers and repeated SQL feature work.
- SQLite-only storage: rejected because geospatial conventions and columnar analytics would need extra conventions and would not align as well with Parquet/GeoParquet workflows.
- PostGIS now: rejected because it adds server setup and operational weight before the product has a proven offline pilot.
- DuckDB database file as the canonical store: rejected because a file database can hide transformation state; Parquet/GeoParquet plus manifests are easier to inspect, validate, replace, and hand off.

## Consequences

- The next Yandex wrapper implementation must write Parquet outputs plus a JSON manifest, not a custom one-off JSON-only artifact.
- Official geo/social and OSM source owners should target the same Parquet/GeoParquet + manifest pattern.
- Validators should check manifests, row counts, required provenance fields, path hygiene, cap metadata, CRS metadata, and schema versions.
- Production database selection remains open and should not block Phase 0.
- Future implementation may still load artifacts into PostGIS or another serving database after the offline pilot proves the feature layer and scorecard.

## References

- Research note: `docs/ai/research/2026-06-24-local-processing-format-runtime.md`
- Parquet: https://parquet.apache.org/
- DuckDB Parquet docs: https://duckdb.org/docs/current/data/parquet/overview.html
- DuckDB spatial docs: https://duckdb.org/docs/current/core_extensions/spatial/overview.html
- GeoParquet v1.0.0: https://geoparquet.org/releases/v1.0.0/
- OGC GeoPackage: https://www.ogc.org/standards/geopackage/
