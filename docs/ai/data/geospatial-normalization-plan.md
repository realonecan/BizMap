# Geospatial Normalization Plan for Yunusobod Pilot

Last updated: 2026-06-23

Owner: Geospatial Normalization Owner

## Scope

This plan defines the pilot geospatial normalization contract for Yunusobod, Tashkent, focused on quick-service / street-food scoring.

It does not decide source licensing, source-specific parsing, final score formulas, or report prose. It also does not copy raw GeoJSON payloads, raw coordinates, or local machine paths.

Relevant source signatures:

- `geo/toshkent shahri/yunusobod-tumani.geojson`
- `cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/geo.geojson`
- `cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/mahallas.json`

## Decision Summary

| Topic | Recommendation |
| --- | --- |
| Pilot candidate boundary | Use a normalized/clipped boundary anchored on the Yandex-derived Yunusobod district GeoJSON. Normalize the raw `GeometryCollection` into a valid polygonal `MultiPolygon`; generate candidates from this boundary; store H3 cells clipped to this boundary for representation and area QA. |
| CERR mahalla union | Use as a QA comparison layer, disputed-edge flag, and fallback candidate boundary only if the Yandex-derived district boundary cannot be used. Do not silently blend both sources into an undocumented synthetic district. |
| Mahalla polygons | Use for context, labels, social-stat enrichment, and reporting. Do not use mahallas as final recommendation units. Do not clip candidate generation to individual mahalla polygons. |
| H3 resolution | Use H3 resolution 9 for the Yunusobod pilot. |
| Catchment | Use a 500m projected/geodesic catchment around each candidate anchor. Never use naive degree-distance buffers. |
| Top-5 geographic deduplication | Use greedy non-maximum suppression after scoring with an 800m minimum projected distance between accepted candidate anchors, plus catchment-overlap audit fields. |

## Boundary Recommendation

Recommended pilot boundary: `analysis_boundary_v0`, a normalized polygonal version of the Yunusobod district boundary from `geo/toshkent shahri/yunusobod-tumani.geojson`.

Rationale:

- ADR-0002 already defines the district GeoJSON as the pilot district boundary.
- The CERR mahalla union and the district boundary are close but not identical; the inspected symmetric difference is small enough for pilot QA but large enough that the choice must be explicit.
- The district file is the correct conceptual search boundary. A mahalla union is an aggregation of lower-level context geometries, not necessarily the authoritative district outline.
- A source-blended boundary would create hard-to-debug technical debt unless there is a documented rule for every included/excluded sliver.

Required boundary normalization:

1. Load the district GeoJSON as WGS84 lon/lat by explicit assumption because CRS is not declared.
2. Extract only polygonal geometry from the raw `GeometryCollection`.
3. Repair invalid geometry with a deterministic `make_valid` strategy.
4. Dissolve polygonal parts into one `MultiPolygon`.
5. Drop non-polygonal and empty components.
6. Compute area, bounds, and validity in a projected CRS in meters.
7. Compare against the CERR mahalla union and record overlap, coverage, and symmetric-difference metrics.

Operational rule:

- Candidate generation uses `analysis_boundary_v0`.
- Candidate display/area geometry is the H3 cell clipped to `analysis_boundary_v0`.
- CERR mahalla union does not clip the primary candidates. It flags edge candidates where the two source boundaries disagree.
- If Yandex-derived boundary source-use rights are not approved, switch to a CERR mahalla-union fallback through a parent decision/ADR update, not through an implementation shortcut.

## Mahalla Polygon Use

Mahalla polygons are context and enrichment geometry, not the ranking unit.

Use them for:

- `primary_mahalla_stir` and source label by maximum area overlap with the clipped candidate cell.
- `intersecting_mahallas` with overlap ratios for reporting.
- Catchment-to-mahalla overlap ratios for social context.
- Area-weighted mahalla social-stat estimates where needed by the feature layer, with a low-spatial-resolution caveat.
- Boundary QA against the district boundary.

Do not use them for:

- Final recommendation zones.
- H3 candidate clipping by individual mahalla.
- Name-based joins. Use `stir` only.
- Treating CERR `ai_insights` text as official deterministic scoring input.

Aggregation rules for social stats:

- Count-like mahalla fields may be area-weighted into a catchment only as an estimate and must carry `mahalla_area_weighted_estimate = true`.
- Rate/score fields can use area-weighted averages, but should not override point/POI/business evidence.
- If a catchment crosses multiple mahallas, preserve the top contributing mahallas and overlap ratios in the evidence packet.
- If a candidate has no confident mahalla association, keep the candidate eligible but lower geometry/social-context confidence.

## H3 Candidate Generation

Recommended resolution: H3 resolution 9.

Why resolution 9:

- Yunusobod is about 41 km2, so resolution 9 should produce roughly a few hundred candidate cells, which is tractable for a pilot.
- Average H3 res 9 cell area is about 0.105 km2. This is materially smaller than a 500m catchment, so the cell is a candidate anchor while the catchment supplies the local market context.
- Resolution 8 is too coarse for top-5 micro-zone selection in one district: only about dozens of cells and cells are similar in scale to the catchment.
- Resolution 10 is likely too noisy for the first pilot: thousands of candidates, many adjacent duplicates, and more sparse/noisy feature vectors.
- Resolution 9 keeps street-scale variation without pretending to identify a storefront-level site.

