#!/usr/bin/env python3
"""Wrap official CERR geo/social files into ADR-0004 raw handoff artifacts."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from datetime import date, datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
from shapely.geometry import GeometryCollection, MultiPolygon, Polygon, mapping, shape
from shapely.ops import unary_union
from shapely.validation import make_valid


SOURCE_FAMILY = "official_geo_social"
SOURCE_SYSTEM = "CERR archive"
SCHEMA_VERSION = "official_geo_social_handoff.v0.1"
AI_QUARANTINE_SCHEMA_VERSION = "official_geo_social_ai_insights_quarantine.v0.1"
DISTRICT_CONTEXT_SCHEMA_VERSION = "official_geo_social_district_context.v0.1"
DEFAULT_DISTRICT_CODE = "1726266"
DEFAULT_REGION_CODE = "1726"
DEFAULT_EXPECTED_MAHALLA_COUNT = 64
SOURCE_SIGNATURE = "cerr_runs/1726_toshkent-shahri/"
MAHALLA_GEO_SOURCE_REF = "cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/geo.geojson"
MAHALLA_STATS_SOURCE_REF = "cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/mahallas.json"
DISTRICT_BOUNDARY_SOURCE_REF = "geo/toshkent shahri/yunusobod-tumani.geojson"
SOURCE_CRS = "EPSG:4326"
SOURCE_CRS_ASSUMPTION = "WGS84 lon/lat (EPSG:4326 assumed for GeoJSON without declared CRS)"
PROJECTED_CRS = "EPSG:32642"
CONTRACT_REF = "docs/ai/data/official-geo-social-preprocessing-contract.md"
ADR_REF = "docs/ai/decisions/ADR-0004-shared-local-processing-format-and-runtime.md"

KPI_VALUE_COLUMNS = {
    "population": "population",
    "active_businesses": "active_businesses",
    "poor_families": "poor_families",
    "unemployed": "unemployed",
    "problem_loans": "problem_loans",
    "rating_score": "rating_score_kpi",
}

APPEAL_FIELDS = ("crime", "divorce", "aid", "employment", "gas", "registry")
INFRA_FIELDS = (
    "road_km",
    "road_dirt_km",
    "road_asphalt_km",
    "no_water",
    "power_cuts",
    "power_hrs",
    "medical_km",
    "school",
    "sport",
    "kindergarten",
    "tomorqa_ha",
)
NULL_COUNT_FIELDS = (
    "population",
    "active_businesses",
    "poor_families",
    "unemployed",
    "problem_loans",
    "rating_score_kpi",
    "appeals_crime",
    "appeals_divorce",
    "appeals_aid",
    "appeals_employment",
    "appeals_gas",
    "appeals_registry",
    "road_km",
    "road_dirt_km",
    "road_asphalt_km",
    "no_water",
    "power_cuts",
    "power_hrs",
    "medical_km",
    "school",
    "sport",
    "kindergarten",
    "tomorqa_ha",
)

ABSOLUTE_PATH_RE = re.compile(
    r"(^[A-Za-z]:[\\/])|(^\\\\)|(^/(?:Users|home|mnt|var|tmp|opt)/)",
    re.IGNORECASE,
)


class HandoffError(RuntimeError):
    """Raised when official geo/social handoff cannot complete safely."""


class IssueLog:
    def __init__(self) -> None:
        self.issues: list[dict[str, Any]] = []

    def add(self, severity: str, code: str, message: str, examples: list[str] | None = None) -> None:
        self.issues.append(
            {
                "severity": severity,
                "code": code,
                "message": message,
                "examples": examples[:10] if examples else [],
            }
        )

    def has_blockers(self) -> bool:
        return any(issue["severity"] == "blocker" for issue in self.issues)

    def counts(self) -> dict[str, int]:
        counts = Counter(issue["severity"] for issue in self.issues)
        return {
            "blockers": counts.get("blocker", 0),
            "warnings": counts.get("warning", 0),
            "info": counts.get("info", 0),
        }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create Phase 0 ADR-0004 raw handoff artifacts from official CERR geo/social inputs."
    )
    parser.add_argument("--summary-json", "--summary", dest="summary_json", required=True, type=Path)
    parser.add_argument("--district-json", "--district", dest="district_json", required=True, type=Path)
    parser.add_argument("--mahalla-geojson", "--mahalla-geo", dest="mahalla_geojson", required=True, type=Path)
    parser.add_argument("--mahalla-stats-json", "--mahalla-stats", dest="mahalla_stats_json", required=True, type=Path)
    parser.add_argument("--district-boundary-geojson", "--district-boundary", dest="district_boundary_geojson", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--wrapper-run-id")
    parser.add_argument("--expected-mahalla-count", type=int, default=DEFAULT_EXPECTED_MAHALLA_COUNT)
    parser.add_argument("--district-code", default=DEFAULT_DISTRICT_CODE)
    parser.add_argument("--region-code", default=DEFAULT_REGION_CODE)
    parser.add_argument("--source-use-status", default="unresolved_for_production")
    parser.add_argument("--print-json", action="store_true")
    return parser.parse_args(argv)


def load_json(path: Path, label: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HandoffError(f"{label} input not found: {sanitize_artifact_ref(path)}") from exc
    except json.JSONDecodeError as exc:
        raise HandoffError(f"{label} input is not valid JSON: {sanitize_artifact_ref(path)}: {exc}") from exc


def file_sha256(path: Path) -> str:
    digest = sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except FileNotFoundError as exc:
        raise HandoffError(f"Input file not found: {sanitize_artifact_ref(path)}") from exc
    return digest.hexdigest()


def looks_like_absolute_path(value: str) -> bool:
    return bool(ABSOLUTE_PATH_RE.search(value.strip()))


def sanitize_artifact_ref(path_or_ref: str | Path | None) -> str | None:
    if path_or_ref is None:
        return None
    value = str(path_or_ref).replace("\\", "/")
    lowered = value.lower()
    marker = "cerr_runs/"
    index = lowered.find(marker)
    if index >= 0:
        return value[index:]
    marker = "geo/geo/"
    index = lowered.find(marker)
    if index >= 0:
        return "geo/" + value[index + len(marker) :].lstrip("/")
    marker = "toshkent shahri/"
    index = lowered.find(marker)
    if index >= 0:
        return "geo/" + value[index:]
    if looks_like_absolute_path(value):
        return f"{SOURCE_FAMILY}/{Path(value).name}"
    return value


def sanitize_value(value: Any) -> Any:
    if isinstance(value, str):
        if looks_like_absolute_path(value) or "cerr_runs/" in value.lower() or "toshkent shahri/" in value.lower():
            return sanitize_artifact_ref(value)
        return value
    if isinstance(value, dict):
        return {str(key): sanitize_value(child) for key, child in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [sanitize_value(child) for child in value]
    return value


def json_ready(value: Any) -> Any:
    value = sanitize_value(value)
    if value is None or value is pd.NA:
        return None
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    if isinstance(value, (pd.Timestamp, datetime, date)):
        if pd.isna(value):
            return None
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): json_ready(child) for key, child in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_ready(child) for child in value]
    try:
        if not isinstance(value, (str, bytes)) and pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "item"):
        try:
            return json_ready(value.item())
        except (TypeError, ValueError):
            pass
    return value


def canonical_json(value: Any) -> str:
    return json.dumps(json_ready(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def raw_hash(source_row: Any) -> str:
    return sha256(canonical_json(source_row).encode("utf-8")).hexdigest()


def iter_strings(value: Any, path: str = "$") -> Iterable[tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, child in value.items():
            yield from iter_strings(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from iter_strings(child, f"{path}[{index}]")


def absolute_path_hits(value: Any, label: str) -> list[str]:
    return [path for path, text in iter_strings(value, label) if looks_like_absolute_path(text)]


def dataframe_path_hits(dataframe: pd.DataFrame, label: str) -> list[str]:
    hits: list[str] = []
    for column in dataframe.columns:
        if str(dataframe[column].dtype) not in {"object", "string"}:
            continue
        for index, value in dataframe[column].items():
            if isinstance(value, str) and looks_like_absolute_path(value):
                hits.append(f"{label}[{index}].{column}")
                if len(hits) >= 20:
                    return hits
    return hits


def is_present(value: Any) -> bool:
    if value is None or value is pd.NA:
        return False
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return False
    if isinstance(value, str):
        return bool(value.strip())
    try:
        result = pd.isna(value)
        if isinstance(result, bool):
            return not result
    except (TypeError, ValueError):
        pass
    return True


def as_string_id(value: Any) -> str | None:
    if not is_present(value):
        return None
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def nested_get(payload: Any, dotted_path: str) -> Any:
    current = payload
    for part in dotted_path.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


def source_snapshot_id(summary_payload: dict[str, Any], region_code: str) -> tuple[str, Any]:
    generated_at = summary_payload.get("generated_at")
    snapshot_part = generated_at or "unknown_generation_time"
    return f"cerr:{region_code}:tashkent:{snapshot_part}", generated_at


def code_matches(value: Any, expected: str) -> bool:
    return as_string_id(value) == expected


def is_polygonal(geometry: Any) -> bool:
    return isinstance(geometry, (Polygon, MultiPolygon))


def polygonal_parts(geometry: Any) -> list[Polygon]:
    if geometry.is_empty:
        return []
    if isinstance(geometry, Polygon):
        return [geometry]
    if isinstance(geometry, MultiPolygon):
        return list(geometry.geoms)
    if isinstance(geometry, GeometryCollection):
        parts: list[Polygon] = []
        for child in geometry.geoms:
            parts.extend(polygonal_parts(child))
        return parts
    return []


def geojson_geometries(payload: Any) -> Iterable[Any]:
    if not isinstance(payload, dict):
        return
    payload_type = payload.get("type")
    if payload_type == "FeatureCollection":
        for feature in payload.get("features", []):
            if isinstance(feature, dict) and isinstance(feature.get("geometry"), dict):
                yield feature["geometry"]
    elif payload_type == "Feature" and isinstance(payload.get("geometry"), dict):
        yield payload["geometry"]
    elif payload_type in {
        "GeometryCollection",
        "Polygon",
        "MultiPolygon",
        "Point",
        "MultiPoint",
        "LineString",
        "MultiLineString",
    }:
        yield payload


def close_polygon_rings(geometry_json: Any, qa: dict[str, int]) -> Any:
    if not isinstance(geometry_json, dict):
        return geometry_json
    geom_type = geometry_json.get("type")
    copied = dict(geometry_json)
    if geom_type == "Polygon":
        copied["coordinates"] = [close_ring(ring, qa) for ring in geometry_json.get("coordinates", [])]
    elif geom_type == "MultiPolygon":
        copied["coordinates"] = [
            [close_ring(ring, qa) for ring in polygon] for polygon in geometry_json.get("coordinates", [])
        ]
    elif geom_type == "GeometryCollection":
        copied["geometries"] = [close_polygon_rings(child, qa) for child in geometry_json.get("geometries", [])]
    return copied


def close_ring(ring: Any, qa: dict[str, int]) -> Any:
    if not isinstance(ring, list) or not ring:
        return ring
    if ring[0] != ring[-1]:
        qa["ring_closure_repair_count"] += 1
        return [*ring, ring[0]]
    return ring


def normalize_optional_district_boundary(path: Path) -> tuple[Any | None, dict[str, Any]]:
    payload = load_json(path, "district boundary GeoJSON")
    shape_failures = 0
    make_valid_count = 0
    ring_qa = {"ring_closure_repair_count": 0}
    polygon_parts: list[Polygon] = []
    source_geometries = list(geojson_geometries(payload))

    for geometry_json in source_geometries:
        geometry_json = close_polygon_rings(geometry_json, ring_qa)
        try:
            geometry = shape(geometry_json)
        except Exception:
            shape_failures += 1
            try:
                geometry = shape(close_polygon_rings(geometry_json, ring_qa))
            except Exception:
                continue
        for part in polygonal_parts(geometry):
            candidate = part
            if not candidate.is_valid:
                candidate = make_valid(candidate)
                make_valid_count += 1
            polygon_parts.extend(polygonal_parts(candidate))

    if not polygon_parts:
        return None, {
            "status": "not_normalized",
            "source_geometry_count": len(source_geometries),
            "shape_failure_count": shape_failures,
            "ring_closure_repair_count": ring_qa["ring_closure_repair_count"],
            "make_valid_count": make_valid_count,
        }

    dissolved = unary_union(polygon_parts)
    if not dissolved.is_valid:
        dissolved = make_valid(dissolved)
        make_valid_count += 1
    final_parts = polygonal_parts(dissolved)
    if not final_parts:
        return None, {
            "status": "not_normalized",
            "source_geometry_count": len(source_geometries),
            "shape_failure_count": shape_failures,
            "ring_closure_repair_count": ring_qa["ring_closure_repair_count"],
            "make_valid_count": make_valid_count,
        }
    normalized = unary_union(final_parts)
    return normalized, {
        "status": "normalized_for_optional_comparison_only",
        "source_geometry_count": len(source_geometries),
        "polygon_part_count": len(final_parts),
        "shape_failure_count": shape_failures,
        "ring_closure_repair_count": ring_qa["ring_closure_repair_count"],
        "make_valid_count": make_valid_count,
        "geometry_type": normalized.geom_type,
        "is_valid": bool(normalized.is_valid),
        "bounds": [round(float(value), 6) for value in normalized.bounds],
    }


def projected_metrics(geometry: Any) -> dict[str, float | None]:
    import geopandas as gpd

    series = gpd.GeoSeries([geometry], crs=SOURCE_CRS)
    projected = series.to_crs(PROJECTED_CRS)
    centroid_projected = projected.centroid
    centroid_wgs84 = gpd.GeoSeries(centroid_projected, crs=PROJECTED_CRS).to_crs(SOURCE_CRS).iloc[0]
    minx, miny, maxx, maxy = geometry.bounds
    return {
        "area_m2_projected": float(projected.area.iloc[0]),
        "perimeter_m_projected": float(projected.length.iloc[0]),
        "centroid_lon": float(centroid_wgs84.x),
        "centroid_lat": float(centroid_wgs84.y),
        "bbox_min_lon": float(minx),
        "bbox_min_lat": float(miny),
        "bbox_max_lon": float(maxx),
        "bbox_max_lat": float(maxy),
    }


def projected_area_m2(geometry: Any) -> float:
    import geopandas as gpd

    return float(gpd.GeoSeries([geometry], crs=SOURCE_CRS).to_crs(PROJECTED_CRS).area.iloc[0])


def coordinates_plausible_for_tashkent(bounds: tuple[float, float, float, float]) -> bool:
    minx, miny, maxx, maxy = bounds
    return 68.5 <= minx <= 70.0 and 68.5 <= maxx <= 70.0 and 40.5 <= miny <= 42.0 and 40.5 <= maxy <= 42.0


def build_mahalla_rows(
    geo_payload: Any,
    input_ref: str,
    snapshot_id: str,
    source_generated_at: Any,
    args: argparse.Namespace,
    issues: IssueLog,
) -> tuple[list[dict[str, Any]], list[Any], dict[str, Any]]:
    features = geo_payload.get("features") if isinstance(geo_payload, dict) else None
    if not isinstance(features, list):
        issues.add("blocker", "mahalla_geojson_not_feature_collection", "Mahalla GeoJSON must be a FeatureCollection with features.")
        return [], [], {}

    rows: list[dict[str, Any]] = []
    geometries: list[Any] = []
    geometry_types: Counter[str] = Counter()
    invalid_count = 0
    empty_count = 0
    non_polygonal_count = 0
    implausible_count = 0

    for index, feature in enumerate(features):
        if not isinstance(feature, dict):
            issues.add("blocker", "mahalla_feature_not_object", "Mahalla GeoJSON feature must be an object.", [str(index)])
            continue
        properties = feature.get("properties") if isinstance(feature.get("properties"), dict) else {}
        geometry_json = feature.get("geometry")
        if not isinstance(geometry_json, dict):
            issues.add("blocker", "mahalla_geometry_missing", "Mahalla feature is missing geometry.", [str(index)])
            continue
        try:
            geometry = shape(geometry_json)
        except Exception as exc:
            issues.add("blocker", "mahalla_geometry_parse_failed", "Mahalla geometry could not be parsed without repair.", [str(index), str(exc)])
            continue

        geometry_types[str(geometry.geom_type)] += 1
        stir = as_string_id(properties.get("stir"))
        if not stir:
            issues.add("blocker", "mahalla_missing_stir", "Mahalla geometry feature missing STIR.", [str(index)])
        if geometry.is_empty:
            empty_count += 1
        if not geometry.is_valid:
            invalid_count += 1
        if not is_polygonal(geometry):
            non_polygonal_count += 1
        if not coordinates_plausible_for_tashkent(geometry.bounds):
            implausible_count += 1

        metrics = projected_metrics(geometry) if not geometry.is_empty and is_polygonal(geometry) and geometry.is_valid else {}
        district_oktmo = as_string_id(properties.get("district_oktmo"))
        if district_oktmo and district_oktmo != args.district_code:
            issues.add(
                "blocker",
                "mahalla_district_oktmo_conflict",
                "Mahalla district_oktmo conflicts with expected pilot district.",
                [district_oktmo],
            )

        source_feature = json_ready(feature)
        raw_feature_hash = raw_hash(source_feature)
        rows.append(
            {
                "mahalla_id": f"cerr:{args.district_code}:{stir}" if stir else None,
                "source_family": SOURCE_FAMILY,
                "source_system": SOURCE_SYSTEM,
                "source_signature": input_ref,
                "source_snapshot_id": snapshot_id,
                "source_generated_at": source_generated_at,
                "region_code": args.region_code,
                "district_code": args.district_code,
                "district_oktmo": district_oktmo,
                "stir": stir,
                "mahalla_name_source": properties.get("mahalla_name"),
                "mahalla_name_normalized": normalize_label(properties.get("mahalla_name")),
                "rating_score_source": properties.get("rating_score"),
                "geometry_type": geometry.geom_type,
                "geometry_valid": bool(geometry.is_valid),
                "geometry_empty": bool(geometry.is_empty),
                "geometry_repair_applied": False,
                "geometry_repair_method": None,
                "geometry_raw_wgs84_ref": "geometry",
                "geometry_normalized_wgs84_ref": "geometry",
                "raw_geometry_preserved": True,
                "source_crs_assumption": SOURCE_CRS_ASSUMPTION,
                "stored_geometry_crs": SOURCE_CRS,
                "projected_measurement_crs": PROJECTED_CRS,
                "source_properties_json": canonical_json(properties),
                "raw_artifact_ref": input_ref,
                "raw_record_ref": f"{input_ref}#/features/{index}",
                "raw_record_index": index,
                "raw_feature_hash": raw_feature_hash,
                **metrics,
            }
        )
        geometries.append(geometry)

    if len(rows) != args.expected_mahalla_count:
        issues.add(
            "blocker",
            "mahalla_row_count_not_expected",
            "Mahalla geometry row count must match the Phase 0 expected count.",
            [str(len(rows)), str(args.expected_mahalla_count)],
        )
    if empty_count:
        issues.add("blocker", "mahalla_empty_geometry", "Mahalla geometries must be non-empty; no repair is allowed.", [str(empty_count)])
    if invalid_count:
        issues.add("blocker", "mahalla_invalid_geometry", "Mahalla geometries must be valid; Phase 0 does not silently repair them.", [str(invalid_count)])
    if non_polygonal_count:
        issues.add("blocker", "mahalla_non_polygonal_geometry", "Mahalla geometries must be polygonal.", [str(non_polygonal_count)])
    if implausible_count:
        issues.add("blocker", "mahalla_coordinate_bounds_implausible", "Mahalla coordinates must look like WGS84 lon/lat in Tashkent.", [str(implausible_count)])
    if any(geom_type != "MultiPolygon" for geom_type in geometry_types):
        issues.add(
            "warning",
            "mahalla_geometry_type_not_all_multipolygon",
            "Mahalla geometries are polygonal but not all MultiPolygon.",
            [str(dict(sorted(geometry_types.items())))],
        )

    qa = {
        "row_count": len(rows),
        "geometry_type_counts": dict(sorted(geometry_types.items())),
        "invalid_geometry_count": invalid_count,
        "empty_geometry_count": empty_count,
        "non_polygonal_geometry_count": non_polygonal_count,
        "implausible_coordinate_bounds_count": implausible_count,
        "geometry_repair_applied_count": 0,
        "crs_assumption": SOURCE_CRS_ASSUMPTION,
        "stored_geometry_crs": SOURCE_CRS,
        "projected_measurement_crs": PROJECTED_CRS,
    }
    return rows, geometries, qa


def normalize_label(value: Any) -> str | None:
    if not is_present(value):
        return None
    return " ".join(str(value).strip().split())


def extract_kpis(kpis: Any) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    values = {column: None for column in KPI_VALUE_COLUMNS.values()}
    metadata: dict[str, Any] = {}
    unknown_keys: list[str] = []
    if not isinstance(kpis, list):
        return values, metadata, unknown_keys
    for item in kpis:
        if not isinstance(item, dict):
            continue
        key = item.get("key")
        if not is_present(key):
            continue
        key = str(key)
        if key in KPI_VALUE_COLUMNS:
            values[KPI_VALUE_COLUMNS[key]] = item.get("value")
        else:
            unknown_keys.append(key)
        metadata[key] = {k: json_ready(v) for k, v in item.items() if k != "value"}
    return values, metadata, sorted(set(unknown_keys))


def infra_metadata(infra: dict[str, Any]) -> dict[str, Any]:
    metadata = {}
    for field in INFRA_FIELDS:
        value = infra.get(field)
        metadata[field] = {
            "source_path": f"overview.detail.infra.{field}",
            "source_primitive_type": type(value).__name__ if value is not None else "null",
            "null_semantics": "null means unknown/not provided, not zero",
        }
    return metadata


def ai_payload_from_record(record: dict[str, Any]) -> tuple[Any, Any, str | None, str | None, Any]:
    top = record.get("ai_insights")
    overview = record.get("overview") if isinstance(record.get("overview"), dict) else {}
    overview_ai = overview.get("ai_insights") if isinstance(overview, dict) else None
    status = None
    model = None
    generated_at = None
    if isinstance(top, dict):
        status = top.get("status")
        nested = top.get("ai_insights")
        if isinstance(nested, dict):
            model = nested.get("model")
            generated_at = nested.get("generated_at")
    if model is None and isinstance(overview_ai, dict):
        model = overview_ai.get("model")
    if generated_at is None and isinstance(overview_ai, dict):
        generated_at = overview_ai.get("generated_at")
    if status is None and isinstance(overview, dict):
        status = overview.get("ai_insights_status")
    return top, overview_ai, status, model, generated_at


def build_stats_rows(
    stats_payload: Any,
    input_ref: str,
    snapshot_id: str,
    source_generated_at: Any,
    args: argparse.Namespace,
    issues: IssueLog,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    if not isinstance(stats_payload, dict):
        issues.add("blocker", "stats_payload_not_object", "Mahalla stats payload must be a JSON object.")
        return [], [], {}
    records = stats_payload.get("mahallas")
    if not isinstance(records, list):
        issues.add("blocker", "stats_mahallas_missing", "Mahalla stats payload must contain a mahallas list.")
        return [], [], {}

    declared_count = stats_payload.get("count")
    if declared_count is not None and int_or_none(declared_count) != len(records):
        issues.add("warning", "stats_declared_count_mismatch", "Stats declared count does not match record count.", [str(declared_count), str(len(records))])
    if len(records) != args.expected_mahalla_count:
        issues.add(
            "blocker",
            "stats_row_count_not_expected",
            "Mahalla stats row count must match the Phase 0 expected count.",
            [str(len(records)), str(args.expected_mahalla_count)],
        )
    if not code_matches(stats_payload.get("district_code"), args.district_code):
        issues.add("blocker", "stats_district_code_conflict", "Stats district_code conflicts with expected pilot district.", [str(stats_payload.get("district_code"))])
    if not code_matches(stats_payload.get("region_code"), args.region_code):
        issues.add("blocker", "stats_region_code_conflict", "Stats region_code conflicts with expected pilot region.", [str(stats_payload.get("region_code"))])

    rows: list[dict[str, Any]] = []
    quarantine_records: list[dict[str, Any]] = []
    unknown_kpi_keys: set[str] = set()

    for index, record in enumerate(records):
        if not isinstance(record, dict):
            issues.add("blocker", "stats_record_not_object", "Each mahalla stats record must be an object.", [str(index)])
            continue
        stir = as_string_id(record.get("stir"))
        overview = record.get("overview") if isinstance(record.get("overview"), dict) else {}
        detail = overview.get("detail") if isinstance(overview.get("detail"), dict) else {}
        appeals = overview.get("appeals") if isinstance(overview.get("appeals"), dict) else {}
        infra = detail.get("infra") if isinstance(detail.get("infra"), dict) else {}
        specialization = detail.get("specialization") if isinstance(detail.get("specialization"), dict) else {}
        subsidies = detail.get("subsidies") if isinstance(detail.get("subsidies"), dict) else {}
        kpi_values, kpi_meta, unknown = extract_kpis(overview.get("kpis"))
        unknown_kpi_keys.update(unknown)
        raw_record_hash = raw_hash(record)
        top_ai, overview_ai, ai_status, ai_model, ai_generated_at = ai_payload_from_record(record)
        has_ai_payload = top_ai is not None or overview_ai is not None
        quarantine_ref = f"ai_insights_quarantine.json#/records/{index}" if has_ai_payload else None

        if has_ai_payload:
            quarantine_records.append(
                {
                    "stir": stir,
                    "mahalla_id": f"cerr:{args.district_code}:{stir}" if stir else None,
                    "source_snapshot_id": snapshot_id,
                    "source_generated_at": source_generated_at,
                    "raw_record_hash": raw_record_hash,
                    "ai_insights_status": ai_status,
                    "ai_insights_model": ai_model,
                    "ai_insights_generated_at": ai_generated_at,
                    "top_level_ai_insights_raw": json_ready(top_ai),
                    "overview_ai_insights_raw": json_ready(overview_ai),
                    "quarantine_reason": "source_generated_text_excluded_from_scoring_evidence_and_report_llm_inputs",
                }
            )

        row = {
            "social_record_id": f"cerr:{args.district_code}:{stir}:social:{source_generated_at or 'unknown'}" if stir else None,
            "source_family": SOURCE_FAMILY,
            "source_system": SOURCE_SYSTEM,
            "source_signature": input_ref,
            "source_snapshot_id": snapshot_id,
            "source_generated_at": source_generated_at,
            "source_period": appeals.get("period"),
            "source_date": subsidies.get("data_date"),
            "region_code": args.region_code,
            "district_code": args.district_code,
            "mahalla_id": f"cerr:{args.district_code}:{stir}" if stir else None,
            "stir": stir,
            "mahalla_name_source": record.get("name"),
            "rating_score_source": record.get("rating_score"),
            **kpi_values,
            "kpi_metadata_json": canonical_json(kpi_meta),
            "appeals_crime": appeals.get("crime"),
            "appeals_divorce": appeals.get("divorce"),
            "appeals_aid": appeals.get("aid"),
            "appeals_employment": appeals.get("employment"),
            "appeals_gas": appeals.get("gas"),
            "appeals_registry": appeals.get("registry"),
            "appeals_year": appeals.get("year"),
            "appeals_period": appeals.get("period"),
            "road_km": infra.get("road_km"),
            "road_dirt_km": infra.get("road_dirt_km"),
            "road_asphalt_km": infra.get("road_asphalt_km"),
            "no_water": infra.get("no_water"),
            "power_cuts": infra.get("power_cuts"),
            "power_hrs": infra.get("power_hrs"),
            "medical_km": infra.get("medical_km"),
            "school": infra.get("school"),
            "sport": infra.get("sport"),
            "kindergarten": infra.get("kindergarten"),
            "tomorqa_ha": infra.get("tomorqa_ha"),
            "infrastructure_metadata_json": canonical_json(infra_metadata(infra)),
            "specialization_items_json": canonical_json(specialization.get("items")),
            "specialization_metadata_json": canonical_json(
                {key: value for key, value in specialization.items() if key != "items"}
            ),
            "subsidy_year": subsidies.get("year"),
            "subsidy_data_date": subsidies.get("data_date"),
            "subsidy_programs_json": canonical_json(subsidies.get("programs")),
            "crops_json": canonical_json(detail.get("crops")),
            "ai_insights_status": ai_status,
            "ai_insights_model": ai_model,
            "ai_insights_generated_at": ai_generated_at,
            "ai_insights_quarantine_ref": quarantine_ref,
            "ai_insights_text_quarantined": bool(has_ai_payload),
            "ai_insights_excluded_from_scoring": True,
            "raw_artifact_ref": input_ref,
            "raw_record_ref": f"{input_ref}#/mahallas/{index}",
            "raw_record_index": index,
            "raw_record_hash": raw_record_hash,
        }
        rows.append(json_ready(row))

    if unknown_kpi_keys:
        issues.add("warning", "unknown_kpi_keys_preserved_in_metadata", "Stats payload contains unknown KPI keys preserved in metadata.", sorted(unknown_kpi_keys))

    qa = {
        "row_count": len(rows),
        "declared_count": declared_count,
        "ai_insights_quarantine_record_count": len(quarantine_records),
        "unknown_kpi_keys": sorted(unknown_kpi_keys),
    }
    return rows, quarantine_records, qa


def int_or_none(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def validate_identity_and_join(
    mahalla_rows: list[dict[str, Any]],
    stats_rows: list[dict[str, Any]],
    args: argparse.Namespace,
    issues: IssueLog,
) -> dict[str, Any]:
    mahalla_stirs = [row.get("stir") for row in mahalla_rows]
    stats_stirs = [row.get("stir") for row in stats_rows]
    mahalla_present = [stir for stir in mahalla_stirs if is_present(stir)]
    stats_present = [stir for stir in stats_stirs if is_present(stir)]
    duplicate_mahalla = sorted(stir for stir, count in Counter(mahalla_present).items() if count > 1)
    duplicate_stats = sorted(stir for stir, count in Counter(stats_present).items() if count > 1)
    missing_mahalla_stir_count = len(mahalla_stirs) - len(mahalla_present)
    missing_stats_stir_count = len(stats_stirs) - len(stats_present)
    if missing_mahalla_stir_count:
        issues.add("blocker", "mahalla_stir_missing", "All mahalla geometry rows must have STIR.", [str(missing_mahalla_stir_count)])
    if missing_stats_stir_count:
        issues.add("blocker", "stats_stir_missing", "All stats rows must have STIR.", [str(missing_stats_stir_count)])
    if duplicate_mahalla:
        issues.add("blocker", "mahalla_stir_duplicate", "Mahalla geometry STIR values must be unique.", duplicate_mahalla)
    if duplicate_stats:
        issues.add("blocker", "stats_stir_duplicate", "Stats STIR values must be unique.", duplicate_stats)

    mahalla_set = set(mahalla_present)
    stats_set = set(stats_present)
    missing_stats_for_mahallas = sorted(mahalla_set - stats_set)
    missing_mahallas_for_stats = sorted(stats_set - mahalla_set)
    if missing_stats_for_mahallas or missing_mahallas_for_stats:
        issues.add(
            "blocker",
            "stir_join_coverage_not_64_64",
            "Mahalla geometry and stats must join 64/64 by STIR for Phase 0.",
            missing_stats_for_mahallas + missing_mahallas_for_stats,
        )

    if len(mahalla_set & stats_set) != args.expected_mahalla_count:
        issues.add(
            "blocker",
            "stir_join_match_count_not_expected",
            "STIR join match count must equal the expected Phase 0 mahalla count.",
            [str(len(mahalla_set & stats_set)), str(args.expected_mahalla_count)],
        )

    name_mismatch_count = 0
    stats_by_stir = {row.get("stir"): row for row in stats_rows}
    for row in mahalla_rows:
        stats_row = stats_by_stir.get(row.get("stir"))
        if stats_row and normalize_label(row.get("mahalla_name_source")) != normalize_label(stats_row.get("mahalla_name_source")):
            name_mismatch_count += 1
    if name_mismatch_count:
        issues.add(
            "warning",
            "mahalla_name_mismatch_after_stir_join",
            "Mahalla names differ after STIR join; names are labels only and must not be join keys.",
            [str(name_mismatch_count)],
        )

    return {
        "mahalla_stir_count": len(mahalla_present),
        "stats_stir_count": len(stats_present),
        "unique_mahalla_stir_count": len(mahalla_set),
        "unique_stats_stir_count": len(stats_set),
        "missing_mahalla_stir_count": missing_mahalla_stir_count,
        "missing_stats_stir_count": missing_stats_stir_count,
        "duplicate_mahalla_stir_count": len(duplicate_mahalla),
        "duplicate_stats_stir_count": len(duplicate_stats),
        "join_match_count": len(mahalla_set & stats_set),
        "missing_stats_for_mahalla_count": len(missing_stats_for_mahallas),
        "missing_mahalla_for_stats_count": len(missing_mahallas_for_stats),
        "name_mismatch_after_stir_join_count": name_mismatch_count,
    }


def validate_hashes(rows: list[dict[str, Any]], hash_field: str, label: str, issues: IssueLog) -> dict[str, int]:
    hashes = [row.get(hash_field) for row in rows]
    present = [value for value in hashes if is_present(value)]
    duplicate_count = int(pd.Series(present).duplicated().sum()) if present else 0
    missing_count = len(hashes) - len(present)
    if missing_count:
        issues.add("blocker", f"{label}_{hash_field}_missing", f"{label} rows missing {hash_field}.", [str(missing_count)])
    if duplicate_count:
        issues.add("blocker", f"{label}_{hash_field}_duplicate", f"{label} {hash_field} values must be unique.", [str(duplicate_count)])
    return {
        f"{label}_{hash_field}_missing_count": missing_count,
        f"{label}_{hash_field}_duplicate_count": duplicate_count,
    }


def null_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    return {
        field: sum(1 for row in rows if not is_present(row.get(field)))
        for field in NULL_COUNT_FIELDS
    }


def ai_text_leak_hits(rows: list[dict[str, Any]]) -> list[str]:
    forbidden_columns = [
        column
        for row in rows
        for column in row.keys()
        if column in {"ai_insights", "overview_ai_insights", "top_level_ai_insights_raw", "overview_ai_insights_raw"}
        or column.startswith("ai_insights_raw")
    ]
    hits = sorted(set(forbidden_columns))
    for path, value in iter_strings(rows, "raw_social_mahalla_stats"):
        lowered = value.lower()
        if "quarantine_reason" in lowered:
            continue
        if "pros" in lowered or "cons" in lowered:
            hits.append(path)
    return hits[:20]


def boundary_comparison(
    mahalla_geometries: list[Any],
    district_boundary_path: Path | None,
    issues: IssueLog,
) -> dict[str, Any] | None:
    if district_boundary_path is None:
        return None
    try:
        boundary, boundary_qa = normalize_optional_district_boundary(district_boundary_path)
    except HandoffError as exc:
        issues.add("warning", "district_boundary_comparison_not_run", "Optional district boundary could not be read; raw handoff continues.", [str(exc)])
        return {
            "status": "not_run_warning",
            "reason": "optional_boundary_read_failed",
            "boundary_qa": {"error": str(exc)},
        }
    except Exception as exc:
        issues.add("warning", "district_boundary_comparison_not_run", "Optional district boundary could not be normalized; raw handoff continues.", [str(exc)])
        return {
            "status": "not_run_warning",
            "reason": "optional_boundary_normalization_failed",
            "boundary_qa": {"error": str(exc)},
        }
    if boundary is None:
        issues.add(
            "warning",
            "district_boundary_comparison_not_run",
            "Optional district boundary had no usable polygonal geometry; raw handoff continues.",
            [canonical_json(boundary_qa)],
        )
        return {
            "status": "not_run_warning",
            "reason": "optional_boundary_no_polygonal_geometry",
            "boundary_qa": boundary_qa,
        }

    if boundary_qa.get("ring_closure_repair_count") or boundary_qa.get("make_valid_count") or boundary_qa.get("shape_failure_count"):
        issues.add(
            "warning",
            "district_boundary_normalized_for_comparison",
            "Optional district boundary required tolerant normalization for comparison only.",
            [canonical_json(boundary_qa)],
        )

    union = unary_union(mahalla_geometries)
    mahalla_union_area = projected_area_m2(union)
    district_area = projected_area_m2(boundary)
    intersection_area = projected_area_m2(union.intersection(boundary))
    symmetric_difference_area = projected_area_m2(union.symmetric_difference(boundary))
    return {
        "status": "ok",
        "boundary_qa": boundary_qa,
        "mahalla_union_area_m2": mahalla_union_area,
        "district_boundary_area_m2": district_area,
        "intersection_area_m2": intersection_area,
        "symmetric_difference_area_m2": symmetric_difference_area,
        "mahalla_union_inside_boundary_ratio": intersection_area / mahalla_union_area if mahalla_union_area else None,
        "district_boundary_covered_by_mahalla_union_ratio": intersection_area / district_area if district_area else None,
        "symmetric_difference_ratio_of_district_boundary": symmetric_difference_area / district_area if district_area else None,
        "comparison_semantics": "optional_boundary_comparison_only_not_raw_mahalla_geometry_repair",
    }


def build_district_context(
    summary_payload: dict[str, Any],
    district_payload: dict[str, Any],
    snapshot_id: str,
    source_generated_at: Any,
    input_refs: dict[str, Any],
    qa_summary: dict[str, Any],
    args: argparse.Namespace,
) -> dict[str, Any]:
    overview = district_payload.get("overview") if isinstance(district_payload.get("overview"), dict) else {}
    macro = district_payload.get("macro") if isinstance(district_payload.get("macro"), dict) else {}
    kpi_meta = []
    for item in overview.get("kpis") or []:
        if isinstance(item, dict):
            kpi_meta.append({key: json_ready(value) for key, value in item.items() if key != "value"})
    return {
        "schema_version": DISTRICT_CONTEXT_SCHEMA_VERSION,
        "source_family": SOURCE_FAMILY,
        "source_system": SOURCE_SYSTEM,
        "source_snapshot_id": snapshot_id,
        "source_generated_at": source_generated_at,
        "wrapper_run_id": args.wrapper_run_id or f"{snapshot_id}:official_geo_social_handoff",
        "region_code": args.region_code,
        "region_name": summary_payload.get("region_name") or district_payload.get("region_name"),
        "district_code": args.district_code,
        "district_name": district_payload.get("name"),
        "declared_mahalla_count": district_payload.get("mahalla_count"),
        "summary_context": {
            "districts_count": summary_payload.get("districts_count"),
            "mahallas_scraped": summary_payload.get("mahallas_scraped"),
            "mahallas_skipped": summary_payload.get("mahallas_skipped"),
            "geo_skipped": summary_payload.get("geo_skipped"),
        },
        "district_overview": {
            "level": overview.get("level"),
            "code": overview.get("code"),
            "ai_insights_status": overview.get("ai_insights_status"),
            "kpi_metadata": kpi_meta,
            "rating_histogram": json_ready(overview.get("rating_histogram")),
        },
        "macro_context": {
            "period": macro.get("period"),
            "district_oktmo": macro.get("district_oktmo"),
            "indicator_definitions": json_ready(macro.get("indicators")),
        },
        "source_refs": input_refs,
        "qa_summary": qa_summary,
        "ai_insights_quarantine_ref": "ai_insights_quarantine.json",
        "scoring_use_status": "context_only_not_direct_score_table",
        "source_use_status": args.source_use_status,
    }


def build_quarantine(
    records: list[dict[str, Any]],
    snapshot_id: str,
    source_generated_at: Any,
    input_ref: str,
    args: argparse.Namespace,
) -> dict[str, Any]:
    return {
        "schema_version": AI_QUARANTINE_SCHEMA_VERSION,
        "source_family": SOURCE_FAMILY,
        "source_system": SOURCE_SYSTEM,
        "source_signature": input_ref,
        "source_snapshot_id": snapshot_id,
        "source_generated_at": source_generated_at,
        "wrapper_run_id": args.wrapper_run_id or f"{snapshot_id}:official_geo_social_handoff",
        "quarantine_policy": "source_generated_text_excluded_from_raw_social_stats_scoring_evidence_and_report_llm_inputs",
        "record_count": len(records),
        "records": records,
    }


def build_manifest(
    args: argparse.Namespace,
    input_refs: dict[str, Any],
    input_hashes: dict[str, str],
    snapshot_id: str,
    source_generated_at: Any,
    record_counts: dict[str, int],
    qa_summary: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "source_family": SOURCE_FAMILY,
        "source_system": SOURCE_SYSTEM,
        "source_signature": SOURCE_SIGNATURE,
        "handoff_contract": "official-geo-social-preprocessing-contract",
        "wrapper_run_id": args.wrapper_run_id or f"{snapshot_id}:official_geo_social_handoff",
        "wrapped_at": datetime.now(tz=timezone.utc).replace(microsecond=0).isoformat(),
        "tool": "tools/processing/official_geo_social_handoff.py",
        "source_snapshot_id": snapshot_id,
        "source_generated_at": source_generated_at,
        "region_code": args.region_code,
        "district_code": args.district_code,
        "expected_mahalla_count": args.expected_mahalla_count,
        "source_use_status": args.source_use_status,
        "source_crs_assumption": SOURCE_CRS_ASSUMPTION,
        "stored_geometry_crs": SOURCE_CRS,
        "projected_measurement_crs": PROJECTED_CRS,
        "input_artifacts": input_refs,
        "input_artifact_sha256": input_hashes,
        "output_artifacts": {
            "raw_mahallas": "raw_mahallas.geoparquet",
            "raw_social_mahalla_stats": "raw_social_mahalla_stats.parquet",
            "district_context": "district_context.json",
            "ai_insights_quarantine": "ai_insights_quarantine.json",
            "manifest": "manifest.json",
            "validation": "validation.json",
        },
        "record_counts": record_counts,
        "qa_summary": qa_summary,
        "contract_refs": {
            "adr": ADR_REF,
            "source_contract": CONTRACT_REF,
            "inventory": "docs/ai/data/official-geo-social-inventory.md",
            "geospatial_normalization_plan": "docs/ai/data/geospatial-normalization-plan.md",
        },
        "identity_policy": "stir_is_only_trusted_join_key_names_are_labels_only",
        "row_hash_policy": "sha256(canonical_json(source_shaped_row_before_wrapper_additions))",
        "ai_insights_policy": "quarantined_sidecar_excluded_from_raw_social_stats_scoring_evidence_and_report_llm_inputs",
        "null_policy": "source_nulls_preserved_as_null_never_zero_filled",
        "geometry_repair_policy": "mahalla_geometry_repair_not_allowed_in_phase_0_optional_district_boundary_may_be_normalized_for_comparison_only",
        "accepted_uses": [
            "Official geo/social raw handoff QA.",
            "Mahalla context and STIR-based social-stat enrichment after Data QA acceptance.",
            "Boundary comparison context for geospatial normalization.",
        ],
        "blocked_uses": [
            "Final scoring before Data QA acceptance.",
            "Using names as join keys.",
            "Using quarantined ai_insights text in deterministic scoring, evidence packets, or report LLM inputs.",
            "Treating null social values as zero.",
        ],
    }


def build_validation(
    issues: IssueLog,
    qa_summary: dict[str, Any],
    manifest: dict[str, Any],
    sidecars: list[dict[str, Any]],
) -> dict[str, Any]:
    path_hits = absolute_path_hits(manifest, "manifest")
    for index, sidecar in enumerate(sidecars):
        path_hits.extend(absolute_path_hits(sidecar, f"sidecar[{index}]"))
    if path_hits:
        issues.add("blocker", "absolute_path_leak", "Absolute local paths remain in manifest or JSON sidecars.", path_hits)

    return {
        "schema_version": SCHEMA_VERSION,
        "validated_at": datetime.now(tz=timezone.utc).replace(microsecond=0).isoformat(),
        "ok": not issues.has_blockers(),
        "issue_counts": issues.counts(),
        "issues": issues.issues,
        "gates": {
            "input_files_present_readable": True,
            "geojson_and_stats_json_parse": True,
            "crs_assumed_normalized_epsg_4326": True,
            "mahalla_row_count_expected": qa_summary["mahalla_geometry"]["row_count"] == manifest["expected_mahalla_count"],
            "stats_row_count_expected": qa_summary["social_stats"]["row_count"] == manifest["expected_mahalla_count"],
            "mahalla_geometry_valid_non_empty_polygonal": (
                qa_summary["mahalla_geometry"]["invalid_geometry_count"] == 0
                and qa_summary["mahalla_geometry"]["empty_geometry_count"] == 0
                and qa_summary["mahalla_geometry"]["non_polygonal_geometry_count"] == 0
            ),
            "mahalla_geometry_repair_not_applied": qa_summary["mahalla_geometry"]["geometry_repair_applied_count"] == 0,
            "unique_non_null_stir_both_datasets": (
                qa_summary["join"]["missing_mahalla_stir_count"] == 0
                and qa_summary["join"]["missing_stats_stir_count"] == 0
                and qa_summary["join"]["duplicate_mahalla_stir_count"] == 0
                and qa_summary["join"]["duplicate_stats_stir_count"] == 0
            ),
            "stir_join_coverage_expected_both_directions": (
                qa_summary["join"]["join_match_count"] == manifest["expected_mahalla_count"]
                and qa_summary["join"]["missing_stats_for_mahalla_count"] == 0
                and qa_summary["join"]["missing_mahalla_for_stats_count"] == 0
            ),
            "raw_hashes_present_unique": (
                qa_summary["hashes"]["raw_mahallas_raw_feature_hash_missing_count"] == 0
                and qa_summary["hashes"]["raw_mahallas_raw_feature_hash_duplicate_count"] == 0
                and qa_summary["hashes"]["raw_social_mahalla_stats_raw_record_hash_missing_count"] == 0
                and qa_summary["hashes"]["raw_social_mahalla_stats_raw_record_hash_duplicate_count"] == 0
            ),
            "path_hygiene_manifest_validation_sidecars": not path_hits,
            "ai_insights_quarantined_outside_stats_table": qa_summary["social_stats"]["ai_text_leak_count_in_stats_rows"] == 0,
            "null_counts_recorded": bool(qa_summary["social_stats"]["null_counts"]),
        },
    }


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def parquet_ready_gdf(gdf: Any) -> Any:
    output = gdf.copy()
    for column in output.columns:
        if column == output.geometry.name:
            continue
        if output[column].dtype == "object":
            output[column] = output[column].map(
                lambda value: canonical_json(value) if isinstance(json_ready(value), (dict, list)) else json_ready(value)
            )
        else:
            output[column] = output[column].map(json_ready)
    return output


def write_geoparquet(path: Path, rows: list[dict[str, Any]], geometries: list[Any]) -> None:
    try:
        import geopandas as gpd
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise HandoffError("geopandas and pyarrow are required to write GeoParquet official geo/social artifacts.") from exc
    gdf = gpd.GeoDataFrame(rows, geometry=geometries, crs=SOURCE_CRS)
    hits = dataframe_path_hits(pd.DataFrame(gdf.drop(columns=["geometry"])), "raw_mahallas")
    if hits:
        raise HandoffError(f"Absolute local paths found in raw_mahallas string fields: {hits[:5]}")
    gdf = parquet_ready_gdf(gdf)
    try:
        gdf.to_parquet(path, index=False, schema_version="1.0.0")
    except TypeError:
        gdf.to_parquet(path, index=False)
    except Exception as exc:  # pragma: no cover - exact engine errors vary.
        raise HandoffError(f"Unable to write raw_mahallas GeoParquet safely: {exc}") from exc
    metadata = pq.read_metadata(path).metadata or {}
    if b"geo" not in metadata:
        raise HandoffError("raw_mahallas.geoparquet missing GeoParquet geo metadata.")


def write_parquet(path: Path, rows: list[dict[str, Any]]) -> None:
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise HandoffError("pyarrow is required to write raw_social_mahalla_stats.parquet.") from exc
    hits = dataframe_path_hits(pd.DataFrame(rows), "raw_social_mahalla_stats")
    if hits:
        raise HandoffError(f"Absolute local paths found in raw_social_mahalla_stats string fields: {hits[:5]}")
    table = pa.Table.from_pylist(rows)
    pq.write_table(table, path)


def verify_written_artifacts(output_dir: Path, validation: dict[str, Any], issues: IssueLog) -> None:
    try:
        import geopandas as gpd
        import pyarrow.parquet as pq

        mahallas = gpd.read_parquet(output_dir / "raw_mahallas.geoparquet")
        metadata = pq.read_metadata(output_dir / "raw_mahallas.geoparquet").metadata or {}
        if b"geo" not in metadata:
            issues.add("blocker", "raw_mahallas_geoparquet_metadata_missing", "raw_mahallas GeoParquet metadata is missing.")
        stats = pq.read_table(output_dir / "raw_social_mahalla_stats.parquet")
        validation["artifact_readback"] = {
            "raw_mahallas_readable": True,
            "raw_mahallas_row_count": int(len(mahallas)),
            "raw_mahallas_crs": str(mahallas.crs),
            "raw_social_mahalla_stats_readable": True,
            "raw_social_mahalla_stats_row_count": int(stats.num_rows),
            "raw_mahallas_geoparquet_metadata_present": b"geo" in metadata,
        }
    except Exception as exc:
        issues.add("blocker", "artifact_readback_failed", "Written official geo/social artifacts are not readable.", [str(exc)])
        validation["artifact_readback"] = {"error": str(exc)}


def build_handoff(args: argparse.Namespace) -> dict[str, Any]:
    issues = IssueLog()
    summary_payload = load_json(args.summary_json, "summary JSON")
    district_payload = load_json(args.district_json, "district JSON")
    mahalla_geo_payload = load_json(args.mahalla_geojson, "mahalla GeoJSON")
    stats_payload = load_json(args.mahalla_stats_json, "mahalla stats JSON")

    if not isinstance(summary_payload, dict) or not isinstance(district_payload, dict):
        issues.add("blocker", "summary_or_district_not_object", "Summary and district inputs must be JSON objects.")
    if not code_matches(district_payload.get("code"), args.district_code):
        issues.add("blocker", "district_code_conflict", "District JSON code conflicts with expected pilot district.", [str(district_payload.get("code"))])
    if not code_matches(district_payload.get("region_code"), args.region_code):
        issues.add("blocker", "district_region_code_conflict", "District JSON region_code conflicts with expected pilot region.", [str(district_payload.get("region_code"))])
    if int_or_none(district_payload.get("mahalla_count")) not in {None, args.expected_mahalla_count}:
        issues.add(
            "warning",
            "district_declared_mahalla_count_mismatch",
            "District declared mahalla_count differs from expected count.",
            [str(district_payload.get("mahalla_count")), str(args.expected_mahalla_count)],
        )

    snapshot_id, generated_at = source_snapshot_id(summary_payload, args.region_code)
    wrapper_run_id = args.wrapper_run_id or f"{snapshot_id}:official_geo_social_handoff"
    args.wrapper_run_id = wrapper_run_id
    input_refs = {
        "summary": sanitize_artifact_ref(args.summary_json),
        "district": sanitize_artifact_ref(args.district_json),
        "mahalla_geojson": sanitize_artifact_ref(args.mahalla_geojson),
        "mahalla_stats_json": sanitize_artifact_ref(args.mahalla_stats_json),
        "district_boundary_geojson": sanitize_artifact_ref(args.district_boundary_geojson),
    }
    input_hashes = {
        "summary": file_sha256(args.summary_json),
        "district": file_sha256(args.district_json),
        "mahalla_geojson": file_sha256(args.mahalla_geojson),
        "mahalla_stats_json": file_sha256(args.mahalla_stats_json),
    }
    if args.district_boundary_geojson:
        input_hashes["district_boundary_geojson"] = file_sha256(args.district_boundary_geojson)

    mahalla_rows, mahalla_geometries, mahalla_qa = build_mahalla_rows(
        mahalla_geo_payload,
        input_refs["mahalla_geojson"] or MAHALLA_GEO_SOURCE_REF,
        snapshot_id,
        generated_at,
        args,
        issues,
    )
    stats_rows, quarantine_records, stats_qa = build_stats_rows(
        stats_payload,
        input_refs["mahalla_stats_json"] or MAHALLA_STATS_SOURCE_REF,
        snapshot_id,
        generated_at,
        args,
        issues,
    )

    join_qa = validate_identity_and_join(mahalla_rows, stats_rows, args, issues)
    hash_qa = {}
    hash_qa.update(validate_hashes(mahalla_rows, "raw_feature_hash", "raw_mahallas", issues))
    hash_qa.update(validate_hashes(stats_rows, "raw_record_hash", "raw_social_mahalla_stats", issues))
    null_count_summary = null_counts(stats_rows)
    ai_leaks = ai_text_leak_hits(stats_rows)
    if ai_leaks:
        issues.add("blocker", "ai_insights_text_leaked_to_stats_rows", "Generated ai_insights text must not appear in raw_social_mahalla_stats.", ai_leaks)
    stats_qa["null_counts"] = null_count_summary
    stats_qa["ai_text_leak_count_in_stats_rows"] = len(ai_leaks)
    stats_qa["raw_social_null_policy"] = "nulls_preserved_as_null_never_zero_filled"

    comparison = boundary_comparison(mahalla_geometries, args.district_boundary_geojson, issues) if mahalla_geometries else None
    qa_summary = {
        "mahalla_geometry": mahalla_qa,
        "social_stats": stats_qa,
        "join": join_qa,
        "hashes": hash_qa,
        "boundary_comparison": comparison,
    }
    record_counts = {
        "raw_mahallas": len(mahalla_rows),
        "raw_social_mahalla_stats": len(stats_rows),
        "ai_insights_quarantine_records": len(quarantine_records),
    }
    district_context = build_district_context(
        summary_payload,
        district_payload,
        snapshot_id,
        generated_at,
        input_refs,
        qa_summary,
        args,
    )
    quarantine = build_quarantine(
        quarantine_records,
        snapshot_id,
        generated_at,
        input_refs["mahalla_stats_json"] or MAHALLA_STATS_SOURCE_REF,
        args,
    )
    manifest = build_manifest(args, input_refs, input_hashes, snapshot_id, generated_at, record_counts, qa_summary)
    validation = build_validation(issues, qa_summary, manifest, [district_context, quarantine])

    if issues.has_blockers():
        return {
            "ok": False,
            "issues": issues.issues,
            "issue_counts": issues.counts(),
            "record_counts": record_counts,
            "qa_summary": qa_summary,
        }

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    write_geoparquet(output_dir / "raw_mahallas.geoparquet", mahalla_rows, mahalla_geometries)
    write_parquet(output_dir / "raw_social_mahalla_stats.parquet", stats_rows)
    write_json(output_dir / "district_context.json", district_context)
    write_json(output_dir / "ai_insights_quarantine.json", quarantine)
    write_json(output_dir / "manifest.json", manifest)
    write_json(output_dir / "validation.json", validation)
    verify_written_artifacts(output_dir, validation, issues)
    if issues.has_blockers():
        validation["ok"] = False
        validation["issue_counts"] = issues.counts()
        validation["issues"] = issues.issues
        write_json(output_dir / "validation.json", validation)
        return {
            "ok": False,
            "issues": issues.issues,
            "issue_counts": issues.counts(),
            "record_counts": record_counts,
            "qa_summary": qa_summary,
        }

    validation["issue_counts"] = issues.counts()
    validation["issues"] = issues.issues
    write_json(output_dir / "validation.json", validation)

    return {
        "ok": True,
        "output_dir": str(output_dir),
        "output_artifacts": manifest["output_artifacts"],
        "record_counts": record_counts,
        "issue_counts": issues.counts(),
        "issues": issues.issues,
    }


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        result = build_handoff(args)
    except HandoffError as exc:
        result = {
            "ok": False,
            "issues": [{"severity": "blocker", "code": "official_geo_social_handoff_error", "message": str(exc), "examples": []}],
            "issue_counts": {"blockers": 1, "warnings": 0, "info": 0},
        }
    if args.print_json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        status = "ok" if result.get("ok") else "failed"
        print(f"Official geo/social handoff {status}")
        for dataset, count in result.get("record_counts", {}).items():
            print(f"  {dataset}: {count}")
        for issue in result.get("issues", [])[:20]:
            print(f"  [{issue['severity']}] {issue['code']}: {issue['message']}")
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
