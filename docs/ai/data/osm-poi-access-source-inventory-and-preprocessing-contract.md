# OSM/POI/Access Source Inventory and Preprocessing Contract

Date: 2026-06-24
Owner: OSM Data Owner
Status: Phase 0D source-owner planning contract

## Scope

This note defines the Phase 0D OpenStreetMap-like source inventory and preprocessing contract for the Yunusobod quick-service pilot.

Owned raw datasets:

- `raw_pois`
- `raw_roads`
- `raw_road_intersections`
- `raw_pedestrian_infrastructure`
- `raw_buildings`
- `raw_parking`

Covered source themes:

- Roads and access context.
- Road intersections as visibility/connectivity proxies.
- Pedestrian infrastructure and pedestrian friction proxies.
- Building footprint/use proxies.
- Parking features and parking-capacity proxies.
- OSM-like POIs and anchor categories relevant to quick-service scouting.

## Non-Scope

- Parser implementation.
- Final scorecard formulas, weights, ranking, or confidence math.
- Final BizMap taxonomy authority.
- Yandex business/review parsing or competitor category mapping.
- Official mahalla/social-stat joins.
- Legal approval of source-use rights.
- Claims that OSM/OSM-like data is complete, current, or authoritative for Yunusobod.

## Known Project Context

- Phase 0 must prove one offline Yunusobod, Tashkent quick-service / street-food pilot report.
- The recommendation unit is H3 resolution 9 micro-zones, not mahallas or storefronts.
- Current H3 candidate layer has 389 candidates using `boundary_overlap_positive_area`; 119 are boundary-edge/low clipped-area candidates and need explicit downstream handling.
- Catchments are 500m around candidate anchors and must use projected/geodesic meter logic, not degree-distance.
- Meter-based Phase 0 Tashkent processing may use `EPSG:32642`.
- Edge catchments may cross the district boundary. Missing outside-district source coverage must lower confidence, not be zero-filled.
- Yandex-like business data currently supports only limited capped business-density prototype use, not final competitor saturation.
- OSM/POI/access data is still planned. No local OSM/POI extract files or artifact names were identified in the required project docs for this pass.
- ADR-0004 requires canonical Parquet for non-spatial artifacts, GeoParquet for geometry-bearing artifacts, JSON manifests for provenance, and DuckDB only as a disposable query workspace.

## Source Availability Blocker

The required project docs do not name available local OSM, OSM-like POI, road, building, pedestrian, or parking source files. Therefore this contract is not based on inspected OSM extracts and must not be treated as parser-ready.

Phase 0D remains blocked for implementation until the parent or OSM owner records:

- approved source family and source-use status;
- extract scope, ideally Tashkent or Yunusobod plus enough edge coverage for 500m catchments;
- source artifact names using sanitized relative signatures only;
- extract timestamp or source freshness metadata;
- geometry encoding and CRS assumptions.

Because this pass uses project docs only and no web/official OSM source material, the tag/taxonomy mappings below are draft taxonomy/contract assumptions, not source-backed facts.

## Raw Dataset Contracts

### `raw_pois`

Expected source inputs:

- OSM-like point, polygon, or multipolygon POI features.
- Optional imported POI/anchor extracts if source provenance and rights are explicit.
- Coverage should include Yunusobod and preferably a buffer around Yunusobod for catchment-edge analysis.

Minimum raw fields:

- `source_feature_id` or stable source object reference where available.
- `osm_type` and `osm_id` when the source is OSM-shaped.
- `source_tags_json` preserving all original tags.
- `name_raw`, nullable.
- `category_raw` or primary tag/key selected by the source wrapper, nullable.
- `lon`, `lat` for point features when available.
- `geometry` for point/polygon POI features.
- `source_last_modified_at` or extract timestamp when available.
- wrapper fields required by ADR-0004: `source_family`, `source_signature`, `raw_artifact_ref`, `raw_record_ref`, `raw_record_index`, `raw_record_hash`.

Provenance requirements:

- Preserve the full tag payload before taxonomy mapping.
- Record extract scope, timestamp, source license/use caveat, and whether the extract is complete or filtered.
- Preserve geometry type and source object reference so duplicate POIs can be audited across points and polygons.

Null semantics:

- Missing `name_raw` means unnamed or not supplied; it is not a duplicate signal by itself.
- Missing category/tag fields means unmapped/unknown, not "not a POI".
- Missing opening hours, brand, operator, or contact fields must remain null and must not be inferred from category.

