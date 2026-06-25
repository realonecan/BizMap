from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pyarrow.parquet as pq
from pyproj import Transformer
from shapely.geometry import Polygon

from tools.processing import yunusobod_scorecard_ranking_dedup as ranking


TO_WGS84 = Transformer.from_crs("EPSG:32642", "EPSG:4326", always_xy=True)
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32642", always_xy=True)
BASE_LON = 69.2500
BASE_LAT = 41.3300
BASE_X, BASE_Y = TO_UTM.transform(BASE_LON, BASE_LAT)


def lonlat_at(x_offset_m: float, y_offset_m: float = 0.0) -> tuple[float, float]:
    return TO_WGS84.transform(BASE_X + x_offset_m, BASE_Y + y_offset_m)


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


def formula_row(
    zone_id: str,
    h3_index: str,
    score: float,
    x_offset_m: float,
    *,
    formula_status: str = "formula_eligible_after_gates",
    top5_eligibility: bool = True,
    candidate_score_eligibility: str = "score_eligible",
    confidence_ceiling: str = "medium",
    clipped_ratio: float = 1.0,
    social_coverage: float = 1.0,
) -> dict:
    lon, lat = lonlat_at(x_offset_m)
    return {
        "zone_id": zone_id,
        "h3_index": h3_index,
        "anchor_lon": lon,
        "anchor_lat": lat,
        "candidate_score_eligibility": candidate_score_eligibility,
        "top5_eligibility": top5_eligibility,
        "formula_status": formula_status,
        "confidence_ceiling": confidence_ceiling,
        "candidate_clipped_area_ratio": clipped_ratio,
        "internal_formula_score_after_risk_0_100": score,
        "social_context_coverage_ratio": social_coverage,
        "risk_reason_codes_json": json.dumps(["source_use_unresolved"], separators=(",", ":")),
        "blocked_claims_json": json.dumps(["exact_public_score_blocked"], separators=(",", ":")),
        "ranking_created": False,
        "top5_selection_created": False,
        "evidence_packet_created": False,
        "report_created": False,
        "recommendation_levels_created": False,
        "exact_public_score_created": False,
        "user_facing_claims_created": False,
    }


