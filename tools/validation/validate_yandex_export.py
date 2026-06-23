#!/usr/bin/env python3
"""Validate Yandex-like BizMap export JSON files without running a scraper."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
from typing import Any, Iterable


VALIDATOR_VERSION = "0.1.0"

TASHKENT_PLAUSIBLE_BBOX = {
    "lat_min": 41.10,
    "lat_max": 41.45,
    "lon_min": 69.10,
    "lon_max": 69.45,
}

BUSINESS_TEXT_FIELDS = {
    "name",
    "normalized_name",
    "address",
    "category",
    "category_label",
    "subcategory",
    "search_query",
    "first_seen_query",
    "last_seen_query",
    "region_name",
    "city",
    "working_hours_raw",
    "services_raw",
    "products_raw",
    "features_raw",
    "price_raw",
}

REVIEW_TEXT_FIELDS = {
    "business_name",
    "business_address",
    "category",
    "category_label",
    "search_query",
    "review_author",
    "review_date",
    "review_text",
    "review_language",
}

LAT_KEYS = ("lat", "latitude", "business_lat")
LON_KEYS = ("lon", "longitude", "business_lon")
CATEGORY_KEYS = (
    "category",
    "category_label",
    "search_query",
    "subcategory",
    "matched_queries",
    "type",
    "types",
    "rubric",
    "rubrics",
)
BUSINESS_URL_KEYS = ("source_url", "href", "reviews_page_url")
REVIEW_JOIN_KEYS = ("business_id", "yandex_org_id")
NULL_TEXT_MARKER_KEYS = (
    "review_text_is_null",
    "review_text_missing_reason",
    "text_missing_reason",
    "has_review_text",
    "is_text_review",
    "non_text_review",
)
ATTENDANCE_KEYS = (
    "attendance",
    "activity",
    "attendance_payload",
    "attendance_raw",
    "popular_times",
    "visitor_activity",
    "activity_buckets",
)

ABSOLUTE_PATH_RE = re.compile(
    r"(^[A-Za-z]:\\)|(^\\\\)|(^/(?:Users|home|mnt|var|tmp|opt)/)"
)
MOJIBAKE_RE = re.compile(
    r"(?:\u00d0|\u00d1|\u00c2|\ufffd|"
    r"\u0420[\u00a0-\u00bf\u0402-\u040f\u0452-\u045f\u0490\u201a-\u203a]|"
    r"\u0421[\u0080-\u00bf\u0402-\u040f\u0452-\u045f\u0490\u201a-\u203a])"
)

MONTH_NAME_RE = re.compile(
    r"\b\d{1,2}\s+"
    r"(?:\u044f\u043d\u0432\u0430\u0440\u044f|\u0444\u0435\u0432\u0440\u0430\u043b\u044f|"
    r"\u043c\u0430\u0440\u0442\u0430|\u0430\u043f\u0440\u0435\u043b\u044f|\u043c\u0430\u044f|"
    r"\u0438\u044e\u043d\u044f|\u0438\u044e\u043b\u044f|\u0430\u0432\u0433\u0443\u0441\u0442\u0430|"
    r"\u0441\u0435\u043d\u0442\u044f\u0431\u0440\u044f|\u043e\u043a\u0442\u044f\u0431\u0440\u044f|"
    r"\u043d\u043e\u044f\u0431\u0440\u044f|\u0434\u0435\u043a\u0430\u0431\u0440\u044f|"
    r"yanvar|fevral|mart|aprel|may|iyun|iyul|"
    r"avgust|sentabr|oktabr|noyabr|dekabr)\b",
    re.IGNORECASE,
)
RELATIVE_DATE_RE = re.compile(
    r"\b(?:\u0441\u0435\u0433\u043e\u0434\u043d\u044f|\u0432\u0447\u0435\u0440\u0430|"
    r"\u043f\u043e\u0437\u0430\u0432\u0447\u0435\u0440\u0430|\u043d\u0430\u0437\u0430\u0434|"
    r"\u0434\u0435\u043d\u044c|\u0434\u043d\u044f|\u0434\u043d\u0435\u0439|"
    r"\u043d\u0435\u0434\u0435\u043b|\u043c\u0435\u0441\u044f\u0446|"
    r"\u043c\u0435\u0441\u044f\u0446\u0430|\u043c\u0435\u0441\u044f\u0446\u0435\u0432|"
    r"\u0433\u043e\u0434|\u0433\u043e\u0434\u0430|\u043b\u0435\u0442|"
    r"today|yesterday|ago|day|week|month|year)\b",
    re.IGNORECASE,
)


def is_present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip() != ""
    if isinstance(value, (list, dict, tuple, set)):
        return len(value) > 0
    return True


def load_json(path: Path) -> Any:
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as exc:
        raise SystemExit(f"Input file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {path}: {exc}") from exc


def records_from_payload(payload: Any, keys: Iterable[str]) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    if not isinstance(payload, dict):
        return []
    for key in keys:
        rows = payload.get(key)
        if isinstance(rows, list):
            return [row for row in rows if isinstance(row, dict)]
    return []


def sanitized_path(path: Path | str) -> str:
    """Return a report-safe path that does not expose local absolute roots."""
    raw = str(path)
    normalized = raw.replace("\\", "/")
    lowered = normalized.lower()
    marker = "/scraper/"
    if marker in lowered:
        index = lowered.index(marker) + len(marker)
        return "local_yandex_scraper/" + normalized[index:].lstrip("/")
    parts = PureWindowsPath(raw).parts
    lower_parts = [part.lower() for part in parts]
    if "scraper" in lower_parts:
        index = lower_parts.index("scraper") + 1
        return "local_yandex_scraper/" + "/".join(parts[index:])
    if Path(raw).is_absolute() or ABSOLUTE_PATH_RE.search(raw):
        return f"<absolute-local-path>/{Path(raw).name}"
    return normalized


def looks_like_absolute_path(value: str) -> bool:
    return bool(ABSOLUTE_PATH_RE.search(value.strip()))


def iter_json_strings(value: Any, path: str = "$") -> Iterable[tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, child in value.items():
            yield from iter_json_strings(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from iter_json_strings(child, f"{path}[{index}]")


def iter_selected_strings(
    record: dict[str, Any], fields: set[str]
) -> Iterable[tuple[str, str]]:
    for field in fields:
        if field not in record:
            continue
        yield from iter_json_strings(record[field], field)


def first_present_value(record: dict[str, Any], keys: Iterable[str]) -> tuple[str | None, Any]:
    for key in keys:
        if key in record and is_present(record[key]):
            return key, record[key]
    return None, None


def to_float(value: Any) -> tuple[float | None, bool]:
    """Return parsed float and whether the original JSON type was numeric."""
    if isinstance(value, bool) or value is None:
        return None, False
    if isinstance(value, (int, float)):
        number = float(value)
        if math.isfinite(number):
            return number, True
        return None, True
    if isinstance(value, str):
        try:
            number = float(value.replace(",", "."))
        except ValueError:
            return None, False
        if math.isfinite(number):
            return number, False
    return None, False


def parse_iso_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    candidate = value.strip()
    if candidate.endswith("Z"):
        candidate = candidate[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(candidate)
    except ValueError:
        return None


def classify_review_date(value: Any) -> str:
    if not is_present(value):
        return "missing"
    if parse_iso_datetime(value):
        return "iso_like"
    text = str(value).strip()
    if RELATIVE_DATE_RE.search(text):
        return "relative"
    if MONTH_NAME_RE.search(text):
        return "partial_no_year"
    if re.search(r"\b\d{4}\b", text):
        return "year_present_unparsed"
    return "source_shaped_unparsed"


def is_inside_bbox(lat: float, lon: float, bbox: dict[str, Any]) -> bool:
    try:
        lat_min = float(bbox["lat_min"])
        lat_max = float(bbox["lat_max"])
        lon_min = float(bbox["lon_min"])
        lon_max = float(bbox["lon_max"])
    except (KeyError, TypeError, ValueError):
        return True
    return lat_min <= lat <= lat_max and lon_min <= lon <= lon_max


def duplicate_stats(values: Iterable[Any]) -> dict[str, Any]:
    normalized = [str(value) for value in values if is_present(value)]
    counts = Counter(normalized)
    duplicated = {value: count for value, count in counts.items() if count > 1}
    return {
        "present_count": len(normalized),
        "unique_count": len(counts),
        "duplicate_value_count": len(duplicated),
        "duplicate_row_count": sum(count - 1 for count in duplicated.values()),
        "examples": sorted(duplicated)[:10],
    }


def find_summary_category(summary_payload: Any, category: str | None) -> dict[str, Any] | None:
    if not isinstance(summary_payload, dict):
        return None
    candidates = []
    summary = summary_payload.get("summary")
    if isinstance(summary, dict):
        raw_categories = summary.get("categories")
        if isinstance(raw_categories, list):
            candidates.extend(row for row in raw_categories if isinstance(row, dict))
    raw_categories = summary_payload.get("categories")
    if isinstance(raw_categories, list):
        candidates.extend(row for row in raw_categories if isinstance(row, dict))
    if not candidates:
        return None
    if category is None:
        return candidates[0]
    for row in candidates:
        if row.get("key") == category or row.get("category") == category:
            return row
    return None


def root_value(payload: Any, dotted_path: str) -> Any:
    current = payload
    for part in dotted_path.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


def compact_counter(counter: Counter[str]) -> dict[str, int]:
    return {key: counter[key] for key in sorted(counter)}


class ValidationResult:
    def __init__(self) -> None:
        self.issues: list[dict[str, Any]] = []

    def add_issue(
        self,
        severity: str,
        code: str,
        message: str,
        affected_count: int = 1,
        examples: list[str] | None = None,
    ) -> None:
        if affected_count <= 0:
            return
        issue: dict[str, Any] = {
            "severity": severity,
            "code": code,
            "message": message,
            "affected_count": affected_count,
        }
        if examples:
            issue["examples"] = examples[:10]
        self.issues.append(issue)

    def counts(self) -> dict[str, int]:
        counts = Counter(issue["severity"] for issue in self.issues)
        return {
            "blockers": counts.get("blocker", 0),
            "warnings": counts.get("warning", 0),
            "info": counts.get("info", 0),
        }

    def verdict(self) -> str:
        counts = self.counts()
        if counts["blockers"] > 0:
            return "not_ready"
        if counts["warnings"] > 0:
            return "ready_with_warnings"
        return "ready_for_raw_handoff"


def validate_run_identity(
    result: ValidationResult,
    summary_payload: Any,
    business_payload: Any,
    review_payload: Any,
    businesses: list[dict[str, Any]],
    reviews: list[dict[str, Any]],
    args: argparse.Namespace,
) -> dict[str, Any]:
    roots = {
        "summary": summary_payload,
        "businesses": business_payload,
        "reviews": review_payload,
    }
    root_run_ids = {
        name: payload.get("parser_run_id")
        for name, payload in roots.items()
        if isinstance(payload, dict) and is_present(payload.get("parser_run_id"))
    }
    business_run_ids = Counter(
        str(row.get("parser_run_id")) for row in businesses if is_present(row.get("parser_run_id"))
    )
    review_run_ids = Counter(
        str(row.get("parser_run_id")) for row in reviews if is_present(row.get("parser_run_id"))
    )
    all_run_ids = set(root_run_ids.values()) | set(business_run_ids) | set(review_run_ids)

    missing_business_run_ids = sum(1 for row in businesses if not is_present(row.get("parser_run_id")))
    missing_review_run_ids = sum(1 for row in reviews if not is_present(row.get("parser_run_id")))

    result.add_issue(
        "blocker",
        "missing_business_parser_run_id",
        "Business rows missing parser_run_id cannot be tied to a single export run.",
        missing_business_run_ids,
    )
    result.add_issue(
        "blocker",
        "missing_review_parser_run_id",
        "Review rows missing parser_run_id cannot be tied to a single export run.",
        missing_review_run_ids,
    )
    if len(all_run_ids) > 1:
        result.add_issue(
            "blocker",
            "mixed_parser_run_ids",
            "Summary, businesses, and reviews contain multiple parser_run_id values.",
            len(all_run_ids),
            sorted(all_run_ids),
        )
    if not root_run_ids.get("summary"):
        result.add_issue(
            "blocker",
            "missing_summary_parser_run_id",
            "Summary JSON has no parser_run_id.",
        )

    generated_at = {
        name: payload.get("generated_at")
        for name, payload in roots.items()
        if isinstance(payload, dict) and is_present(payload.get("generated_at"))
    }
    if "summary" not in generated_at:
        result.add_issue(
            "blocker",
            "missing_summary_generated_at",
            "Summary JSON has no generated_at timestamp.",
        )
    if "businesses" not in generated_at:
        result.add_issue(
            "warning",
            "missing_business_generated_at",
            "Business JSON has no file-level generated_at timestamp.",
        )
    if "reviews" not in generated_at:
        result.add_issue(
            "warning",
            "missing_review_generated_at",
            "Review JSON has no file-level generated_at timestamp.",
        )

    statuses: dict[str, Any] = {}
    if isinstance(summary_payload, dict):
        summary_status = summary_payload.get("status") or root_value(summary_payload, "summary.status")
        if is_present(summary_status):
            statuses["summary"] = summary_status
    for name, payload in (("businesses", business_payload), ("reviews", review_payload)):
        if isinstance(payload, dict) and is_present(payload.get("status")):
            statuses[name] = payload.get("status")
    for name, status in statuses.items():
        if status != "completed":
            result.add_issue(
                "blocker",
                f"{name}_status_not_completed",
                f"{name} JSON status is {status!r}, not 'completed'.",
            )

    total_queries = root_value(summary_payload, "summary.total_search_queries")
    completed_queries = root_value(summary_payload, "summary.completed_search_queries")
    failed_queries = root_value(summary_payload, "summary.failed_search_queries")
    pending_queries = root_value(summary_payload, "summary.pending_search_queries")

    if args.min_total_search_queries is not None:
        try:
            observed_queries = int(total_queries)
        except (TypeError, ValueError):
            observed_queries = -1
        if observed_queries < args.min_total_search_queries:
            result.add_issue(
                "blocker",
                "total_search_queries_below_expected",
                "Run query count is below the expected current Yunusobod restaurants plan.",
                max(args.min_total_search_queries - max(observed_queries, 0), 1),
                [f"observed={observed_queries}", f"expected_min={args.min_total_search_queries}"],
            )
    for code, value in (
        ("failed_search_queries_present", failed_queries),
        ("pending_search_queries_present", pending_queries),
    ):
        try:
            count = int(value)
        except (TypeError, ValueError):
            count = 0
        result.add_issue(
            "blocker",
            code,
            "Run has failed or pending search queries.",
            count,
        )
    if total_queries is not None and completed_queries is not None:
        try:
            if int(total_queries) != int(completed_queries):
                result.add_issue(
                    "blocker",
                    "completed_search_query_mismatch",
                    "Completed search query count does not equal total search query count.",
                )
        except (TypeError, ValueError):
            result.add_issue(
                "warning",
                "search_query_counts_unparseable",
                "Search query counts are present but not parseable as integers.",
            )

    region_keys = {
        str(value)
        for value in (
            root_value(summary_payload, "region_key"),
            root_value(business_payload, "region_key"),
            root_value(review_payload, "region_key"),
        )
        if is_present(value)
    }
    if args.expected_region_key and args.expected_region_key not in region_keys:
        result.add_issue(
            "blocker",
            "unexpected_region_key",
            "Export region_key does not match the expected pilot region.",
            len(region_keys) or 1,
            sorted(region_keys) or ["<missing>"],
        )
    if args.reject_test_runs and any("test" in key.lower() for key in region_keys | all_run_ids):
        result.add_issue(
            "blocker",
            "test_run_rejected",
            "Export appears to be a test run and --reject-test-runs was set.",
        )
    elif any("test" in key.lower() for key in region_keys | all_run_ids):
        result.add_issue(
            "warning",
            "test_run_detected",
            "Export appears to be a test run; do not use it as district-scale Phase 0 evidence.",
        )

    return {
        "root_parser_run_ids": root_run_ids,
        "business_record_parser_run_ids": dict(business_run_ids),
        "review_record_parser_run_ids": dict(review_run_ids),
        "unique_parser_run_ids": sorted(all_run_ids),
        "generated_at": generated_at,
        "status": statuses,
        "region_keys": sorted(region_keys),
        "search_queries": {
            "total": total_queries,
            "completed": completed_queries,
            "failed": failed_queries,
            "pending": pending_queries,
            "expected_min": args.min_total_search_queries,
        },
    }


def validate_businesses(
    result: ValidationResult,
    summary_payload: Any,
    business_payload: Any,
    businesses: list[dict[str, Any]],
    args: argparse.Namespace,
) -> dict[str, Any]:
    if not businesses:
        result.add_issue("blocker", "no_business_rows", "Business export has no records.")
        return {"count": 0}

    required_fields = ("business_id", "source", "yandex_org_id", "name", "parser_run_id", "scraped_at")
    missing_by_field: dict[str, int] = {}
    for field in required_fields:
        count = sum(1 for row in businesses if not is_present(row.get(field)))
        missing_by_field[field] = count
        result.add_issue(
            "blocker",
            f"missing_business_{field}",
            f"Business rows missing required field {field}.",
            count,
        )

    missing_lat = 0
    missing_lon = 0
    coordinate_string_count = 0
    invalid_coordinate_count = 0
    outside_tashkent_count = 0
    outside_region_bbox_count = 0
    swapped_coordinate_suspects = 0

    region_bbox = None
    for payload in (business_payload, summary_payload):
        if isinstance(payload, dict) and isinstance(payload.get("region_bbox"), dict):
            region_bbox = payload["region_bbox"]
            break

    for row in businesses:
        _, lat_value = first_present_value(row, LAT_KEYS)
        _, lon_value = first_present_value(row, LON_KEYS)
        if not is_present(lat_value):
            missing_lat += 1
        if not is_present(lon_value):
            missing_lon += 1
        lat, lat_was_number = to_float(lat_value)
        lon, lon_was_number = to_float(lon_value)
        if lat is None or lon is None:
            invalid_coordinate_count += 1
            continue
        if not lat_was_number or not lon_was_number:
            coordinate_string_count += 1
        if not is_inside_bbox(lat, lon, TASHKENT_PLAUSIBLE_BBOX):
            outside_tashkent_count += 1
        if region_bbox and not is_inside_bbox(lat, lon, region_bbox):
            outside_region_bbox_count += 1
        if is_inside_bbox(lon, lat, TASHKENT_PLAUSIBLE_BBOX) and not is_inside_bbox(
            lat, lon, TASHKENT_PLAUSIBLE_BBOX
        ):
            swapped_coordinate_suspects += 1

    result.add_issue(
        "blocker",
        "missing_business_lat",
        "Business rows missing latitude field.",
        missing_lat,
    )
    result.add_issue(
        "blocker",
        "missing_business_lon",
        "Business rows missing longitude field.",
        missing_lon,
    )
    result.add_issue(
        "blocker",
        "invalid_business_coordinates",
        "Business rows have nonnumeric or impossible coordinates.",
        invalid_coordinate_count,
    )
    result.add_issue(
        "warning",
        "business_coordinate_values_are_strings",
        "Business coordinates parse as numbers but are encoded as JSON strings.",
        coordinate_string_count,
    )
    result.add_issue(
        "blocker",
        "business_coordinates_outside_tashkent_plausible_bbox",
        "Business coordinates fall outside the broad Tashkent plausibility bbox.",
        outside_tashkent_count,
    )
    result.add_issue(
        "warning",
        "business_coordinates_outside_export_bbox",
        "Business coordinates fall outside the export region bbox; bbox is not final district membership.",
        outside_region_bbox_count,
    )
    result.add_issue(
        "blocker",
        "business_coordinates_probably_swapped",
        "Business coordinates look like latitude/longitude may be swapped.",
        swapped_coordinate_suspects,
    )

    missing_category = sum(
        1 for row in businesses if first_present_value(row, CATEGORY_KEYS)[0] is None
    )
    result.add_issue(
        "blocker",
        "missing_business_category_signal",
        "Business rows missing category/category_label/search_query or equivalent source signal.",
        missing_category,
    )

    missing_url = sum(
        1 for row in businesses if first_present_value(row, BUSINESS_URL_KEYS)[0] is None
    )
    result.add_issue(
        "blocker",
        "missing_business_source_url_or_href",
        "Business rows missing source_url/href/reviews_page_url provenance.",
        missing_url,
    )

    business_id_stats = duplicate_stats(row.get("business_id") for row in businesses)
    yandex_org_id_stats = duplicate_stats(row.get("yandex_org_id") for row in businesses)
    result.add_issue(
        "blocker",
        "duplicate_business_id",
        "business_id values are duplicated within the export.",
        business_id_stats["duplicate_row_count"],
        business_id_stats["examples"],
    )
    result.add_issue(
        "blocker",
        "duplicate_yandex_org_id",
        "yandex_org_id values are duplicated within the export.",
        yandex_org_id_stats["duplicate_row_count"],
        yandex_org_id_stats["examples"],
    )

    source_signature_missing = sum(1 for row in businesses if not is_present(row.get("source_signature")))
    raw_ref_missing = sum(
        1
        for row in businesses
        if not (
            is_present(row.get("raw_record_ref"))
            or is_present(row.get("raw_payload_ref"))
            or is_present(row.get("raw_source_ref"))
        )
    )
    result.add_issue(
        "warning",
        "business_source_signature_missing",
        "Business rows do not carry source_signature; downstream wrapper must add sanitized source signature before raw handoff.",
        source_signature_missing,
    )
    result.add_issue(
        "warning",
        "business_raw_record_ref_missing",
        "Business rows do not carry raw_record_ref or equivalent artifact row reference.",
        raw_ref_missing,
    )

    category_counter = Counter(str(row.get("category")) for row in businesses if is_present(row.get("category")))
    source_counter = Counter(str(row.get("source")) for row in businesses if is_present(row.get("source")))

    expected_category = args.expected_category
    if expected_category and category_counter and expected_category not in category_counter:
        result.add_issue(
            "blocker",
            "unexpected_business_category",
            "Business category values do not include the expected category.",
            1,
            sorted(category_counter),
        )

    return {
        "count": len(businesses),
        "missing_required_fields": missing_by_field,
        "business_id_uniqueness": business_id_stats,
        "yandex_org_id_uniqueness": yandex_org_id_stats,
        "coordinates": {
            "tashkent_plausible_bbox": TASHKENT_PLAUSIBLE_BBOX,
            "export_region_bbox": region_bbox,
            "bbox_note": "Export bbox plausibility is not final Yunusobod district polygon inclusion.",
            "missing_lat": missing_lat,
            "missing_lon": missing_lon,
            "invalid_or_nonnumeric": invalid_coordinate_count,
            "json_string_coordinates": coordinate_string_count,
            "outside_tashkent_plausible_bbox": outside_tashkent_count,
            "outside_export_region_bbox": outside_region_bbox_count,
            "swapped_coordinate_suspects": swapped_coordinate_suspects,
        },
        "category_values": compact_counter(category_counter),
        "source_values": compact_counter(source_counter),
        "source_signature_missing": source_signature_missing,
        "raw_record_ref_missing": raw_ref_missing,
    }


def validate_reviews(
    result: ValidationResult,
    businesses: list[dict[str, Any]],
    reviews: list[dict[str, Any]],
) -> dict[str, Any]:
    if not reviews:
        result.add_issue("blocker", "no_review_rows", "Review export has no records.")
        return {"count": 0}

    required_fields = ("review_id", "source", "parser_run_id", "review_date", "review_rating")
    missing_by_field: dict[str, int] = {}
    for field in required_fields:
        count = sum(1 for row in reviews if not is_present(row.get(field)))
        missing_by_field[field] = count
        result.add_issue(
            "blocker",
            f"missing_review_{field}",
            f"Review rows missing required field {field}.",
            count,
        )

    missing_join_key = sum(1 for row in reviews if first_present_value(row, REVIEW_JOIN_KEYS)[0] is None)
    result.add_issue(
        "blocker",
        "missing_review_join_key",
        "Review rows missing both business_id and yandex_org_id.",
        missing_join_key,
    )

    missing_text_or_marker = 0
    empty_text_count = 0
    for row in reviews:
        if "review_text" in row:
            if row["review_text"] == "":
                empty_text_count += 1
            continue
        if any(key in row for key in NULL_TEXT_MARKER_KEYS):
            continue
        missing_text_or_marker += 1
    result.add_issue(
        "blocker",
        "missing_review_text_or_null_marker",
        "Review rows missing review_text and any explicit null-text marker.",
        missing_text_or_marker,
    )
    result.add_issue(
        "warning",
        "empty_review_text",
        "Review rows contain an empty string review_text.",
        empty_text_count,
    )

    review_id_stats = duplicate_stats(row.get("review_id") for row in reviews)
    result.add_issue(
        "blocker",
        "duplicate_review_id",
        "review_id values are duplicated within the export.",
        review_id_stats["duplicate_row_count"],
        review_id_stats["examples"],
    )

    business_ids = {str(row.get("business_id")) for row in businesses if is_present(row.get("business_id"))}
    yandex_org_ids = {str(row.get("yandex_org_id")) for row in businesses if is_present(row.get("yandex_org_id"))}
    unjoined = 0
    review_counts_by_business: Counter[str] = Counter()
    for row in reviews:
        business_id = row.get("business_id")
        yandex_org_id = row.get("yandex_org_id")
        joined = False
        if is_present(business_id) and str(business_id) in business_ids:
            joined = True
            review_counts_by_business[str(business_id)] += 1
        elif is_present(yandex_org_id) and str(yandex_org_id) in yandex_org_ids:
            joined = True
        if not joined:
            unjoined += 1
    result.add_issue(
        "blocker",
        "unjoined_reviews",
        "Review rows do not join to exported businesses by business_id or yandex_org_id.",
        unjoined,
    )

    invalid_rating_count = 0
    rating_string_count = 0
    for row in reviews:
        rating, was_number = to_float(row.get("review_rating"))
        if rating is None or rating < 1 or rating > 5:
            invalid_rating_count += 1
        elif not was_number:
            rating_string_count += 1
    result.add_issue(
        "blocker",
        "invalid_review_rating",
        "Review ratings are missing, nonnumeric, or outside the expected 1-5 range.",
        invalid_rating_count,
    )
    result.add_issue(
        "warning",
        "review_rating_values_are_strings",
        "Review ratings parse as numbers but are encoded as JSON strings.",
        rating_string_count,
    )

    date_classes = Counter(classify_review_date(row.get("review_date")) for row in reviews)
    unnormalized_dates = len(reviews) - date_classes.get("iso_like", 0)
    result.add_issue(
        "warning",
        "review_dates_not_normalized",
        "Review dates are source-shaped/non-ISO; freshness scoring needs a separate normalization layer.",
        unnormalized_dates,
    )

    source_signature_missing = sum(1 for row in reviews if not is_present(row.get("source_signature")))
    raw_ref_missing = sum(
        1
        for row in reviews
        if not (
            is_present(row.get("raw_record_ref"))
            or is_present(row.get("raw_payload_ref"))
            or is_present(row.get("raw_source_ref"))
        )
    )
    result.add_issue(
        "warning",
        "review_source_signature_missing",
        "Review rows do not carry source_signature; downstream wrapper must add sanitized source signature before raw handoff.",
        source_signature_missing,
    )
    result.add_issue(
        "warning",
        "review_raw_record_ref_missing",
        "Review rows do not carry raw_record_ref or equivalent artifact row reference.",
        raw_ref_missing,
    )

    reviewed_business_count = len(review_counts_by_business)
    businesses_without_reviews = max(len(businesses) - reviewed_business_count, 0)

    return {
        "count": len(reviews),
        "missing_required_fields": missing_by_field,
        "review_id_uniqueness": review_id_stats,
        "join_coverage": {
            "joined_reviews": len(reviews) - unjoined,
            "unjoined_reviews": unjoined,
            "join_rate": (len(reviews) - unjoined) / len(reviews) if reviews else None,
            "businesses_with_reviews": reviewed_business_count,
            "businesses_without_reviews": businesses_without_reviews,
        },
        "review_rating": {
            "invalid_or_out_of_range": invalid_rating_count,
            "json_string_ratings": rating_string_count,
        },
        "review_date_classes": compact_counter(date_classes),
        "source_signature_missing": source_signature_missing,
        "raw_record_ref_missing": raw_ref_missing,
    }


def validate_review_coverage(
    result: ValidationResult,
    businesses: list[dict[str, Any]],
    reviews: list[dict[str, Any]],
) -> dict[str, Any]:
    review_counts_by_business = Counter(
        str(row.get("business_id")) for row in reviews if is_present(row.get("business_id"))
    )
    fields = ("text_reviews_total", "review_coverage", "scraped_review_count")
    metrics: dict[str, Any] = {}
    for field in fields:
        present = sum(1 for row in businesses if field in row)
        known = sum(1 for row in businesses if is_present(row.get(field)))
        null_or_unknown = len(businesses) - known
        metrics[field] = {
            "field_present_rows": present,
            "known_rows": known,
            "null_or_unknown_rows": null_or_unknown,
        }

    if metrics["text_reviews_total"]["known_rows"] == 0:
        result.add_issue(
            "warning",
            "text_reviews_total_unknown",
            "text_reviews_total is unavailable for all businesses; review coverage denominator remains unknown.",
            len(businesses),
        )
    if metrics["review_coverage"]["known_rows"] == 0:
        result.add_issue(
            "warning",
            "review_coverage_unknown",
            "review_coverage is unavailable for all businesses; preserve null as unknown, not zero.",
            len(businesses),
        )

    scraped_review_count_mismatch = 0
    scraped_review_count_missing = 0
    for row in businesses:
        business_id = row.get("business_id")
        expected = review_counts_by_business.get(str(business_id), 0)
        actual_value = row.get("scraped_review_count")
        actual, _ = to_float(actual_value)
        if actual is None:
            scraped_review_count_missing += 1
        elif int(actual) != expected:
            scraped_review_count_mismatch += 1
    result.add_issue(
        "warning",
        "scraped_review_count_missing",
        "Businesses missing scraped_review_count cannot be reconciled with review rows.",
        scraped_review_count_missing,
    )
    result.add_issue(
        "warning",
        "scraped_review_count_mismatch",
        "Business scraped_review_count differs from actual linked review rows.",
        scraped_review_count_mismatch,
    )

    invalid_coverage_values = 0
    for row in businesses:
        if not is_present(row.get("review_coverage")):
            continue
        value, _ = to_float(row.get("review_coverage"))
        if value is None or value < 0:
            invalid_coverage_values += 1
    result.add_issue(
        "warning",
        "invalid_review_coverage_values",
        "review_coverage values are nonnumeric or negative.",
        invalid_coverage_values,
    )

    metrics["scraped_review_count_reconciliation"] = {
        "missing": scraped_review_count_missing,
        "mismatched_to_review_rows": scraped_review_count_mismatch,
    }
    return metrics


def validate_attendance(
    result: ValidationResult,
    businesses: list[dict[str, Any]],
) -> dict[str, Any]:
    fields_present = Counter()
    non_null_rows = 0
    invalid_payload_rows = 0
    rows_with_24_slot_arrays = 0

    for row in businesses:
        row_has_payload = False
        row_has_24_slots = False
        for key in ATTENDANCE_KEYS:
            if key not in row:
                continue
            fields_present[key] += 1
            payload = row.get(key)
            if not is_present(payload):
                continue
            row_has_payload = True
            if not isinstance(payload, (dict, list)):
                invalid_payload_rows += 1
            if contains_numeric_24_slot_array(payload):
                row_has_24_slots = True
        if row_has_payload:
            non_null_rows += 1
        if row_has_24_slots:
            rows_with_24_slot_arrays += 1

    result.add_issue(
        "warning",
        "invalid_attendance_payload_shape",
        "Attendance/activity payload exists but is not a dict/list source-shaped payload.",
        invalid_payload_rows,
    )

    return {
        "optional": True,
        "available_rows": non_null_rows,
        "fields_present": compact_counter(fields_present),
        "invalid_payload_rows": invalid_payload_rows,
        "rows_with_numeric_24_slot_arrays": rows_with_24_slot_arrays,
        "note": "Attendance/activity is optional for this validator; absence is unknown coverage, not a zero activity signal.",
    }


def contains_numeric_24_slot_array(value: Any) -> bool:
    if isinstance(value, list):
        if len(value) == 24 and all(isinstance(item, (int, float)) and not isinstance(item, bool) for item in value):
            return True
        return any(contains_numeric_24_slot_array(item) for item in value)
    if isinstance(value, dict):
        return any(contains_numeric_24_slot_array(item) for item in value.values())
    return False


def validate_encoding(
    result: ValidationResult,
    businesses: list[dict[str, Any]],
    reviews: list[dict[str, Any]],
) -> dict[str, Any]:
    business_hits: list[str] = []
    review_hits: list[str] = []
    for index, row in enumerate(businesses):
        for field_path, text in iter_selected_strings(row, BUSINESS_TEXT_FIELDS):
            if MOJIBAKE_RE.search(text):
                business_hits.append(f"businesses[{index}].{field_path}")
                break
    for index, row in enumerate(reviews):
        for field_path, text in iter_selected_strings(row, REVIEW_TEXT_FIELDS):
            if MOJIBAKE_RE.search(text):
                review_hits.append(f"reviews[{index}].{field_path}")
                break
    result.add_issue(
        "warning",
        "business_text_mojibake_indicators",
        "Business text fields contain mojibake/replacement-character indicators.",
        len(business_hits),
        business_hits[:10],
    )
    result.add_issue(
        "warning",
        "review_text_mojibake_indicators",
        "Review text fields contain mojibake/replacement-character indicators.",
        len(review_hits),
        review_hits[:10],
    )
    return {
        "business_rows_with_mojibake_indicators": len(business_hits),
        "review_rows_with_mojibake_indicators": len(review_hits),
        "sample_locations": {
            "businesses": business_hits[:10],
            "reviews": review_hits[:10],
        },
    }


def validate_absolute_paths(
    result: ValidationResult,
    summary_payload: Any,
    business_payload: Any,
    review_payload: Any,
) -> dict[str, Any]:
    hits: list[str] = []
    for label, payload in (
        ("summary", summary_payload),
        ("businesses", business_payload),
        ("reviews", review_payload),
    ):
        for path, text in iter_json_strings(payload, label):
            if looks_like_absolute_path(text):
                hits.append(path)
    result.add_issue(
        "warning",
        "absolute_local_paths_in_export_metadata",
        "Export metadata contains absolute local paths; sanitize before docs/raw handoff.",
        len(hits),
        hits[:10],
    )
    return {"absolute_path_string_count": len(hits), "field_paths": hits[:50]}


def build_result(args: argparse.Namespace) -> dict[str, Any]:
    summary_payload = load_json(args.summary)
    business_payload = load_json(args.businesses)
    review_payload = load_json(args.reviews)
    businesses = records_from_payload(business_payload, ("businesses", "records", "data"))
    reviews = records_from_payload(review_payload, ("reviews", "records", "data"))

    result = ValidationResult()

    if isinstance(summary_payload, dict):
        summary_category = find_summary_category(summary_payload, args.expected_category)
        if args.expected_category and summary_category is None:
            result.add_issue(
                "blocker",
                "expected_category_missing_from_summary",
                "Summary JSON does not include the expected category.",
                1,
                [args.expected_category],
            )
        elif summary_category:
            expected_business_count = summary_category.get("business_count")
            expected_review_count = summary_category.get("review_count")
            try:
                expected_business_total = int(expected_business_count)
            except (TypeError, ValueError):
                expected_business_total = None
            try:
                expected_review_total = int(expected_review_count)
            except (TypeError, ValueError):
                expected_review_total = None
            if expected_business_count is not None and expected_business_total is None:
                result.add_issue(
                    "warning",
                    "summary_business_count_unparseable",
                    "Summary category business_count is present but not parseable as an integer.",
                )
            if expected_review_count is not None and expected_review_total is None:
                result.add_issue(
                    "warning",
                    "summary_review_count_unparseable",
                    "Summary category review_count is present but not parseable as an integer.",
                )
            if expected_business_total is not None and expected_business_total != len(businesses):
                result.add_issue(
                    "blocker",
                    "summary_business_count_mismatch",
                    "Summary category business_count does not match business JSON row count.",
                )
            if expected_review_total is not None and expected_review_total != len(reviews):
                result.add_issue(
                    "blocker",
                    "summary_review_count_mismatch",
                    "Summary category review_count does not match review JSON row count.",
                )
    else:
        summary_category = None

    checks = {
        "run_identity": validate_run_identity(
            result, summary_payload, business_payload, review_payload, businesses, reviews, args
        ),
        "businesses": validate_businesses(result, summary_payload, business_payload, businesses, args),
        "reviews": validate_reviews(result, businesses, reviews),
        "review_coverage": validate_review_coverage(result, businesses, reviews),
        "attendance_activity": validate_attendance(result, businesses),
        "encoding": validate_encoding(result, businesses, reviews),
        "absolute_path_hygiene": validate_absolute_paths(result, summary_payload, business_payload, review_payload),
    }

    if summary_category:
        checks["summary_category"] = {
            key: value
            for key, value in summary_category.items()
            if key not in {"businesses_file", "reviews_file"}
        }

    output = {
        "validator": {
            "name": "validate_yandex_export",
            "version": VALIDATOR_VERSION,
            "validated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        },
        "inputs": {
            "summary": sanitized_path(args.summary),
            "businesses": sanitized_path(args.businesses),
            "reviews": sanitized_path(args.reviews),
        },
        "expectations": {
            "expected_region_key": args.expected_region_key,
            "expected_category": args.expected_category,
            "min_total_search_queries": args.min_total_search_queries,
            "reject_test_runs": args.reject_test_runs,
        },
        "record_counts": {
            "businesses": len(businesses),
            "reviews": len(reviews),
        },
        "readiness_verdict": result.verdict(),
        "issue_counts": result.counts(),
        "issues": result.issues,
        "checks": checks,
        "notes": [
            "Coordinate bbox checks are plausibility checks only; they are not final Yunusobod district polygon inclusion.",
            "Null review coverage and missing attendance/activity are preserved as unknown, not converted to zero.",
            "This validator never runs Selenium, browser, network calls, live canaries, or scrape jobs.",
        ],
    }
    if args.selection_note:
        output["selection_note"] = args.selection_note
    return output


def render_human(result: dict[str, Any]) -> str:
    lines = [
        "Yandex export validation",
        f"  verdict: {result['readiness_verdict']}",
        (
            "  issues: "
            f"{result['issue_counts']['blockers']} blockers, "
            f"{result['issue_counts']['warnings']} warnings, "
            f"{result['issue_counts']['info']} info"
        ),
        f"  businesses: {result['record_counts']['businesses']}",
        f"  reviews: {result['record_counts']['reviews']}",
        f"  summary: {result['inputs']['summary']}",
        f"  businesses file: {result['inputs']['businesses']}",
        f"  reviews file: {result['inputs']['reviews']}",
        "",
        "Top issues:",
    ]
    if not result["issues"]:
        lines.append("  none")
    else:
        for issue in result["issues"][:20]:
            lines.append(
                "  "
                f"[{issue['severity']}] {issue['code']}: "
                f"{issue['message']} "
                f"(affected={issue['affected_count']})"
            )
    lines.extend(
        [
            "",
            "Notes:",
            "  bbox checks are not final district polygon inclusion",
            "  null coverage/activity values remain unknown, not zero",
        ]
    )
    return "\n".join(lines)


def render_markdown(result: dict[str, Any]) -> str:
    issue_lines = []
    for severity in ("blocker", "warning", "info"):
        matching = [issue for issue in result["issues"] if issue["severity"] == severity]
        if not matching:
            issue_lines.append(f"### {severity.title()}s\n\nNone.")
            continue
        rows = [
            f"- `{issue['code']}`: {issue['message']} Affected: {issue['affected_count']}."
            for issue in matching
        ]
        issue_lines.append(f"### {severity.title()}s\n\n" + "\n".join(rows))

    checks = result["checks"]
    run_identity = checks["run_identity"]
    businesses = checks["businesses"]
    reviews = checks["reviews"]
    review_coverage = checks["review_coverage"]
    attendance = checks["attendance_activity"]
    encoding = checks["encoding"]
    path_hygiene = checks["absolute_path_hygiene"]

    selection = result.get("selection_note") or "Not provided."
    expected_category = result["expectations"].get("expected_category") or "<category>"
    expected_region = result["expectations"].get("expected_region_key") or "<region>"
    min_queries = result["expectations"].get("min_total_search_queries")
    min_query_line = (
        f" --min-total-search-queries {min_queries}" if min_queries is not None else ""
    )
    example = (
        "python tools/validation/validate_yandex_export.py "
        "--summary local_yandex_scraper/runs/yandex/<summary>.json "
        "--businesses local_yandex_scraper/runs/yandex/<businesses>.json "
        "--reviews local_yandex_scraper/runs/yandex/<reviews>.json "
        f"--expected-region-key {expected_region} "
        f"--expected-category {expected_category}"
        f"{min_query_line} "
        "--reject-test-runs"
    )

    return "\n".join(
        [
            "# Yandex Current Export Validation Report",
            "",
            f"Generated by: `tools/validation/validate_yandex_export.py` v{VALIDATOR_VERSION}",
            f"Validated at: `{result['validator']['validated_at']}`",
            "",
            "## Scope",
            "",
            "Read-only validation of Yandex-like Yunusobod restaurants export JSON artifacts. The validator did not run the scraper, Selenium, browser, network, live canary, or any scrape job.",
            "",
            "## Inputs",
            "",
            f"- Summary: `{result['inputs']['summary']}`",
            f"- Businesses: `{result['inputs']['businesses']}`",
            f"- Reviews: `{result['inputs']['reviews']}`",
            f"- Selection note: {selection}",
            "",
            "## Verdict",
            "",
            f"- Phase 0 readiness verdict: `{result['readiness_verdict']}`",
            f"- Blocker issue types: {result['issue_counts']['blockers']}",
            f"- Warning issue types: {result['issue_counts']['warnings']}",
            f"- Business rows: {result['record_counts']['businesses']}",
            f"- Review rows: {result['record_counts']['reviews']}",
            "",
            "## Key Metrics",
            "",
            f"- Parser run IDs: `{', '.join(run_identity['unique_parser_run_ids']) or '<missing>'}`",
            f"- Region keys: `{', '.join(run_identity['region_keys']) or '<missing>'}`",
            f"- Search queries: total `{run_identity['search_queries']['total']}`, completed `{run_identity['search_queries']['completed']}`, failed `{run_identity['search_queries']['failed']}`, pending `{run_identity['search_queries']['pending']}`",
            f"- Business ID duplicates: {businesses.get('business_id_uniqueness', {}).get('duplicate_row_count')}",
            f"- Yandex org ID duplicates: {businesses.get('yandex_org_id_uniqueness', {}).get('duplicate_row_count')}",
            f"- Coordinates outside broad Tashkent bbox: {businesses.get('coordinates', {}).get('outside_tashkent_plausible_bbox')}",
            f"- Coordinates outside export bbox: {businesses.get('coordinates', {}).get('outside_export_region_bbox')}",
            f"- Review ID duplicates: {reviews.get('review_id_uniqueness', {}).get('duplicate_row_count')}",
            f"- Unjoined reviews: {reviews.get('join_coverage', {}).get('unjoined_reviews')}",
            f"- Businesses with linked reviews: {reviews.get('join_coverage', {}).get('businesses_with_reviews')}",
            f"- Businesses without linked reviews: {reviews.get('join_coverage', {}).get('businesses_without_reviews')}",
            f"- `text_reviews_total` known rows: {review_coverage.get('text_reviews_total', {}).get('known_rows')}",
            f"- `review_coverage` known rows: {review_coverage.get('review_coverage', {}).get('known_rows')}",
            f"- `scraped_review_count` mismatches: {review_coverage.get('scraped_review_count_reconciliation', {}).get('mismatched_to_review_rows')}",
            f"- Attendance/activity rows with payload: {attendance.get('available_rows')}",
            f"- Business rows with mojibake indicators: {encoding.get('business_rows_with_mojibake_indicators')}",
            f"- Review rows with mojibake indicators: {encoding.get('review_rows_with_mojibake_indicators')}",
            f"- Absolute local path strings in export metadata: {path_hygiene.get('absolute_path_string_count')}",
            "",
            "## Issues",
            "",
            "\n\n".join(issue_lines),
            "",
            "## Validator Command Examples",
            "",
            "Sanitized example:",
            "",
            "```bash",
            example,
            "```",
            "",
            "Write JSON and Markdown outputs:",
            "",
            "```bash",
            "python tools/validation/validate_yandex_export.py "
            "--summary local_yandex_scraper/runs/yandex/<summary>.json "
            "--businesses local_yandex_scraper/runs/yandex/<businesses>.json "
            "--reviews local_yandex_scraper/runs/yandex/<reviews>.json "
            "--json-output <validation-result>.json "
            "--markdown-report docs/ai/data/yandex-current-export-validation-report.md",
            "```",
            "",
            "## Assumptions",
            "",
            "- The input files are existing local export artifacts and were inspected read-only.",
            "- The broad Tashkent bbox is only a coordinate plausibility guard.",
            "- The export region bbox is not a final Yunusobod district polygon.",
            "- Null `text_reviews_total`, null `review_coverage`, and missing attendance/activity are unknown values, not zero.",
            "- The selected export can be a useful schema/data sample even when it is not current enough for raw handoff.",
            "",
            "## Risks And Unresolved Questions",
            "",
            "- Fresh/current district-scale export validation is still required when the current scraper plan differs from the selected artifact.",
            "- Source-use/legal status remains unresolved outside this validator.",
            "- Bbox-filtered businesses still require downstream polygon filtering before H3/micro-zone scoring.",
            "- Review dates remain source-shaped unless a later normalization layer parses them.",
            "- Missing `source_signature` or `raw_record_ref` must be wrapped or added before raw handoff.",
            "",
            "## Checks Run And Results",
            "",
            f"- Validator completed with verdict `{result['readiness_verdict']}`.",
            "- Checked run identity, timestamps, status, query completion, and mixed-run indicators.",
            "- Checked required business fields, ID uniqueness, coordinate plausibility, category/source provenance, and path hygiene.",
            "- Checked required review fields, ID uniqueness, review-to-business joins, rating range, date shape, and text/null-marker presence.",
            "- Checked review coverage fields while preserving null as unknown.",
            "- Checked optional attendance/activity presence and basic payload shape when available.",
            "- Checked mojibake indicators in business and review text fields.",
            "",
            "## Logical Next Step",
            "",
            "Produce and validate a fresh current-version `yunusobod/restaurants` export under parent-approved source-use and run controls, then rerun this validator before raw handoff.",
            "",
        ]
    )


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate existing Yandex-like BizMap export JSON files without running a scraper."
    )
    parser.add_argument("--summary", required=True, type=Path, help="Summary JSON path.")
    parser.add_argument("--businesses", required=True, type=Path, help="Business export JSON path.")
    parser.add_argument("--reviews", required=True, type=Path, help="Review export JSON path.")
    parser.add_argument("--expected-region-key", help="Expected region_key, for example yunusobod.")
    parser.add_argument("--expected-category", help="Expected category key, for example restaurants.")
    parser.add_argument(
        "--min-total-search-queries",
        type=int,
        help="Minimum acceptable summary.total_search_queries for the current run plan.",
    )
    parser.add_argument(
        "--reject-test-runs",
        action="store_true",
        help="Treat parser_run_id/region_key containing 'test' as a blocker.",
    )
    parser.add_argument(
        "--selection-note",
        help="Short sanitized note explaining why these artifacts were selected.",
    )
    parser.add_argument("--json-output", type=Path, help="Optional JSON result output path.")
    parser.add_argument("--markdown-report", type=Path, help="Optional Markdown report output path.")
    parser.add_argument("--print-json", action="store_true", help="Print JSON result to stdout.")
    parser.add_argument(
        "--quiet-human",
        action="store_true",
        help="Suppress human-readable stdout summary unless --print-json is set.",
    )
    parser.add_argument(
        "--fail-on-blockers",
        action="store_true",
        help="Exit with status 2 when blocker issues are present.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    result = build_result(args)

    if args.json_output:
        write_text(args.json_output, json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    if args.markdown_report:
        write_text(args.markdown_report, render_markdown(result))

    if args.print_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif not args.quiet_human:
        print(render_human(result))

    if args.fail_on_blockers and result["issue_counts"]["blockers"] > 0:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
