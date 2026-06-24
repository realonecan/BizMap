from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import h3
import pandas as pd
import pyarrow.parquet as pq
from shapely.geometry import Point, Polygon, mapping

from tools.processing.yunusobod_h3_candidates import (
    assign_business_points_to_candidates,
    build_candidate_layer,
    h3_cell_polygon,
    parse_args,
)


def write_geojson(path: Path, geometry: Polygon) -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"name": "synthetic"},
                "geometry": mapping(geometry),
            }
        ],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def center_inside_cells(boundary: Polygon, resolution: int) -> list[str]:
    cells = h3.geo_to_cells(boundary.__geo_interface__, resolution)
    output = []
    for cell in cells:
        lat, lon = h3.cell_to_latlng(cell)
        if boundary.covers(Point(lon, lat)):
            output.append(cell)
    return sorted(output)


def write_businesses(path: Path, boundary: Polygon, resolution: int) -> list[str]:
    cells = center_inside_cells(boundary, resolution)
    assert len(cells) >= 2
    lat_0, lon_0 = h3.cell_to_latlng(cells[0])
    lat_1, lon_1 = h3.cell_to_latlng(cells[1])
    businesses = pd.DataFrame(
        [
            {
                "business_id": "inside-1",
                "lon": lon_0,
                "lat": lat_0,
                "is_capped_export": True,
                "coverage_semantics": "fresh_controlled_capped_export_not_exhaustive_district_coverage",
            },
            {
                "business_id": "inside-2",
                "lon": lon_1,
                "lat": lat_1,
                "is_capped_export": True,
                "coverage_semantics": "fresh_controlled_capped_export_not_exhaustive_district_coverage",
            },
            {
                "business_id": "outside",
                "lon": 69.45,
                "lat": 41.45,
                "is_capped_export": True,
                "coverage_semantics": "fresh_controlled_capped_export_not_exhaustive_district_coverage",
            },
        ]
    )
    businesses.to_parquet(path, index=False)
    return cells


def run_tool(tmp_path: Path, extra_args: list[str] | None = None) -> dict:
    boundary = Polygon(
        [
            (69.24, 41.32),
            (69.30, 41.32),
            (69.30, 41.37),
            (69.24, 41.37),
            (69.24, 41.32),
        ]
    )
    boundary_path = tmp_path / "boundary.geojson"
    businesses_path = tmp_path / "raw_businesses.parquet"
    output_dir = tmp_path / "out"
    write_geojson(boundary_path, boundary)
    write_businesses(businesses_path, boundary, 9)

    argv = [
        "--boundary-geojson",
        str(boundary_path),
        "--businesses-parquet",
        str(businesses_path),
        "--output-dir",
        str(output_dir),
        "--h3-resolution",
        "9",
    ]
    if extra_args:
        argv.extend(extra_args)
    args = parse_args(argv)
    result = build_candidate_layer(args)
    assert result["ok"] is True
    return result


def test_builds_geoparquet_candidates_with_capped_density(tmp_path: Path) -> None:
    result = run_tool(tmp_path)
    output_dir = Path(result["output_dir"])

    candidates_path = output_dir / "yunusobod_h3_res9_candidates.geoparquet"
    assert candidates_path.exists()
    assert b"geo" in (pq.read_metadata(candidates_path).metadata or {})

    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    candidates = gpd.read_parquet(candidates_path)

    assert validation["ok"] is True
    assert manifest["h3_resolution"] == 9
    assert manifest["record_counts"]["input_business_rows"] == 3
    assert manifest["record_counts"]["inside_business_rows"] == 2
    assert manifest["record_counts"]["candidate_rows"] == len(candidates)
    assert candidates.crs.to_string() == "EPSG:4326"
    assert candidates["capped_business_count"].sum() == 2
    assert set(candidates["business_density_signal_semantics"]) == {
        "capped_search_output_density_prototype_not_exhaustive_competitor_density"
    }
    assert set(candidates["candidate_inclusion_rule"]) == {"boundary_overlap_positive_area"}
    assert set(candidates["edge_assignment_policy_version"]) == {"h3_edge_assignment_policy.v0.1"}
    assert {"anchor_inside_boundary_flag", "full_cell_intersects_boundary_flag"}.issubset(candidates.columns)
    assert {"zone_id", "h3_index", "anchor_lon", "anchor_lat", "cell_geometry_wkt", "cell_geometry_clipped_wkt"}.issubset(
        candidates.columns
    )
    assert validation["gates"]["all_inside_businesses_assigned_to_candidates"] is True
    assert validation["gates"]["candidate_inclusion_rule"] == "boundary_overlap_positive_area"


