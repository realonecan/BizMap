from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pyarrow.parquet as pq
from shapely.geometry import MultiPolygon, Polygon, mapping

from tools.processing import official_geo_social_handoff as handoff


def write_json(path: Path, payload: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def polygon_feature(stir: str, name: str, x0: float, y0: float) -> dict:
    polygon = Polygon([(x0, y0), (x0 + 0.001, y0), (x0 + 0.001, y0 + 0.001), (x0, y0 + 0.001), (x0, y0)])
    return {
        "type": "Feature",
        "properties": {
            "stir": stir,
            "mahalla_name": name,
            "district_oktmo": 1726266,
            "rating_score": 55.5,
        },
        "geometry": mapping(MultiPolygon([polygon])),
    }


def stats_record(stir: str, name: str, ai_marker: str, registry_value=None) -> dict:
    return {
        "stir": stir,
        "name": name,
        "rating_score": 60.0,
        "overview": {
            "code": stir,
            "level": "mahalla",
            "ai_insights_status": "ready",
            "kpis": [
                {"key": "population", "value": 1000, "label": "Population", "format": "number"},
                {"key": "active_businesses", "value": 50, "label": "Active", "format": "number"},
                {"key": "poor_families", "value": None, "label": "Poor", "format": "number"},
                {"key": "unemployed", "value": 5, "label": "Unemployed", "format": "number"},
                {"key": "problem_loans", "value": 2, "label": "Loans", "format": "number"},
                {"key": "rating_score", "value": 60.0, "label": "Rating", "format": "score"},
            ],
            "appeals": {
                "crime": 1,
                "divorce": None,
                "aid": 3,
                "employment": 4,
                "gas": None,
                "registry": registry_value,
                "year": 2026,
                "period": "2026 Q1",
            },
            "detail": {
                "infra": {
                    "road_km": 1.5,
                    "road_dirt_km": None,
                    "road_asphalt_km": 1.5,
                    "no_water": 0,
                    "power_cuts": 2,
                    "power_hrs": None,
                    "medical_km": 0.4,
                    "school": 1,
                    "sport": None,
                    "kindergarten": 1,
                    "tomorqa_ha": None,
                },
                "specialization": {"items": [{"slot": "main", "type": "Service"}], "residual_percent": 50.0},
                "subsidies": {"programs": [], "year": 2026, "data_date": "2026-04-08"},
                "crops": {"seasons": [], "total_homestead_area_sotikh": 0.0},
            },
            "ai_insights": {
                "pros": [f"DO_NOT_SCORE_{ai_marker}_PRO"],
                "cons": [f"DO_NOT_SCORE_{ai_marker}_CON"],
                "model": "Qwen 397B",
                "generated_at": "2026-04-23T10:00:00Z",
            },
        },
        "ai_insights": {
            "status": "ready",
            "ai_insights": {
                "pros": [f"DO_NOT_SCORE_{ai_marker}_TOP_PRO"],
                "cons": [f"DO_NOT_SCORE_{ai_marker}_TOP_CON"],
                "model": "Qwen 397B",
                "generated_at": "2026-04-23T10:00:00Z",
            },
        },
    }


def write_inputs(tmp_path: Path, *, stats_override: dict | None = None, geo_override: dict | None = None) -> dict[str, Path]:
    summary = {
        "generated_at": "2026-05-06T16:01:05.780667",
        "region_code": 1726,
        "region_name": "Tashkent city",
        "districts_count": 12,
        "mahallas_scraped": 585,
        "mahallas_skipped": 0,
        "geo_skipped": 0,
    }
    district = {
        "code": 1726266,
        "name": "Yunusobod",
        "region_code": 1726,
        "region_name": "Tashkent city",
        "mahalla_count": 2,
        "overview": {
            "level": "district",
            "code": 1726266,
            "ai_insights_status": "unavailable",
            "kpis": [{"key": "population", "value": 2000, "label": "Population"}],
            "rating_histogram": {"good": 1},
        },
        "macro": {
            "period": "2026 Q1",
            "district_oktmo": 1726266,
            "indicators": [{"key": "population", "label": "Population", "points": []}],
        },
    }
    geo = geo_override or {
        "type": "FeatureCollection",
        "features": [
            polygon_feature("1001", "Alpha MFY", 69.20, 41.30),
            polygon_feature("1002", "Beta MFY", 69.205, 41.305),
        ],
    }
    stats = stats_override or {
        "district_code": 1726266,
        "district_name": "Yunusobod",
        "region_code": 1726,
        "count": 2,
        "mahallas": [
            stats_record("1001", "Alpha", "A"),
            stats_record("1002", "Beta", "B", registry_value=0),
        ],
    }
    boundary = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[(69.19, 41.29), (69.22, 41.29), (69.22, 41.32), (69.19, 41.32)]],
                },
            }
        ],
    }
    return {
        "summary": write_json(tmp_path / "summary.json", summary),
        "district": write_json(tmp_path / "district.json", district),
        "geo": write_json(tmp_path / "geo.geojson", geo),
        "stats": write_json(tmp_path / "mahallas.json", stats),
        "boundary": write_json(tmp_path / "yunusobod-tumani.geojson", boundary),
    }


def run_handoff(tmp_path: Path, paths: dict[str, Path], extra: list[str] | None = None) -> Path:
    output_dir = tmp_path / "out"
    args = [
        "--summary-json",
        str(paths["summary"]),
        "--district-json",
        str(paths["district"]),
        "--mahalla-geojson",
        str(paths["geo"]),
        "--mahalla-stats-json",
        str(paths["stats"]),
        "--district-boundary-geojson",
        str(paths["boundary"]),
        "--output-dir",
        str(output_dir),
        "--expected-mahalla-count",
        "2",
        "--wrapper-run-id",
        "test-official-wrapper",
    ]
    if extra:
        args.extend(extra)
    code = handoff.main(args)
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