Geometry requirements:

- Accept point and polygonal geometries; preserve source geometry as WGS84/GeoParquet unless a later source contract proves a different CRS.
- For polygons, compute a representative point only as a helper while preserving the original polygon.
- Reject empty geometries. Invalid polygon repairs must be counted and reviewed.

Phase 0 blockers:

- No approved local POI source artifact.
- No extract timestamp or source-use status.
- No preserved raw tag payload.
- POI taxonomy collision with Yandex business categories unresolved.
- Duplicate policy across OSM POIs and Yandex businesses unresolved.

### `raw_roads`

Expected source inputs:

- OSM-like line features for public roads, service roads, alleys, and access-relevant ways.
- Extract coverage should include Yunusobod plus surrounding area needed for 500m edge catchments.

Minimum raw fields:

- `source_feature_id` or OSM-shaped `osm_type`/`osm_id`.
- `source_tags_json`.
- `highway_raw`, nullable.
- `name_raw`, nullable.
- `oneway_raw`, nullable.
- `access_raw`, `motor_vehicle_raw`, `service_raw`, nullable.
- `geometry` as LineString/MultiLineString.
- source freshness/provenance and ADR-0004 wrapper fields.

Provenance requirements:

- Preserve all access and road classification tags without collapsing them into a single "good access" flag.
- Record extract timestamp and whether minor/service roads were included or filtered.

Null semantics:

- Missing access tags mean unknown/default source semantics, not unrestricted access.
- Missing road name is normal and not a quality failure by itself.
- Missing oneway tag means unknown/not tagged; do not infer bidirectionality unless a later source-backed policy allows it.

Geometry requirements:

- Line geometry must be non-empty and within plausible Tashkent/Yunusobod coverage bounds.
- Clip only in preprocessing/feature work; raw geometry remains source-shaped.
- Lengths must be measured in projected meters, not lon/lat degrees.

Phase 0 blockers:

- No approved road extract.
- Road access semantics not documented enough for scoring use.
- Coverage outside Yunusobod unknown, which can undercount edge catchment roads.

### `raw_road_intersections`

Expected source inputs:

- Derived from `raw_roads` by deterministic preprocessing, not an independent external source unless explicitly recorded.
- May include road-crossing nodes and graph intersections where road segments meet.

Minimum raw fields:

- `intersection_id` generated deterministically.
- `source_road_refs` as source feature references contributing to the intersection.
- `degree_count` or number of incident road segments.
- `road_class_summary` from source road tags.
- `geometry` as Point.
- derivation metadata: source artifact refs, algorithm version, CRS/method.

Provenance requirements:

- Record that this layer is derived from `raw_roads`.
- Preserve source road references for audit.
- Record snapping/tolerance policy if any; do not hide topology repair.

Null semantics:

- Missing intersection for a place means no derived intersection under the algorithm, not proof of poor visibility.
- Unknown road class in an intersection summary remains unknown.

Geometry requirements:

- Points must be generated in a projected/geodesic-safe workflow.
- If line endpoints are snapped or clustered, tolerance must be recorded in meters.

Phase 0 blockers:

- `raw_roads` unavailable.
- No approved deterministic intersection derivation policy.
- Any topology cleanup that changes road geometry without audit counts.

### `raw_pedestrian_infrastructure`

Expected source inputs:

- OSM-like sidewalks, footways, crossings, pedestrian streets, paths, steps, signals, barriers, and access restrictions where available.
- These may be separate features or tags on road features.

Minimum raw fields:

- `source_feature_id` or OSM-shaped object reference.
- `source_tags_json`.
- pedestrian class raw fields such as `highway_raw`, `footway_raw`, `sidewalk_raw`, `crossing_raw`, `barrier_raw`, `access_raw`, nullable.
- `geometry` as Point/LineString/Polygon where source-shaped.
- source freshness/provenance and ADR-0004 wrapper fields.

Provenance requirements:

- Preserve whether pedestrian signal came from standalone features or road-side tags.
- Record extraction filters; sparse pedestrian tagging is a known risk.

Null semantics:

- Missing sidewalks/crossings in OSM-like data means unknown/not mapped, not absence on the ground.
- Missing barrier/access tags must not be interpreted as fully walkable.

Geometry requirements:

- Preserve source geometry type.
- Measure pedestrian lengths and distances in projected meters.
- Polygon pedestrian areas may need representative points for catchment joins, but original geometry must remain.

Phase 0 blockers:

- No approved pedestrian infrastructure extract.
- Tag coverage unknown.
- No network-walkability model; Phase 0 can use only cautious proximity/length/count proxies.

### `raw_buildings`

Expected source inputs:

- OSM-like building footprints and related tags.
- Optional building-use attributes when present.

Minimum raw fields:

- `source_feature_id` or OSM-shaped object reference.
- `source_tags_json`.
- `building_raw`, nullable.
- `building_use_raw`, `amenity_raw`, `shop_raw`, `office_raw`, nullable.
- `levels_raw`, nullable.
- `name_raw`, nullable.
- `geometry` as Polygon/MultiPolygon.
- source freshness/provenance and ADR-0004 wrapper fields.

Provenance requirements:

- Preserve all source tags because commercial-use inference may depend on sparse or inconsistent combinations.
- Record whether footprints are complete for the extract coverage.

Null semantics:

- Missing building-use tags mean unknown, not residential or non-commercial.
- Missing levels means unknown, not single-storey.
- Building footprint presence is a density proxy, not proof of active commercial frontage.

Geometry requirements:

- Polygonal geometry only; reject empty geometries.
- Repair invalid polygons only with deterministic method and QA counts.
- Area/overlap metrics must use projected meters.

Phase 0 blockers:

- No approved building extract.
- Building-use proxy policy not accepted.
- Footprint completeness unknown.

### `raw_parking`

Expected source inputs:

- OSM-like parking lots, parking entrances, street parking tags, service/amenity parking features, and related access/capacity tags where present.
- Custom/local parking datasets only if separately approved and provenance-compatible.

Minimum raw fields:

- `source_feature_id` or OSM-shaped object reference.
- `source_tags_json`.
- `amenity_raw`, `parking_raw`, `capacity_raw`, `access_raw`, `fee_raw`, nullable.
- `geometry` as Point/LineString/Polygon.
- source freshness/provenance and ADR-0004 wrapper fields.

Provenance requirements:

- Preserve raw capacity, access, fee, and parking subtype tags.
- Record whether on-street parking tags were extracted from roads or separate features.

Null semantics:

- Missing capacity means unknown, not zero.
- Missing access/fee means unknown, not public/free.
- Missing mapped parking in a catchment means unknown availability, not no parking.

Geometry requirements:

- Preserve source geometry type.
- Use projected area for polygon parking and projected length for street-parking proxies.
- Point parking features can support proximity/count proxies only.

Phase 0 blockers:

- No approved parking extract.
- Parking capacity is likely sparse; capacity-derived scoring is blocked unless coverage is validated.
- Public/private access cannot be inferred from missing tags.

## Draft Tag and Taxonomy Strategy

These mappings are draft contract assumptions only. They are not source-backed in this pass and must be reviewed against actual source tags before implementation.

General rules:

- Preserve source tags first; map later.
- Store raw tag keys/values separately from BizMap normalized categories.
- Unsupported mappings must be labeled `proxy` or `unmapped`.
- OSM-like POIs are anchors/environment signals unless reconciled with Yandex-like businesses through an explicit duplicate/taxonomy policy.
- Do not claim OSM POI coverage is complete.

Draft POI/anchor buckets:

| Draft bucket | Possible OSM-like signals | Phase 0 interpretation |
| --- | --- | --- |
| food_and_drink_anchor | restaurants, cafes, fast food, food courts, bakeries where tagged | Potential demand/competition context; collision with Yandex business taxonomy must be reviewed. |
| transit_anchor | metro, bus stop, station, platform | Access/demand proxy only after coverage QA. |
| education_anchor | school, university, college, training | Footfall/context proxy; not direct demand proof. |
| office_work_anchor | office, commercial building/use tags | Weak daytime demand proxy. |
| retail_anchor | shop, mall, market, supermarket | Commercial environment proxy. |
| leisure_anchor | park, sports, entertainment | Context proxy; must not dominate scoring. |
| civic_service_anchor | clinic, bank, government/service POIs | Footfall/context proxy. |
| unmapped_anchor | any preserved tag without accepted mapping | Excluded from scoring until reviewed. |

Road/access buckets:

- Major vehicle roads: possible visibility/access proxy, but may also indicate pedestrian friction.
- Local/service roads: access context proxy, not guaranteed customer access.
- Restricted/private roads: blocked from positive access use unless source tags are explicit and reviewed.
- Missing access tags: unknown.

