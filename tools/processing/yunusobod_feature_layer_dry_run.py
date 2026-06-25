from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
from shapely.geometry import Point


SCHEMA_VERSION = "yunusobod_feature_layer_dry_run.v0.1"
OUTPUT_FILENAME = "yunusobod_feature_layer_dry_run.geoparquet"
WGS84_CRS = "EPSG:4326"
METRIC_CRS = "EPSG:32642"
DEFAULT_RADIUS_M = 500.0
LOW_SOCIAL_COVERAGE_THRESHOLD = 0.80

MAJOR_HIGHWAY_VALUES = {
    "motorway",
    "trunk",
    "primary",
    "secondary",
    "tertiary",
    "motorway_link",
    "trunk_link",
    "primary_link",
    "secondary_link",
    "tertiary_link",
}

COUNT_SOCIAL_FIELDS = [
    "population",
    "active_businesses",
    "poor_families",
    "unemployed",
    "problem_loans",
]
RATE_SOCIAL_FIELDS = ["rating_score_kpi"]

REQUIRED_CANDIDATE_COLUMNS = {
    "zone_id",
    "h3_index",
    "anchor_lon",
    "anchor_lat",
    "area_m2_projected",
    "clipped_area_ratio",
    "boundary_edge_flag",
    "boundary_disagreement_flag",
}
REQUIRED_YANDEX_COLUMNS = {"business_id", "lon", "lat", "is_capped_export"}
REQUIRED_OSM_SOURCE_COLUMNS = {"raw_record_hash"}
REQUIRED_ROAD_COLUMNS = {"highway_raw"}
REQUIRED_POI_COLUMNS = {"anchor_bucket_raw"}
REQUIRED_PEDESTRIAN_COLUMNS = {"highway_raw", "footway_raw", "crossing_raw", "raw_category_value"}
REQUIRED_PARKING_COLUMNS = {"raw_category_value"}
REQUIRED_INTERSECTION_COLUMNS = {"intersection_id"}
REQUIRED_MAHALLA_COLUMNS = {"stir", "mahalla_id"}
REQUIRED_STATS_COLUMNS = {"stir", *COUNT_SOCIAL_FIELDS, *RATE_SOCIAL_FIELDS}

FORBIDDEN_SCORING_COLUMNS = {
    "suitability_score",
    "score",
    "rank",
    "recommendation_level",
    "top5_rank",
    "top_zone_rank",
}


class FeatureLayerError(RuntimeError):
    pass


class IssueLog:
    def __init__(self) -> None:
        self.issues: list[dict[str, Any]] = []

    def add(self, severity: str, code: str, message: str, examples: list[str] | None = None) -> None:
        self.issues.append(
            {
                "severity": severity,
                "code": code,
                "message": message,
                "examples": examples or [],
            }
        )

    def counts(self) -> dict[str, int]:
        return {
            "blockers": sum(1 for issue in self.issues if issue["severity"] == "blocker"),
            "warnings": sum(1 for issue in self.issues if issue["severity"] == "warning"),
            "info": sum(1 for issue in self.issues if issue["severity"] == "info"),
        }

    def has_blockers(self) -> bool:
        return self.counts()["blockers"] > 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a Yunusobod Phase 0 normalized feature-layer dry run without scoring."
    )
    parser.add_argument("--h3-candidates-geoparquet", required=True)
    parser.add_argument("--yandex-businesses-parquet", required=True)
    parser.add_argument("--osm-roads-geoparquet", required=True)
    parser.add_argument("--osm-buildings-geoparquet", required=True)
    parser.add_argument("--osm-pois-geoparquet", required=True)
    parser.add_argument("--osm-pedestrian-geoparquet", required=True)
    parser.add_argument("--osm-parking-geoparquet", required=True)
    parser.add_argument("--osm-intersections-geoparquet", required=True)
    parser.add_argument("--raw-mahallas-geoparquet", required=True)
    parser.add_argument("--raw-social-stats-parquet", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--wrapper-run-id", default=None)
    parser.add_argument("--catchment-radius-m", type=float, default=DEFAULT_RADIUS_M)
    parser.add_argument("--print-json", action="store_true")
    return parser.parse_args(argv)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def require_dependencies() -> tuple[Any, Any, Any]:
    try:
        import geopandas as gpd
        import pyarrow.parquet as pq
        from shapely.validation import explain_validity
    except ImportError as exc:  # pragma: no cover - dependency gate for local runtime
        raise FeatureLayerError("geopandas, shapely, pyarrow, and pandas are required for this dry run.") from exc
    return gpd, pq, explain_validity


def looks_like_absolute_path(value: str) -> bool:
    return bool(
        re.search(r"[A-Za-z]:[\\/]", value)
        or value.startswith("\\\\")
        or value.startswith("/home/")
        or value.startswith("/Users/")
        or value.startswith("/mnt/")
        or value.startswith("/tmp/")
    )


def sanitize_artifact_ref(path_or_ref: str | Path) -> str:
    text = str(path_or_ref).replace("\\", "/")
    known_prefixes = (
        "local_yandex_scraper/",
        "local_osm_pipeline/",
        "cerr_runs/",
        "geo/",
        "<outside-repo-temp-output>/",
    )
    if text.startswith(known_prefixes):
        return text
    if looks_like_absolute_path(text):
        return f"<outside-repo-temp-output>/{Path(text).name}"
    return text


def json_ready(value: Any) -> Any:
    if value is None:
        return None
    if value is pd.NA:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, dict):
        return {str(key): json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_ready(item) for item in value]
    if hasattr(value, "item"):
        try:
            return json_ready(value.item())
        except (TypeError, ValueError):
            pass
    return value


