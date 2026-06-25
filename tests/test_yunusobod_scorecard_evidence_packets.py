from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
from shapely.geometry import Polygon

from tools.processing import yunusobod_scorecard_evidence_packets as packets
from tools.processing import yunusobod_scorecard_gates as gates


def square(lon: float, lat: float, delta: float = 0.001) -> Polygon:
    return Polygon(
        [
            (lon - delta, lat - delta),
            (lon + delta, lat - delta),
            (lon + delta, lat + delta),
            (lon - delta, lat + delta),
            (lon - delta, lat - delta),
        ]
    )


def compact_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def all_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from all_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from all_strings(item)


def component_status_json() -> str:
    return compact_json(gates.COMPONENT_STATUS)


def formula_reasons_json() -> str:
    return compact_json(
        {
            "demand_activity": ["restricted_proxy_component", "capped_yandex_density_proxy"],
            "competition_balance": ["restricted_proxy_component", "competition_proxy_not_exhaustive"],
            "access_convenience": ["restricted_proxy_component", "osm_access_proxy_only"],
            "commercial_environment": ["restricted_proxy_component", "building_footprint_proxy"],
            "customer_pain_opportunity": ["disabled_component_weight_not_redistributed"],
        }
    )


def formula_row(zone_num: int, *, status: str = "formula_eligible_after_gates") -> dict:
    score = 90.0 - zone_num
    lon = 69.24 + (zone_num * 0.01)
    lat = 41.33
    return {
        "zone_id": f"zone-{zone_num}",
        "h3_index": f"h3-{zone_num}",
        "district_code": "1726266",
        "anchor_lon": lon,
        "anchor_lat": lat,
        "candidate_clipped_area_ratio": 1.0,
        "boundary_edge_flag": False,
        "boundary_disagreement_flag": False,
        "social_context_coverage_ratio": 1.0,
        "confidence_ceiling": "medium",
        "candidate_score_eligibility": "score_eligible",
        "top5_eligibility": True,
        "component_status_json": component_status_json(),
        "eligibility_reason_codes_json": compact_json(["top5_eligible_after_gates", "local_yandex_capped_demand_proxy_present"]),
        "confidence_reason_codes_json": compact_json(["capped_yandex_restricted_proxy", "osm_proxy_only"]),
        "risk_reason_codes_json": compact_json(
            [
                "source_use_unresolved",
                "capped_yandex_restricted_proxy",
                "osm_proxy_only",
                "competition_proxy_not_exhaustive",
            ]
        ),
        "blocked_claims_json": compact_json(
            [
                "source_use_unresolved",
                "exact_public_score_blocked",
                "production_claims_blocked",
                "access_walkability_parking_claims_blocked",
                "competitor_saturation_claims_blocked",
                "review_pain_claims_blocked",
            ]
        ),
        "formula_status": status,
        "formula_component_reason_codes_json": formula_reasons_json(),
        "formula_risk_reason_codes_json": compact_json(["source_use_unresolved_blocks_claims_only", "capped_yandex_restricted_proxy"]),
        "internal_formula_score_after_risk_0_100": score,
        "max_possible_score_current_components_0_100": 90.0,
        "row_risk_penalty_points": 1.0,
        "demand_activity_component_score_0_100": 80.0,
        "competition_balance_component_score_0_100": 78.0,
        "access_convenience_component_score_0_100": 76.0,
        "commercial_environment_component_score_0_100": 70.0,
        "customer_pain_opportunity_component_score_0_100": None,
        "demand_activity_weighted_contribution": 24.0,
        "competition_balance_weighted_contribution": 19.5,
        "access_convenience_weighted_contribution": 19.0,
        "commercial_environment_weighted_contribution": 7.0,
        "customer_pain_opportunity_weighted_contribution": 0.0,
        "yandex_capped_business_count_500m": 4 + zone_num,
        "osm_poi_count_500m": 50 + zone_num,
        "osm_food_poi_count_500m": 5 + zone_num,
        "local_yandex_capped_demand_proxy_present": True,
        "local_osm_poi_anchor_context_present": True,
        "local_demand_activity_proxy_present": True,
        "report_created": False,
        "report_text_created": False,
        "llm_report_created": False,
        "user_facing_claims_created": False,
        "public_top5_selection_created": False,
        "exact_public_score_created": False,
        "recommendation_levels_created": False,
        "top5_selection_created": False,
    }


