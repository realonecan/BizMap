from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pyarrow.parquet as pq
from shapely.geometry import LineString, Point, Polygon

from tools.processing import osm_missing_layers_handoff as handoff


def write_layer(path: Path, rows: list[dict]) -> None:
    gdf = gpd.GeoDataFrame(rows, crs="EPSG:4326")
    gdf.to_file(path, driver="GeoJSON")


def source_row(source_feature_id: str, osm_id: str, geometry, raw_category_value: str = "test") -> dict:
    return {
        "source_feature_id": source_feature_id,
        "osm_type": "way",
        "osm_id": osm_id,
        "source_tags_json": json.dumps({"id": osm_id, "name": source_feature_id}, sort_keys=True),
        "raw_category_key": "amenity",
        "raw_category_value": raw_category_value,
        "source_family": "openstreetmap_like",
        "source_signature": "local_osm_pipeline/",
        "extract_scope": "tashkent_city_boundary",
        "source_use_status": "unresolved_for_production",
        "geometry": geometry,
    }


def write_inputs(tmp_path: Path) -> Path:
    input_dir = tmp_path / "input"
    input_dir.mkdir()
    write_layer(
        input_dir / "osm_roads_full_tags_tashkent.geojson",
        [
            source_row("way/r1", "r1", LineString([(69.20, 41.30), (69.21, 41.31)]), "residential"),
            source_row(
                "way/r2",
                "r2",
                Polygon([(69.22, 41.32), (69.221, 41.32), (69.221, 41.321), (69.22, 41.321), (69.22, 41.32)]),
                "service",
            ),
        ],
    )
    write_layer(
        input_dir / "osm_buildings_full_tags_tashkent.geojson",
        [
            source_row(
                "way/b1",
                "b1",
                Polygon([(69.23, 41.33), (69.231, 41.33), (69.231, 41.331), (69.23, 41.331), (69.23, 41.33)]),
                "yes",
            ),
            source_row("node/b2", "b2", Point(69.24, 41.34), "yes"),
        ],
    )
    write_layer(input_dir / "osm_pois_tashkent.geojson", [source_row("node/p1", "p1", Point(69.25, 41.35), "restaurant")])
    write_layer(
        input_dir / "osm_pedestrian_infrastructure_tashkent.geojson",
        [source_row("way/ped1", "ped1", LineString([(69.26, 41.36), (69.27, 41.37)]), "footway")],
    )
    write_layer(
        input_dir / "osm_parking_tashkent.geojson",
        [source_row("node/park1", "park1", Point(69.28, 41.38), "nan")],
    )
    write_layer(
        input_dir / "osm_road_intersections_tashkent.geojson",
        [
            {
                "intersection_id": "i1",
                "source_road_refs_json": json.dumps(["way/r1", "way/r2"]),
                "degree_count": 2,
                "road_class_summary_json": json.dumps(["residential", "service"]),
                "derivation_source": "osm_roads_full_tags_tashkent.geojson",
                "derivation_algorithm": "shared_projected_vertex_cluster_v1",
                "tolerance_m": 1.0,
                "metric_crs": "EPSG:32642",
                "source_family": "openstreetmap_like",
                "source_signature": "local_osm_pipeline/",
                "extract_scope": "tashkent_city_boundary",
                "source_use_status": "unresolved_for_production",
                "geometry": Point(69.205, 41.305),
            }
        ],
    )
    return input_dir


def run_handoff(tmp_path: Path) -> Path:
    input_dir = write_inputs(tmp_path)
    output_dir = tmp_path / "out"
    code = handoff.main(
        [
            "--input-dir",
            str(input_dir),
            "--output-dir",
            str(output_dir),
            "--wrapper-run-id",
            "test-osm-missing-wrapper",
        ]
    )
    assert code == 0
    return output_dir


def all_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from all_strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from all_strings(child)