def test_manifest_uses_sanitized_refs_not_absolute_paths(tmp_path: Path) -> None:
    result = run_tool(tmp_path)
    manifest_text = (Path(result["output_dir"]) / "manifest.json").read_text(encoding="utf-8")

    assert str(tmp_path) not in manifest_text
    assert "<outside-repo-temp-output>/raw_businesses.parquet" in manifest_text


def test_rejects_unlabeled_non_capped_business_parquet(tmp_path: Path) -> None:
    boundary = Polygon(
        [
            (69.24, 41.32),
            (69.26, 41.32),
            (69.26, 41.34),
            (69.24, 41.34),
            (69.24, 41.32),
        ]
    )
    boundary_path = tmp_path / "boundary.geojson"
    businesses_path = tmp_path / "raw_businesses.parquet"
    write_geojson(boundary_path, boundary)
    pd.DataFrame([{"business_id": "inside", "lon": 69.25, "lat": 41.33}]).to_parquet(businesses_path, index=False)

    args = parse_args(
        [
            "--boundary-geojson",
            str(boundary_path),
            "--businesses-parquet",
            str(businesses_path),
            "--output-dir",
            str(tmp_path / "out"),
        ]
    )

    try:
        build_candidate_layer(args)
    except Exception as exc:
        assert "is_capped_export" in str(exc)
    else:
        raise AssertionError("Expected missing capped semantics to block candidate layer generation")


def test_boundary_overlap_includes_cell_with_center_outside_and_assigns_inside_point(tmp_path: Path) -> None:
    target_cell = h3.latlng_to_cell(41.33, 69.25, 9)
    target_polygon = h3_cell_polygon(target_cell)
    target_center_lat, target_center_lon = h3.cell_to_latlng(target_cell)
    target_center = Point(target_center_lon, target_center_lat)

    boundary = None
    point = None
    for lon, lat, *_ in target_polygon.exterior.coords[:-1]:
        candidate_boundary = Point(lon, lat).buffer(0.00012, cap_style=3)
        clipped = target_polygon.intersection(candidate_boundary)
        if not clipped.is_empty and clipped.area > 0 and not candidate_boundary.covers(target_center):
            candidate_point = clipped.representative_point()
            if candidate_boundary.covers(candidate_point) and target_polygon.covers(candidate_point):
                boundary = candidate_boundary
                point = candidate_point
                break

    assert boundary is not None
    assert point is not None

    boundary_path = tmp_path / "boundary.geojson"
    businesses_path = tmp_path / "raw_businesses.parquet"
    output_dir = tmp_path / "out"
    write_geojson(boundary_path, boundary)
    pd.DataFrame(
        [
            {
                "business_id": "inside-sliced-edge",
                "lon": point.x,
                "lat": point.y,
                "is_capped_export": True,
            }
        ]
    ).to_parquet(businesses_path, index=False)

    args = parse_args(
        [
            "--boundary-geojson",
            str(boundary_path),
            "--businesses-parquet",
            str(businesses_path),
            "--output-dir",
            str(output_dir),
            "--h3-resolution",
            "9",
        ]
    )
    result = build_candidate_layer(args)
    assert result["ok"] is True

    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    candidates = gpd.read_parquet(output_dir / "yunusobod_h3_res9_candidates.geoparquet")
    assigned = candidates.loc[candidates["capped_business_count"] == 1]

    assert manifest["record_counts"]["inside_business_rows"] == 1
    assert manifest["record_counts"]["assigned_inside_business_rows"] == 1
    assert manifest["record_counts"]["unassigned_inside_business_rows"] == 0
    assert validation["gates"]["all_inside_businesses_assigned_to_candidates"] is True
    assert target_cell in set(candidates["h3_index"])
    assert assigned.iloc[0]["h3_index"] == target_cell
    assert bool(assigned.iloc[0]["anchor_inside_boundary_flag"]) is False
    assert bool(assigned.iloc[0]["boundary_edge_flag"]) is True


def test_exact_coverage_tie_assigns_lexicographically_smallest_candidate_once() -> None:
    rows = [
        {"h3_index": "b-cell", "area_m2_projected": 1_000_000.0},
        {"h3_index": "a-cell", "area_m2_projected": 1_000_000.0},
    ]
    geometries = [
        Polygon([(0, 0), (2, 0), (2, 2), (0, 2)]),
        Polygon([(1, 0), (3, 0), (3, 2), (1, 2)]),
    ]

    assignment = assign_business_points_to_candidates(rows, geometries, [Point(1.5, 1)])

    assert assignment["assigned_inside_business_count"] == 1
    assert assignment["unassigned_inside_business_count"] == 0
    assert assignment["candidate_assignment_tie_count"] == 1
    assert rows[0]["capped_business_count"] == 0
    assert rows[1]["capped_business_count"] == 1