def ranking_row(zone_num: int, *, selected: bool = True, status: str = "formula_eligible_after_gates") -> dict:
    lon = 69.24 + (zone_num * 0.01)
    lat = 41.33
    dedup_rank = zone_num if selected else None
    return {
        "zone_id": f"zone-{zone_num}",
        "h3_index": f"h3-{zone_num}",
        "anchor_lon": lon,
        "anchor_lat": lat,
        "formula_status": status,
        "confidence_ceiling": "medium",
        "pre_dedup_rank_internal": zone_num,
        "dedup_rank_internal": dedup_rank,
        "selected_internal_top_zone": selected,
        "dedup_selection_status": "accepted_internal_top_zone" if selected else "eligible_not_selected_after_limit",
        "nearest_accepted_zone_id": None if zone_num == 1 else "zone-1",
        "nearest_accepted_distance_m": None if zone_num == 1 else 1000.0 + zone_num,
        "deduped_by_zone_id": None,
        "deduped_by_pre_dedup_rank": None,
        "min_distance_to_any_higher_scored_candidate_m": None if zone_num == 1 else 1000.0 + zone_num,
        "suppression_reason_codes_json": compact_json([]),
        "rank_tie_breaker_trace_json": compact_json({"zone_id_asc": f"zone-{zone_num}", "score_desc": 90.0 - zone_num}),
        "risk_reason_codes_json": compact_json(["source_use_unresolved", "capped_yandex_restricted_proxy"]),
        "blocked_claims_json": compact_json(["source_use_unresolved", "exact_public_score_blocked", "production_claims_blocked"]),
        "report_created": False,
        "report_text_created": False,
        "llm_report_created": False,
        "user_facing_claims_created": False,
        "public_top5_selection_created": False,
        "exact_public_score_created": False,
        "recommendation_levels_created": False,
        "top5_selection_created": False,
    }


