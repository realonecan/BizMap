from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from tools.processing import yandex_raw_handoff as handoff


def write_json(path: Path, payload: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def base_payloads(tmp_path: Path) -> tuple[Path, Path, Path]:
    run_id = "bizmap_yunusobod_food_20260624_capped01"
    summary = {
        "generated_at": "2026-06-24T10:00:00+00:00",
        "config_file": r"C:\Users\operator\Desktop\local_yandex_scraper\scraper\config\config.json",
        "parser_run_id": run_id,
        "region_key": "yunusobod",
        "category": "restaurants",
        "max_results_per_query": 10,
        "max_reviews_per_business": 3,
        "search_plan": [{"query": "restaurants"}],
        "summary": {
            "status": "completed",
            "total_search_queries": 42,
            "completed_search_queries": 42,
            "failed_search_queries": 0,
            "pending_search_queries": 0,
            "categories": [
                {
                    "key": "restaurants",
                    "business_count": 2,
                    "review_count": 2,
                    "businesses_file": r"C:\Users\operator\Desktop\local_yandex_scraper\scraper\runs\biz.json",
                    "reviews_file": r"C:\Users\operator\Desktop\local_yandex_scraper\scraper\runs\rev.json",
                }
            ],
        },
        "region_bbox": {"lat_min": 41.2, "lat_max": 41.4, "lon_min": 69.2, "lon_max": 69.4},
    }
    businesses = {
        "generated_at": "2026-06-24T10:00:00+00:00",
        "config_file": r"C:\Users\operator\Desktop\local_yandex_scraper\scraper\config\config.json",
        "parser_run_id": run_id,
        "region_key": "yunusobod",
        "category": "restaurants",
        "region_bbox": summary["region_bbox"],
        "businesses": [
            {
                "business_id": "b1",
                "yandex_org_id": "yo1",
                "source": "yandex_maps",
                "name": "Cafe One",
                "lat": 41.31,
                "lon": 69.28,
                "parser_run_id": run_id,
                "scraped_at": "2026-06-24T10:00:00+00:00",
                "region_key": "yunusobod",
                "category": "restaurants",
                "source_url": "https://example.test/b1",
                "metadata_path": r"C:\Users\operator\Desktop\local_yandex_scraper\scraper\runs\detail.json",
                "features_raw": ["delivery"],
            },
            {
                "business_id": "b2",
                "yandex_org_id": "yo2",
                "source": "yandex_maps",
                "name": "Cafe Two",
                "lat": 41.32,
                "lon": 69.29,
                "parser_run_id": run_id,
                "scraped_at": "2026-06-24T10:00:00+00:00",
                "region_key": "yunusobod",
                "category": "restaurants",
                "source_url": "https://example.test/b2",
                "features_raw": [],
            },
        ],
    }
    reviews = {
        "generated_at": "2026-06-24T10:00:00+00:00",
        "config_file": r"C:\Users\operator\Desktop\local_yandex_scraper\scraper\config\config.json",
        "parser_run_id": run_id,
        "region_key": "yunusobod",
        "category": "restaurants",
        "reviews": [
            {
                "review_id": "r1",
                "business_id": "b1",
                "yandex_org_id": "yo1",
                "source": "yandex_maps",
                "parser_run_id": run_id,
                "region_key": "yunusobod",
                "category": "restaurants",
                "review_date": "2026-05-10",
                "review_rating": 5,
                "review_text": "Good",
                "scraped_at": "2026-06-24T10:00:00+00:00",
            },
            {
                "review_id": "r2",
                "business_id": "b2",
                "yandex_org_id": "yo2",
                "source": "yandex_maps",
                "parser_run_id": run_id,
                "region_key": "yunusobod",
                "category": "restaurants",
                "review_date": "10 \u043c\u0430\u044f",
                "review_rating": 4,
                "review_text": "Fine",
                "scraped_at": "2026-06-24T10:00:00+00:00",
            },
        ],
    }
    return (
        write_json(tmp_path / "summary.json", summary),
        write_json(tmp_path / "businesses.json", businesses),
        write_json(tmp_path / "reviews.json", reviews),
    )


def run_handoff(tmp_path: Path, summary: Path, businesses: Path, reviews: Path) -> Path:
    output_dir = tmp_path / "out"
    code = handoff.main(
        [
            "--summary",
            str(summary),
            "--businesses",
            str(businesses),
            "--reviews",
            str(reviews),
            "--output-dir",
            str(output_dir),
            "--wrapper-run-id",
            "test-wrapper",
            "--max-reviewed-businesses-per-run",
            "20",
        ]
    )
    assert code == 0
    return output_dir


def read_manifest(output_dir: Path) -> dict:
    return json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))