def write_formula_artifact(tmp_path: Path, rows: list[dict]) -> dict[str, Path]:
    paths = {
        "formulas": tmp_path / "yunusobod_scorecard_formulas.geoparquet",
        "manifest": tmp_path / "manifest.json",
        "validation": tmp_path / "validation.json",
    }
    geometries = [square(row["anchor_lon"], row["anchor_lat"]) for row in rows]
    gdf = gpd.GeoDataFrame(rows, geometry=geometries, crs="EPSG:4326")
    gdf.to_parquet(paths["formulas"], index=False, schema_version="1.0.0")
    paths["manifest"].write_text(
        json.dumps(
            {
                "schema_version": "yunusobod_scorecard_formulas.v0.1",
                "artifact_kind": "scorecard_formula_internal_dry_run",
                "record_counts": {"output_formula_rows": len(rows)},
                "input_artifacts": {"scorecard_gates": "<outside-repo-temp-output>/gates.geoparquet"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    paths["validation"].write_text(
        json.dumps(
            {
                "schema_version": "yunusobod_scorecard_formulas.v0.1",
                "ok": True,
                "issue_counts": {"blockers": 0, "warnings": 0, "info": 0},
                "issues": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return paths


def run_tool(tmp_path: Path, paths: dict[str, Path]) -> Path:
    output_dir = tmp_path / "ranking"
    code = ranking.main(
        [
            "--scorecard-formulas-geoparquet",
            str(paths["formulas"]),
            "--scorecard-formulas-manifest-json",
            str(paths["manifest"]),
            "--scorecard-formulas-validation-json",
            str(paths["validation"]),
            "--output-dir",
            str(output_dir),
            "--wrapper-run-id",
            "unit-test-ranking",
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


def base_spacing_rows() -> list[dict]:
    return [
        formula_row("zone-1", "h3-1", 90.0, 0.0),
        formula_row("zone-2-near", "h3-2", 89.0, 799.0),
        formula_row("zone-3-at-distance", "h3-3", 88.0, 800.5),
        formula_row("zone-4", "h3-4", 1700.0, 1700.0),
        formula_row("zone-5", "h3-5", 86.0, 2600.0),
        formula_row("zone-6", "h3-6", 85.0, 3500.0),
        formula_row("zone-7-after-limit", "h3-7", 84.0, 4400.0),
    ]


def test_ranking_accepts_top5_with_projected_800m_dedup_and_suppression(tmp_path: Path) -> None:
    paths = write_formula_artifact(tmp_path, base_spacing_rows())
    output_dir = run_tool(tmp_path, paths)
    output_path = output_dir / "yunusobod_scorecard_ranking_dedup.geoparquet"
    layer = gpd.read_parquet(output_path).set_index("zone_id")
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    assert validation["ok"] is True
    assert b"geo" in (pq.read_metadata(output_path).metadata or {})
    assert len(layer) == 7
    assert manifest["artifact_kind"] == "ranking_dedup_internal_dry_run"
    assert manifest["ranking_scope"] == "offline_pilot_internal_only"
    assert manifest["record_counts"]["accepted_internal_top_zone_rows"] == 5
    assert layer.loc["zone-1", "dedup_selection_status"] == "accepted_internal_top_zone"
    assert layer.loc["zone-2-near", "dedup_selection_status"] == "suppressed_near_duplicate"
    assert layer.loc["zone-2-near", "deduped_by_zone_id"] == "zone-1"
    assert layer.loc["zone-2-near", "nearest_accepted_distance_m"] < 800.0
    assert layer.loc["zone-3-at-distance", "dedup_selection_status"] == "accepted_internal_top_zone"
    assert layer.loc["zone-3-at-distance", "nearest_accepted_distance_m"] >= 800.0
    assert layer.loc["zone-7-after-limit", "dedup_selection_status"] == "eligible_not_selected_after_limit"
    assert layer["ranking_created"].astype(bool).all()
    assert layer["deduplication_created"].astype(bool).all()
    assert layer["internal_top_zone_selection_created"].astype(bool).all()
    assert not layer["top5_selection_created"].astype(bool).any()


def test_diagnostic_only_rows_are_never_selected_even_with_high_score(tmp_path: Path) -> None:
    rows = [
        formula_row(
            "zone-diagnostic-high",
            "h3-diagnostic",
            999.0,
            0.0,
            formula_status="diagnostic_score_only_not_top5_eligible",
            top5_eligibility=False,
            candidate_score_eligibility="score_only_not_top5_eligible",
        ),
        formula_row("zone-1", "h3-1", 90.0, 1000.0),
        formula_row("zone-2", "h3-2", 89.0, 2000.0),
        formula_row("zone-3", "h3-3", 88.0, 3000.0),
        formula_row("zone-4", "h3-4", 87.0, 4000.0),
        formula_row("zone-5", "h3-5", 86.0, 5000.0),
    ]
    output_dir = run_tool(tmp_path, write_formula_artifact(tmp_path, rows))
    layer = gpd.read_parquet(output_dir / "yunusobod_scorecard_ranking_dedup.geoparquet").set_index("zone_id")
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    assert validation["gates"]["diagnostic_rows_not_selected"] is True
    assert layer.loc["zone-diagnostic-high", "dedup_selection_status"] == "diagnostic_excluded"
    assert bool(layer.loc["zone-diagnostic-high", "selected_internal_top_zone"]) is False
    assert layer.loc["zone-diagnostic-high", "pre_dedup_rank_internal"] != layer.loc["zone-diagnostic-high", "pre_dedup_rank_internal"]


def test_deterministic_tie_breakers_use_confidence_clipped_coverage_then_zone_id(tmp_path: Path) -> None:
    rows = [
        formula_row("zone-e-low", "h3-e", 50.0, 5000.0, confidence_ceiling="low", clipped_ratio=1.0, social_coverage=1.0),
        formula_row("zone-d-ratio", "h3-d", 50.0, 4000.0, confidence_ceiling="medium", clipped_ratio=0.5, social_coverage=1.0),
        formula_row("zone-c-coverage-low", "h3-c", 50.0, 3000.0, confidence_ceiling="medium", clipped_ratio=0.9, social_coverage=0.1),
        formula_row("zone-b", "h3-b", 50.0, 2000.0, confidence_ceiling="medium", clipped_ratio=0.9, social_coverage=0.7),
        formula_row("zone-a", "h3-a", 50.0, 1000.0, confidence_ceiling="medium", clipped_ratio=0.9, social_coverage=0.7),
        formula_row("zone-f-very-low", "h3-f", 50.0, 6000.0, confidence_ceiling="very_low", clipped_ratio=1.0, social_coverage=1.0),
    ]
    output_dir = run_tool(tmp_path, write_formula_artifact(tmp_path, rows))
    layer = gpd.read_parquet(output_dir / "yunusobod_scorecard_ranking_dedup.geoparquet")
    ordered = layer.dropna(subset=["pre_dedup_rank_internal"]).sort_values("pre_dedup_rank_internal")["zone_id"].tolist()

    assert ordered == [
        "zone-a",
        "zone-b",
        "zone-c-coverage-low",
        "zone-d-ratio",
        "zone-e-low",
        "zone-f-very-low",
    ]
    first_trace = json.loads(layer.set_index("zone_id").loc["zone-a", "rank_tie_breaker_trace_json"])
    assert first_trace["source_coverage_tie_breaker_column"] == "social_context_coverage_ratio"


def test_fewer_than_3_accepted_zones_fails_validation_and_writes_no_geoparquet(tmp_path: Path) -> None:
    rows = [
        formula_row("zone-1", "h3-1", 90.0, 0.0),
        formula_row("zone-2", "h3-2", 89.0, 1000.0),
    ]
    paths = write_formula_artifact(tmp_path, rows)
    output_dir = tmp_path / "ranking-fail"
    code = ranking.main(
        [
            "--scorecard-formulas-geoparquet",
            str(paths["formulas"]),
            "--scorecard-formulas-manifest-json",
            str(paths["manifest"]),
            "--scorecard-formulas-validation-json",
            str(paths["validation"]),
            "--output-dir",
            str(output_dir),
        ]
    )

    assert code == 1
    assert not (output_dir / "yunusobod_scorecard_ranking_dedup.geoparquet").exists()
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    assert validation["ok"] is False
    assert any(issue["code"] == "fewer_than_3_accepted_zones" for issue in validation["issues"])


def test_ranking_eligible_rows_without_numeric_scores_block_before_output(tmp_path: Path) -> None:
    rows = base_spacing_rows()
    rows[0]["internal_formula_score_after_risk_0_100"] = None
    paths = write_formula_artifact(tmp_path, rows)
    output_dir = tmp_path / "missing-score"

    code = ranking.main(
        [
            "--scorecard-formulas-geoparquet",
            str(paths["formulas"]),
            "--scorecard-formulas-manifest-json",
            str(paths["manifest"]),
            "--scorecard-formulas-validation-json",
            str(paths["validation"]),
            "--output-dir",
            str(output_dir),
        ]
    )

    assert code == 1
    assert not (output_dir / "yunusobod_scorecard_ranking_dedup.geoparquet").exists()
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    assert validation["ok"] is False
    assert any(issue["code"] == "eligible_formula_score_missing" for issue in validation["issues"])


def test_manifest_validation_and_rows_do_not_leak_absolute_paths(tmp_path: Path) -> None:
    output_dir = run_tool(tmp_path, write_formula_artifact(tmp_path, base_spacing_rows()))
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    layer = gpd.read_parquet(output_dir / "yunusobod_scorecard_ranking_dedup.geoparquet")

    strings = list(all_strings(manifest)) + list(all_strings(validation))
    for column in layer.select_dtypes(include=["object", "string"]).columns:
        strings.extend(str(value) for value in layer[column].dropna().tolist())

    assert not any(str(tmp_path) in value for value in strings)
    assert validation["gates"]["path_hygiene_manifest_and_rows"] is True


def test_later_stage_public_and_user_facing_flags_remain_false(tmp_path: Path) -> None:
    output_dir = run_tool(tmp_path, write_formula_artifact(tmp_path, base_spacing_rows()))
    layer = gpd.read_parquet(output_dir / "yunusobod_scorecard_ranking_dedup.geoparquet")
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    for flag in (
        "evidence_packet_created",
        "report_created",
        "top5_selection_created",
        "recommendation_levels_created",
        "exact_public_score_created",
        "user_facing_claims_created",
        "public_top5_selection_created",
    ):
        assert not layer[flag].astype(bool).any()
    assert validation["gates"]["evidence_report_user_facing_public_flags_absent"] is True
