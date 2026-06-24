from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pyarrow.parquet as pq
from shapely.geometry import LineString, Polygon

from tools.processing import osm_raw_handoff as handoff


def write_inputs(tmp_path: Path) -> tuple[Path, Path]:
    roads_path = tmp_path / "osm_roads_tashkent.geojson"
    buildings_path = tmp_path / "osm_buildings_tashkent.geojson"

    roads = gpd.GeoDataFrame(
        [
            {
                "osm_id": "r1",
                "road_type": "primary",
                "road_name": "Road One",
                "is_main_road": True,
                "geometry": LineString([(69.20, 41.30), (69.21, 41.31)]),
            },
            {
                "osm_id": "r2",
                "road_type": "service",
                "road_name": None,
                "is_main_road": False,
                "geometry": LineString([(69.22, 41.32), (69.23, 41.33)]),
            },
        ],
        crs="EPSG:4326",
    )
    buildings = gpd.GeoDataFrame(
        [
            {
                "osm_id": "b1",
                "building_type": "retail",
                "building_area_m2": 120.5,
                "geometry": Polygon(
                    [
                        (69.20, 41.30),
                        (69.201, 41.30),
                        (69.201, 41.301),
                        (69.20, 41.301),
                    ]
                ),
            },
            {
                "osm_id": "b2",
                "building_type": "apartments",
                "building_area_m2": 300.0,
                "geometry": Polygon(
                    [
                        (69.22, 41.32),
                        (69.221, 41.32),
                        (69.221, 41.321),
                        (69.22, 41.321),
                    ]
                ),
            },
        ],
        crs="EPSG:4326",
    )
    roads.to_file(roads_path, driver="GeoJSON")
    buildings.to_file(buildings_path, driver="GeoJSON")
    return roads_path, buildings_path


def run_handoff(tmp_path: Path) -> Path:
    roads_path, buildings_path = write_inputs(tmp_path)
    output_dir = tmp_path / "out"
    code = handoff.main(
        [
            "--roads-geojson",
            str(roads_path),
            "--buildings-geojson",
            str(buildings_path),
            "--output-dir",
            str(output_dir),
            "--wrapper-run-id",
            "test-osm-wrapper",
            "--source-freshness",
            "2026-05-23T09:33:14Z",
        ]
    )
    assert code == 0
    return output_dir


def test_osm_handoff_writes_geoparquet_manifest_and_visible_limitations(tmp_path: Path) -> None:
    output_dir = run_handoff(tmp_path)
    roads_path = output_dir / "raw_roads.geoparquet"
    buildings_path = output_dir / "raw_buildings.geoparquet"

    assert roads_path.exists()
    assert buildings_path.exists()
    assert b"geo" in (pq.read_metadata(roads_path).metadata or {})
    assert b"geo" in (pq.read_metadata(buildings_path).metadata or {})

    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    roads = gpd.read_parquet(roads_path)
    buildings = gpd.read_parquet(buildings_path)

    assert validation["ok"] is True
    assert validation["gates"]["raw_tags_preserved"] is False
    assert manifest["record_counts"] == {"roads": 2, "buildings": 2}
    assert manifest["raw_tag_payload_status"] == "not_preserved_in_simplified_pipeline_outputs"
    assert "raw_pois" in manifest["disabled_raw_datasets"]
    assert set(roads["source_signature"]) == {handoff.SOURCE_SIGNATURE}
    assert set(buildings["source_signature"]) == {handoff.SOURCE_SIGNATURE}
    assert set(roads["raw_tags_preserved"]) == {False}
    assert set(buildings["raw_tags_preserved"]) == {False}
    assert set(roads["road_access_semantics_status"]) == {"not_available_in_simplified_output"}
    assert set(buildings["building_use_semantics_status"]) == {"simplified_proxy_only"}
    assert roads["raw_record_hash"].nunique() == 2
    assert buildings["raw_record_hash"].nunique() == 2


def test_manifest_and_records_do_not_leak_absolute_paths(tmp_path: Path) -> None:
    output_dir = run_handoff(tmp_path)
    manifest_text = (output_dir / "manifest.json").read_text(encoding="utf-8")
    validation_text = (output_dir / "validation.json").read_text(encoding="utf-8")
    roads = gpd.read_parquet(output_dir / "raw_roads.geoparquet")

    assert str(tmp_path) not in manifest_text
    assert str(tmp_path) not in validation_text
    assert "local_osm_pipeline/osm_roads_tashkent.geojson" in manifest_text
    assert not any(str(tmp_path) in str(value) for value in roads.drop(columns=["geometry"]).to_numpy().ravel())


def test_missing_required_road_column_blocks_handoff(tmp_path: Path) -> None:
    roads_path, buildings_path = write_inputs(tmp_path)
    roads = gpd.read_file(roads_path).drop(columns=["road_type"])
    roads.to_file(roads_path, driver="GeoJSON")

    code = handoff.main(
        [
            "--roads-geojson",
            str(roads_path),
            "--buildings-geojson",
            str(buildings_path),
            "--output-dir",
            str(tmp_path / "out"),
        ]
    )

    assert code == 2
    assert not (tmp_path / "out" / "raw_roads.geoparquet").exists()


def test_raw_record_hash_uses_source_row_not_wrapper_fields() -> None:
    source = {"properties": {"osm_id": "1", "road_type": "primary"}, "geometry": {"type": "LineString"}}
    with_wrapper = dict(source)
    with_wrapper["raw_record_ref"] = "local_osm_pipeline/file.geojson#/features/0"

    assert handoff.raw_record_hash(source) == handoff.raw_record_hash(
        {"geometry": {"type": "LineString"}, "properties": {"road_type": "primary", "osm_id": "1"}}
    )
    assert handoff.raw_record_hash(source) != handoff.raw_record_hash(with_wrapper)