def all_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from all_strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from all_strings(child)


def test_raw_record_hash_ignores_wrapper_additions_and_is_deterministic():
    source = {"b": 2, "a": ["x", {"c": 3}]}
    with_wrapper = dict(source)
    with_wrapper["raw_record_ref"] = "local_yandex_scraper/file.json#/businesses/0"

    assert handoff.raw_record_hash(source) == handoff.raw_record_hash({"a": ["x", {"c": 3}], "b": 2})
    assert handoff.raw_record_hash(source) != handoff.raw_record_hash(with_wrapper)


def test_absolute_paths_are_sanitized_from_manifest_and_records(tmp_path: Path):
    summary, businesses, reviews = base_payloads(tmp_path)
    output_dir = run_handoff(tmp_path, summary, businesses, reviews)
    manifest = read_manifest(output_dir)
    business_rows = pq.read_table(output_dir / "raw_businesses.parquet").to_pylist()

    strings = list(all_strings(manifest)) + list(all_strings(business_rows))
    assert not any("C:\\Users" in value or "C:/Users" in value or "Desktop" in value for value in strings)
    assert any("local_yandex_scraper/" in value for value in strings)


def test_nested_scraper_path_sanitizes_to_single_scraper_prefix():
    path = r"C:\Users\operator\Desktop\scraper\scraper\runs\yandex\export.json"

    assert handoff.sanitize_path_string(path) == "local_yandex_scraper/scraper/runs/yandex/export.json"


def test_review_date_partial_without_year_remains_unresolved(tmp_path: Path):
    summary, businesses, reviews = base_payloads(tmp_path)
    output_dir = run_handoff(tmp_path, summary, businesses, reviews)
    rows = pq.read_table(output_dir / "raw_reviews.parquet").to_pylist()
    partial = next(row for row in rows if row["review_id"] == "r2")

    assert partial["review_date_raw"] == "10 \u043c\u0430\u044f"
    assert partial["review_date_normalized"] is None
    assert partial["review_date_granularity"] == "month_day_no_year"
    assert partial["review_date_parse_status"] == "partial_unresolved"


def test_duplicate_ids_or_unjoined_reviews_fail(tmp_path: Path):
    summary, businesses, reviews = base_payloads(tmp_path)
    review_payload = json.loads(reviews.read_text(encoding="utf-8"))
    review_payload["reviews"][1]["business_id"] = "missing"
    review_payload["reviews"][1]["yandex_org_id"] = "missing"
    write_json(reviews, review_payload)

    assert (
        handoff.main(
            [
                "--summary",
                str(summary),
                "--businesses",
                str(businesses),
                "--reviews",
                str(reviews),
                "--output-dir",
                str(tmp_path / "bad-out"),
            ]
        )
        == 2
    )

    summary, businesses, reviews = base_payloads(tmp_path / "dup")
    business_payload = json.loads(businesses.read_text(encoding="utf-8"))
    business_payload["businesses"][1]["business_id"] = "b1"
    write_json(businesses, business_payload)

    assert (
        handoff.main(
            [
                "--summary",
                str(summary),
                "--businesses",
                str(businesses),
                "--reviews",
                str(reviews),
                "--output-dir",
                str(tmp_path / "dup-out"),
            ]
        )
        == 2
    )


def test_successful_run_writes_parquet_files_and_manifest_cap_metadata(tmp_path: Path):
    summary, businesses, reviews = base_payloads(tmp_path)
    output_dir = run_handoff(tmp_path, summary, businesses, reviews)
    manifest = read_manifest(output_dir)

    assert (output_dir / "raw_businesses.parquet").exists()
    assert (output_dir / "raw_reviews.parquet").exists()
    assert manifest["is_capped_export"] is True
    assert manifest["max_results_per_query"] == 10
    assert manifest["max_reviews_per_business"] == 3
    assert manifest["max_reviewed_businesses_per_run"] == 20
    assert manifest["coverage_semantics"] == handoff.COVERAGE_SEMANTICS
    assert manifest["record_counts"] == {"businesses": 2, "reviews": 2}
