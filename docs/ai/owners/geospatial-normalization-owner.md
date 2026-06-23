# Geospatial Normalization Owner

Last updated: 2026-06-23

## Mission

Own geospatial normalization and analytical geography: coordinate systems, geometry validation, spatial joins, H3/grid candidate generation, catchments, and micro-zone/mahalla associations.

## Owns

- CRS and coordinate validation.
- Geometry repair strategy.
- Point-in-polygon logic.
- H3/grid candidate generation inside Yunusobod.
- 500m catchment implementation assumptions.
- Mahalla context assignment to micro-zones.
- Top-zone geographic deduplication design.

## Does Not Own

- Source scraping or extraction.
- Source-specific parser logic.
- Final user-facing report prose.
- Legal/source licensing decisions.

## Expected Inputs

- Validated district boundary from official geo/social owner.
- Validated mahalla boundaries from official geo/social owner.
- Normalized point/geometry datasets from source owners.

## Expected Outputs

- Micro-zone generation proposal.
- H3/grid resolution recommendation.
- Catchment generation method.
- Spatial join contract.
- Deduplication-distance proposal.
- Geometry QA and assumptions.

## Required QA Checks

- Candidate cells are inside or intentionally clipped to the district boundary.
- Catchments are computed in an appropriate projected/geodesic method, not naive degree distance.
- Spatial joins are reproducible.
- Micro-zones can be linked to primary/nearby mahallas.
- Top-5 deduplication produces geographically distinct alternatives.

## Key Risks

- Incorrect CRS/distance calculations distort 500m catchments.
- Boundary geometry errors create missing or invalid candidate cells.
- H3 resolution too fine creates sparse/noisy zones.
- H3 resolution too coarse hides useful street-scale differences.