def test_missing_layers_handoff_writes_six_geoparquets_manifest_and_validation(tmp_path: Path) -> None:
    output_dir = run_handoff(tmp_path)
    expected_outputs = {
        "raw_roads.geoparquet",
        "raw_buildings.geoparquet",
        "raw_pois.geoparquet",
        "raw_pedestrian_infrastructure.geoparquet",
        "raw_parking.geoparquet",
        "raw_road_intersections.geoparquet",
    }

    for filename in expected_outputs:
        path = output_dir / filename
        assert path.exists()
        assert b"geo" in (pq.read_metadata(path).metadata or {})

    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    assert validation["ok"] is True
    assert manifest["record_counts"] == {
        "raw_roads": 2,
        "raw_buildings": 2,
        "raw_pois": 1,
        "raw_pedestrian_infrastructure": 1,
        "raw_parking": 1,
        "raw_road_intersections": 1,
    }
    assert set(manifest["output_artifacts"]) >= {
        "raw_roads",
        "raw_buildings",
        "raw_pois",
        "raw_pedestrian_infrastructure",
        "raw_parking",
        "raw_road_intersections",
    }
    assert validation["gates"]["source_tags_preserved_for_source_layers"] is True
    assert validation["issue_counts"]["warnings"] == 4


def test_missing_layers_handoff_preserves_tags_and_derivation_semantics(tmp_path: Path) -> None:
    output_dir = run_handoff(tmp_path)
    roads = gpd.read_parquet(output_dir / "raw_roads.geoparquet")
    intersections = gpd.read_parquet(output_dir / "raw_road_intersections.geoparquet")

    assert set(roads["source_signature"]) == {handoff.SOURCE_SIGNATURE}
    assert set(roads["raw_tags_preserved"]) == {True}
    assert set(roads["source_tag_payload_status"]) == {"preserved_in_source_tags_json"}
    assert roads["raw_record_hash"].nunique() == len(roads)
    assert roads["raw_record_hash_status"].unique().tolist() == ["generated_by_wrapper"]
    assert set(intersections["raw_tags_preserved"]) == {False}
    assert set(intersections["derivation_semantics"]) == {handoff.INTERSECTION_PROXY_SEMANTICS}


def test_missing_layers_manifest_and_records_do_not_leak_absolute_paths(tmp_path: Path) -> None:
    output_dir = run_handoff(tmp_path)
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    pois = gpd.read_parquet(output_dir / "raw_pois.geoparquet")

    strings = list(all_strings(manifest)) + list(all_strings(validation))
    strings.extend(str(value) for value in pois.drop(columns=["geometry"]).to_numpy().ravel())

    drive_users = "C:" + "\\Users"
    slash_users = "C:" + "/Users"
    assert not any(str(tmp_path) in value for value in strings)
    assert not any(drive_users in value or slash_users in value for value in strings)
    assert any("local_osm_pipeline/" in value for value in strings)


def test_missing_expected_input_blocks_handoff(tmp_path: Path) -> None:
    input_dir = write_inputs(tmp_path)
    (input_dir / "osm_parking_tashkent.geojson").unlink()
    output_dir = tmp_path / "out"

    code = handoff.main(["--input-dir", str(input_dir), "--output-dir", str(output_dir)])

    assert code == 2
    assert not output_dir.exists()


def test_duplicate_source_ids_block_handoff(tmp_path: Path) -> None:
    input_dir = write_inputs(tmp_path)
    roads = gpd.read_file(input_dir / "osm_roads_full_tags_tashkent.geojson")
    roads.loc[1, "source_feature_id"] = roads.loc[0, "source_feature_id"]
    roads.to_file(input_dir / "osm_roads_full_tags_tashkent.geojson", driver="GeoJSON")

    code = handoff.main(["--input-dir", str(input_dir), "--output-dir", str(tmp_path / "out")])

    assert code == 2


def test_raw_record_hash_generation_is_deterministic() -> None:
    first = {
        "properties": {"source_feature_id": "way/1", "osm_id": "1"},
        "geometry": {"type": "Point", "coordinates": [69.2, 41.3]},
    }
    second = {
        "geometry": {"coordinates": [69.2, 41.3], "type": "Point"},
        "properties": {"osm_id": "1", "source_feature_id": "way/1"},
    }

    assert handoff.raw_record_hash(first) == handoff.raw_record_hash(second)
