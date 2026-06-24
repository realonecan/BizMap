#!/usr/bin/env python3
"""Wrap fresh capped Yandex export JSONs into canonical raw handoff artifacts."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from datetime import date, datetime, timezone
from hashlib import sha256
from pathlib import Path, PureWindowsPath
from typing import Any, Iterable


SOURCE_FAMILY = "yandex_like"
SOURCE_SIGNATURE = "local_yandex_scraper/"
HANDOFF_CONTRACT = "yandex-raw-handoff-provenance-contract"
HANDOFF_CONTRACT_DATE = "2026-06-24"
SCHEMA_VERSION = "yandex_raw_handoff.v0.1"
DEFAULT_REGION = "yunusobod"
DEFAULT_CATEGORY = "restaurants"
DEFAULT_QUERY_COUNT = 42
DEFAULT_MAX_RESULTS_PER_QUERY = 10
DEFAULT_MAX_REVIEWS_PER_BUSINESS = 3
DEFAULT_MAX_REVIEWED_BUSINESSES_PER_RUN = 20
COLLECTION_SCOPE = "yunusobod_rectangular_export_bbox_restaurants_eatery_queries"
COVERAGE_SEMANTICS = "fresh_controlled_capped_export_not_exhaustive_district_coverage"
BOUNDARY_MODE = "export_bbox_only"
DISTRICT_MEMBERSHIP_STATUS = "not_determined_in_raw_layer"
CAP_SCOPE = "business_results_per_query_and_reviews_per_business_and_reviewed_businesses_per_run"
CAP_REASON = "controlled_phase_0c_handoff"
ATTENDANCE_COLLECTION_STATUS = "not_collected"

TASHKENT_PLAUSIBLE_BBOX = {
    "lat_min": 41.10,
    "lat_max": 41.45,
    "lon_min": 69.10,
    "lon_max": 69.45,
}

ABSOLUTE_PATH_RE = re.compile(
    r"(^[A-Za-z]:[\\/])|(^\\\\)|(^/(?:Users|home|mnt|var|tmp|opt)/)",
    re.IGNORECASE,
)
MONTH_NAME_RE = re.compile(
    r"\b\d{1,2}\s+"
    r"(?:\u044f\u043d\u0432\u0430\u0440\u044f|\u0444\u0435\u0432\u0440\u0430\u043b\u044f|"
    r"\u043c\u0430\u0440\u0442\u0430|\u0430\u043f\u0440\u0435\u043b\u044f|\u043c\u0430\u044f|"
    r"\u0438\u044e\u043d\u044f|\u0438\u044e\u043b\u044f|\u0430\u0432\u0433\u0443\u0441\u0442\u0430|"
    r"\u0441\u0435\u043d\u0442\u044f\u0431\u0440\u044f|\u043e\u043a\u0442\u044f\u0431\u0440\u044f|"
    r"\u043d\u043e\u044f\u0431\u0440\u044f|\u0434\u0435\u043a\u0430\u0431\u0440\u044f|"
    r"yanvar|fevral|mart|aprel|may|iyun|iyul|avgust|sentabr|oktabr|noyabr|dekabr)\b",
    re.IGNORECASE,
)
RELATIVE_DATE_RE = re.compile(
    r"\b(?:\u0441\u0435\u0433\u043e\u0434\u043d\u044f|\u0432\u0447\u0435\u0440\u0430|"
    r"\u043f\u043e\u0437\u0430\u0432\u0447\u0435\u0440\u0430|\u043d\u0430\u0437\u0430\u0434|"
    r"\u0434\u0435\u043d\u044c|\u0434\u043d\u044f|\u0434\u043d\u0435\u0439|"
    r"\u043d\u0435\u0434\u0435\u043b|\u043c\u0435\u0441\u044f\u0446|"
    r"\u0433\u043e\u0434|\u0433\u043e\u0434\u0430|\u043b\u0435\u0442|"
    r"today|yesterday|ago|day|week|month|year)\b",
    re.IGNORECASE,
)


class HandoffError(RuntimeError):
    """Raised when the input export cannot be wrapped safely."""


class IssueLog:
    def __init__(self) -> None:
        self.issues: list[dict[str, Any]] = []

    def add(self, severity: str, code: str, message: str, examples: list[str] | None = None) -> None:
        self.issues.append(
            {
                "severity": severity,
                "code": code,
                "message": message,
                "examples": examples[:10] if examples else [],
            }
        )

    def has_blockers(self) -> bool:
        return any(issue["severity"] == "blocker" for issue in self.issues)

    def has_warnings(self) -> bool:
        return any(issue["severity"] == "warning" for issue in self.issues)

    def counts(self) -> dict[str, int]:
        counts = Counter(issue["severity"] for issue in self.issues)
        return {
            "blockers": counts.get("blocker", 0),
            "warnings": counts.get("warning", 0),
            "info": counts.get("info", 0),
        }


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HandoffError(f"Input file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise HandoffError(f"Invalid JSON in {path}: {exc}") from exc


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


def is_present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip() != ""
    if isinstance(value, (list, dict, tuple, set)):
        return len(value) > 0
    return True


def root_value(payload: Any, dotted_path: str) -> Any:
    current = payload
    for part in dotted_path.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def raw_record_hash(source_shaped_row: dict[str, Any]) -> str:
    return sha256(canonical_json(source_shaped_row).encode("utf-8")).hexdigest()


def looks_like_absolute_path(value: str) -> bool:
    return bool(ABSOLUTE_PATH_RE.search(value.strip()))


def sanitize_path_string(value: str) -> str:
    normalized = value.replace("\\", "/")
    lowered = normalized.lower()
    if "local_yandex_scraper/" in lowered:
        index = lowered.index("local_yandex_scraper/")
        return "local_yandex_scraper/" + normalized[index + len("local_yandex_scraper/") :].lstrip("/")
    if "/scraper/" in lowered:
        index = lowered.index("/scraper/") + len("/scraper/")
        return "local_yandex_scraper/" + normalized[index:].lstrip("/")
    parts = PureWindowsPath(value).parts
    lower_parts = [part.lower().rstrip("\\/") for part in parts]
    if "scraper" in lower_parts:
        index = lower_parts.index("scraper") + 1
        return "local_yandex_scraper/" + "/".join(part.strip("\\/") for part in parts[index:])
    if looks_like_absolute_path(value):
        return "local_yandex_scraper/" + Path(normalized).name
    return normalized


def sanitize_value(value: Any) -> Any:
    if isinstance(value, str):
        return sanitize_path_string(value) if looks_like_absolute_path(value) or "local_yandex_scraper" in value.lower() else value
    if isinstance(value, list):
        return [sanitize_value(item) for item in value]
    if isinstance(value, dict):
        return {key: sanitize_value(child) for key, child in value.items()}
    return value


def iter_strings(value: Any, path: str = "$") -> Iterable[tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, child in value.items():
            yield from iter_strings(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from iter_strings(child, f"{path}[{index}]")


def absolute_path_hits(value: Any, label: str) -> list[str]:
    return [path for path, text in iter_strings(value, label) if looks_like_absolute_path(text)]


def sanitized_artifact_ref(path: Path) -> str:
    return sanitize_path_string(str(path))


def parse_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value.replace(",", "."))
        except ValueError:
            return None
    else:
        return None
    return number if math.isfinite(number) else None


def bbox_from_payloads(*payloads: Any) -> dict[str, Any] | None:
    for payload in payloads:
        if isinstance(payload, dict) and isinstance(payload.get("region_bbox"), dict):
            return payload["region_bbox"]
    return None


def is_inside_bbox(lat: float, lon: float, bbox: dict[str, Any]) -> bool:
    try:
        return (
            float(bbox["lat_min"]) <= lat <= float(bbox["lat_max"])
            and float(bbox["lon_min"]) <= lon <= float(bbox["lon_max"])
        )
    except (KeyError, TypeError, ValueError):
        return True


def unique_values(payloads: Iterable[Any], rows: list[dict[str, Any]], key: str) -> set[str]:
    values = {str(payload.get(key)) for payload in payloads if isinstance(payload, dict) and is_present(payload.get(key))}
    values.update(str(row.get(key)) for row in rows if is_present(row.get(key)))
    return values


def query_counts(summary_payload: Any) -> dict[str, Any]:
    return {
        "total": root_value(summary_payload, "summary.total_search_queries"),
        "completed": root_value(summary_payload, "summary.completed_search_queries"),
        "failed": root_value(summary_payload, "summary.failed_search_queries"),
        "pending": root_value(summary_payload, "summary.pending_search_queries"),
    }


def int_or_none(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def duplicate_examples(rows: list[dict[str, Any]], field: str) -> list[str]:
    values = [str(row.get(field)) for row in rows if is_present(row.get(field))]
    counts = Counter(values)
    return sorted(value for value, count in counts.items() if count > 1)


def validate_inputs(
    issues: IssueLog,
    summary_payload: Any,
    business_payload: Any,
    review_payload: Any,
    businesses: list[dict[str, Any]],
    reviews: list[dict[str, Any]],
    args: argparse.Namespace,
) -> None:
    if not businesses:
        issues.add("blocker", "no_business_rows", "Business export has no business records.")
    if not reviews:
        issues.add("blocker", "no_review_rows", "Review export has no review records.")

    run_ids = unique_values((summary_payload, business_payload, review_payload), businesses + reviews, "parser_run_id")
    if len(run_ids) != 1:
        issues.add("blocker", "parser_run_id_not_single", "Expected exactly one parser_run_id across all inputs.", sorted(run_ids))
    elif next(iter(run_ids)).lower().find("test") >= 0:
        issues.add("blocker", "test_run_rejected", "parser_run_id looks like a test run.", sorted(run_ids))

    region_keys = unique_values((summary_payload, business_payload, review_payload), businesses + reviews, "region_key")
    if region_keys != {args.expected_region_key}:
        issues.add("blocker", "unexpected_region_key", "Inputs must all use the expected region_key.", sorted(region_keys))

    categories = unique_values((business_payload, review_payload), businesses + reviews, "category")
    if args.expected_category not in categories or any(category != args.expected_category for category in categories):
        issues.add("blocker", "unexpected_category", "Inputs must all use the expected category.", sorted(categories))

    counts = query_counts(summary_payload)
    for key in ("total", "completed", "failed", "pending"):
        if int_or_none(counts[key]) is None:
            issues.add("blocker", f"query_count_{key}_missing", f"summary.{key} search query count is missing or invalid.")
    if int_or_none(counts["total"]) != args.expected_query_count:
        issues.add("blocker", "query_total_not_expected", "Search query total must match the current handoff plan.", [str(counts["total"])])
    if int_or_none(counts["completed"]) != args.expected_query_count:
        issues.add("blocker", "query_completed_not_expected", "Completed query count must match the current handoff plan.", [str(counts["completed"])])
    if int_or_none(counts["failed"]) != 0:
        issues.add("blocker", "failed_queries_present", "Failed query count must be zero.", [str(counts["failed"])])
    if int_or_none(counts["pending"]) != 0:
        issues.add("blocker", "pending_queries_present", "Pending query count must be zero.", [str(counts["pending"])])

    for field in ("business_id", "yandex_org_id"):
        missing = sum(1 for row in businesses if not is_present(row.get(field)))
        if missing:
            issues.add("blocker", f"missing_business_{field}", f"Business rows missing {field}.", [str(missing)])
        duplicates = duplicate_examples(businesses, field)
        if duplicates:
            issues.add("blocker", f"duplicate_business_{field}", f"Duplicate business {field} values are not allowed.", duplicates)

    missing_review_ids = sum(1 for row in reviews if not is_present(row.get("review_id")))
    if missing_review_ids:
        issues.add("blocker", "missing_review_id", "Review rows missing review_id.", [str(missing_review_ids)])
    duplicate_review_ids = duplicate_examples(reviews, "review_id")
    if duplicate_review_ids:
        issues.add("blocker", "duplicate_review_id", "Duplicate review_id values are not allowed.", duplicate_review_ids)

    business_ids = {str(row.get("business_id")) for row in businesses if is_present(row.get("business_id"))}
    org_ids = {str(row.get("yandex_org_id")) for row in businesses if is_present(row.get("yandex_org_id"))}
    unjoined = []
    for index, row in enumerate(reviews):
        business_match = is_present(row.get("business_id")) and str(row.get("business_id")) in business_ids
        org_match = is_present(row.get("yandex_org_id")) and str(row.get("yandex_org_id")) in org_ids
        if not business_match and not org_match:
            unjoined.append(f"reviews[{index}]")
    if unjoined:
        issues.add("blocker", "unjoined_reviews", "Every review must join to an exported business.", unjoined)

    region_bbox = bbox_from_payloads(business_payload, summary_payload, review_payload)
    coordinate_errors = []
    for index, row in enumerate(businesses):
        lat = parse_number(row.get("lat", row.get("latitude")))
        lon = parse_number(row.get("lon", row.get("longitude")))
        if lat is None or lon is None:
            coordinate_errors.append(f"businesses[{index}]: invalid")
            continue
        if not is_inside_bbox(lat, lon, TASHKENT_PLAUSIBLE_BBOX):
            coordinate_errors.append(f"businesses[{index}]: outside_tashkent")
        elif region_bbox and not is_inside_bbox(lat, lon, region_bbox):
            coordinate_errors.append(f"businesses[{index}]: outside_export_bbox")
    if coordinate_errors:
        issues.add("blocker", "invalid_or_implausible_coordinates", "Business coordinates must be numeric and plausible.", coordinate_errors)

    for label, payload in (("summary", summary_payload), ("businesses", business_payload), ("reviews", review_payload)):
        hits = absolute_path_hits(sanitize_value(payload), label)
        if hits:
            issues.add("blocker", f"{label}_path_sanitization_failed", "Absolute local paths remain after sanitization.", hits)


def parse_iso_datetime(value: str) -> datetime | None:
    candidate = value.strip()
    if candidate.endswith("Z"):
        candidate = candidate[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(candidate)
    except ValueError:
        return None


def parse_iso_date(value: str) -> date | None:
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def normalize_review_date(raw_value: Any) -> dict[str, Any]:
    if raw_value is None or (isinstance(raw_value, str) and not raw_value.strip()):
        return {
            "review_date_raw": raw_value,
            "review_date_normalized": None,
            "review_datetime_normalized": None,
            "review_date_granularity": "unknown",
            "review_date_parse_status": "missing",
            "review_date_reference_date": None,
            "review_date_assumptions": None,
            "review_age_days": None,
        }

    text = str(raw_value).strip()
    parsed_dt = parse_iso_datetime(text)
    if parsed_dt is not None and re.search(r"[T ]\d{2}:\d{2}", text):
        return {
            "review_date_raw": raw_value,
            "review_date_normalized": parsed_dt.date().isoformat(),
            "review_datetime_normalized": parsed_dt.isoformat(),
            "review_date_granularity": "day",
            "review_date_parse_status": "parsed_exact",
            "review_date_reference_date": None,
            "review_date_assumptions": None,
            "review_age_days": None,
        }

    parsed_date = parse_iso_date(text)
    if parsed_date is not None:
        return {
            "review_date_raw": raw_value,
            "review_date_normalized": parsed_date.isoformat(),
            "review_datetime_normalized": None,
            "review_date_granularity": "day",
            "review_date_parse_status": "parsed_exact",
            "review_date_reference_date": None,
            "review_date_assumptions": None,
            "review_age_days": None,
        }

    if RELATIVE_DATE_RE.search(text):
        granularity = "relative"
        status = "relative_unresolved"
    elif MONTH_NAME_RE.search(text) and not re.search(r"\b\d{4}\b", text):
        granularity = "month_day_no_year"
        status = "partial_unresolved"
    elif re.search(r"\b\d{4}\b", text):
        granularity = "unknown"
        status = "invalid"
    else:
        granularity = "unknown"
        status = "partial_unresolved"

    return {
        "review_date_raw": raw_value,
        "review_date_normalized": None,
        "review_datetime_normalized": None,
        "review_date_granularity": granularity,
        "review_date_parse_status": status,
        "review_date_reference_date": None,
        "review_date_assumptions": None,
        "review_age_days": None,
    }


def cap_context(args: argparse.Namespace) -> dict[str, Any]:
    return {
        "max_results_per_query": args.max_results_per_query,
        "max_reviews_per_business": args.max_reviews_per_business,
        "max_reviewed_businesses_per_run": args.max_reviewed_businesses_per_run,
        "cap_scope": CAP_SCOPE,
        "cap_reason": CAP_REASON,
    }


def wrap_businesses(
    rows: list[dict[str, Any]],
    artifact_ref: str,
    parser_run_id: str,
    args: argparse.Namespace,
) -> list[dict[str, Any]]:
    wrapped = []
    caps = cap_context(args)
    for index, row in enumerate(rows):
        source_row = sanitize_value(row)
        wrapped_row = dict(source_row)
        wrapped_row.update(
            {
                "source_signature": SOURCE_SIGNATURE,
                "raw_artifact_ref": artifact_ref,
                "raw_record_ref": f"{artifact_ref}#/businesses/{index}",
                "raw_record_index": index,
                "raw_record_hash": raw_record_hash(source_row),
                "extract_run_id": parser_run_id,
                "is_capped_export": True,
                "max_results_per_query": args.max_results_per_query,
                "max_reviews_per_business": args.max_reviews_per_business,
                "max_reviewed_businesses_per_run": args.max_reviewed_businesses_per_run,
                "cap_scope": CAP_SCOPE,
                "cap_reason": CAP_REASON,
                "cap_context": caps,
                "collection_scope": COLLECTION_SCOPE,
                "coverage_semantics": COVERAGE_SEMANTICS,
                "district_membership_status": DISTRICT_MEMBERSHIP_STATUS,
                "raw_path_sanitized": True,
            }
        )
        wrapped.append(wrapped_row)
    return wrapped


def wrap_reviews(
    rows: list[dict[str, Any]],
    artifact_ref: str,
    parser_run_id: str,
    business_ids: set[str],
    org_ids: set[str],
    args: argparse.Namespace,
) -> list[dict[str, Any]]:
    wrapped = []
    caps = cap_context(args)
    for index, row in enumerate(rows):
        source_row = sanitize_value(row)
        business_match = is_present(source_row.get("business_id")) and str(source_row.get("business_id")) in business_ids
        org_match = is_present(source_row.get("yandex_org_id")) and str(source_row.get("yandex_org_id")) in org_ids
        date_fields = normalize_review_date(source_row.get("review_date"))
        wrapped_row = dict(source_row)
        wrapped_row.update(
            {
                "source_signature": SOURCE_SIGNATURE,
                "raw_artifact_ref": artifact_ref,
                "raw_record_ref": f"{artifact_ref}#/reviews/{index}",
                "raw_record_index": index,
                "raw_record_hash": raw_record_hash(source_row),
                "extract_run_id": parser_run_id,
                "is_capped_export": True,
                "max_results_per_query": args.max_results_per_query,
                "max_reviews_per_business": args.max_reviews_per_business,
                "max_reviewed_businesses_per_run": args.max_reviewed_businesses_per_run,
                "cap_scope": CAP_SCOPE,
                "cap_reason": CAP_REASON,
                "cap_context": caps,
                "collection_scope": COLLECTION_SCOPE,
                "coverage_semantics": COVERAGE_SEMANTICS,
                "district_membership_status": DISTRICT_MEMBERSHIP_STATUS,
                "raw_path_sanitized": True,
                "review_cap_effect": "reviewed_business_cap_and_per_business_review_cap",
                "review_join_status": "joined" if business_match or org_match else "unjoined",
                **date_fields,
            }
        )
        wrapped.append(wrapped_row)
    return wrapped


def parquet_ready_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    prepared = []
    for row in rows:
        output: dict[str, Any] = {}
        for key, value in row.items():
            if isinstance(value, (dict, list)):
                output[f"{key}_json"] = canonical_json(value)
            else:
                output[key] = value
        prepared.append(output)
    return prepared


def write_parquet(path: Path, rows: list[dict[str, Any]]) -> None:
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise HandoffError("pyarrow is required to write Parquet handoff artifacts.") from exc

    table = pa.Table.from_pylist(parquet_ready_rows(rows))
    pq.write_table(table, path)


def safe_output_dir(output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def build_manifest(
    summary_payload: dict[str, Any],
    business_payload: dict[str, Any],
    review_payload: dict[str, Any],
    business_count: int,
    review_count: int,
    parser_run_id: str,
    wrapper_run_id: str,
    input_refs: dict[str, str],
    args: argparse.Namespace,
) -> dict[str, Any]:
    counts = query_counts(summary_payload)
    sanitized_summary = sanitize_value(summary_payload)
    source = None
    for payload in (business_payload, review_payload):
        rows = records_from_payload(payload, ("businesses", "reviews", "records", "data"))
        if rows and is_present(rows[0].get("source")):
            source = rows[0].get("source")
            break

    return {
        "schema_version": SCHEMA_VERSION,
        "source_family": SOURCE_FAMILY,
        "source": source,
        "source_signature": SOURCE_SIGNATURE,
        "handoff_contract": HANDOFF_CONTRACT,
        "handoff_contract_date": HANDOFF_CONTRACT_DATE,
        "parser_run_id": parser_run_id,
        "extract_run_id": parser_run_id,
        "wrapper_run_id": wrapper_run_id,
        "generated_at": sanitized_summary.get("generated_at"),
        "wrapped_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "region_key": args.expected_region_key,
        "category": args.expected_category,
        "query_plan_id": f"{args.expected_region_key}_{args.expected_category}_{args.expected_query_count}_query_capped_plan",
        "query_plan_ref": "local_yandex_scraper/scraper/config/search_plan/yunusobod_restaurants_42_query_plan",
        "query_count_total": int_or_none(counts["total"]),
        "query_count_completed": int_or_none(counts["completed"]),
        "query_count_failed": int_or_none(counts["failed"]),
        "query_count_pending": int_or_none(counts["pending"]),
        "search_plan": sanitize_value(summary_payload.get("search_plan")),
        "collection_scope": COLLECTION_SCOPE,
        "coverage_semantics": COVERAGE_SEMANTICS,
        "boundary_mode": BOUNDARY_MODE,
        "district_membership_status": DISTRICT_MEMBERSHIP_STATUS,
        "max_results_per_query": args.max_results_per_query,
        "max_reviews_per_business": args.max_reviews_per_business,
        "max_reviewed_businesses_per_run": args.max_reviewed_businesses_per_run,
        "cap_scope": CAP_SCOPE,
        "cap_reason": CAP_REASON,
        "is_capped_export": True,
        "attendance_collection_status": ATTENDANCE_COLLECTION_STATUS,
        "input_artifacts": input_refs,
        "output_artifacts": {
            "raw_businesses": "raw_businesses.parquet",
            "raw_reviews": "raw_reviews.parquet",
            "manifest": "manifest.json",
            "validation": "validation.json",
        },
        "record_counts": {
            "businesses": business_count,
            "reviews": review_count,
        },
        "contract_refs": {
            "adr": "docs/ai/decisions/ADR-0004-shared-local-processing-format-and-runtime.md",
            "handoff_contract": "docs/ai/data/yandex-raw-handoff-provenance-contract.md",
            "validation_report": "docs/ai/data/yandex-fresh-export-validation-report.md",
            "schema_check": "docs/ai/data/yandex-fresh-export-schema-check.md",
        },
        "validation_report_ref": "docs/ai/data/yandex-fresh-export-validation-report.md",
        "schema_check_ref": "docs/ai/data/yandex-fresh-export-schema-check.md",
        "source_use_status": "unresolved_for_production",
        "path_sanitization_status": "passed",
        "row_hash_policy": "sha256(canonical_json(sanitized_source_shaped_row_before_wrapper_additions))",
        "nested_field_policy": "unstable nested source values are serialized as deterministic JSON string columns with _json suffix in Parquet",
        "date_policy": "preserve raw review_date; normalize only safely parseable ISO full dates/datetimes; partial dates without year remain unresolved",
    }


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def build_handoff(args: argparse.Namespace) -> dict[str, Any]:
    summary_payload = load_json(args.summary)
    business_payload = load_json(args.businesses)
    review_payload = load_json(args.reviews)
    businesses = records_from_payload(business_payload, ("businesses", "records", "data"))
    reviews = records_from_payload(review_payload, ("reviews", "records", "data"))

    issues = IssueLog()
    validate_inputs(issues, summary_payload, business_payload, review_payload, businesses, reviews, args)
    if args.fail_on_warning and issues.has_warnings():
        issues.add("blocker", "warnings_rejected", "--fail-on-warning was set and warnings were present.")
    if issues.has_blockers():
        return {"ok": False, "issues": issues.issues, "issue_counts": issues.counts()}

    sanitized_summary = sanitize_value(summary_payload)
    sanitized_business_payload = sanitize_value(business_payload)
    sanitized_review_payload = sanitize_value(review_payload)
    parser_run_id = next(iter(unique_values((sanitized_summary, sanitized_business_payload, sanitized_review_payload), businesses + reviews, "parser_run_id")))
    wrapper_run_id = args.wrapper_run_id or f"{parser_run_id}_raw_handoff"

    input_refs = {
        "summary": sanitized_artifact_ref(args.summary),
        "businesses": sanitized_artifact_ref(args.businesses),
        "reviews": sanitized_artifact_ref(args.reviews),
    }
    business_artifact_ref = input_refs["businesses"]
    review_artifact_ref = input_refs["reviews"]
    business_ids = {str(row.get("business_id")) for row in businesses if is_present(row.get("business_id"))}
    org_ids = {str(row.get("yandex_org_id")) for row in businesses if is_present(row.get("yandex_org_id"))}

    wrapped_businesses = wrap_businesses(businesses, business_artifact_ref, parser_run_id, args)
    wrapped_reviews = wrap_reviews(reviews, review_artifact_ref, parser_run_id, business_ids, org_ids, args)
    manifest = build_manifest(
        sanitized_summary,
        sanitized_business_payload,
        sanitized_review_payload,
        len(wrapped_businesses),
        len(wrapped_reviews),
        parser_run_id,
        wrapper_run_id,
        input_refs,
        args,
    )

    path_hits = (
        absolute_path_hits(manifest, "manifest")
        + absolute_path_hits(wrapped_businesses, "businesses")
        + absolute_path_hits(wrapped_reviews, "reviews")
    )
    if path_hits:
        issues.add("blocker", "absolute_paths_after_wrapping", "Absolute local paths remain in wrapped outputs.", path_hits)
        return {"ok": False, "issues": issues.issues, "issue_counts": issues.counts()}

    output_dir = safe_output_dir(args.output_dir)
    write_parquet(output_dir / "raw_businesses.parquet", wrapped_businesses)
    write_parquet(output_dir / "raw_reviews.parquet", wrapped_reviews)

    validation = {
        "schema_version": SCHEMA_VERSION,
        "validated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "ok": True,
        "issue_counts": issues.counts(),
        "issues": issues.issues,
        "gates": {
            "single_parser_run_id": True,
            "query_counts": True,
            "duplicate_ids": True,
            "review_joins": True,
            "coordinate_plausibility": True,
            "path_sanitization": True,
        },
    }
    write_json(output_dir / "manifest.json", manifest)
    write_json(output_dir / "validation.json", validation)

    return {
        "ok": True,
        "issues": issues.issues,
        "issue_counts": issues.counts(),
        "output_dir": str(output_dir),
        "record_counts": manifest["record_counts"],
        "output_artifacts": manifest["output_artifacts"],
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create Phase 0 raw-handoff Parquet artifacts from fresh capped Yandex JSON exports."
    )
    parser.add_argument("--summary", required=True, type=Path)
    parser.add_argument("--businesses", required=True, type=Path)
    parser.add_argument("--reviews", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--wrapper-run-id")
    parser.add_argument("--max-reviewed-businesses-per-run", type=int, default=DEFAULT_MAX_REVIEWED_BUSINESSES_PER_RUN)
    parser.add_argument("--fail-on-warning", action="store_true")
    parser.add_argument("--max-results-per-query", type=int, default=DEFAULT_MAX_RESULTS_PER_QUERY)
    parser.add_argument("--max-reviews-per-business", type=int, default=DEFAULT_MAX_REVIEWS_PER_BUSINESS)
    parser.add_argument("--expected-region-key", default=DEFAULT_REGION)
    parser.add_argument("--expected-category", default=DEFAULT_CATEGORY)
    parser.add_argument("--expected-query-count", type=int, default=DEFAULT_QUERY_COUNT)
    parser.add_argument("--print-json", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        result = build_handoff(args)
    except HandoffError as exc:
        result = {"ok": False, "issues": [{"severity": "blocker", "code": "handoff_error", "message": str(exc), "examples": []}]}
    if args.print_json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        status = "ok" if result.get("ok") else "failed"
        print(f"Yandex raw handoff {status}")
        if result.get("record_counts"):
            print(f"  businesses: {result['record_counts']['businesses']}")
            print(f"  reviews: {result['record_counts']['reviews']}")
        for issue in result.get("issues", [])[:20]:
            print(f"  [{issue['severity']}] {issue['code']}: {issue['message']}")
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