def test_official_handoff_writes_expected_artifacts_and_metadata(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    output_dir = run_handoff(tmp_path, paths)
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    assert (output_dir / "raw_mahallas.geoparquet").exists()
    assert (output_dir / "raw_social_mahalla_stats.parquet").exists()
    assert (output_dir / "district_context.json").exists()
    assert (output_dir / "ai_insights_quarantine.json").exists()
    assert b"geo" in (pq.read_metadata(output_dir / "raw_mahallas.geoparquet").metadata or {})
    assert manifest["record_counts"] == {
        "raw_mahallas": 2,
        "raw_social_mahalla_stats": 2,
        "ai_insights_quarantine_records": 2,
    }
    assert validation["gates"]["stir_join_coverage_expected_both_directions"] is True
    assert validation["gates"]["mahalla_geometry_repair_not_applied"] is True
    assert validation["artifact_readback"]["raw_mahallas_row_count"] == 2


def test_ai_insights_are_quarantined_and_not_in_stats_parquet(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    output_dir = run_handoff(tmp_path, paths)
    stats_rows = pq.read_table(output_dir / "raw_social_mahalla_stats.parquet").to_pylist()
    quarantine = json.loads((output_dir / "ai_insights_quarantine.json").read_text(encoding="utf-8"))

    stats_strings = list(all_strings(stats_rows))
    quarantine_strings = list(all_strings(quarantine))

    assert not any("DO_NOT_SCORE" in value for value in stats_strings)
    assert any("DO_NOT_SCORE_A_PRO" in value for value in quarantine_strings)
    assert all(row["ai_insights_quarantine_ref"] for row in stats_rows)
    assert all(row["ai_insights_excluded_from_scoring"] is True for row in stats_rows)


def test_source_nulls_remain_null_not_zero_filled(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    output_dir = run_handoff(tmp_path, paths)
    stats_rows = pq.read_table(output_dir / "raw_social_mahalla_stats.parquet").to_pylist()
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    first = next(row for row in stats_rows if row["stir"] == "1001")
    assert first["appeals_registry"] is None
    assert first["tomorqa_ha"] is None
    assert first["appeals_registry"] != 0
    assert validation["gates"]["null_counts_recorded"] is True
    assert validation["issues"]


def test_stir_join_mismatch_blocks_handoff(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    payload = json.loads(paths["stats"].read_text(encoding="utf-8"))
    payload["mahallas"][1]["stir"] = "9999"
    write_json(paths["stats"], payload)

    code = handoff.main(
        [
            "--summary-json",
            str(paths["summary"]),
            "--district-json",
            str(paths["district"]),
            "--mahalla-geojson",
            str(paths["geo"]),
            "--mahalla-stats-json",
            str(paths["stats"]),
            "--output-dir",
            str(tmp_path / "bad-out"),
            "--expected-mahalla-count",
            "2",
        ]
    )

    assert code == 2
    assert not (tmp_path / "bad-out").exists()


def test_invalid_mahalla_geometry_blocks_without_repair(tmp_path: Path) -> None:
    invalid_polygon = Polygon([(69.20, 41.30), (69.21, 41.31), (69.20, 41.31), (69.21, 41.30), (69.20, 41.30)])
    geo = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"stir": "1001", "mahalla_name": "Alpha", "district_oktmo": 1726266},
                "geometry": mapping(invalid_polygon),
            },
            polygon_feature("1002", "Beta MFY", 69.205, 41.305),
        ],
    }
    paths = write_inputs(tmp_path, geo_override=geo)

    code = handoff.main(
        [
            "--summary-json",
            str(paths["summary"]),
            "--district-json",
            str(paths["district"]),
            "--mahalla-geojson",
            str(paths["geo"]),
            "--mahalla-stats-json",
            str(paths["stats"]),
            "--output-dir",
            str(tmp_path / "invalid-out"),
            "--expected-mahalla-count",
            "2",
        ]
    )

    assert code == 2
    assert not (tmp_path / "invalid-out").exists()


def test_optional_unclosed_boundary_normalizes_with_warning_and_handoff_continues(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    output_dir = run_handoff(tmp_path, paths)
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))

    issue_codes = {issue["code"] for issue in validation["issues"]}
    assert "district_boundary_normalized_for_comparison" in issue_codes
    assert manifest["qa_summary"]["boundary_comparison"]["status"] == "ok"
    assert manifest["qa_summary"]["boundary_comparison"]["boundary_qa"]["ring_closure_repair_count"] > 0


def test_manifest_sidecars_and_records_do_not_leak_absolute_paths(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path)
    output_dir = run_handoff(tmp_path, paths)
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    district_context = json.loads((output_dir / "district_context.json").read_text(encoding="utf-8"))
    quarantine = json.loads((output_dir / "ai_insights_quarantine.json").read_text(encoding="utf-8"))
    mahallas = gpd.read_parquet(output_dir / "raw_mahallas.geoparquet")
    stats = pq.read_table(output_dir / "raw_social_mahalla_stats.parquet").to_pylist()

    strings = list(all_strings(manifest)) + list(all_strings(validation))
    strings.extend(all_strings(district_context))
    strings.extend(all_strings(quarantine))
    strings.extend(str(value) for value in mahallas.drop(columns=["geometry"]).to_numpy().ravel())
    strings.extend(all_strings(stats))

    drive_users = "C:" + "\\Users"
    slash_users = "C:" + "/Users"
    assert not any(str(tmp_path) in value for value in strings)
    assert not any(drive_users in value or slash_users in value for value in strings)
    assert any("official_geo_social/" in value for value in strings)
