from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyarrow.parquet as pq
from shapely.geometry import LineString, Point, Polygon

from tools.processing import yunusobod_feature_layer_dry_run as feature_layer


def square(lon: float, lat: float, delta: float = 0.0015) -> Polygon:
    return Polygon(
        [
            (lon - delta, lat - delta),
            (lon + delta, lat - delta),
            (lon + delta, lat + delta),
            (lon - delta, lat + delta),
            (lon - delta, lat - delta),
        ]
    )


def write_geoparquet(path: Path, rows: list[dict], geometries: list) -> None:
    gdf = gpd.GeoDataFrame(rows, geometry=geometries, crs="EPSG:4326")
    gdf.to_parquet(path, index=False, schema_version="1.0.0")


def write_inputs(tmp_path: Path, *, missing_candidate_column: bool = False) -> dict[str, Path]:
    paths = {
        "candidates": tmp_path / "h3_candidates.geoparquet",
        "yandex": tmp_path / "raw_businesses.parquet",
        "roads": tmp_path / "raw_roads.geoparquet",
        "buildings": tmp_path / "raw_buildings.geoparquet",
        "pois": tmp_path / "raw_pois.geoparquet",
        "pedestrian": tmp_path / "raw_pedestrian.geoparquet",
        "parking": tmp_path / "raw_parking.geoparquet",
        "intersections": tmp_path / "raw_intersections.geoparquet",
        "mahallas": tmp_path / "raw_mahallas.geoparquet",
        "stats": tmp_path / "raw_social_stats.parquet",
    }

    candidate_rows = [
        {
            "zone_id": "zone-1",
            "h3_index": "h3-1",
            "h3_resolution": 9,
            "district_code": "1726266",
            "anchor_lon": 69.2500,
            "anchor_lat": 41.3300,
            "area_m2_projected": 100000.0,
            "clipped_area_ratio": 1.0,
            "boundary_edge_flag": False,
            "boundary_disagreement_flag": False,
            "boundary_disagreement_area_ratio": 0.0,
            "anchor_inside_boundary_flag": True,
            "candidate_inclusion_rule": "boundary_overlap_positive_area",
            "capped_business_count": 1,
            "prototype_capped_business_density_per_km2": 10.0,
        },
        {
            "zone_id": "zone-2",
            "h3_index": "h3-2",
            "h3_resolution": 9,
            "district_code": "1726266",
            "anchor_lon": 69.2700,
            "anchor_lat": 41.3300,
            "area_m2_projected": 100000.0,
            "clipped_area_ratio": 0.2,
            "boundary_edge_flag": True,
            "boundary_disagreement_flag": True,
            "boundary_disagreement_area_ratio": 0.05,
            "anchor_inside_boundary_flag": True,
            "candidate_inclusion_rule": "boundary_overlap_positive_area",
            "capped_business_count": 0,
            "prototype_capped_business_density_per_km2": 0.0,
        },
    ]
    if missing_candidate_column:
        for row in candidate_rows:
            row.pop("anchor_lat")
    write_geoparquet(paths["candidates"], candidate_rows, [square(69.2500, 41.3300), square(69.2700, 41.3300)])

    pd.DataFrame(
        [
            {"business_id": "inside-1", "lon": 69.2500, "lat": 41.3300, "is_capped_export": True},
            {"business_id": "inside-2", "lon": 69.2700, "lat": 41.3300, "is_capped_export": True},
            # Within 500m of zone-1 anchor, but outside the candidate-covered boundary.
            {"business_id": "bbox-leak", "lon": 69.2530, "lat": 41.3300, "is_capped_export": True},
        ]
    ).to_parquet(paths["yandex"], index=False)

    source_base = {
        "raw_record_hash": "hash",
        "source_feature_id": "feature",
        "osm_id": "1",
        "source_tags_json": "{}",
    }
    write_geoparquet(
        paths["roads"],
        [
            {**source_base, "raw_record_hash": "road-line", "highway_raw": "primary"},
            {**source_base, "raw_record_hash": "road-poly", "source_feature_id": "road-poly", "osm_id": "2", "highway_raw": "service"},
        ],
        [LineString([(69.247, 41.330), (69.253, 41.330)]), square(69.2500, 41.3300, 0.0003)],
    )
    write_geoparquet(
        paths["buildings"],
        [
            {**source_base, "raw_record_hash": "building-poly"},
            {**source_base, "raw_record_hash": "building-point", "source_feature_id": "building-point", "osm_id": "3"},
        ],
        [square(69.2500, 41.3300, 0.0002), Point(69.2501, 41.3301)],
    )
    write_geoparquet(
        paths["pois"],
        [
            {**source_base, "raw_record_hash": "poi-food", "anchor_bucket_raw": "food_and_drink_anchor"},
            {**source_base, "raw_record_hash": "poi-retail", "source_feature_id": "poi-retail", "osm_id": "4", "anchor_bucket_raw": "retail_anchor"},
        ],
        [Point(69.2500, 41.3300), Point(69.2700, 41.3300)],
    )
    write_geoparquet(
        paths["pedestrian"],
        [
            {
                **source_base,
                "raw_record_hash": "ped-line",
                "highway_raw": "footway",
                "footway_raw": None,
                "crossing_raw": None,
                "raw_category_value": "footway",
            },
            {
                **source_base,
                "raw_record_hash": "ped-crossing",
                "source_feature_id": "ped-crossing",
                "osm_id": "5",
                "highway_raw": "crossing",
                "footway_raw": "crossing",
                "crossing_raw": "zebra",
                "raw_category_value": "crossing",
            },
        ],
        [LineString([(69.249, 41.329), (69.251, 41.331)]), Point(69.2500, 41.3300)],
    )
    write_geoparquet(
        paths["parking"],
        [
            {**source_base, "raw_record_hash": "parking-poly", "raw_category_value": "parking"},
            {
                **source_base,
                "raw_record_hash": "parking-unknown",
                "source_feature_id": "parking-unknown",
                "osm_id": "6",
                "raw_category_value": None,
            },
        ],
        [square(69.2500, 41.3300, 0.0002), Point(69.2500, 41.3300)],
    )
    write_geoparquet(
        paths["intersections"],
        [{"intersection_id": "i-1", "raw_record_hash": "intersection"}],
        [Point(69.2500, 41.3300)],
    )
    write_geoparquet(
        paths["mahallas"],
        [
            {"stir": "m-null", "mahalla_id": "mahalla-null", "mahalla_name_source": "Null Mahalla"},
            {"stir": "m-values", "mahalla_id": "mahalla-values", "mahalla_name_source": "Value Mahalla"},
        ],
        [square(69.2500, 41.3300, 0.004), square(69.2700, 41.3300, 0.004)],
    )
    pd.DataFrame(
        [
            {
                "stir": "m-null",
                "population": None,
                "active_businesses": 100,
                "poor_families": 5,
                "unemployed": 7,
                "problem_loans": 2,
                "rating_score_kpi": None,
            },
            {
                "stir": "m-values",
                "population": 1000,
                "active_businesses": 200,
                "poor_families": 10,
                "unemployed": 8,
                "problem_loans": 3,
                "rating_score_kpi": 60.0,
            },
        ]
    ).to_parquet(paths["stats"], index=False)
    return paths


