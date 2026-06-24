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
SCHEMA_VERSION = "yunusobod_h3_candidate_layer.v0.1"
BOUNDARY_SOURCE_SIGNATURE = "geo/toshkent shahri/yunusobod-tumani.geojson"
BUSINESS_SOURCE_SIGNATURE = "<outside-repo-temp-output>/raw_businesses.parquet"
BOUNDARY_EDGE_RATIO_THRESHOLD = 0.995
BOUNDARY_DISAGREEMENT_RATIO_THRESHOLD = 0.001
CAPPED_DENSITY_SEMANTICS = "capped_search_output_density_prototype_not_exhaustive_competitor_density"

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


def generate_center_inside_cells(boundary: Any, resolution: int) -> list[str]:
    import h3

    cells = h3.geo_to_cells(boundary.__geo_interface__, resolution)
    center_inside = []
    for cell in cells:
        lon, lat = h3_cell_anchor(cell)
        if boundary.covers(Point(lon, lat)):
            center_inside.append(cell)
    return sorted(center_inside)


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
) -> tuple[list[dict[str, Any]], list[Any]]:
    rows: list[dict[str, Any]] = []
    geometries: list[Any] = []
    cerr_symdiff = boundary.symmetric_difference(cerr_boundary) if cerr_boundary is not None else None

    for h3_index in generate_center_inside_cells(boundary, resolution):
        full_cell = h3_cell_polygon(h3_index)
        clipped_cell = full_cell.intersection(boundary)
        if clipped_cell.is_empty:
            continue

        full_area = projected_area_m2(full_cell)
        clipped_area = projected_area_m2(clipped_cell)
        clipped_ratio = clipped_area / full_area if full_area else 0.0
        lon, lat = h3_cell_anchor(h3_index)
        capped_count = sum(1 for point in business_points if clipped_cell.covers(point))
        density = capped_count / (clipped_area / 1_000_000.0) if clipped_area > 0 else None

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
                "cell_geometry_wkt": full_cell.wkt,
                "cell_geometry_clipped_wkt": clipped_cell.wkt,
                "area_m2_projected": clipped_area,
                "full_cell_area_m2_projected": full_area,
                "clipped_area_ratio": clipped_ratio,
                "boundary_edge_flag": clipped_ratio < BOUNDARY_EDGE_RATIO_THRESHOLD,
                "boundary_disagreement_flag": disagreement_flag,
                "boundary_disagreement_area_ratio": disagreement_ratio,
                "capped_business_count": capped_count,
                "prototype_capped_business_density_per_km2": density,
                "business_density_signal_semantics": CAPPED_DENSITY_SEMANTICS,
                "source_coverage_caveat": "Yandex-like source is capped and not exhaustive district coverage.",
            }
        )
        geometries.append(clipped_cell)

    return rows, geometries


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
    assigned_inside_business_count: int,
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
            "assigned_inside_business_rows": assigned_inside_business_count,
            "unassigned_inside_business_rows": business_qa["inside_boundary_count"] - assigned_inside_business_count,
            "outside_business_rows": business_qa["outside_boundary_count"],
            "invalid_business_coordinate_rows": business_qa["invalid_coordinate_count"],
            "candidate_rows": candidate_count,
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
            "assigned_inside_business_count": assigned_inside_business_count,
            "unassigned_inside_business_count": business_qa["inside_boundary_count"] - assigned_inside_business_count,
        },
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
                "severity": "warning",
                "code": "inside_businesses_unassigned_to_center_inside_candidates",
                "message": (
                    "Some inside-boundary business points fall in H3 edge cells whose centers are outside "
                    "the accepted boundary, so they are not counted by any center-inside candidate cell."
                ),
                "examples": [str(unassigned_inside)],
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
            "all_inside_businesses_assigned_to_candidates": unassigned_inside == 0,
        },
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
    rows, geometries = build_candidate_rows(boundary, business_points, args.h3_resolution, args.district_code, cerr_boundary)
    assigned_inside_business_count = int(sum(row["capped_business_count"] for row in rows))
    comparison = boundary_comparison(boundary, cerr_boundary)
    manifest = build_manifest(
        args=args,
        boundary_sha256=boundary_sha256,
        cerr_sha256=cerr_sha256,
        boundary_qa=boundary_qa,
        cerr_qa=cerr_qa,
        business_qa=business_qa,
        assigned_inside_business_count=assigned_inside_business_count,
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
