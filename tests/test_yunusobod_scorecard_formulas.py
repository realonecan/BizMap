from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pyarrow.parquet as pq
from shapely.geometry import Polygon

from tools.processing import yunusobod_scorecard_formulas as formulas
from tools.processing import yunusobod_scorecard_gates as gates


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


def base_feature_row(zone_id: str, h3_index: str, lon: float, lat: float) -> dict:
    return {
        "zone_id": zone_id,
        "h3_index": h3_index,
        "h3_resolution": 9,
        "district_code": "1726266",
        "anchor_lon": lon,
        "anchor_lat": lat,
        "candidate_clipped_area_ratio": 1.0,
        "boundary_edge_flag": False,
        "boundary_disagreement_flag": False,
        "boundary_disagreement_area_ratio": 0.0,
        "catchment_radius_m": 500.0,
        "catchment_projected_crs": "EPSG:32642",
        "yandex_capped_business_count_500m": 0,
        "yandex_fields_are_capped_prototype_non_exhaustive": True,
        "yandex_candidate_filter_semantics": "only_candidate_covered_points_used_bbox_leakage_excluded",
        "osm_fields_are_proxy_only": True,
        "osm_poi_count_500m": 0,
        "osm_food_poi_count_500m": 0,
        "osm_poi_yandex_duplicate_policy_unresolved": True,
        "osm_poi_yandex_duplicate_policy_status": "unresolved",
        "source_use_unresolved": True,
        "social_context_coverage_ratio": 1.0,
        "low_social_coverage_flag": False,
        "social_area_weighted_proxy_estimate": True,
        "social_nulls_preserved": True,
        "ai_insights_required_or_read": False,
        "feature_layer_status": "dry_run_not_scoring",
        "scorecard_ready": False,
        "user_facing_claims_blocked": True,
        "osm_road_line_count_500m": 1,
        "osm_road_line_length_m_500m": 1000.0,
        "osm_major_road_proxy_count_500m": 0,
        "osm_major_road_proxy_length_m_500m": 0.0,
        "osm_pedestrian_line_count_500m": 1,
        "osm_pedestrian_line_length_m_500m": 1000.0,
        "osm_pedestrian_crossing_proxy_count_500m": 0,
        "osm_parking_count_500m": 0,
        "osm_intersection_vertex_cluster_proxy_count_500m": 1,
        "osm_parking_unknown_category_helper_count_500m": 0,
        "osm_road_polygon_skipped_count_500m": 0,
        "osm_building_footprint_count_500m": 1,
        "osm_building_footprint_area_m2_500m": 50000.0,
        "osm_building_non_polygon_skipped_count_500m": 0,
        "social_population_area_weighted_proxy_estimate": 2000.0,
        "social_active_businesses_area_weighted_proxy_estimate": 50.0,
        "social_rating_score_kpi_area_weighted_proxy_estimate": 60.0,
    }