def run_tool(tmp_path: Path, paths: dict[str, Path]) -> Path:
    output_dir = tmp_path / "out"
    code = feature_layer.main(
        [
            "--h3-candidates-geoparquet",
            str(paths["candidates"]),
            "--yandex-businesses-parquet",
            str(paths["yandex"]),
            "--osm-roads-geoparquet",
            str(paths["roads"]),
            "--osm-buildings-geoparquet",
            str(paths["buildings"]),
            "--osm-pois-geoparquet",
            str(paths["pois"]),
            "--osm-pedestrian-geoparquet",
            str(paths["pedestrian"]),
            "--osm-parking-geoparquet",
            str(paths["parking"]),
            "--osm-intersections-geoparquet",
            str(paths["intersections"]),
            "--raw-mahallas-geoparquet",
            str(paths["mahallas"]),
            "--raw-social-stats-parquet",
            str(paths["stats"]),
            "--output-dir",
            str(output_dir),
            "--wrapper-run-id",
            "unit-test-run",
        ]
    )
    assert code == 0
    return output_dir


def all_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from all_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from all_strings(item)


def test_feature_layer_writes_one_row_per_candidate_and_no_scoring(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    output_dir = run_tool(tmp_path, paths)
    output_path = output_dir / "yunusobod_feature_layer_dry_run.geoparquet"
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    layer = gpd.read_parquet(output_path)

    assert validation["ok"] is True
    assert b"geo" in (pq.read_metadata(output_path).metadata or {})
    assert len(layer) == 2
    assert manifest["record_counts"]["candidate_rows"] == 2
    assert manifest["record_counts"]["output_rows"] == 2
    assert not {"suitability_score", "rank", "recommendation_level"} & set(layer.columns)
    assert layer["feature_layer_status"].eq("dry_run_not_scoring").all()
    assert not layer["scorecard_ready"].astype(bool).any()


def test_yandex_bbox_leakage_is_excluded_from_candidate_and_catchment_counts(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    output_dir = run_tool(tmp_path, paths)
    layer = gpd.read_parquet(output_dir / "yunusobod_feature_layer_dry_run.geoparquet")
    zone_1 = layer.set_index("zone_id").loc["zone-1"]
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))

    assert manifest["record_counts"]["input_yandex_rows"] == 3
    assert manifest["record_counts"]["candidate_covered_rows"] == 2
    assert manifest["record_counts"]["outside_candidate_or_invalid_rows"] == 1
    assert zone_1["yandex_candidate_cell_capped_business_count_recomputed"] == 1
    assert zone_1["yandex_capped_business_count_500m"] == 1
    assert bool(zone_1["yandex_fields_are_capped_prototype_non_exhaustive"]) is True


