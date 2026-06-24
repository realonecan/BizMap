from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import h3
import pandas as pd
import pyarrow.parquet as pq
from shapely.geometry import Point, Polygon, mapping

from tools.processing.yunusobod_h3_candidates import build_candidate_layer, parse_args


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
    assert {"zone_id", "h3_index", "anchor_lon", "anchor_lat", "cell_geometry_wkt", "cell_geometry_clipped_wkt"}.issubset(
        candidates.columns
    )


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