Generation approach:

1. Generate H3 resolution 9 cells whose H3 center lies inside `analysis_boundary_v0`.
2. Convert each H3 cell polygon to WGS84 geometry.
3. Clip the cell polygon to `analysis_boundary_v0` for representation and area calculations.
4. Reject empty clipped cells.
5. Flag cells with low clipped-area ratio as boundary-edge candidates instead of silently treating them as normal interior cells.
6. Attach primary/intersecting mahalla context by area overlap with the clipped cell.
7. Store deterministic IDs based on district code, resolution, and H3 index.

Recommended candidate fields:

| Field | Meaning |
| --- | --- |
| `zone_id` | Stable BizMap candidate identifier. |
| `h3_index` | H3 cell index. |
| `h3_resolution` | `9` for pilot v0. |
| `district_code` | `1726266` for Yunusobod. |
| `cell_geometry_wgs84` | Full H3 cell polygon. |
| `cell_geometry_clipped_wgs84` | H3 cell clipped to `analysis_boundary_v0`. |
| `anchor_point_wgs84` | H3 center point used for catchment generation. |
| `area_m2_projected` | Clipped cell area measured in projected CRS. |
| `clipped_area_ratio` | Clipped area divided by full H3 cell area. |
| `boundary_edge_flag` | True when the cell is near/at district boundary. |
| `boundary_disagreement_flag` | True when Yandex-derived boundary and CERR mahalla union materially disagree around the cell. |
| `primary_mahalla_stir` | Mahalla with largest clipped-cell overlap. |
| `mahalla_overlap_summary` | Compact overlap ratios for reporting/context. |

## 500m Catchment Method

The 500m catchment must be computed in meters.

Recommended method:

1. Treat source lon/lat geometries as WGS84.
2. Transform candidate anchor points to WGS84 / UTM zone 42N (`EPSG:32642`) or use a geodesic/geography operation with meter units.
3. Buffer the projected anchor point by 500m.
4. Store the catchment geometry transformed back to WGS84 for interchange.
5. Use projected geometry for all distance, area, line-length, and overlap measurements.

Do not:

- Buffer by decimal degrees.
- Compare raw lon/lat deltas to approximate 500m.
- Clip all market signals to the district boundary by default.

Catchment boundary policy:

- The recommendation anchor and candidate cell must be inside Yunusobod.
- The full 500m catchment may cross district boundaries because competitors, anchors, and access conditions do not stop at administrative edges.
- Also store a district-clipped catchment and `catchment_inside_district_ratio` for reporting and confidence.
- If source coverage exists only inside Yunusobod, edge candidates whose catchment extends outside available data coverage must receive a data-coverage confidence penalty, not zero-filled outside-district metrics.

Recommended catchment fields:

| Field | Meaning |
| --- | --- |
| `zone_id` | Candidate identifier. |
| `catchment_radius_m` | `500`. |
| `catchment_geometry_wgs84` | Full 500m catchment. |
| `catchment_projected_crs` | CRS used for measurement, initially `EPSG:32642`. |
| `catchment_area_m2` | Full projected catchment area. |
| `catchment_district_geometry_wgs84` | Catchment clipped to `analysis_boundary_v0`. |
| `catchment_inside_district_ratio` | District-clipped area divided by full catchment area. |
| `source_coverage_ratio` | Share of catchment covered by available source data, where measurable. |
| `edge_catchment_flag` | True when catchment crosses boundary or coverage edge materially. |

## Spatial Join Contract

Use deterministic geometry predicates and measurement units.

Point features:

- Assign to catchments with meter-based `distance <= 500`.
- Use `covers`/boundary-inclusive logic for points exactly on polygon boundaries.
- Keep source provenance and deduplication state from source owners.

Line features:

- Clip roads, pedestrian paths, and similar line geometries to the projected catchment.
- Measure length in meters.
- Preserve road/path class so the feature layer can separate major roads, walkable paths, crossings, and access friction.

Polygon features:

- Intersect buildings, parking polygons, mahallas, and other area features with the projected catchment.
- Measure overlap area in square meters and overlap ratio.
- For building and commercial-environment metrics, avoid double-counting overlapping polygons from different sources unless the data QA owner marks them reconciled.

Mahalla joins:

- Candidate-to-mahalla: max area overlap with clipped cell.
- Catchment-to-mahalla: area overlap across full catchment and district-clipped catchment.
- Social-stat joins: `stir` only.

## Top-5 Geographic Deduplication

Recommended deduplication distance: 800m between accepted candidate anchors.

Rationale:

- Adjacent H3 res 9 cells are close enough that top-ranked neighbors can describe the same commercial cluster.
- A 500m catchment means candidates closer than 800m still substantially overlap or represent the same local scouting area.
- 800m is strict enough to prevent five variants of one cluster but still allows multiple Yunusobod sub-areas to surface.