Pedestrian buckets:

- Footways/sidewalks/crossings/pedestrian streets: walkability proxies only.
- Barriers/steps/limited access: possible pedestrian friction proxy.
- Missing pedestrian tags: unknown coverage, not absence.

Building buckets:

- Commercial/retail-tagged buildings: commercial environment proxy.
- Residential/mixed/unknown buildings: context only unless source tags support stronger mapping.
- Building density: built-form proxy, not demand proof.
- Ground-floor retail: unsupported unless explicit tags or another validated source supports it.

Parking buckets:

- Parking lot/garage/entrance/street parking: convenience proxy only.
- Capacity values: use only as raw/QA fields until coverage and comparability are validated.
- Unknown access/fee/capacity: unknown, not public/free/zero.

## Preprocessing Rules Before Normalized Feature-Layer Consumption

1. Wrap raw source artifacts into ADR-0004 outputs before any normalized feature work.
2. Use GeoParquet for geometry-bearing raw artifacts and JSON manifests for source/provenance metadata.
3. Preserve raw source tags in full, preferably in typed nested fields if stable or canonical JSON strings if unstable.
4. Add deterministic `raw_record_hash` over source-shaped rows before wrapper-added fields.
5. Sanitize all artifact references; do not emit real local machine paths in manifests or shared docs.
6. Record extract boundary, extract timestamp, source family, source signature, source-use caveat, and filter criteria.
7. Validate CRS assumptions. GeoJSON-like lon/lat inputs should be recorded as WGS84 by assumption unless source metadata proves otherwise.
8. Reject empty geometries. Repair invalid polygonal geometry only with deterministic method and QA counts.
9. Preserve raw geometry and add helper geometries only in derived/preprocessed layers.
10. Derive `raw_road_intersections` only after `raw_roads` is validated and a deterministic derivation policy is recorded.
11. Deduplicate within each raw dataset by stable source object reference plus geometry/tag hash fallback.
12. Do not deduplicate across OSM POIs and Yandex businesses until a parent/taxonomy/Data QA policy defines collision handling.
13. Spatial joins to H3 candidates/catchments must use projected/geodesic meter methods and boundary-inclusive point logic where applicable.
14. Keep coverage metrics per source family, per dataset, and per candidate/catchment. Missing data lowers confidence, not suitability.
15. Keep road, pedestrian, building-use, parking-capacity, and POI-anchor outputs labeled as proxies unless validated source coverage supports stronger semantics.

## QA Gates

CRS:

- Manifest records source CRS or explicit CRS assumption.
- Coordinate ranges are plausible for the extract area before projection.
- Meter-based measurements use `EPSG:32642` or a documented geodesic method.

Geometry validity:

- Empty geometries are blocked.
- Invalid geometry counts, repair method, and repair counts are recorded.
- Line/polygon/point type expectations are enforced by dataset.

Boundary and catchment coverage:

- Extract coverage includes Yunusobod and records whether 500m edge catchments are covered.
- If only inside-district data exists, edge catchment metrics must carry coverage penalties.
- Boundary-edge/low clipped-area H3 candidates must not receive naive density-per-area interpretation.

Duplicate handling:

- Within-source duplicate keys are reported.
- Geometry/tag-hash fallback duplicate checks are reported.
- Cross-source POI/business duplicates are flagged for taxonomy review, not silently merged.

Road access caution:

- Missing access tags are unknown.
- Major-road proximity can be positive for visibility and negative for pedestrian friction; source preprocessing must not collapse it to one score.
- Private/restricted/service semantics require explicit tag evidence.

Pedestrian/access caution:

- Pedestrian infrastructure absence in source data is not absence on the ground.
- Sidewalk/crossing/path counts are proxies, not a network-walkability model.
- Barriers and steps require cautious interpretation and manual spot checks for high-ranked zones.

Building-use proxy caution:

- Building footprint density is a built-form proxy.
- Building-use tags are optional/sparse and cannot prove ground-floor retail without stronger evidence.
- Missing use tags remain unknown.

Parking-capacity proxy caution:

- Parking presence and capacity tags are likely sparse.
- Missing capacity means unknown.
- Public/private/free parking cannot be inferred from null access/fee tags.

POI/business taxonomy collision handling:

- OSM-like food POIs may duplicate or conflict with Yandex-like businesses.
- OSM-like categories must not overwrite Yandex-like business category mappings.
- Collisions should be surfaced in a QA table with both raw source references.

Source freshness/provenance:

- Extract timestamp, source family, source signature, artifact refs, row counts, filter scope, and validation status are mandatory.
- Unknown freshness blocks final scoring use and allows only exploratory/raw QA use.
- Source-use caveats must remain visible in manifests and handoffs.

## ADR-0004 Output Target

Expected raw/preprocessed artifact pattern:

- `raw_pois.geoparquet` plus `manifest.json`
- `raw_roads.geoparquet` plus `manifest.json`
- `raw_road_intersections.geoparquet` plus `manifest.json`
- `raw_pedestrian_infrastructure.geoparquet` plus `manifest.json`
- `raw_buildings.geoparquet` plus `manifest.json`
- `raw_parking.geoparquet` plus `manifest.json`

Manifests should include:

- schema version;
- source family and source signature;
- extract scope and timestamp;
- input artifact refs without real local paths;
- contract reference to this note;
- row counts and geometry-type counts;
- CRS/source CRS assumption;
- validation blockers/warnings;
- source-use and coverage caveats;
- output artifact refs.

DuckDB may be used to inspect/query these artifacts, but any `.duckdb` file is disposable and must not be treated as source of truth.

## Accepted Uses for Phase 0

Before source inspection and QA:

- Planning, parser design, and taxonomy review only.

After approved source artifacts are wrapped and pass QA:

- Raw source archival and inspection.
- Geometry/provenance QA.
- Feature-layer dry runs with explicit proxy labels and coverage caveats.
- Limited access/environment context in offline prototype evidence if parent/Data QA accepts the coverage limitations.

## Blocked Uses for Phase 0

- Final scorecard scoring until source artifacts, coverage, freshness, and proxy semantics are validated or explicitly waived.
- User-facing claims that a zone has good/bad access, parking, walkability, or commercial frontage based only on sparse OSM-like tags.
- Treating unmapped/missing tags as negative evidence.
- Treating OSM-like POIs as exhaustive demand or competitor coverage.
- Merging OSM food POIs with Yandex businesses without a duplicate/taxonomy policy.
- Using parking capacity, building use, or ground-floor retail as strong signals without validated coverage.
- Network travel-time/walk-time claims; Phase 0 only supports cautious geometry/proximity proxies unless a routing/network owner later adds a network model.

## Risks and Unresolved Questions for Parent Shared Memory

- Local OSM/POI/access source artifacts are not yet named or inspected; implementation is blocked.
- Source-use rights and freshness for OSM-like extracts are unresolved.
- OSM completeness for Yunusobod roads, pedestrian infrastructure, POIs, buildings, and parking is unknown.
- 500m edge catchments may be undercounted if extracts cover only Yunusobod.
- OSM-like food POIs can collide with Yandex-like businesses and distort competition counts without dedupe/taxonomy rules.
- Road proximity has ambiguous meaning: visibility/access may improve while pedestrian comfort may worsen.
- Pedestrian infrastructure tags are likely sparse and must not become a false walkability score.
- Building-use and ground-floor retail inference is a weak proxy unless validated against stronger sources.
- Parking capacity/access tags are likely too sparse for strong convenience claims.
- Low clipped-area H3 boundary candidates can produce unstable density ratios if feature work divides by tiny areas without guardrails.

## Handoff

Files touched:

- `docs/ai/data/osm-poi-access-source-inventory-and-preprocessing-contract.md`

Assumptions:

- Required project docs are the only sources used for this pass.
- No local OSM/POI/access artifacts were available or named in those docs.
- Draft tag mappings are contract assumptions, not source-backed facts.
- Future OSM raw wrappers will follow ADR-0004.

Risks/unresolved questions:

- Source availability, licensing/use rights, freshness, and coverage remain unresolved.
- Cross-source POI/business duplicate policy remains unresolved.
- Proxy semantics need Data QA and parent acceptance before scoring.

Checks run:

- `git diff --check`: passed.
- `git status --short`: showed only this new untracked contract file.
- Path-leak grep for real local paths in this file: passed, no hits.

Logical next step:

- Parent should review this owner contract, then either assign source discovery for approved OSM/OSM-like artifacts or record that OSM/access signals remain disabled for Phase 0 scoring until source files and QA are available.