def write_feature_layer(tmp_path: Path) -> dict[str, Path]:
    rows = [
        {
            **base_feature_row("zone-strong", "h3-strong", 69.2500, 41.3300),
            "yandex_capped_business_count_500m": 6,
            "osm_poi_count_500m": 90,
            "osm_food_poi_count_500m": 8,
            "osm_road_line_length_m_500m": 12000.0,
            "osm_major_road_proxy_length_m_500m": 4000.0,
            "osm_pedestrian_line_length_m_500m": 10000.0,
            "osm_pedestrian_crossing_proxy_count_500m": 20,
            "osm_parking_count_500m": 8,
            "osm_intersection_vertex_cluster_proxy_count_500m": 80,
            "osm_building_footprint_area_m2_500m": 170000.0,
            "social_population_area_weighted_proxy_estimate": 7500.0,
            "social_active_businesses_area_weighted_proxy_estimate": 175.0,
            "social_rating_score_kpi_area_weighted_proxy_estimate": 75.0,
        },
        {
            **base_feature_row("zone-social-only", "h3-social", 69.2700, 41.3300),
            "social_population_area_weighted_proxy_estimate": 12000.0,
            "social_active_businesses_area_weighted_proxy_estimate": 220.0,
            "social_rating_score_kpi_area_weighted_proxy_estimate": 80.0,
        },
        {
            **base_feature_row("zone-edge", "h3-edge", 69.2900, 41.3300),
            "candidate_clipped_area_ratio": 0.20,
            "boundary_edge_flag": True,
            "yandex_capped_business_count_500m": 20,
            "osm_poi_count_500m": 200,
            "osm_food_poi_count_500m": 40,
            "osm_road_line_length_m_500m": 20000.0,
            "osm_major_road_proxy_length_m_500m": 6000.0,
            "osm_pedestrian_line_length_m_500m": 15000.0,
            "osm_pedestrian_crossing_proxy_count_500m": 30,
            "osm_parking_count_500m": 12,
            "osm_intersection_vertex_cluster_proxy_count_500m": 100,
            "osm_building_footprint_area_m2_500m": 200000.0,
            "osm_parking_unknown_category_helper_count_500m": 4,
            "osm_road_polygon_skipped_count_500m": 1,
            "osm_building_non_polygon_skipped_count_500m": 1,
        },
        {
            **base_feature_row("zone-low-social", "h3-low-social", 69.3100, 41.3300),
            "candidate_clipped_area_ratio": 0.60,
            "boundary_edge_flag": True,
            "boundary_disagreement_flag": True,
            "boundary_disagreement_area_ratio": 0.05,
            "yandex_capped_business_count_500m": 1,
            "osm_poi_count_500m": 3,
            "osm_food_poi_count_500m": 1,
            "social_context_coverage_ratio": 0.40,
            "low_social_coverage_flag": True,
        },
    ]
    paths = {
        "feature": tmp_path / "yunusobod_feature_layer_dry_run.geoparquet",
        "feature_manifest": tmp_path / "feature_manifest.json",
        "feature_validation": tmp_path / "feature_validation.json",
    }
    gdf = gpd.GeoDataFrame(
        rows,
        geometry=[
            square(69.2500, 41.3300),
            square(69.2700, 41.3300),
            square(69.2900, 41.3300),
            square(69.3100, 41.3300),
        ],
        crs="EPSG:4326",
    )
    gdf.to_parquet(paths["feature"], index=False, schema_version="1.0.0")
    paths["feature_manifest"].write_text(
        json.dumps(
            {
                "schema_version": "yunusobod_feature_layer_dry_run.v0.1",
                "record_counts": {"candidate_rows": len(rows), "output_rows": len(rows)},
                "measurement": {"projected_measurement_crs": "EPSG:32642"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    paths["feature_validation"].write_text(
        json.dumps(
            {
                "schema_version": "yunusobod_feature_layer_dry_run.v0.1",
                "ok": True,
                "issue_counts": {"blockers": 0, "warnings": 0, "info": 0},
                "issues": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return paths


def run_gates(tmp_path: Path, paths: dict[str, Path]) -> dict[str, Path]:
    output_dir = tmp_path / "gates"
    code = gates.main(
        [
            "--feature-layer-geoparquet",
            str(paths["feature"]),
            "--feature-layer-manifest-json",
            str(paths["feature_manifest"]),
            "--feature-layer-validation-json",
            str(paths["feature_validation"]),
            "--output-dir",
            str(output_dir),
            "--wrapper-run-id",
            "unit-test-gates",
        ]
    )
    assert code == 0
    return {
        **paths,
        "gates": output_dir / "yunusobod_scorecard_gates.geoparquet",
        "gates_manifest": output_dir / "manifest.json",
        "gates_validation": output_dir / "validation.json",
    }


def run_formulas(tmp_path: Path, paths: dict[str, Path]) -> Path:
    output_dir = tmp_path / "formulas"
    code = formulas.main(
        [
            "--feature-layer-geoparquet",
            str(paths["feature"]),
            "--feature-layer-manifest-json",
            str(paths["feature_manifest"]),
            "--feature-layer-validation-json",
            str(paths["feature_validation"]),
            "--scorecard-gates-geoparquet",
            str(paths["gates"]),
            "--scorecard-gates-manifest-json",
            str(paths["gates_manifest"]),
            "--scorecard-gates-validation-json",
            str(paths["gates_validation"]),
            "--output-dir",
            str(output_dir),
            "--wrapper-run-id",
            "unit-test-formulas",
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


def test_formula_artifact_writes_internal_scores_without_later_stage_outputs(tmp_path: Path) -> None:
    paths = run_gates(tmp_path, write_feature_layer(tmp_path))
    output_dir = run_formulas(tmp_path, paths)
    output_path = output_dir / "yunusobod_scorecard_formulas.geoparquet"
    layer = gpd.read_parquet(output_path)
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    assert validation["ok"] is True
    assert b"geo" in (pq.read_metadata(output_path).metadata or {})
    assert len(layer) == 4
    assert manifest["record_counts"]["input_gate_rows"] == 4
    assert layer["formula_score_created"].astype(bool).any()
    assert layer["internal_formula_score_after_risk_0_100"].notna().all()
    assert layer["internal_formula_score_after_risk_0_100"].between(0, 90).all()
    assert not {"rank", "top5_selected", "recommendation_level", "public_score", "report_json"} & set(layer.columns)
    assert not layer["ranking_created"].astype(bool).any()
    assert not layer["top5_selection_created"].astype(bool).any()
    assert not layer["user_facing_claims_created"].astype(bool).any()
    assert not layer["exact_public_score_created"].astype(bool).any()


def test_disabled_customer_pain_weight_is_not_redistributed(tmp_path: Path) -> None:
    paths = run_gates(tmp_path, write_feature_layer(tmp_path))
    output_dir = run_formulas(tmp_path, paths)
    layer = gpd.read_parquet(output_dir / "yunusobod_scorecard_formulas.geoparquet")
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    assert layer["customer_pain_opportunity_component_score_0_100"].isna().all()
    assert layer["customer_pain_opportunity_weighted_contribution"].eq(0.0).all()
    assert layer["max_possible_score_current_components_0_100"].eq(90.0).all()
    assert layer["disabled_component_weight_not_redistributed"].astype(bool).all()
    assert validation["gates"]["disabled_subsignal_scores_absent"] is True
    assert not (formulas.DISABLED_SUBSIGNAL_SCORE_COLUMNS & set(layer.columns))


def test_social_only_or_low_competition_does_not_create_opportunity(tmp_path: Path) -> None:
    paths = run_gates(tmp_path, write_feature_layer(tmp_path))
    output_dir = run_formulas(tmp_path, paths)
    layer = gpd.read_parquet(output_dir / "yunusobod_scorecard_formulas.geoparquet").set_index("zone_id")

    social_only = layer.loc["zone-social-only"]
    strong = layer.loc["zone-strong"]
    assert social_only["formula_status"] == "diagnostic_score_only_not_top5_eligible"
    assert bool(social_only["top5_eligibility"]) is False
    assert social_only["competition_balance_component_score_0_100"] <= 20.0
    assert social_only["internal_formula_score_after_risk_0_100"] < strong["internal_formula_score_after_risk_0_100"]
    assert "no_local_demand_activity_proxy_formula_guard_applied" in social_only["formula_risk_reason_codes_json"]


def test_edge_candidate_formula_guard_applies_before_any_top5_selection(tmp_path: Path) -> None:
    paths = run_gates(tmp_path, write_feature_layer(tmp_path))
    output_dir = run_formulas(tmp_path, paths)
    layer = gpd.read_parquet(output_dir / "yunusobod_scorecard_formulas.geoparquet").set_index("zone_id")
    edge = layer.loc["zone-edge"]

    assert edge["formula_status"] == "diagnostic_score_only_not_top5_eligible"
    assert bool(edge["top5_eligibility"]) is False
    assert edge["row_risk_penalty_points"] > 0
    assert edge["internal_formula_score_after_risk_0_100"] < edge["positive_component_score_configured_weighted_0_100"]
    assert "low_clipped_area_below_0_50_formula_guard_applied" in edge["formula_risk_reason_codes_json"]
    assert bool(edge["top5_selection_created"]) is False


def test_feature_gate_id_mismatch_blocks_formula_output(tmp_path: Path) -> None:
    paths = run_gates(tmp_path, write_feature_layer(tmp_path))
    gate_layer = gpd.read_parquet(paths["gates"])
    gate_layer.loc[0, "h3_index"] = "wrong-h3"
    gate_layer.to_parquet(paths["gates"], index=False, schema_version="1.0.0")

    output_dir = tmp_path / "bad-formulas"
    code = formulas.main(
        [
            "--feature-layer-geoparquet",
            str(paths["feature"]),
            "--feature-layer-manifest-json",
            str(paths["feature_manifest"]),
            "--feature-layer-validation-json",
            str(paths["feature_validation"]),
            "--scorecard-gates-geoparquet",
            str(paths["gates"]),
            "--scorecard-gates-manifest-json",
            str(paths["gates_manifest"]),
            "--scorecard-gates-validation-json",
            str(paths["gates_validation"]),
            "--output-dir",
            str(output_dir),
        ]
    )

    assert code == 1
    assert not (output_dir / "yunusobod_scorecard_formulas.geoparquet").exists()
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    assert any(issue["code"] == "feature_gate_id_mismatch" for issue in validation["issues"])


def test_formula_manifest_validation_and_rows_do_not_leak_absolute_paths(tmp_path: Path) -> None:
    paths = run_gates(tmp_path, write_feature_layer(tmp_path))
    output_dir = run_formulas(tmp_path, paths)
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    layer = gpd.read_parquet(output_dir / "yunusobod_scorecard_formulas.geoparquet")

    strings = list(all_strings(manifest)) + list(all_strings(validation))
    for column in layer.select_dtypes(include=["object", "string"]).columns:
        strings.extend(str(value) for value in layer[column].dropna().tolist())

    assert not any(str(tmp_path) in value for value in strings)
    assert validation["gates"]["path_hygiene_manifest_and_rows"] is True