def write_inputs(tmp_path: Path, formula_rows: list[dict] | None = None, ranking_rows: list[dict] | None = None) -> dict[str, Path]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    formulas = formula_rows or [formula_row(i) for i in range(1, 7)]
    rankings = ranking_rows or [ranking_row(i, selected=i <= 5) for i in range(1, 7)]
    paths = {
        "formulas": tmp_path / "yunusobod_scorecard_formulas.geoparquet",
        "formula_manifest": tmp_path / "formula_manifest.json",
        "formula_validation": tmp_path / "formula_validation.json",
        "ranking": tmp_path / "yunusobod_scorecard_ranking_dedup.geoparquet",
        "ranking_manifest": tmp_path / "ranking_manifest.json",
        "ranking_validation": tmp_path / "ranking_validation.json",
    }

    formula_gdf = gpd.GeoDataFrame(
        formulas,
        geometry=[square(row["anchor_lon"], row["anchor_lat"]) for row in formulas],
        crs="EPSG:4326",
    )
    ranking_gdf = gpd.GeoDataFrame(
        rankings,
        geometry=[square(row["anchor_lon"], row["anchor_lat"]) for row in rankings],
        crs="EPSG:4326",
    )
    formula_gdf.to_parquet(paths["formulas"], index=False, schema_version="1.0.0")
    ranking_gdf.to_parquet(paths["ranking"], index=False, schema_version="1.0.0")

    paths["formula_manifest"].write_text(
        json.dumps(
            {
                "schema_version": "yunusobod_scorecard_formulas.v0.1",
                "artifact_kind": "scorecard_formula_internal_dry_run",
                "record_counts": {"output_formula_rows": len(formulas)},
                "status": {
                    "report_created": False,
                    "report_text_created": False,
                    "llm_report_created": False,
                    "user_facing_claims_created": False,
                    "public_top5_selection_created": False,
                    "exact_public_score_created": False,
                    "recommendation_levels_created": False,
                    "top5_selection_created": False,
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    paths["ranking_manifest"].write_text(
        json.dumps(
            {
                "schema_version": "yunusobod_scorecard_ranking_dedup.v0.1",
                "artifact_kind": "ranking_dedup_internal_dry_run",
                "record_counts": {
                    "output_ranking_rows": len(rankings),
                    "accepted_internal_top_zone_rows": sum(row["selected_internal_top_zone"] for row in rankings),
                },
                "status": {
                    "report_created": False,
                    "report_text_created": False,
                    "llm_report_created": False,
                    "user_facing_claims_created": False,
                    "public_top5_selection_created": False,
                    "exact_public_score_created": False,
                    "recommendation_levels_created": False,
                    "top5_selection_created": False,
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    for validation_path, schema in (
        (paths["formula_validation"], "yunusobod_scorecard_formulas.v0.1"),
        (paths["ranking_validation"], "yunusobod_scorecard_ranking_dedup.v0.1"),
    ):
        validation_path.write_text(
            json.dumps(
                {
                    "schema_version": schema,
                    "ok": True,
                    "issue_counts": {"blockers": 0, "warnings": 0, "info": 0},
                    "issues": [],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    return paths


def run_tool(tmp_path: Path, paths: dict[str, Path], *, expect_ok: bool = True) -> Path:
    output_dir = tmp_path / "evidence"
    code = packets.main(
        [
            "--scorecard-ranking-dedup-geoparquet",
            str(paths["ranking"]),
            "--scorecard-ranking-dedup-manifest-json",
            str(paths["ranking_manifest"]),
            "--scorecard-ranking-dedup-validation-json",
            str(paths["ranking_validation"]),
            "--scorecard-formulas-geoparquet",
            str(paths["formulas"]),
            "--scorecard-formulas-manifest-json",
            str(paths["formula_manifest"]),
            "--scorecard-formulas-validation-json",
            str(paths["formula_validation"]),
            "--output-dir",
            str(output_dir),
            "--wrapper-run-id",
            "unit-test-evidence",
        ]
    )
    assert code == (0 if expect_ok else 1)
    return output_dir


def test_writes_5_packets_sorted_by_dedup_rank_with_required_guardrails(tmp_path: Path) -> None:
    rows = [ranking_row(i, selected=i <= 5) for i in [3, 1, 5, 2, 4, 6]]
    paths = write_inputs(tmp_path, ranking_rows=rows)
    output_dir = run_tool(tmp_path, paths)
    artifact = json.loads((output_dir / "yunusobod_scorecard_evidence_packets.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    assert validation["ok"] is True
    assert artifact["schema_version"] == packets.SCHEMA_VERSION
    assert artifact["artifact_kind"] == "evidence_packet_internal_dry_run"
    assert artifact["packet_scope"] == "offline_pilot_internal_only"
    assert [packet["dedup_rank_internal"] for packet in artifact["packets"]] == [1, 2, 3, 4, 5]
    assert len(artifact["packets"]) == artifact["selected_zone_count"] == 5
    assert artifact["llm_must_not_rank"] is True
    assert artifact["llm_must_not_create_new_facts"] is True
    assert artifact["global_guardrails"]["field_verification_required"] is True
    for packet in artifact["packets"]:
        assert packet["blocked_claims"]
        assert packet["risk_reason_codes"]
        assert packet["llm_instruction_guardrails"]["must_include_offline_validation_if_later_rendered"] is True
        assert packet["component_evidence"]["customer_pain_opportunity"]["status"] == "disabled"
        assert packet["component_evidence"]["customer_pain_opportunity"]["component_score_0_100"] is None
        assert "score_band_internal" in packet


def test_diagnostic_or_blocked_selected_row_blocks_output(tmp_path: Path) -> None:
    formula_rows = [formula_row(i, status="diagnostic_score_only_not_top5_eligible" if i == 1 else "formula_eligible_after_gates") for i in range(1, 7)]
    ranking_rows = [ranking_row(i, selected=i <= 5, status="diagnostic_score_only_not_top5_eligible" if i == 1 else "formula_eligible_after_gates") for i in range(1, 7)]
    output_dir = run_tool(tmp_path, write_inputs(tmp_path, formula_rows=formula_rows, ranking_rows=ranking_rows), expect_ok=False)

    assert not (output_dir / "yunusobod_scorecard_evidence_packets.json").exists()
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    assert any(issue["code"] == "diagnostic_row_selected" for issue in validation["issues"])


def test_exact_public_score_is_only_inside_internal_diagnostics(tmp_path: Path) -> None:
    output_dir = run_tool(tmp_path, write_inputs(tmp_path))
    artifact = json.loads((output_dir / "yunusobod_scorecard_evidence_packets.json").read_text(encoding="utf-8"))

    assert packets.exact_score_exposure_paths(artifact) == []
    assert all(
        "internal_formula_score_after_risk_0_100" in packet["internal_diagnostics"]
        for packet in artifact["packets"]
    )


def test_report_public_user_facing_flags_remain_false_and_evidence_created_true(tmp_path: Path) -> None:
    output_dir = run_tool(tmp_path, write_inputs(tmp_path))
    artifact = json.loads((output_dir / "yunusobod_scorecard_evidence_packets.json").read_text(encoding="utf-8"))
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    for flag in (
        "report_created",
        "report_text_created",
        "llm_report_created",
        "user_facing_claims_created",
        "public_top5_selection_created",
        "exact_public_score_created",
        "recommendation_levels_created",
    ):
        assert artifact[flag] is False
        assert manifest["status"][flag] is False
    assert artifact["evidence_packet_created"] is True
    assert manifest["status"]["evidence_packet_created"] is True
    assert validation["gates"]["report_user_facing_public_flags_false"] is True
    assert validation["gates"]["evidence_packet_created_true"] is True


def test_missing_caveats_risk_or_blocked_claims_blocks_output(tmp_path: Path) -> None:
    formula_rows = [formula_row(i) for i in range(1, 7)]
    formula_rows[0]["risk_reason_codes_json"] = compact_json([])
    formula_rows[0]["blocked_claims_json"] = compact_json([])
    output_dir = run_tool(tmp_path, write_inputs(tmp_path, formula_rows=formula_rows), expect_ok=False)
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    codes = {issue["code"] for issue in validation["issues"]}
    assert "selected_zone_missing_risk_reason_codes" in codes
    assert "selected_zone_missing_blocked_claims" in codes


def test_path_hygiene_for_packet_manifest_validation_and_input_path_leaks(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    output_dir = run_tool(tmp_path, paths)
    artifact = json.loads((output_dir / "yunusobod_scorecard_evidence_packets.json").read_text(encoding="utf-8"))
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    strings = list(all_strings(artifact)) + list(all_strings(manifest)) + list(all_strings(validation))
    assert not any(str(tmp_path) in value for value in strings)
    assert validation["gates"]["path_hygiene_outputs"] is True

    bad_paths = write_inputs(tmp_path / "bad")
    bad_manifest = json.loads(bad_paths["formula_manifest"].read_text(encoding="utf-8"))
    fake_windows_path = "C:" + "\\Us" + "ers\\someone\\secret\\source.json"
    bad_manifest["leaked_path"] = fake_windows_path
    bad_paths["formula_manifest"].write_text(json.dumps(bad_manifest), encoding="utf-8")
    bad_output = run_tool(tmp_path / "bad-run", bad_paths, expect_ok=False)
    bad_validation = json.loads((bad_output / "validation.json").read_text(encoding="utf-8"))
    assert any(issue["code"] == "absolute_path_leak_in_inputs" for issue in bad_validation["issues"])
    assert not any(fake_windows_path in value for value in all_strings(bad_validation))


def test_selected_ranking_formula_mismatch_blocks_output(tmp_path: Path) -> None:
    formula_rows = [formula_row(i) for i in range(1, 7)]
    formula_rows[0]["h3_index"] = "different-h3"
    output_dir = run_tool(tmp_path, write_inputs(tmp_path, formula_rows=formula_rows), expect_ok=False)
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    assert any(issue["code"] == "selected_ranking_formula_mismatch" for issue in validation["issues"])
    assert not (output_dir / "yunusobod_scorecard_evidence_packets.json").exists()