Algorithm:

1. Score every eligible candidate first.
2. Sort candidates by internal suitability descending.
3. Use confidence, data coverage, and stable `zone_id` as deterministic tie-breakers.
4. Accept the highest-ranked candidate.
5. For each next candidate, compute projected anchor distance to all accepted candidates.
6. Reject the candidate as a near-duplicate if its minimum accepted-distance is below 800m.
7. Also compute 500m catchment-overlap ratio against accepted candidates and store it for audit.
8. Continue until five accepted zones are found.
9. Preserve rejected near-duplicates in an audit table with `deduped_by_zone_id`, `distance_m`, `catchment_overlap_ratio`, and original rank.

Do not deduplicate before scoring. The scoring layer must see all candidates so high-scoring clusters can be audited instead of hidden.

If fewer than five distinct candidates remain after the 800m rule, do not silently lower the threshold. Escalate to parent/scoring owner with a ranked fallback list and a distinctness warning.

## Geometry Preprocessing and QA Rules

CRS and coordinate QA:

- Record `source_crs_assumption = WGS84 lon/lat` for GeoJSON without declared CRS.
- Validate lon/lat coordinate ranges before projection.
- Use `EPSG:32642` or a documented geodesic/geography method for meter-based operations.
- Store both WGS84 interchange geometry and projected measurement metadata.

Geometry validity:

- Reject empty geometries.
- Repair invalid polygonal geometry deterministically.
- Drop non-polygonal district-boundary components from candidate-boundary construction.
- Preserve source hashes/provenance so repairs are reproducible.
- Record every repair count in a QA report.

Boundary QA:

- Compare normalized district boundary against CERR mahalla union.
- Record area, intersection area, coverage in both directions, and symmetric difference.
- Warn when symmetric difference is material for edge candidates.
- Block or require parent decision if boundary disagreement exceeds an agreed threshold, for example above 1% of district area or if it affects a high-ranked candidate.

Candidate QA:

- Every candidate anchor must be inside `analysis_boundary_v0`.
- Every candidate must have non-empty clipped geometry.
- Candidate count must be compared with expected count from district area and H3 resolution.
- Boundary-edge candidates must be explicitly flagged.
- Every candidate should have a reproducible mahalla overlap summary.

Catchment QA:

- Full 500m catchment area should be close to the expected circle area in projected meters.
- Sample buffers should be spot-checked against geodesic distance.
- Edge catchments must carry district-overlap and source-coverage ratios.
- Metric code must use projected or geodesic distances only.

Join QA:

- Use `stir` for mahalla geometry/stat joins.
- Preserve source IDs for point, line, and polygon features.
- Do not infer opportunity from missing data.
- Track feature coverage by source family and candidate.

## Outputs to Next Stage

The geospatial normalization stage should hand off these artifacts to the micro-zone feature layer and scorecard:

| Output | Contents |
| --- | --- |
| `analysis_boundary_v0` | Normalized Yunusobod boundary geometry, source signature, CRS assumption, QA metrics, and source-use caveat. |
| `mahalla_context_layer` | Valid mahalla geometries, `stir`, source labels, stats join status, and social-stat fields marked by provenance. |
| `microzone_candidates` | H3 res 9 candidate table with anchor, clipped geometry, boundary flags, mahalla context, and area metrics. |
| `catchments_500m` | Full and district-clipped 500m catchments with CRS, area, boundary, and source-coverage fields. |
| `spatial_join_inputs` | Reproducible join rules and normalized geometry fields needed for businesses, POIs, roads, buildings, parking, reviews, and social context. |
| `geometry_qa_report` | Counts, validity, repairs, area comparisons, boundary disagreement, candidate count, and catchment checks. |
| `deduplication_audit` | Original ranks, accepted top zones, rejected near-duplicates, distances, and overlap ratios. |
| `confidence_inputs` | Geometry quality, edge flags, source coverage, CRS assumptions, and boundary-disagreement signals for confidence calculation. |

## Open Questions and Risks

- Yandex-derived district boundary source-use rights are unresolved. This is acceptable only as a pilot caveat, not a production assumption.
- CERR source licensing and downstream product-use rights are unresolved.
- CERR mahalla union and Yandex-derived district boundary differ slightly. Edge candidates may be sensitive to this disagreement.
- If normalized Yandex boundary cannot be used, the project needs a parent decision on CERR mahalla-union fallback before implementation.
- Source coverage outside Yunusobod may be missing. Edge catchments could be undercounted unless outside-district data is available or confidence is penalized.
- Mahalla social-stat area weighting assumes uniform distribution inside a mahalla. This is a weak proxy and should not dominate point/POI/business evidence.
- H3 resolution 9 should be validated after the first business, POI, road, and building density pass. If feature vectors are too sparse or too noisy, revisit resolution before broader rollout.
- Euclidean 500m catchment is a v0 proxy. A future version may need pedestrian-network catchments for access realism.
- Geometry QA thresholds should be reviewed visually for high-ranked candidates before the first external-facing report.

