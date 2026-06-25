from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyarrow.parquet as pq
from shapely.geometry import Polygon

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
        "osm_road_line_length_m_500m": 100.0,
        "osm_major_road_proxy_count_500m": 1,
        "osm_major_road_proxy_length_m_500m": 50.0,
        "osm_pedestrian_line_count_500m": 1,
        "osm_pedestrian_line_length_m_500m": 40.0,
        "osm_pedestrian_crossing_proxy_count_500m": 1,
        "osm_parking_count_500m": 1,
        "osm_intersection_vertex_cluster_proxy_count_500m": 1,
        "osm_parking_unknown_category_helper_count_500m": 0,
        "osm_road_polygon_skipped_count_500m": 0,
        "osm_building_non_polygon_skipped_count_500m": 0,
    }


def write_feature_layer(tmp_path: Path, *, validation_ok: bool = True, add_rank_column: bool = False) -> dict[str, Path]:
    rows = [
        {
            **base_feature_row("zone-1", "h3-1", 69.2500, 41.3300),
            "yandex_capped_business_count_500m": 2,
        },
        # Social-only context is not enough for top-5.
        base_feature_row("zone-2", "h3-2", 69.2700, 41.3300),
        {
            **base_feature_row("zone-3", "h3-3", 69.2900, 41.3300),
            "candidate_clipped_area_ratio": 0.20,
            "boundary_edge_flag": True,
            "yandex_capped_business_count_500m": 1,
        },
        {
            **base_feature_row("zone-4", "h3-4", 69.3100, 41.3300),
            "candidate_clipped_area_ratio": 0.60,
            "boundary_edge_flag": True,
            "boundary_disagreement_flag": True,
            "boundary_disagreement_area_ratio": 0.05,
            "osm_poi_count_500m": 3,
            "osm_food_poi_count_500m": 1,
            "social_context_coverage_ratio": 0.40,
            "low_social_coverage_flag": True,
        },
    ]
    if add_rank_column:
        for index, row in enumerate(rows, start=1):
            row["rank"] = index

    paths = {
        "feature": tmp_path / "yunusobod_feature_layer_dry_run.geoparquet",
        "manifest": tmp_path / "manifest.json",
        "validation": tmp_path / "validation.json",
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
    paths["manifest"].write_text(
        json.dumps(
            {
                "schema_version": "yunusobod_feature_layer_dry_run.v0.1",
                "record_counts": {"candidate_rows": len(rows), "output_rows": len(rows)},
                "measurement": {"projected_measurement_crs": "EPSG:32642"},
                "input_artifacts": {"feature": "<outside-repo-temp-output>/feature.geoparquet"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    paths["validation"].write_text(
        json.dumps(
            {
                "schema_version": "yunusobod_feature_layer_dry_run.v0.1",
                "ok": validation_ok,
                "issue_counts": {"blockers": 0 if validation_ok else 1, "warnings": 0, "info": 0},
                "issues": [] if validation_ok else [{"severity": "blocker", "code": "forced"}],
                "gates": {"feature_layer_status_dry_run_not_scoring": True},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return paths


def run_tool(tmp_path: Path, paths: dict[str, Path]) -> Path:
    output_dir = tmp_path / "out"
    code = gates.main(
        [
            "--feature-layer-geoparquet",
            str(paths["feature"]),
            "--feature-layer-manifest-json",
            str(paths["manifest"]),
            "--feature-layer-validation-json",
            str(paths["validation"]),
            "--output-dir",
            str(output_dir),
            "--wrapper-run-id",
            "unit-test-gates",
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


def test_scorecard_gates_write_non_scoring_gate_artifact(tmp_path: Path) -> None:
    paths = write_feature_layer(tmp_path)
    output_dir = run_tool(tmp_path, paths)
    output_path = output_dir / "yunusobod_scorecard_gates.geoparquet"
    layer = gpd.read_parquet(output_path)
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    assert validation["ok"] is True
    assert b"geo" in (pq.read_metadata(output_path).metadata or {})
    assert len(layer) == 4
    assert manifest["record_counts"]["input_feature_layer_rows"] == 4
    assert not {"suitability_score", "score", "rank", "recommendation_level", "top5_rank"} & set(layer.columns)
    assert not layer["formula_scores_created"].astype(bool).any()
    assert not layer["ranking_created"].astype(bool).any()
    assert not layer["top5_selection_created"].astype(bool).any()
    assert not layer["user_facing_claims_created"].astype(bool).any()


def test_top5_requires_local_demand_proxy_not_social_context_only(tmp_path: Path) -> None:
    paths = write_feature_layer(tmp_path)
    output_dir = run_tool(tmp_path, paths)
    layer = gpd.read_parquet(output_dir / "yunusobod_scorecard_gates.geoparquet").set_index("zone_id")

    assert bool(layer.loc["zone-1", "top5_eligibility"]) is True
    assert bool(layer.loc["zone-2", "top5_eligibility"]) is False
    assert layer.loc["zone-2", "candidate_score_eligibility"] == "score_only_not_top5_eligible"
    assert bool(layer.loc["zone-2", "official_geo_social_context_top5_sufficient"]) is False
    assert "official_social_context_not_sufficient_for_top5" in layer.loc["zone-2", "eligibility_reason_codes_json"]


def test_edge_and_low_coverage_rows_get_confidence_caps(tmp_path: Path) -> None:
    paths = write_feature_layer(tmp_path)
    output_dir = run_tool(tmp_path, paths)
    layer = gpd.read_parquet(output_dir / "yunusobod_scorecard_gates.geoparquet").set_index("zone_id")

    assert layer.loc["zone-1", "confidence_ceiling"] == "medium"
    assert layer.loc["zone-3", "confidence_ceiling"] == "very_low"
    assert bool(layer.loc["zone-3", "top5_eligibility"]) is False
    assert layer.loc["zone-4", "confidence_ceiling"] == "low"
    assert bool(layer.loc["zone-4", "top5_eligibility"]) is True
    assert "clipped_area_below_0_80_confidence_cap" in layer.loc["zone-4", "confidence_reason_codes_json"]


def test_component_status_and_weight_shares_are_explicit(tmp_path: Path) -> None:
    paths = write_feature_layer(tmp_path)
    output_dir = run_tool(tmp_path, paths)
    layer = gpd.read_parquet(output_dir / "yunusobod_scorecard_gates.geoparquet")
    row = layer.iloc[0]
    component_status = json.loads(row["component_status_json"])
    blocked_claims = json.loads(row["blocked_claims_json"])

    assert component_status["demand_activity"]["status"] == "restricted_proxy"
    assert component_status["customer_pain_opportunity"]["status"] == "disabled"
    assert "direct_saturation_disabled_missing_taxonomy" in component_status["competition_balance"]["reason_codes"]
    assert row["enabled_weight_share"] == 0.0
    assert row["restricted_proxy_weight_share"] == 0.9
    assert row["disabled_weight_share"] == 0.1
    assert row["rank_countable_weight_share"] == 0.9
    assert "source_use_unresolved" in blocked_claims
    assert "exact_public_score_blocked" in blocked_claims


def test_manifest_validation_and_rows_do_not_leak_absolute_paths(tmp_path: Path) -> None:
    paths = write_feature_layer(tmp_path)
    output_dir = run_tool(tmp_path, paths)
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    layer = gpd.read_parquet(output_dir / "yunusobod_scorecard_gates.geoparquet")

    strings = list(all_strings(manifest)) + list(all_strings(validation))
    for column in layer.select_dtypes(include=["object", "string"]).columns:
        strings.extend(str(value) for value in layer[column].dropna().tolist())

    assert not any(str(tmp_path) in value for value in strings)
    assert validation["gates"]["path_hygiene_manifest_and_rows"] is True


def test_feature_validation_blocker_stops_gate_output(tmp_path: Path) -> None:
    paths = write_feature_layer(tmp_path, validation_ok=False)
    output_dir = tmp_path / "bad-out"
    code = gates.main(
        [
            "--feature-layer-geoparquet",
            str(paths["feature"]),
            "--feature-layer-manifest-json",
            str(paths["manifest"]),
            "--feature-layer-validation-json",
            str(paths["validation"]),
            "--output-dir",
            str(output_dir),
        ]
    )

    assert code == 1
    assert not (output_dir / "yunusobod_scorecard_gates.geoparquet").exists()
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    assert validation["ok"] is False
    assert any(issue["code"] == "feature_validation_not_ok" for issue in validation["issues"])


def test_existing_rank_column_in_feature_layer_blocks_gate_output(tmp_path: Path) -> None:
    paths = write_feature_layer(tmp_path, add_rank_column=True)
    output_dir = tmp_path / "ranked-out"
    code = gates.main(
        [
            "--feature-layer-geoparquet",
            str(paths["feature"]),
            "--feature-layer-manifest-json",
            str(paths["manifest"]),
            "--feature-layer-validation-json",
            str(paths["validation"]),
            "--output-dir",
            str(output_dir),
        ]
    )

    assert code == 1
    assert not (output_dir / "yunusobod_scorecard_gates.geoparquet").exists()
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    assert any(issue["code"] == "scoring_columns_present_in_input" for issue in validation["issues"])