def test_osm_geometry_exceptions_are_counted_and_skipped(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    output_dir = run_tool(tmp_path, paths)
    layer = gpd.read_parquet(output_dir / "yunusobod_feature_layer_dry_run.geoparquet")
    zone_1 = layer.set_index("zone_id").loc["zone-1"]
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    issue_codes = {issue["code"] for issue in validation["issues"]}

    assert zone_1["osm_road_line_length_m_500m"] > 0
    assert zone_1["osm_major_road_proxy_length_m_500m"] > 0
    assert zone_1["osm_road_polygon_skipped_count_500m"] == 1
    assert zone_1["osm_building_footprint_count_500m"] == 1
    assert zone_1["osm_building_non_polygon_skipped_count_500m"] == 1
    assert zone_1["osm_parking_unknown_category_helper_count_500m"] == 1
    assert "osm_road_polygon_rows_skipped" in issue_codes
    assert "osm_building_non_polygon_rows_skipped" in issue_codes


def test_social_nulls_are_preserved_and_ai_insights_not_required(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    output_dir = run_tool(tmp_path, paths)
    layer = gpd.read_parquet(output_dir / "yunusobod_feature_layer_dry_run.geoparquet").set_index("zone_id")
    zone_1 = layer.loc["zone-1"]

    assert pd.isna(zone_1["social_population_area_weighted_proxy_estimate"])
    assert pd.isna(zone_1["social_rating_score_kpi_area_weighted_proxy_estimate"])
    assert zone_1["social_active_businesses_area_weighted_proxy_estimate"] > 0
    assert bool(zone_1["social_nulls_preserved"]) is True
    assert bool(zone_1["ai_insights_required_or_read"]) is False


def test_manifest_validation_and_rows_do_not_leak_absolute_paths(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    output_dir = run_tool(tmp_path, paths)
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    layer = gpd.read_parquet(output_dir / "yunusobod_feature_layer_dry_run.geoparquet")

    strings = list(all_strings(manifest)) + list(all_strings(validation))
    for column in layer.select_dtypes(include=["object", "string"]).columns:
        strings.extend(str(value) for value in layer[column].dropna().tolist())

    assert not any(str(tmp_path) in value for value in strings)
    assert "<outside-repo-temp-output>/h3_candidates.geoparquet" in json.dumps(manifest)
    assert validation["gates"]["path_hygiene_manifest_and_rows"] is True


def test_missing_required_input_columns_block_dry_run(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path, missing_candidate_column=True)
    output_dir = tmp_path / "bad-out"
    code = feature_layer.main(
        [
            "--h3-candidates-geoparquet",
            str(paths["candidates"]),
            "--yandex-businesses-parquet",
            str(paths["yandex"]),
            "--osm-roads-geoparquet",
            str(paths["roads"]),
            "--osm-buildings-geoparquet",
            str(paths["buildings"]),
            "--osm-pois-geoparquet",
            str(paths["pois"]),
            "--osm-pedestrian-geoparquet",
            str(paths["pedestrian"]),
            "--osm-parking-geoparquet",
            str(paths["parking"]),
            "--osm-intersections-geoparquet",
            str(paths["intersections"]),
            "--raw-mahallas-geoparquet",
            str(paths["mahallas"]),
            "--raw-social-stats-parquet",
            str(paths["stats"]),
            "--output-dir",
            str(output_dir),
        ]
    )

    assert code == 1
    assert not (output_dir / "yunusobod_feature_layer_dry_run.geoparquet").exists()


def test_yandex_capped_flag_must_be_explicit_true(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    pd.DataFrame(
        [
            {"business_id": "not-capped", "lon": 69.2500, "lat": 41.3300, "is_capped_export": "False"},
        ]
    ).to_parquet(paths["yandex"], index=False)
    output_dir = tmp_path / "not-capped-out"

    code = feature_layer.main(
        [
            "--h3-candidates-geoparquet",
            str(paths["candidates"]),
            "--yandex-businesses-parquet",
            str(paths["yandex"]),
            "--osm-roads-geoparquet",
            str(paths["roads"]),
            "--osm-buildings-geoparquet",
            str(paths["buildings"]),
            "--osm-pois-geoparquet",
            str(paths["pois"]),
            "--osm-pedestrian-geoparquet",
            str(paths["pedestrian"]),
            "--osm-parking-geoparquet",
            str(paths["parking"]),
            "--osm-intersections-geoparquet",
            str(paths["intersections"]),
            "--raw-mahallas-geoparquet",
            str(paths["mahallas"]),
            "--raw-social-stats-parquet",
            str(paths["stats"]),
            "--output-dir",
            str(output_dir),
        ]
    )

    assert code == 1
    assert not (output_dir / "yunusobod_feature_layer_dry_run.geoparquet").exists()
