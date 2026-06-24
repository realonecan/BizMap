#!/usr/bin/env python3
"""Create Phase 0 Yunusobod H3 candidate layer with capped business density."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
from shapely.geometry import GeometryCollection, MultiPolygon, Point, Polygon, shape
from shapely.ops import unary_union
from shapely.validation import make_valid


DISTRICT_CODE = "1726266"
DEFAULT_H3_RESOLUTION = 9
PROJECTED_CRS = "EPSG:32642"
SOURCE_CRS_ASSUMPTION = "WGS84 lon/lat (EPSG:4326 assumed for GeoJSON without declared CRS)"
SCHEMA_VERSION = "yunusobod_h3_candidate_layer.v0.2"
BOUNDARY_SOURCE_SIGNATURE = "geo/toshkent shahri/yunusobod-tumani.geojson"
BUSINESS_SOURCE_SIGNATURE = "<outside-repo-temp-output>/raw_businesses.parquet"
BOUNDARY_EDGE_RATIO_THRESHOLD = 0.995
BOUNDARY_DISAGREEMENT_RATIO_THRESHOLD = 0.001
CAPPED_DENSITY_SEMANTICS = "capped_search_output_density_prototype_not_exhaustive_competitor_density"
CANDIDATE_INCLUSION_RULE = "boundary_overlap_positive_area"
EDGE_ASSIGNMENT_POLICY_VERSION = "h3_edge_assignment_policy.v0.1"
PRIOR_CENTER_INSIDE_SMOKE_CANDIDATE_COUNT = 324

ABSOLUTE_PATH_RE = re.compile(
    r"(^[A-Za-z]:[\\/])|(^\\\\)|(^/(?:Users|home|mnt|var|tmp|opt)/)",
    re.IGNORECASE,
)


class CandidateLayerError(RuntimeError):
    """Raised when candidate layer generation cannot be completed safely."""


def candidates_filename(resolution: int) -> str:
    return f"yunusobod_h3_res{resolution}_candidates.geoparquet"


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Create a Phase 0 H3 candidate layer for the Yunusobod pilot boundary "
            "and join capped prototype Yandex business point density."
        )
    )
    parser.add_argument("--boundary-geojson", required=True, type=Path)
    parser.add_argument("--businesses-parquet", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--cerr-comparison-geojson", type=Path)
    parser.add_argument("--h3-resolution", type=int, default=DEFAULT_H3_RESOLUTION)
    parser.add_argument("--district-code", default=DISTRICT_CODE)
    parser.add_argument("--boundary-source-ref", default=BOUNDARY_SOURCE_SIGNATURE)
    parser.add_argument("--business-source-ref", default=BUSINESS_SOURCE_SIGNATURE)
    parser.add_argument("--cerr-source-ref", default="cerr_runs/1726_toshkent-shahri/districts/1726266_yunusobod-tumani/geo.geojson")
    parser.add_argument("--print-json", action="store_true")
    return parser.parse_args(argv)


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise CandidateLayerError(f"Input file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise CandidateLayerError(f"Invalid GeoJSON/JSON file: {path}: {exc}") from exc


def file_sha256(path: Path) -> str:
    digest = sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except FileNotFoundError as exc:
        raise CandidateLayerError(f"Input file not found: {path}") from exc
    return digest.hexdigest()


def iter_geojson_geometries(payload: Any) -> Iterable[Any]:
    if not isinstance(payload, dict):
        return
    payload_type = payload.get("type")
    if payload_type == "FeatureCollection":
        for feature in payload.get("features", []):
            if isinstance(feature, dict) and isinstance(feature.get("geometry"), dict):
                yield feature["geometry"]
    elif payload_type == "Feature":
        if isinstance(payload.get("geometry"), dict):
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


def normalize_polygonal_geojson(path: Path) -> tuple[Any, dict[str, Any]]:
    payload = read_json(path)
    source_geometries = [shape(geometry) for geometry in iter_geojson_geometries(payload)]
    raw_polygon_parts = []
    repair_count = 0

    for geometry in source_geometries:
        for part in polygonal_parts(geometry):
            repaired = part
            if not part.is_valid:
                repaired = make_valid(part)
                repair_count += 1
            raw_polygon_parts.extend(polygonal_parts(repaired))

    if not raw_polygon_parts:
        raise CandidateLayerError(f"No polygonal geometry found in {path}")

    dissolved = unary_union(raw_polygon_parts)
    if not dissolved.is_valid:
        dissolved = make_valid(dissolved)
        repair_count += 1
    polygon_parts = polygonal_parts(dissolved)
    if not polygon_parts:
        raise CandidateLayerError(f"Polygonal geometry became empty after repair: {path}")

    normalized = unary_union(polygon_parts)
    if normalized.is_empty:
        raise CandidateLayerError(f"Normalized polygonal geometry is empty: {path}")

    return normalized, {
        "source_geometry_count": len(source_geometries),
        "polygon_part_count": len(polygon_parts),
        "repair_count": repair_count,
        "geometry_type": normalized.geom_type,
        "is_valid": bool(normalized.is_valid),
        "bounds": [round(value, 6) for value in normalized.bounds],
    }


def projected_area_m2(geometry: Any) -> float:
    import geopandas as gpd

    return float(gpd.GeoSeries([geometry], crs="EPSG:4326").to_crs(PROJECTED_CRS).area.iloc[0])


def h3_versions() -> dict[str, str]:
    import h3

    versions = h3.versions()
    return {str(key): str(value) for key, value in versions.items()}


def h3_cell_polygon(h3_index: str) -> Polygon:
    import h3

    boundary = h3.cell_to_boundary(h3_index)
    return Polygon([(lng, lat) for lat, lng in boundary])


def h3_cell_anchor(h3_index: str) -> tuple[float, float]:
    import h3

    lat, lon = h3.cell_to_latlng(h3_index)
    return float(lon), float(lat)


def _latlng_loop_from_ring(ring: Any) -> list[tuple[float, float]]:
    coords = list(ring.coords)
    if len(coords) > 1 and coords[0] == coords[-1]:
        coords = coords[:-1]
    return [(float(lat), float(lon)) for lon, lat, *_ in coords]


def h3shape_from_polygonal_geometry(geometry: Any) -> Any:
    import h3

    polys = []
    for polygon in polygonal_parts(geometry):
        outer = _latlng_loop_from_ring(polygon.exterior)
        holes = [_latlng_loop_from_ring(interior) for interior in polygon.interiors]
        polys.append(h3.LatLngPoly(outer, *holes))
    if not polys:
        raise CandidateLayerError("Cannot convert empty polygonal geometry to H3 shape.")
    if len(polys) == 1:
        return polys[0]
    return h3.LatLngMultiPoly(*polys)


def generate_center_inside_cells(boundary: Any, resolution: int) -> list[str]:
    import h3

    cells = h3.geo_to_cells(boundary.__geo_interface__, resolution)
    center_inside = []
    for cell in cells:
        lon, lat = h3_cell_anchor(cell)
        if boundary.covers(Point(lon, lat)):
            center_inside.append(cell)
    return sorted(center_inside)


def boundary_vertex_seed_cells(boundary: Any, resolution: int) -> set[str]:
    import h3

    seeds: set[str] = set()
    for polygon in polygonal_parts(boundary):
        for lon, lat, *_ in polygon.exterior.coords:
            seeds.add(h3.latlng_to_cell(float(lat), float(lon), resolution))
        for interior in polygon.interiors:
            for lon, lat, *_ in interior.coords:
                seeds.add(h3.latlng_to_cell(float(lat), float(lon), resolution))
    point = boundary.representative_point()
    seeds.add(h3.latlng_to_cell(float(point.y), float(point.x), resolution))
    return seeds


def generate_boundary_overlap_cells(boundary: Any, resolution: int) -> tuple[list[str], dict[str, Any]]:
    import h3

    center_cells = set(generate_center_inside_cells(boundary, resolution))
    method = "h3shape_to_cells_experimental_overlap"
    fallback_used = False
    fallback_reason = None

    try:
        h3_shape = h3shape_from_polygonal_geometry(boundary)
        overlap_cells = set(h3.h3shape_to_cells_experimental(h3_shape, resolution, contain="overlap"))
        if not overlap_cells:
            raise CandidateLayerError("Native H3 overlap generation returned no cells.")
        if len(overlap_cells) < len(center_cells):
            raise CandidateLayerError("Native H3 overlap generation returned fewer cells than center-inside generation.")
    except Exception as exc:
        fallback_used = True
        fallback_reason = str(exc)
        method = "bounded_grid_disk_expansion_from_center_and_boundary_seed_cells"
        seed_cells = center_cells | boundary_vertex_seed_cells(boundary, resolution)
        overlap_cells = set(seed_cells)
        for cell in sorted(seed_cells):
            overlap_cells.update(h3.grid_disk(cell, 1))

    return sorted(overlap_cells), {
        "candidate_inclusion_rule": CANDIDATE_INCLUSION_RULE,
        "h3_cell_generation_method": method,
        "native_overlap_mode": "overlap",
        "candidate_generation_fallback_used": fallback_used,
        "candidate_generation_fallback_reason": fallback_reason,
        "candidate_cells_before_positive_area_filter": len(overlap_cells),
        "center_inside_candidate_rows_reference": len(center_cells),
        "prior_center_inside_smoke_candidate_rows": PRIOR_CENTER_INSIDE_SMOKE_CANDIDATE_COUNT,
    }


def as_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value.replace(",", "."))
        except ValueError:
            return None
    else:
        return None
    return number if math.isfinite(number) else None


def load_business_points(path: Path, boundary: Any) -> tuple[pd.DataFrame, list[Point], dict[str, Any]]:
    try:
        businesses = pd.read_parquet(path)
    except FileNotFoundError as exc:
        raise CandidateLayerError(f"Input file not found: {path}") from exc
    except Exception as exc:  # pragma: no cover - exact engine errors vary by environment.
        raise CandidateLayerError(f"Unable to read businesses Parquet: {path}: {exc}") from exc

    if "lon" not in businesses.columns or "lat" not in businesses.columns:
        raise CandidateLayerError("Businesses Parquet must contain lon and lat columns.")
    if "is_capped_export" not in businesses.columns:
        raise CandidateLayerError("Businesses Parquet must contain is_capped_export so density cannot be mislabeled.")
    if not businesses["is_capped_export"].fillna(False).astype(bool).all():
        raise CandidateLayerError("All business rows must have is_capped_export=true for this prototype density layer.")

    valid_points: list[Point] = []
    valid_indices: list[int] = []
    invalid_coordinate_count = 0
    outside_count = 0
    boundary_point_count = 0

    for index, row in businesses.iterrows():
        lon = as_number(row.get("lon"))
        lat = as_number(row.get("lat"))
        if lon is None or lat is None:
            invalid_coordinate_count += 1
            continue
        point = Point(lon, lat)
        if not boundary.covers(point):
            outside_count += 1
            continue
        if boundary.boundary.covers(point):
            boundary_point_count += 1
        valid_points.append(point)
        valid_indices.append(index)

    inside_businesses = businesses.loc[valid_indices].copy()
    return inside_businesses, valid_points, {
        "input_row_count": int(len(businesses)),
        "invalid_coordinate_count": invalid_coordinate_count,
        "inside_boundary_count": int(len(inside_businesses)),
        "outside_boundary_count": outside_count,
        "boundary_point_count": boundary_point_count,
    }


def build_candidate_rows(
    boundary: Any,
    business_points: list[Point],
    resolution: int,
    district_code: str,
    cerr_boundary: Any | None,
) -> tuple[list[dict[str, Any]], list[Any], dict[str, Any], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    geometries: list[Any] = []
    cerr_symdiff = boundary.symmetric_difference(cerr_boundary) if cerr_boundary is not None else None
    candidate_cells, generation_qa = generate_boundary_overlap_cells(boundary, resolution)
    skipped_empty_clipped_cells = 0
    skipped_non_positive_area_cells = 0

    for h3_index in candidate_cells:
        full_cell = h3_cell_polygon(h3_index)
        full_cell_intersects_boundary = full_cell.intersects(boundary)
        clipped_cell = full_cell.intersection(boundary)
        if clipped_cell.is_empty:
            skipped_empty_clipped_cells += 1
            continue

        full_area = projected_area_m2(full_cell)
        clipped_area = projected_area_m2(clipped_cell)
        if clipped_area <= 0:
            skipped_non_positive_area_cells += 1
            continue
        clipped_ratio = clipped_area / full_area if full_area else 0.0
        lon, lat = h3_cell_anchor(h3_index)
        anchor_inside_boundary = boundary.covers(Point(lon, lat))

        disagreement_ratio = None
        disagreement_flag = None
        if cerr_symdiff is not None:
            disagreement_area = projected_area_m2(clipped_cell.intersection(cerr_symdiff))
            disagreement_ratio = disagreement_area / clipped_area if clipped_area else 0.0
            disagreement_flag = disagreement_ratio > BOUNDARY_DISAGREEMENT_RATIO_THRESHOLD

        rows.append(
            {
                "zone_id": f"BIZMAP-{district_code}-H3R{resolution}-{h3_index}",
                "h3_index": h3_index,
                "h3_resolution": resolution,
                "district_code": district_code,
                "anchor_lon": lon,
                "anchor_lat": lat,
                "anchor_inside_boundary_flag": anchor_inside_boundary,
                "candidate_inclusion_rule": CANDIDATE_INCLUSION_RULE,
                "full_cell_intersects_boundary_flag": full_cell_intersects_boundary,
                "edge_assignment_policy_version": EDGE_ASSIGNMENT_POLICY_VERSION,
                "cell_geometry_wkt": full_cell.wkt,
                "cell_geometry_clipped_wkt": clipped_cell.wkt,
                "area_m2_projected": clipped_area,
                "full_cell_area_m2_projected": full_area,
                "clipped_area_ratio": clipped_ratio,
                "boundary_edge_flag": (not anchor_inside_boundary) or clipped_ratio < BOUNDARY_EDGE_RATIO_THRESHOLD,
                "boundary_disagreement_flag": disagreement_flag,
                "boundary_disagreement_area_ratio": disagreement_ratio,
                "capped_business_count": 0,
                "prototype_capped_business_density_per_km2": 0.0,
                "business_density_signal_semantics": CAPPED_DENSITY_SEMANTICS,
                "source_coverage_caveat": "Yandex-like source is capped and not exhaustive district coverage.",
            }
        )
        geometries.append(clipped_cell)

    assignment_qa = assign_business_points_to_candidates(rows, geometries, business_points)
    generation_qa.update(
        {
            "candidate_cells_after_positive_area_filter": len(rows),
            "skipped_empty_clipped_cells": skipped_empty_clipped_cells,
            "skipped_non_positive_clipped_area_cells": skipped_non_positive_area_cells,
        }
    )
    return rows, geometries, generation_qa, assignment_qa


def assign_business_points_to_candidates(
    rows: list[dict[str, Any]],
    geometries: list[Any],
    business_points: list[Point],
) -> dict[str, Any]:
    counts = [0 for _ in rows]
    tie_count = 0
    unassigned_count = 0

    for point in business_points:
        covered_indexes = [index for index, geometry in enumerate(geometries) if geometry.covers(point)]
        if not covered_indexes:
            unassigned_count += 1
            continue
        if len(covered_indexes) > 1:
            tie_count += 1
        chosen_index = min(covered_indexes, key=lambda index: rows[index]["h3_index"])
        counts[chosen_index] += 1

    for index, count in enumerate(counts):
        rows[index]["capped_business_count"] = count
        area_m2 = rows[index]["area_m2_projected"]
        rows[index]["prototype_capped_business_density_per_km2"] = (
            count / (area_m2 / 1_000_000.0) if area_m2 > 0 else None
        )

    assigned_count = int(sum(counts))
    return {
        "assigned_inside_business_count": assigned_count,
        "unassigned_inside_business_count": unassigned_count,
        "candidate_assignment_tie_count": tie_count,
        "candidate_rows_with_business_count": sum(1 for count in counts if count > 0),
    }


def boundary_comparison(boundary: Any, cerr_boundary: Any | None) -> dict[str, Any] | None:
    if cerr_boundary is None:
        return None

    accepted_area = projected_area_m2(boundary)
    cerr_area = projected_area_m2(cerr_boundary)
    intersection_area = projected_area_m2(boundary.intersection(cerr_boundary))
    symmetric_difference_area = projected_area_m2(boundary.symmetric_difference(cerr_boundary))
    return {
        "accepted_boundary_area_m2": accepted_area,
        "cerr_union_area_m2": cerr_area,
        "intersection_area_m2": intersection_area,
        "symmetric_difference_area_m2": symmetric_difference_area,
        "symmetric_difference_ratio_of_accepted": symmetric_difference_area / accepted_area if accepted_area else None,
        "accepted_covered_by_cerr_ratio": intersection_area / accepted_area if accepted_area else None,
        "cerr_covered_by_accepted_ratio": intersection_area / cerr_area if cerr_area else None,
    }


def looks_like_absolute_path(value: str) -> bool:
    return bool(ABSOLUTE_PATH_RE.search(value.strip()))


def sanitize_artifact_ref(path_or_ref: str | Path) -> str:
    value = str(path_or_ref).replace("\\", "/")
    lowered = value.lower()
    markers = [
        "geo/",
        "cerr_runs/",
        "local_yandex_scraper/",
    ]
    for marker in markers:
        index = lowered.find(marker)
        if index >= 0:
            return value[index:]
    if "raw_businesses.parquet" in lowered:
        return "<outside-repo-temp-output>/raw_businesses.parquet"
    if looks_like_absolute_path(value):
        return f"<outside-repo-temp-output>/{Path(value).name}"
    return value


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


def dataframe_path_hits(dataframe: pd.DataFrame) -> list[str]:
    hits: list[str] = []
    object_columns = [column for column in dataframe.columns if dataframe[column].dtype == "object"]
    for column in object_columns:
        for index, value in dataframe[column].items():
            if isinstance(value, str) and looks_like_absolute_path(value):
                hits.append(f"candidates[{index}].{column}")
                if len(hits) >= 20:
                    return hits
    return hits


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_geoparquet(path: Path, rows: list[dict[str, Any]], geometries: list[Any]) -> None:
    try:
        import geopandas as gpd
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise CandidateLayerError("geopandas and pyarrow are required to write GeoParquet candidate artifacts.") from exc

    if not hasattr(gpd.GeoDataFrame, "to_parquet"):
        raise CandidateLayerError("Installed geopandas does not support GeoDataFrame.to_parquet; cannot write GeoParquet safely.")

    gdf = gpd.GeoDataFrame(rows, geometry=geometries, crs="EPSG:4326")
    hits = dataframe_path_hits(pd.DataFrame(gdf.drop(columns=["geometry"])))
    if hits:
        raise CandidateLayerError(f"Absolute local paths found in candidate string fields: {hits[:5]}")

    try:
        gdf.to_parquet(path, index=False, schema_version="1.0.0")
    except TypeError:
        gdf.to_parquet(path, index=False)
    except Exception as exc:  # pragma: no cover - exact engine errors vary by environment.
        raise CandidateLayerError(f"Unable to write GeoParquet safely: {exc}") from exc

    metadata = pq.read_metadata(path).metadata or {}
    if b"geo" not in metadata:
        raise CandidateLayerError("GeoParquet write did not include required geo metadata; refusing to treat output as GeoParquet.")


def build_manifest(
    args: argparse.Namespace,
    boundary_sha256: str,
    cerr_sha256: str | None,
    boundary_qa: dict[str, Any],
    cerr_qa: dict[str, Any] | None,
    business_qa: dict[str, Any],
    generation_qa: dict[str, Any],
    assignment_qa: dict[str, Any],
    candidate_area_qa: dict[str, Any],
    candidate_count: int,
    boundary_area_m2: float,
    comparison: dict[str, Any] | None,
) -> dict[str, Any]:
    import h3

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": pd.Timestamp.now(tz=timezone.utc).replace(microsecond=0).isoformat(),
        "tool": "tools/processing/yunusobod_h3_candidates.py",
        "source_refs": {
            "boundary": sanitize_artifact_ref(args.boundary_source_ref or args.boundary_geojson),
            "businesses": sanitize_artifact_ref(args.business_source_ref or args.businesses_parquet),
            "cerr_comparison": sanitize_artifact_ref(args.cerr_source_ref) if args.cerr_comparison_geojson else None,
        },
        "input_artifacts": {
            "boundary_geojson": sanitize_artifact_ref(args.boundary_geojson),
            "businesses_parquet": sanitize_artifact_ref(args.businesses_parquet),
            "cerr_comparison_geojson": sanitize_artifact_ref(args.cerr_comparison_geojson) if args.cerr_comparison_geojson else None,
        },
        "output_artifacts": {
            "candidates_geoparquet": candidates_filename(args.h3_resolution),
            "manifest": "manifest.json",
            "validation": "validation.json",
        },
        "h3_version": getattr(h3, "__version__", None),
        "h3_versions": h3_versions(),
        "h3_resolution": args.h3_resolution,
        "district_code": args.district_code,
        "candidate_generation": generation_qa,
        "candidate_inclusion_rule": CANDIDATE_INCLUSION_RULE,
        "edge_assignment_policy_version": EDGE_ASSIGNMENT_POLICY_VERSION,
        "boundary_source_signature": {
            "ref": sanitize_artifact_ref(args.boundary_source_ref or args.boundary_geojson),
            "sha256": boundary_sha256,
        },
        "cerr_comparison_source_signature": (
            {
                "ref": sanitize_artifact_ref(args.cerr_source_ref),
                "sha256": cerr_sha256,
            }
            if args.cerr_comparison_geojson
            else None
        ),
        "business_source_signature": {
            "ref": sanitize_artifact_ref(args.business_source_ref or args.businesses_parquet),
        },
        "crs_assumptions": {
            "source_boundary": SOURCE_CRS_ASSUMPTION,
            "business_points": "lon/lat treated as WGS84 coordinates from accepted wrapped handoff",
            "stored_geometry_crs": "EPSG:4326",
            "projected_measurement_crs": PROJECTED_CRS,
        },
        "record_counts": {
            "input_business_rows": business_qa["input_row_count"],
            "inside_business_rows": business_qa["inside_boundary_count"],
            "assigned_inside_business_rows": assignment_qa["assigned_inside_business_count"],
            "unassigned_inside_business_rows": assignment_qa["unassigned_inside_business_count"],
            "candidate_assignment_tie_count": assignment_qa["candidate_assignment_tie_count"],
            "outside_business_rows": business_qa["outside_boundary_count"],
            "invalid_business_coordinate_rows": business_qa["invalid_coordinate_count"],
            "candidate_rows": candidate_count,
            "center_inside_candidate_rows_reference": generation_qa["center_inside_candidate_rows_reference"],
            "prior_center_inside_smoke_candidate_rows": generation_qa["prior_center_inside_smoke_candidate_rows"],
            "boundary_edge_candidate_rows": candidate_area_qa["boundary_edge_candidate_rows"],
            "low_clipped_area_candidate_rows": candidate_area_qa["low_clipped_area_candidate_rows"],
        },
        "boundary_qa": {
            **boundary_qa,
            "area_m2_projected": boundary_area_m2,
        },
        "cerr_comparison_qa": cerr_qa,
        "boundary_comparison": comparison,
        "business_density_signal": {
            "field": "prototype_capped_business_density_per_km2",
            "semantics": CAPPED_DENSITY_SEMANTICS,
            "inside_boundary_business_count": business_qa["inside_boundary_count"],
            "assigned_inside_business_count": assignment_qa["assigned_inside_business_count"],
            "unassigned_inside_business_count": assignment_qa["unassigned_inside_business_count"],
            "candidate_assignment_tie_count": assignment_qa["candidate_assignment_tie_count"],
        },
        "candidate_area_qa": candidate_area_qa,
        "accepted_uses": [
            "Phase 0 H3 candidate-layer plumbing for Yunusobod pilot.",
            "Limited capped business point-density prototype using only inside-boundary points.",
            "Geometry QA and downstream feature-layer dry runs with caveats preserved.",
        ],
        "blocked_uses": [
            "Final scoring or production ranking.",
            "Exhaustive competitor-density or competitor-saturation claims.",
            "Demand/activity inference from business presence alone.",
            "Production or user-facing claims before source-use and coverage status are resolved.",
        ],
        "caveats": [
            "This is not a scoring pipeline.",
            "Business counts are capped search-output density, not complete market coverage.",
            "Accepted boundary source-use status remains pilot-only pending parent/legal decision.",
        ],
    }


def build_validation(candidate_count: int, manifest: dict[str, Any]) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    if candidate_count <= 0:
        issues.append(
            {
                "severity": "blocker",
                "code": "no_candidates",
                "message": "H3 generation produced no candidate rows.",
            }
        )
    path_hits = absolute_path_hits(manifest, "manifest")
    if path_hits:
        issues.append(
            {
                "severity": "blocker",
                "code": "absolute_path_leak",
                "message": "Absolute local paths remain in manifest.",
                "examples": path_hits[:20],
            }
        )
    unassigned_inside = manifest["record_counts"]["unassigned_inside_business_rows"]
    if unassigned_inside:
        issues.append(
            {
                "severity": "blocker",
                "code": "inside_businesses_unassigned_to_boundary_overlap_candidates",
                "message": (
                    "All inside-boundary business points must be assigned by clipped H3 candidate geometry "
                    "under the boundary-overlap positive-area policy."
                ),
                "examples": [str(unassigned_inside)],
            }
        )
    if manifest["candidate_area_qa"]["non_positive_included_candidate_rows"]:
        issues.append(
            {
                "severity": "blocker",
                "code": "non_positive_included_candidate_area",
                "message": "Included H3 candidates must have non-empty positive clipped area in the projected CRS.",
                "examples": [str(manifest["candidate_area_qa"]["non_positive_included_candidate_rows"])],
            }
        )
    if candidate_count > manifest["record_counts"]["prior_center_inside_smoke_candidate_rows"]:
        issues.append(
            {
                "severity": "warning",
                "code": "candidate_count_increased_from_center_inside_smoke",
                "message": "Boundary-overlap positive-area inclusion increased the candidate count versus the prior center-inside smoke run.",
                "examples": [
                    str(manifest["record_counts"]["prior_center_inside_smoke_candidate_rows"]),
                    str(candidate_count),
                ],
            }
        )
    if manifest["record_counts"]["low_clipped_area_candidate_rows"]:
        issues.append(
            {
                "severity": "warning",
                "code": "low_clipped_area_candidate_rows",
                "message": "Some boundary-overlap candidates have low clipped-area ratios and should remain visible as edge cases.",
                "examples": [
                    str(manifest["record_counts"]["low_clipped_area_candidate_rows"]),
                    str(manifest["candidate_area_qa"]["min_clipped_area_ratio"]),
                ],
            }
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "validated_at": pd.Timestamp.now(tz=timezone.utc).replace(microsecond=0).isoformat(),
        "ok": not any(issue["severity"] == "blocker" for issue in issues),
        "issue_counts": {
            "blockers": sum(1 for issue in issues if issue["severity"] == "blocker"),
            "warnings": sum(1 for issue in issues if issue["severity"] == "warning"),
        },
        "issues": issues,
        "gates": {
            "candidate_count_positive": candidate_count > 0,
            "manifest_path_hygiene": not path_hits,
            "geo_artifact_type": "geoparquet",
            "not_scoring": True,
            "capped_density_labeled": True,
            "candidate_inclusion_rule": manifest["candidate_inclusion_rule"],
            "edge_assignment_policy_version": manifest["edge_assignment_policy_version"],
            "included_candidate_clipped_area_positive": not manifest["candidate_area_qa"][
                "non_positive_included_candidate_rows"
            ],
            "all_inside_businesses_assigned_to_candidates": unassigned_inside == 0,
            "candidate_assignment_tie_count": manifest["record_counts"]["candidate_assignment_tie_count"],
            "low_clipped_area_candidate_rows": manifest["record_counts"]["low_clipped_area_candidate_rows"],
            "min_clipped_area_ratio": manifest["candidate_area_qa"]["min_clipped_area_ratio"],
        },
    }


def candidate_area_qa(rows: list[dict[str, Any]]) -> dict[str, Any]:
    clipped_areas = [float(row["area_m2_projected"]) for row in rows]
    clipped_ratios = [float(row["clipped_area_ratio"]) for row in rows]
    return {
        "non_positive_included_candidate_rows": sum(1 for area in clipped_areas if area <= 0),
        "min_clipped_area_m2": min(clipped_areas) if clipped_areas else None,
        "min_clipped_area_ratio": min(clipped_ratios) if clipped_ratios else None,
        "low_clipped_area_candidate_rows": sum(
            1 for ratio in clipped_ratios if ratio < BOUNDARY_EDGE_RATIO_THRESHOLD
        ),
        "boundary_edge_candidate_rows": sum(1 for row in rows if row["boundary_edge_flag"]),
        "anchor_outside_boundary_candidate_rows": sum(
            1 for row in rows if not row["anchor_inside_boundary_flag"]
        ),
    }


def build_candidate_layer(args: argparse.Namespace) -> dict[str, Any]:
    if args.h3_resolution < 0 or args.h3_resolution > 15:
        raise CandidateLayerError("--h3-resolution must be between 0 and 15.")

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    boundary, boundary_qa = normalize_polygonal_geojson(args.boundary_geojson)
    boundary_sha256 = file_sha256(args.boundary_geojson)
    boundary_area = projected_area_m2(boundary)

    cerr_boundary = None
    cerr_qa = None
    cerr_sha256 = None
    if args.cerr_comparison_geojson:
        cerr_boundary, cerr_qa = normalize_polygonal_geojson(args.cerr_comparison_geojson)
        cerr_sha256 = file_sha256(args.cerr_comparison_geojson)

    inside_businesses, business_points, business_qa = load_business_points(args.businesses_parquet, boundary)
    rows, geometries, generation_qa, assignment_qa = build_candidate_rows(
        boundary, business_points, args.h3_resolution, args.district_code, cerr_boundary
    )
    area_qa = candidate_area_qa(rows)
    comparison = boundary_comparison(boundary, cerr_boundary)
    manifest = build_manifest(
        args=args,
        boundary_sha256=boundary_sha256,
        cerr_sha256=cerr_sha256,
        boundary_qa=boundary_qa,
        cerr_qa=cerr_qa,
        business_qa=business_qa,
        generation_qa=generation_qa,
        assignment_qa=assignment_qa,
        candidate_area_qa=area_qa,
        candidate_count=len(rows),
        boundary_area_m2=boundary_area,
        comparison=comparison,
    )
    validation = build_validation(len(rows), manifest)
    if not validation["ok"]:
        return {
            "ok": False,
            "issues": validation["issues"],
            "record_counts": manifest["record_counts"],
        }

    candidates_path = output_dir / candidates_filename(args.h3_resolution)
    write_geoparquet(candidates_path, rows, geometries)
    write_json(output_dir / "manifest.json", manifest)
    write_json(output_dir / "validation.json", validation)

    return {
        "ok": True,
        "output_dir": str(output_dir),
        "output_artifacts": manifest["output_artifacts"],
        "record_counts": manifest["record_counts"],
        "inside_business_sample_count": int(len(inside_businesses)),
        "issues": validation["issues"],
    }


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        result = build_candidate_layer(args)
    except CandidateLayerError as exc:
        result = {
            "ok": False,
            "issues": [
                {
                    "severity": "blocker",
                    "code": "candidate_layer_error",
                    "message": str(exc),
                }
            ],
        }

    if args.print_json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        status = "ok" if result.get("ok") else "failed"
        print(f"Yunusobod H3 candidate layer {status}")
        counts = result.get("record_counts")
        if counts:
            print(f"  candidates: {counts['candidate_rows']}")
            print(f"  input businesses: {counts['input_business_rows']}")
            print(f"  inside-boundary businesses: {counts['inside_business_rows']}")
        for issue in result.get("issues", [])[:20]:
            print(f"  [{issue['severity']}] {issue['code']}: {issue['message']}")

    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