def json_dumps(value: Any) -> str:
    return json.dumps(json_ready(value), ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False)


def iter_strings(value: Any, path: str = "$") -> Iterable[tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from iter_strings(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from iter_strings(item, f"{path}[{index}]")


def absolute_path_hits(value: Any, label: str) -> list[str]:
    return [f"{label}:{path}={text}" for path, text in iter_strings(value) if looks_like_absolute_path(text)]


def dataframe_path_hits(dataframe: pd.DataFrame, label: str) -> list[str]:
    hits: list[str] = []
    string_columns = dataframe.select_dtypes(include=["object", "string"]).columns
    for column in string_columns:
        for index, value in dataframe[column].dropna().items():
            if isinstance(value, str) and looks_like_absolute_path(value):
                hits.append(f"{label}.{column}[{index}]={value}")
                if len(hits) >= 25:
                    return hits
    return hits


def is_present(value: Any) -> bool:
    if value is None:
        return False
    if value is pd.NA:
        return False
    if isinstance(value, float) and math.isnan(value):
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return True


def normalize_str(value: Any) -> str | None:
    if not is_present(value):
        return None
    text = str(value).strip()
    if text.lower() in {"nan", "none", "null", ""}:
        return None
    return text


def output_dir_is_safe(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def read_geoparquet(path: Path, label: str, required_columns: set[str]) -> Any:
    gpd, _, _ = require_dependencies()
    if not path.exists():
        raise FeatureLayerError(f"{label} input is missing: {path}")
    try:
        gdf = gpd.read_parquet(path)
    except Exception as exc:  # pragma: no cover - defensive readback
        raise FeatureLayerError(f"Unable to read {label} as GeoParquet: {exc}") from exc
    if "geometry" not in gdf.columns:
        raise FeatureLayerError(f"{label} is missing geometry column.")
    missing = sorted(required_columns - set(gdf.columns))
    if missing:
        raise FeatureLayerError(f"{label} is missing required columns: {', '.join(missing)}")
    if gdf.crs is None:
        gdf = gdf.set_crs(WGS84_CRS)
    elif gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs(WGS84_CRS)
    if gdf.geometry.is_empty.any() or gdf.geometry.isna().any():
        raise FeatureLayerError(f"{label} has empty or missing geometries.")
    return gdf


def read_parquet(path: Path, label: str, required_columns: set[str]) -> pd.DataFrame:
    if not path.exists():
        raise FeatureLayerError(f"{label} input is missing: {path}")
    try:
        dataframe = pd.read_parquet(path)
    except Exception as exc:  # pragma: no cover - defensive readback
        raise FeatureLayerError(f"Unable to read {label} as Parquet: {exc}") from exc
    missing = sorted(required_columns - set(dataframe.columns))
    if missing:
        raise FeatureLayerError(f"{label} is missing required columns: {', '.join(missing)}")
    return dataframe


def to_metric(gdf: Any) -> Any:
    if gdf.crs is None:
        gdf = gdf.set_crs(WGS84_CRS)
    return gdf.to_crs(METRIC_CRS)


def query_intersections(gdf: Any, spatial_index: Any, geometry: Any) -> Any:
    if len(gdf) == 0:
        return gdf
    indices = list(spatial_index.query(geometry, predicate="intersects"))
    if not indices:
        return gdf.iloc[[]]
    subset = gdf.iloc[indices]
    return subset[subset.geometry.intersects(geometry)]


def count_point_features_in_geometry(gdf: Any, spatial_index: Any, geometry: Any) -> int:
    subset = query_intersections(gdf, spatial_index, geometry)
    if len(subset) == 0:
        return 0
    return int(subset.geometry.map(geometry.covers).sum())


def line_metrics_in_geometry(gdf: Any, spatial_index: Any, geometry: Any) -> tuple[int, float]:
    subset = query_intersections(gdf, spatial_index, geometry)
    if len(subset) == 0:
        return 0, 0.0
    intersections = subset.geometry.intersection(geometry)
    lengths = intersections.length
    positive = lengths > 0
    return int(positive.sum()), float(lengths[positive].sum())


def polygon_metrics_in_geometry(gdf: Any, spatial_index: Any, geometry: Any) -> tuple[int, float]:
    subset = query_intersections(gdf, spatial_index, geometry)
    if len(subset) == 0:
        return 0, 0.0
    intersections = subset.geometry.intersection(geometry)
    areas = intersections.area
    positive = areas > 0
    return int(positive.sum()), float(areas[positive].sum())


def feature_count_in_geometry(gdf: Any, spatial_index: Any, geometry: Any) -> tuple[Any, int]:
    subset = query_intersections(gdf, spatial_index, geometry)
    return subset, int(len(subset))


def assign_yandex_points_to_candidates(yandex: pd.DataFrame, candidates_metric: Any) -> tuple[Any, dict[str, Any]]:
    gpd, _, _ = require_dependencies()
    working = yandex.copy()
    working["lon"] = pd.to_numeric(working["lon"], errors="coerce")
    working["lat"] = pd.to_numeric(working["lat"], errors="coerce")
    valid = working[working["lon"].notna() & working["lat"].notna()].copy()
    if len(valid) == 0:
        empty = gpd.GeoDataFrame(valid, geometry=[], crs=WGS84_CRS).to_crs(METRIC_CRS)
        return empty, {
            "input_yandex_rows": int(len(yandex)),
            "valid_coordinate_rows": 0,
            "candidate_covered_rows": 0,
            "outside_candidate_or_invalid_rows": int(len(yandex)),
        }

    points_wgs = gpd.GeoDataFrame(
        valid,
        geometry=[Point(lon, lat) for lon, lat in zip(valid["lon"], valid["lat"])],
        crs=WGS84_CRS,
    )
    points_metric = points_wgs.to_crs(METRIC_CRS)
    candidate_lookup = candidates_metric[["zone_id", "h3_index", "geometry"]].copy()
    sindex = candidate_lookup.sindex
    assigned_zone_ids: list[str | None] = []
    assigned_h3_indices: list[str | None] = []

    for point in points_metric.geometry:
        indices = list(sindex.query(point, predicate="intersects"))
        matches: list[tuple[str, str]] = []
        for candidate_position in indices:
            candidate = candidate_lookup.iloc[candidate_position]
            if candidate.geometry.covers(point):
                matches.append((str(candidate["h3_index"]), str(candidate["zone_id"])))
        if not matches:
            assigned_h3_indices.append(None)
            assigned_zone_ids.append(None)
            continue
        h3_index, zone_id = sorted(matches)[0]
        assigned_h3_indices.append(h3_index)
        assigned_zone_ids.append(zone_id)

    points_metric["assigned_h3_index"] = assigned_h3_indices
    points_metric["assigned_zone_id"] = assigned_zone_ids
    assigned = points_metric[points_metric["assigned_zone_id"].notna()].copy()
    summary = {
        "input_yandex_rows": int(len(yandex)),
        "valid_coordinate_rows": int(len(valid)),
        "candidate_covered_rows": int(len(assigned)),
        "outside_candidate_or_invalid_rows": int(len(yandex) - len(assigned)),
    }
    return assigned, summary


def yandex_is_capped(yandex: pd.DataFrame) -> bool:
    if len(yandex) == 0:
        return False
    values = yandex["is_capped_export"]
    if values.isna().any():
        return False
    return bool(values.map(parse_bool).all())


def count_by_zone(series: pd.Series) -> dict[str, int]:
    return {str(key): int(value) for key, value in series.value_counts().to_dict().items()}


def yandex_catchment_count(points_metric: Any, spatial_index: Any | None, buffer: Any) -> int:
    if spatial_index is None or len(points_metric) == 0:
        return 0
    return count_point_features_in_geometry(points_metric, spatial_index, buffer)


def parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes", "y"}
    return bool(value)


def road_metrics(roads_metric: Any, road_index: Any, buffer: Any) -> dict[str, Any]:
    geom_types = roads_metric.geometry.geom_type
    line_roads = roads_metric[geom_types.isin(["LineString", "MultiLineString"])]
    polygon_roads = roads_metric[geom_types.isin(["Polygon", "MultiPolygon"])]
    line_count, line_length = line_metrics_in_geometry(line_roads, line_roads.sindex, buffer)
    polygon_skipped = int(len(query_intersections(polygon_roads, polygon_roads.sindex, buffer))) if len(polygon_roads) else 0

    major_mask = line_roads["highway_raw"].map(lambda value: str(value).lower() in MAJOR_HIGHWAY_VALUES if is_present(value) else False)
    major_roads = line_roads[major_mask]
    major_count, major_length = line_metrics_in_geometry(major_roads, major_roads.sindex, buffer) if len(major_roads) else (0, 0.0)
    return {
        "osm_road_line_count_500m": line_count,
        "osm_road_line_length_m_500m": line_length,
        "osm_major_road_proxy_count_500m": major_count,
        "osm_major_road_proxy_length_m_500m": major_length,
        "osm_road_polygon_skipped_count_500m": polygon_skipped,
    }


def building_metrics(buildings_metric: Any, buffer: Any) -> dict[str, Any]:
    geom_types = buildings_metric.geometry.geom_type
    polygon_buildings = buildings_metric[geom_types.isin(["Polygon", "MultiPolygon"])]
    non_polygon_buildings = buildings_metric[~geom_types.isin(["Polygon", "MultiPolygon"])]
    count, area = polygon_metrics_in_geometry(polygon_buildings, polygon_buildings.sindex, buffer) if len(polygon_buildings) else (0, 0.0)
    skipped = (
        int(len(query_intersections(non_polygon_buildings, non_polygon_buildings.sindex, buffer)))
        if len(non_polygon_buildings)
        else 0
    )
    return {
        "osm_building_footprint_count_500m": count,
        "osm_building_footprint_area_m2_500m": area,
        "osm_building_non_polygon_skipped_count_500m": skipped,
    }


def poi_metrics(pois_metric: Any, poi_index: Any, buffer: Any) -> dict[str, Any]:
    subset, count = feature_count_in_geometry(pois_metric, poi_index, buffer)
    bucket_counts: dict[str, int] = {}
    if count:
        buckets = [normalize_str(value) or "unknown" for value in subset["anchor_bucket_raw"]]
        bucket_counts = dict(sorted(Counter(buckets).items()))
    return {
        "osm_poi_count_500m": count,
        "osm_poi_anchor_bucket_counts_json": json_dumps(bucket_counts),
        "osm_food_poi_count_500m": int(bucket_counts.get("food_and_drink_anchor", 0)),
        "osm_food_poi_semantics": "osm_mapped_food_context_proxy_not_merged_with_yandex_competitors",
        "osm_poi_yandex_duplicate_policy_status": "unresolved",
    }


def is_crossing_row(row: pd.Series) -> bool:
    for column in ("crossing_raw", "footway_raw", "highway_raw", "raw_category_value", "raw_category_key"):
        if column in row.index:
            text = normalize_str(row[column])
            if text and "crossing" in text.lower():
                return True
    return False


def pedestrian_metrics(pedestrian_metric: Any, pedestrian_index: Any, buffer: Any) -> dict[str, Any]:
    geom_types = pedestrian_metric.geometry.geom_type
    line_features = pedestrian_metric[geom_types.isin(["LineString", "MultiLineString"])]
    line_count, line_length = (
        line_metrics_in_geometry(line_features, line_features.sindex, buffer) if len(line_features) else (0, 0.0)
    )
    subset, _ = feature_count_in_geometry(pedestrian_metric, pedestrian_index, buffer)
    crossing_count = int(subset.apply(is_crossing_row, axis=1).sum()) if len(subset) else 0
    return {
        "osm_pedestrian_line_count_500m": line_count,
        "osm_pedestrian_line_length_m_500m": line_length,
        "osm_pedestrian_crossing_proxy_count_500m": crossing_count,
        "osm_pedestrian_proxy_semantics": "mapped_infrastructure_proxy_not_network_walkability_score",
    }


def parking_unknown_category(value: Any) -> bool:
    return normalize_str(value) is None


def parking_metrics(parking_metric: Any, parking_index: Any, buffer: Any) -> dict[str, Any]:
    subset, count = feature_count_in_geometry(parking_metric, parking_index, buffer)
    geom_types = parking_metric.geometry.geom_type
    polygon_parking = parking_metric[geom_types.isin(["Polygon", "MultiPolygon"])]
    _, area = polygon_metrics_in_geometry(polygon_parking, polygon_parking.sindex, buffer) if len(polygon_parking) else (0, 0.0)
    unknown_helper_count = int(subset["raw_category_value"].map(parking_unknown_category).sum()) if len(subset) else 0
    return {
        "osm_parking_count_500m": count,
        "osm_parking_polygon_area_m2_500m": area,
        "osm_parking_unknown_category_helper_count_500m": unknown_helper_count,
        "osm_parking_public_free_capacity_claim_status": "blocked",
    }


def intersection_metrics(intersections_metric: Any, intersections_index: Any, buffer: Any) -> dict[str, Any]:
    return {
        "osm_intersection_vertex_cluster_proxy_count_500m": count_point_features_in_geometry(
            intersections_metric, intersections_index, buffer
        ),
        "osm_intersection_semantics": "derived_vertex_cluster_proxy_not_routing_topology",
    }


def get_stat(stats_by_stir: dict[str, dict[str, Any]], stir: str, field: str) -> Any:
    row = stats_by_stir.get(str(stir), {})
    return row.get(field)


def numeric_or_none(value: Any) -> float | None:
    if not is_present(value):
        return None
    converted = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
    if pd.isna(converted):
        return None
    return float(converted)


def mahalla_overlaps(mahallas_metric: Any, mahalla_index: Any, geometry: Any, denominator_area: float) -> list[dict[str, Any]]:
    subset = query_intersections(mahallas_metric, mahalla_index, geometry)
    overlaps: list[dict[str, Any]] = []
    if len(subset) == 0 or denominator_area <= 0:
        return overlaps
    for _, row in subset.iterrows():
        overlap_area = float(row.geometry.intersection(geometry).area)
        if overlap_area <= 0:
            continue
        mahalla_area = float(row.geometry.area) if row.geometry.area else None
        overlaps.append(
            {
                "stir": str(row["stir"]),
                "mahalla_id": str(row.get("mahalla_id", "")),
                "mahalla_name": normalize_str(row.get("mahalla_name_source"))
                or normalize_str(row.get("mahalla_name_normalized")),
                "overlap_area_m2": overlap_area,
                "overlap_ratio_of_geometry": overlap_area / denominator_area,
                "overlap_ratio_of_mahalla": overlap_area / mahalla_area if mahalla_area else None,
                "mahalla_area_m2": mahalla_area,
            }
        )
    overlaps.sort(key=lambda item: item["overlap_area_m2"], reverse=True)
    return overlaps


def social_estimates(
    overlaps: list[dict[str, Any]], stats_by_stir: dict[str, dict[str, Any]], catchment_area_m2: float
) -> tuple[dict[str, Any], dict[str, float | None]]:
    values: dict[str, Any] = {}
    coverage_by_field: dict[str, float | None] = {}
    for field in COUNT_SOCIAL_FIELDS:
        total = 0.0
        covered_area = 0.0
        has_value = False
        for overlap in overlaps:
            stat = numeric_or_none(get_stat(stats_by_stir, overlap["stir"], field))
            mahalla_area = overlap.get("mahalla_area_m2")
            if stat is None or not mahalla_area:
                continue
            has_value = True
            total += stat * (overlap["overlap_area_m2"] / mahalla_area)
            covered_area += overlap["overlap_area_m2"]
        values[f"social_{field}_area_weighted_proxy_estimate"] = total if has_value else None
        coverage_by_field[field] = covered_area / catchment_area_m2 if has_value and catchment_area_m2 else None

    for field in RATE_SOCIAL_FIELDS:
        weighted_sum = 0.0
        weight_area = 0.0
        for overlap in overlaps:
            stat = numeric_or_none(get_stat(stats_by_stir, overlap["stir"], field))
            if stat is None:
                continue
            weighted_sum += stat * overlap["overlap_area_m2"]
            weight_area += overlap["overlap_area_m2"]
        values[f"social_{field}_area_weighted_proxy_estimate"] = weighted_sum / weight_area if weight_area else None
        coverage_by_field[field] = weight_area / catchment_area_m2 if weight_area and catchment_area_m2 else None
    return values, coverage_by_field


def source_row_counts(**layers: Any) -> dict[str, int]:
    return {name: int(len(layer)) for name, layer in layers.items()}


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(json_ready(payload), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def write_geoparquet(path: Path, gdf: Any) -> None:
    _, pq, _ = require_dependencies()
    try:
        gdf.to_parquet(path, index=False, schema_version="1.0.0")
    except TypeError:
        gdf.to_parquet(path, index=False)
    metadata = pq.read_metadata(path).metadata or {}
    if b"geo" not in metadata:
        raise FeatureLayerError(f"{path.name} missing GeoParquet geo metadata.")


def build_manifest(
    args: argparse.Namespace,
    wrapper_run_id: str,
    generated_at: str,
    record_counts: dict[str, Any],
    field_groups: dict[str, list[str]],
    exception_counts: dict[str, int],
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_kind": "normalized_feature_layer_dry_run",
        "wrapper_run_id": wrapper_run_id,
        "generated_at": generated_at,
        "output_artifacts": {
            "feature_layer": OUTPUT_FILENAME,
            "manifest": "manifest.json",
            "validation": "validation.json",
        },
        "input_artifacts": {
            "h3_candidates": sanitize_artifact_ref(args.h3_candidates_geoparquet),
            "yandex_businesses": sanitize_artifact_ref(args.yandex_businesses_parquet),
            "osm_roads": sanitize_artifact_ref(args.osm_roads_geoparquet),
            "osm_buildings": sanitize_artifact_ref(args.osm_buildings_geoparquet),
            "osm_pois": sanitize_artifact_ref(args.osm_pois_geoparquet),
            "osm_pedestrian": sanitize_artifact_ref(args.osm_pedestrian_geoparquet),
            "osm_parking": sanitize_artifact_ref(args.osm_parking_geoparquet),
            "osm_intersections": sanitize_artifact_ref(args.osm_intersections_geoparquet),
            "raw_mahallas": sanitize_artifact_ref(args.raw_mahallas_geoparquet),
            "raw_social_stats": sanitize_artifact_ref(args.raw_social_stats_parquet),
        },
        "record_counts": record_counts,
        "field_groups": field_groups,
        "exception_counts": exception_counts,
        "measurement": {
            "stored_geometry_crs": WGS84_CRS,
            "projected_measurement_crs": METRIC_CRS,
            "catchment_radius_m": args.catchment_radius_m,
            "catchment_method": "anchor_point_projected_buffer",
        },
        "status": {
            "feature_layer_status": "dry_run_not_scoring",
            "scorecard_ready": False,
            "ranking_created": False,
            "user_facing_claims_created": False,
        },
        "caveats": {
            "yandex": "capped_search_output_density_prototype_not_exhaustive_competitor_density",
            "osm": "proxy_signals_only_not_final_scoring_or_user_facing_claims",
            "official_geo_social": "mahalla_level_area_weighted_context_proxy_not_microzone_fact",
            "source_use": "unresolved_for_production",
            "osm_poi_yandex_duplicate_policy": "unresolved",
        },
        "contract_refs": [
            "docs/ai/decisions/ADR-0004-shared-local-processing-format-and-runtime.md",
            "docs/ai/data/yunusobod-h3-candidate-layer-qa.md",
            "docs/ai/data/yandex-business-polygon-filter-qa.md",
            "docs/ai/data/osm-missing-layers-wrapped-handoff-data-qa-report.md",
            "docs/ai/data/official-geo-social-wrapped-handoff-data-qa-report.md",
        ],
    }


def build_validation(
    manifest: dict[str, Any],
    output_gdf: Any,
    expected_candidate_rows: int,
    issues: IssueLog,
) -> dict[str, Any]:
    scoring_columns_present = sorted(FORBIDDEN_SCORING_COLUMNS & set(output_gdf.columns))
    if scoring_columns_present:
        issues.add("blocker", "scoring_columns_present", "Dry-run output must not contain score/rank fields.", scoring_columns_present)

    path_hits = absolute_path_hits(manifest, "manifest") + dataframe_path_hits(output_gdf, "feature_layer")
    if path_hits:
        issues.add("blocker", "absolute_path_leak", "Real local paths are present in manifest or output rows.", path_hits[:10])

    if int(len(output_gdf)) != int(expected_candidate_rows):
        issues.add(
            "blocker",
            "output_row_count_mismatch",
            "Feature-layer row count must equal H3 candidate row count.",
            [f"output={len(output_gdf)}", f"candidates={expected_candidate_rows}"],
        )

    if not output_gdf["feature_layer_status"].eq("dry_run_not_scoring").all():
        issues.add("blocker", "feature_layer_status_invalid", "All rows must be marked dry_run_not_scoring.")
    if output_gdf["scorecard_ready"].astype(bool).any():
        issues.add("blocker", "scorecard_ready_true", "Dry-run rows must not be scorecard-ready.")

    issue_counts = issues.counts()
    validation = {
        "schema_version": SCHEMA_VERSION,
        "ok": issue_counts["blockers"] == 0,
        "issue_counts": issue_counts,
        "issues": issues.issues,
        "gates": {
            "output_row_count_equals_candidates": len(output_gdf) == expected_candidate_rows,
            "stored_geometry_crs_epsg_4326": output_gdf.crs is not None and output_gdf.crs.to_epsg() == 4326,
            "projected_measurement_crs_epsg_32642": manifest["measurement"]["projected_measurement_crs"] == METRIC_CRS,
            "feature_layer_status_dry_run_not_scoring": output_gdf["feature_layer_status"].eq("dry_run_not_scoring").all(),
            "scorecard_ready_false": not output_gdf["scorecard_ready"].astype(bool).any(),
            "scoring_columns_absent": not scoring_columns_present,
            "path_hygiene_manifest_and_rows": not path_hits,
            "yandex_fields_marked_capped": output_gdf["yandex_fields_are_capped_prototype_non_exhaustive"].astype(bool).all(),
            "osm_fields_marked_proxy": output_gdf["osm_fields_are_proxy_only"].astype(bool).all(),
            "source_use_unresolved_visible": output_gdf["source_use_unresolved"].astype(bool).all(),
            "duplicate_policy_unresolved_visible": output_gdf["osm_poi_yandex_duplicate_policy_unresolved"].astype(bool).all(),
            "social_area_weighting_proxy_visible": output_gdf["social_area_weighted_proxy_estimate"].astype(bool).all(),
            "social_nulls_preserved_visible": output_gdf["social_nulls_preserved"].astype(bool).all(),
        },
    }
    validation_hits = absolute_path_hits(validation, "validation")
    if validation_hits:
        issues.add("blocker", "absolute_path_leak_in_validation", "Real local paths are present in validation.", validation_hits[:10])
        validation["issue_counts"] = issues.counts()
        validation["issues"] = issues.issues
        validation["ok"] = False
        validation["gates"]["path_hygiene_manifest_and_rows"] = False
    return validation


def add_expected_warnings(issues: IssueLog, exception_counts: dict[str, int], output_gdf: Any) -> None:
    issues.add("warning", "dry_run_not_scoring", "This artifact is a normalized dry run only; scoring and ranking are intentionally absent.")
    issues.add("warning", "source_use_unresolved", "Production source-use status remains unresolved and must stay visible.")
    issues.add("warning", "osm_poi_yandex_duplicate_policy_unresolved", "OSM food POIs are not merged with Yandex businesses.")
    if exception_counts["road_polygon_rows_total"]:
        issues.add(
            "warning",
            "osm_road_polygon_rows_skipped",
            "Road polygon rows are skipped for road-length metrics.",
            [str(exception_counts["road_polygon_rows_total"])],
        )
    if exception_counts["building_non_polygon_rows_total"]:
        issues.add(
            "warning",
            "osm_building_non_polygon_rows_skipped",
            "Non-polygon building rows are skipped for footprint metrics.",
            [str(exception_counts["building_non_polygon_rows_total"])],
        )
    if exception_counts["parking_unknown_category_rows_total"]:
        issues.add(
            "warning",
            "osm_parking_unknown_category_helpers",
            "Parking null/nan category helper values remain unknown.",
            [str(exception_counts["parking_unknown_category_rows_total"])],
        )
    edge_count = int(output_gdf["edge_candidate"].astype(bool).sum()) if "edge_candidate" in output_gdf else 0
    if edge_count:
        issues.add("warning", "edge_candidates_present", "Boundary edge candidates require later confidence handling.", [str(edge_count)])


def build_feature_layer(args: argparse.Namespace) -> dict[str, Any]:
    if args.catchment_radius_m <= 0:
        raise FeatureLayerError("--catchment-radius-m must be positive.")

    gpd, pq, _ = require_dependencies()
    generated_at = utc_now_iso()
    wrapper_run_id = args.wrapper_run_id or f"yunusobod-feature-dry-run-{generated_at.replace(':', '').replace('+', 'Z')}"
    output_dir = output_dir_is_safe(Path(args.output_dir))

    candidates = read_geoparquet(Path(args.h3_candidates_geoparquet), "h3 candidates", REQUIRED_CANDIDATE_COLUMNS)
    yandex = read_parquet(Path(args.yandex_businesses_parquet), "Yandex businesses", REQUIRED_YANDEX_COLUMNS)
    roads = read_geoparquet(
        Path(args.osm_roads_geoparquet),
        "OSM roads",
        REQUIRED_OSM_SOURCE_COLUMNS | REQUIRED_ROAD_COLUMNS,
    )
    buildings = read_geoparquet(Path(args.osm_buildings_geoparquet), "OSM buildings", REQUIRED_OSM_SOURCE_COLUMNS)
    pois = read_geoparquet(Path(args.osm_pois_geoparquet), "OSM POIs", REQUIRED_OSM_SOURCE_COLUMNS | REQUIRED_POI_COLUMNS)
    pedestrian = read_geoparquet(
        Path(args.osm_pedestrian_geoparquet),
        "OSM pedestrian infrastructure",
        REQUIRED_OSM_SOURCE_COLUMNS | REQUIRED_PEDESTRIAN_COLUMNS,
    )
    parking = read_geoparquet(
        Path(args.osm_parking_geoparquet),
        "OSM parking",
        REQUIRED_OSM_SOURCE_COLUMNS | REQUIRED_PARKING_COLUMNS,
    )
    intersections = read_geoparquet(
        Path(args.osm_intersections_geoparquet),
        "OSM road intersections",
        REQUIRED_INTERSECTION_COLUMNS,
    )
    mahallas = read_geoparquet(Path(args.raw_mahallas_geoparquet), "raw mahallas", REQUIRED_MAHALLA_COLUMNS)
    stats = read_parquet(Path(args.raw_social_stats_parquet), "raw social stats", REQUIRED_STATS_COLUMNS)

    if not yandex_is_capped(yandex):
        raise FeatureLayerError("Yandex businesses input must be explicitly marked is_capped_export=true.")

    candidates = candidates.copy()
    candidates["anchor_lon"] = pd.to_numeric(candidates["anchor_lon"], errors="coerce")
    candidates["anchor_lat"] = pd.to_numeric(candidates["anchor_lat"], errors="coerce")
    if candidates["anchor_lon"].isna().any() or candidates["anchor_lat"].isna().any():
        raise FeatureLayerError("H3 candidates have missing/non-numeric anchor coordinates.")

    candidates_metric = to_metric(candidates)
    roads_metric = to_metric(roads)
    buildings_metric = to_metric(buildings)
    pois_metric = to_metric(pois)
    pedestrian_metric = to_metric(pedestrian)
    parking_metric = to_metric(parking)
    intersections_metric = to_metric(intersections)
    mahallas_metric = to_metric(mahallas)

    assigned_yandex, yandex_summary = assign_yandex_points_to_candidates(yandex, candidates_metric)
    yandex_zone_counts = count_by_zone(assigned_yandex["assigned_zone_id"]) if len(assigned_yandex) else {}
    yandex_index = assigned_yandex.sindex if len(assigned_yandex) else None

    roads_index = roads_metric.sindex
    pois_index = pois_metric.sindex
    pedestrian_index = pedestrian_metric.sindex
    parking_index = parking_metric.sindex
    intersections_index = intersections_metric.sindex
    mahalla_index = mahallas_metric.sindex

    stats_by_stir = {str(row["stir"]): row.to_dict() for _, row in stats.iterrows()}
    road_polygon_total = int(roads_metric.geometry.geom_type.isin(["Polygon", "MultiPolygon"]).sum())
    building_non_polygon_total = int((~buildings_metric.geometry.geom_type.isin(["Polygon", "MultiPolygon"])).sum())
    parking_unknown_total = int(parking["raw_category_value"].map(parking_unknown_category).sum())

    output_rows: list[dict[str, Any]] = []
    output_geometries: list[Any] = []

    for candidate_index, candidate in candidates.iterrows():
        candidate_metric = candidates_metric.loc[candidate_index]
        anchor_point_wgs = Point(float(candidate["anchor_lon"]), float(candidate["anchor_lat"]))
        anchor_point_metric = gpd.GeoSeries([anchor_point_wgs], crs=WGS84_CRS).to_crs(METRIC_CRS).iloc[0]
        catchment = anchor_point_metric.buffer(float(args.catchment_radius_m))
        catchment_area_m2 = float(catchment.area)

        candidate_area_m2 = float(candidate_metric.geometry.area) if candidate_metric.geometry.area else None
        candidate_overlaps = mahalla_overlaps(
            mahallas_metric,
            mahalla_index,
            candidate_metric.geometry,
            candidate_area_m2 or 0.0,
        )
        primary_mahalla = candidate_overlaps[0] if candidate_overlaps else None

        catchment_overlaps = mahalla_overlaps(mahallas_metric, mahalla_index, catchment, catchment_area_m2)
        total_social_area = float(sum(overlap["overlap_area_m2"] for overlap in catchment_overlaps))
        social_coverage_ratio = total_social_area / catchment_area_m2 if catchment_area_m2 else None
        social_values, social_field_coverage = social_estimates(catchment_overlaps, stats_by_stir, catchment_area_m2)

        road_values = road_metrics(roads_metric, roads_index, catchment)
        building_values = building_metrics(buildings_metric, catchment)
        poi_values = poi_metrics(pois_metric, pois_index, catchment)
        pedestrian_values = pedestrian_metrics(pedestrian_metric, pedestrian_index, catchment)
        parking_values = parking_metrics(parking_metric, parking_index, catchment)
        intersection_values = intersection_metrics(intersections_metric, intersections_index, catchment)

        zone_id = str(candidate["zone_id"])
        h3_existing_count = int(candidate["capped_business_count"]) if "capped_business_count" in candidates.columns and is_present(candidate["capped_business_count"]) else None
        h3_existing_density = (
            float(candidate["prototype_capped_business_density_per_km2"])
            if "prototype_capped_business_density_per_km2" in candidates.columns
            and is_present(candidate["prototype_capped_business_density_per_km2"])
            else None
        )

        row: dict[str, Any] = {
            "zone_id": zone_id,
            "h3_index": str(candidate["h3_index"]),
            "h3_resolution": int(candidate["h3_resolution"]) if "h3_resolution" in candidates.columns and is_present(candidate["h3_resolution"]) else None,
            "district_code": str(candidate["district_code"]) if "district_code" in candidates.columns and is_present(candidate["district_code"]) else None,
            "anchor_lon": float(candidate["anchor_lon"]),
            "anchor_lat": float(candidate["anchor_lat"]),
            "candidate_clipped_area_m2": float(candidate["area_m2_projected"]) if is_present(candidate["area_m2_projected"]) else candidate_area_m2,
            "candidate_clipped_area_ratio": float(candidate["clipped_area_ratio"]) if is_present(candidate["clipped_area_ratio"]) else None,
            "boundary_edge_flag": parse_bool(candidate["boundary_edge_flag"]),
            "boundary_disagreement_flag": parse_bool(candidate["boundary_disagreement_flag"]),
            "boundary_disagreement_area_ratio": float(candidate["boundary_disagreement_area_ratio"])
            if "boundary_disagreement_area_ratio" in candidates.columns and is_present(candidate["boundary_disagreement_area_ratio"])
            else None,
            "anchor_inside_boundary_flag": parse_bool(candidate["anchor_inside_boundary_flag"])
            if "anchor_inside_boundary_flag" in candidates.columns
            else None,
            "candidate_inclusion_rule": normalize_str(candidate.get("candidate_inclusion_rule")),
            "edge_candidate": parse_bool(candidate["boundary_edge_flag"]),
            "catchment_radius_m": float(args.catchment_radius_m),
            "catchment_area_m2": catchment_area_m2,
            "catchment_projected_crs": METRIC_CRS,
            "yandex_candidate_cell_capped_business_count_existing": h3_existing_count,
            "yandex_candidate_cell_capped_business_density_per_km2_existing": h3_existing_density,
            "yandex_candidate_cell_capped_business_count_recomputed": int(yandex_zone_counts.get(zone_id, 0)),
            "yandex_capped_business_count_500m": yandex_catchment_count(assigned_yandex, yandex_index, catchment),
            "yandex_fields_are_capped_prototype_non_exhaustive": True,
            "yandex_signal_semantics": "capped_search_output_density_prototype_not_exhaustive_competitor_density",
            "yandex_candidate_filter_semantics": "only_candidate_covered_points_used_bbox_leakage_excluded",
            "osm_fields_are_proxy_only": True,
            "osm_source_use_status": "unresolved_for_production",
            "osm_proxy_semantics": "mapped_osm_proxy_not_final_scoring_or_user_facing_claim",
            "official_geo_social_semantics": "mahalla_level_area_weighted_context_proxy",
            "candidate_primary_mahalla_stir": primary_mahalla["stir"] if primary_mahalla else None,
            "candidate_primary_mahalla_id": primary_mahalla["mahalla_id"] if primary_mahalla else None,
            "candidate_primary_mahalla_name": primary_mahalla["mahalla_name"] if primary_mahalla else None,
            "candidate_primary_mahalla_overlap_ratio": primary_mahalla["overlap_ratio_of_geometry"] if primary_mahalla else None,
            "candidate_mahalla_overlap_summary_json": json_dumps(candidate_overlaps[:8]),
            "catchment_to_mahalla_overlap_summary_json": json_dumps(catchment_overlaps[:8]),
            "social_context_coverage_ratio": social_coverage_ratio,
            "low_social_coverage_flag": social_coverage_ratio is None or social_coverage_ratio < LOW_SOCIAL_COVERAGE_THRESHOLD,
            "social_area_weighted_proxy_estimate": True,
            "social_area_weighted_field_coverage_json": json_dumps(social_field_coverage),
            "social_nulls_preserved": True,
            "ai_insights_required_or_read": False,
            "feature_layer_status": "dry_run_not_scoring",
            "scorecard_ready": False,
            "source_use_unresolved": True,
            "osm_poi_yandex_duplicate_policy_unresolved": True,
            "user_facing_claims_blocked": True,
        }
        row.update(road_values)
        row.update(building_values)
        row.update(poi_values)
        row.update(pedestrian_values)
        row.update(parking_values)
        row.update(intersection_values)
        row.update(social_values)

        output_rows.append(row)
        output_geometries.append(candidate.geometry)

    output_gdf = gpd.GeoDataFrame(output_rows, geometry=output_geometries, crs=WGS84_CRS)

    exception_counts = {
        "road_polygon_rows_total": road_polygon_total,
        "building_non_polygon_rows_total": building_non_polygon_total,
        "parking_unknown_category_rows_total": parking_unknown_total,
    }
    record_counts = {
        "candidate_rows": int(len(candidates)),
        "output_rows": int(len(output_gdf)),
        **yandex_summary,
        **source_row_counts(
            osm_roads=roads,
            osm_buildings=buildings,
            osm_pois=pois,
            osm_pedestrian=pedestrian,
            osm_parking=parking,
            osm_intersections=intersections,
            raw_mahallas=mahallas,
            raw_social_stats=stats,
        ),
    }
    field_groups = {
        "candidate_basics": [
            "zone_id",
            "h3_index",
            "anchor_lon",
            "anchor_lat",
            "candidate_clipped_area_m2",
            "candidate_clipped_area_ratio",
            "boundary_edge_flag",
            "boundary_disagreement_flag",
        ],
        "yandex_capped_business_signals": [
            "yandex_candidate_cell_capped_business_count_existing",
            "yandex_candidate_cell_capped_business_count_recomputed",
            "yandex_capped_business_count_500m",
        ],
        "osm_proxy_signals": [
            "osm_road_line_length_m_500m",
            "osm_building_footprint_area_m2_500m",
            "osm_poi_anchor_bucket_counts_json",
            "osm_pedestrian_line_length_m_500m",
            "osm_parking_count_500m",
            "osm_intersection_vertex_cluster_proxy_count_500m",
        ],
        "official_geo_social_context": [
            "candidate_primary_mahalla_stir",
            "catchment_to_mahalla_overlap_summary_json",
            *[f"social_{field}_area_weighted_proxy_estimate" for field in COUNT_SOCIAL_FIELDS + RATE_SOCIAL_FIELDS],
            "social_context_coverage_ratio",
        ],
        "confidence_and_caveats": [
            "feature_layer_status",
            "scorecard_ready",
            "source_use_unresolved",
            "osm_poi_yandex_duplicate_policy_unresolved",
            "low_social_coverage_flag",
        ],
    }

    issues = IssueLog()
    add_expected_warnings(issues, exception_counts, output_gdf)
    manifest = build_manifest(args, wrapper_run_id, generated_at, record_counts, field_groups, exception_counts)
    validation = build_validation(manifest, output_gdf, len(candidates), issues)

    if not validation["ok"]:
        write_json(output_dir / "validation.json", validation)
        raise FeatureLayerError("Feature-layer dry run validation failed; see validation.json.")

    feature_path = output_dir / OUTPUT_FILENAME
    write_geoparquet(feature_path, output_gdf)
    if b"geo" not in (pq.read_metadata(feature_path).metadata or {}):
        raise FeatureLayerError("Feature layer output is missing GeoParquet metadata.")
    validation["artifact_readback"] = {
        "feature_layer_row_count": int(len(gpd.read_parquet(feature_path))),
        "feature_layer_geo_metadata_present": True,
    }
    write_json(output_dir / "manifest.json", manifest)
    write_json(output_dir / "validation.json", validation)

    return {
        "ok": True,
        "output_dir": str(output_dir),
        "output_artifacts": manifest["output_artifacts"],
        "record_counts": record_counts,
        "issue_counts": validation["issue_counts"],
        "warnings": [issue for issue in validation["issues"] if issue["severity"] == "warning"],
    }


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        result = build_feature_layer(args)
    except FeatureLayerError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.print_json:
        print(json.dumps(json_ready(result), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
