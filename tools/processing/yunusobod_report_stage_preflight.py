from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterable

if __package__ in {None, ""}:  # pragma: no cover - direct script execution path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.processing import yunusobod_scorecard_gates as gates
from tools.processing import yunusobod_structured_review as review


SCHEMA_VERSION = "bizmap_report_stage_preflight.v0.1"
VALIDATOR_CONTRACT_VERSION = "report_stage_preflight_validator.v0.1"
ARTIFACT_KIND = "report_stage_preflight_internal"
INPUT_ARTIFACT_KIND = "structured_review_internal_dry_run"
INPUT_STATUS = "ready_for_internal_review"
OUTPUT_FILENAME = "yunusobod_report_stage_preflight.json"
SELECTED_ZONE_COUNT = 5
SUCCESS_STATUS = "blocked_until_report_stage_qa"
FAILURE_STATUS = "blocked_guardrail_error"

SUCCESS_TRUE_FLAGS = ["structured_review_created", "report_stage_preflight_created"]
SUCCESS_FALSE_FLAGS = [
    "prompt_envelope_created",
    "llm_report_created",
    "report_created",
    "report_text_created",
    "public_renderer_created",
    "public_top5_selection_created",
    "user_facing_claims_created",
    "exact_public_score_created",
    "recommendation_levels_created",
    "confidence_upgraded",
]
STATUS_FLAG_KEYS = SUCCESS_TRUE_FLAGS + SUCCESS_FALSE_FLAGS

UPSTREAM_FALSE_FLAGS = [
    "report_created",
    "report_text_created",
    "llm_report_created",
    "user_facing_claims_created",
    "public_top5_selection_created",
    "top5_selection_created",
    "exact_public_score_created",
    "recommendation_levels_created",
]
UPSTREAM_TRUE_FLAGS = ["evidence_packet_created", "structured_review_created"]
REPORT_PUBLIC_USER_FLAG_NAMES = set(SUCCESS_FALSE_FLAGS + UPSTREAM_FALSE_FLAGS)

INPUT_GUARDRAIL_VALUES = {
    "public_claims_allowed": False,
    "exact_public_scores_allowed": False,
    "report_generation_allowed": False,
    "llm_must_not_rank": True,
    "llm_must_not_create_new_facts": True,
    "llm_must_preserve_caveats": True,
}

PREFLIGHT_BLOCKED_CLAIMS = [
    "report_stage_preflight_fail_closed_until_qa",
    "prompt_envelope_not_created",
    "llm_report_not_created",
    "report_text_not_created",
    "public_renderer_blocked",
    "public_top5_recommendations_blocked",
    "exact_public_score_blocked",
    "recommendation_levels_blocked_until_mapping_defined",
    "display_metadata_not_available_in_current_structured_review",
    "hard_coded_display_metadata_blocked",
    "production_claims_blocked",
    "source_use_safe_claims_blocked",
    "revenue_profit_customer_count_prediction_blocked",
    "success_probability_claims_blocked",
    "exhaustive_demand_competition_claims_blocked",
    "confidence_upgrade_blocked",
    "new_facts_blocked",
    "access_walkability_parking_visibility_crossing_travel_time_claims_blocked",
    "direct_saturation_chain_pressure_attendance_review_pain_claims_blocked",
]

FORBIDDEN_TRANSFORMS = [
    "create_prompt_envelope",
    "call_llm",
    "create_llm_output",
    "create_renderer_output",
    "create_report_text",
    "create_prose",
    "create_public_top5_selection",
    "create_recommendation_labels",
    "create_exact_public_scores",
    "upgrade_confidence",
    "infer_display_metadata",
    "hard_code_city_district_profile_or_zone_labels",
    "convert_internal_score_band_to_recommendation_level",
    "make_positive_access_parking_walkability_visibility_crossing_or_travel_time_claim",
    "make_direct_saturation_chain_pressure_attendance_or_review_pain_claim",
    "make_revenue_profit_customer_count_or_success_probability_claim",
    "make_production_or_source_use_safe_claim",
    "claim_exhaustive_demand_or_competition",
]

FORBIDDEN_RECURSIVE_FIELD_PATTERNS = [
    "internal_diagnostics",
    "internal_formula_score_after_risk_0_100",
    "component_scores_0_100",
    "component_score_0_100",
    "*_component_score_0_100",
    "component_contributions",
    "weighted_contribution",
    "*_weighted_contribution",
    "weight_share",
    "*weight_share*",
    "public_score",
    "*public_score*",
    "report_text",
    "prose",
    "recommendations",
    "public_top5",
    "public_top5_selection",
    "recommendation_levels",
    "prompt_envelope",
    "llm_output",
    "renderer_output",
    "*_ru",
]

DISPLAY_LABEL_FIELD_PATTERNS = [
    "display_label",
    "*_display_label",
    "city_label",
    "district_label",
    "profile_label",
    "zone_label",
    "city_name",
    "district_name",
    "profile_name",
    "zone_name",
    "city_display*",
    "district_display*",
    "profile_display*",
    "zone_display*",
    "fallback_city*",
    "fallback_district*",
    "fallback_profile*",
    "fallback_zone*",
    "recommendation_label",
    "*recommendation_label*",
    "coarse_recommendation_label",
]

FORBIDDEN_POSITIVE_CLAIM_CATEGORIES = [
    "access",
    "parking",
    "walkability",
    "visibility",
    "crossing",
    "travel_time",
    "direct_saturation",
    "chain_pressure",
    "attendance",
    "review_pain",
    "production",
    "source_use_safe",
    "revenue",
    "profit",
    "customer_count",
    "success_probability",
    "exhaustive_demand",
    "exhaustive_competition",
]

SAFE_NEGATION_TOKENS = [
    "blocked",
    "disabled",
    "unresolved",
    "proxy",
    "caveat",
    "required",
    "must_not",
    "not_",
    "no_",
    "without",
    "forbidden",
    "denied",
    "fail_closed",
]

LOCKED_ZONE_REF_FIELDS = {"zone_id", "h3_index", "dedup_rank_internal", "confidence_ceiling"}
CODE_FAMILY_FIELDS = [
    "blocked_claims",
    "risk_reason_codes",
    "confidence_reason_codes",
    "eligibility_reason_codes",
]

SUCCESS_TOP_LEVEL_FIELDS = {
    "schema_version",
    "artifact_kind",
    "status",
    "generated_at",
    "wrapper_run_id",
    "input_trace",
    "status_flags",
    "upstream_status_flags",
    "scope_ids",
    "locked_zone_refs",
    "code_propagation",
    "blocked_claims",
    "display_metadata_status",
    "prompt_boundary",
    "renderer_boundary",
    "stage_creation_audit",
    "validation_contract",
}

FAILURE_TOP_LEVEL_FIELDS = {
    "schema_version",
    "artifact_kind",
    "status",
    "generated_at",
    "wrapper_run_id",
    "input_trace",
    "status_flags",
    "blocked_claims",
    "prompt_boundary",
    "renderer_boundary",
    "stage_creation_audit",
    "validation_contract",
}

MACHINE_STRING_RE = re.compile(r"^[A-Za-z0-9_.$:/+\-<>\[\]*]+$")
WEB_URL_RE = re.compile(r"(?i)\b(?:https?://|www\.)")
MOJIBAKE_MARKERS = [
    "\u0420\u00a0",
    "\u0420\u045f",
    "\u0420\u00bb",
    "\u0420\u0455",
    "\u0421\u2026",
    "\u0421\u0453",
    "\u0421\u201a",
    "\u0421\u0403",
    "\u0421\u040a",
    "\u0421\u040b",
    "\u0420\u040e",
    "\u0420\u0409",
    "\u0420\u040a",
    "\u0420\u0453",
    "\u0420\u045a",
    "\u0420\u045b",
    "\u043f\u0457\u0405",
    "\ufffd",
]


class ReportStagePreflightError(RuntimeError):
    pass


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a fail-closed Yunusobod report-stage preflight artifact without prompt, LLM, renderer, or prose."
    )
    parser.add_argument("--structured-review-json", required=True)
    parser.add_argument("--structured-review-manifest-json", default=None)
    parser.add_argument("--structured-review-validation-json", required=True)
    parser.add_argument("--evidence-packets-json", default=None)
    parser.add_argument("--evidence-packets-manifest-json", default=None)
    parser.add_argument("--evidence-packets-validation-json", default=None)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--wrapper-run-id", default=None)
    parser.add_argument("--print-json", action="store_true")
    return parser.parse_args(argv)


def utc_now_iso() -> str:
    return gates.utc_now_iso()


def canonical_json(value: Any) -> str:
    return json.dumps(gates.json_ready(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def deep_copy(value: Any) -> Any:
    return json.loads(canonical_json(value))


def deep_equal(left: Any, right: Any) -> bool:
    return canonical_json(left) == canonical_json(right)


def safe_read_json(path: Path, label: str, issues: gates.IssueLog) -> dict[str, Any] | None:
    if not path.exists():
        issues.add("blocker", f"{label}_missing", f"{label} is missing.")
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        issues.add("blocker", f"{label}_json_unreadable", f"{label} must be readable JSON.")
        return None
    if not isinstance(value, dict):
        issues.add("blocker", f"{label}_not_object", f"{label} must be a JSON object.")
        return None
    return value


def is_machine_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value) and bool(MACHINE_STRING_RE.fullmatch(value))


def is_code_list(value: Any, *, allow_empty: bool) -> bool:
    return isinstance(value, list) and (allow_empty or bool(value)) and all(is_machine_string(item) for item in value)


def as_code_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if is_machine_string(item)]


def merge_codes(*code_lists: Iterable[str]) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()
    for codes in code_lists:
        for code in codes:
            text = str(code)
            if text not in seen:
                merged.append(text)
                seen.add(text)
    return merged


def add_redacted_path_issue(issues: gates.IssueLog, code: str, message: str, hit_count: int) -> None:
    if hit_count:
        issues.add("blocker", code, message, [f"redacted_path_hit_count={hit_count}"])


def issue_counts(issues: gates.IssueLog) -> dict[str, int]:
    return issues.counts()


def bool_flag_is(value: Any, expected: bool) -> bool:
    return isinstance(value, bool) and value is expected


def base_status_flags(*, success: bool) -> dict[str, bool]:
    flags = {flag: False for flag in STATUS_FLAG_KEYS}
    if success:
        flags["structured_review_created"] = True
        flags["report_stage_preflight_created"] = True
    return flags


def expected_stage_creation_audit() -> dict[str, bool]:
    return {
        "new_facts_created": False,
        "prompt_envelope_created": False,
        "llm_called": False,
        "llm_report_created": False,
        "report_created": False,
        "report_text_created": False,
        "public_renderer_created": False,
        "renderer_output_created": False,
        "public_top5_selection_created": False,
        "user_facing_claims_created": False,
        "exact_public_score_created": False,
        "recommendation_levels_created": False,
        "confidence_upgraded": False,
    }


def safe_trace_value(value: Any) -> Any:
    if isinstance(value, (bool, int, float)) or value is None:
        return value
    if is_machine_string(value) and not gates.looks_like_absolute_path(value) and not WEB_URL_RE.search(value):
        return value
    return None


def iter_keys_values(value: Any, path: str = "$") -> Iterable[tuple[str, str, Any]]:
    if isinstance(value, dict):
        for key, item in value.items():
            child_path = f"{path}.{key}"
            yield child_path, str(key), item
            yield from iter_keys_values(item, child_path)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from iter_keys_values(item, f"{path}[{index}]")


def iter_strings(value: Any, path: str = "$") -> Iterable[tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from iter_strings(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from iter_strings(item, f"{path}[{index}]")


def key_matches_any(key: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(key, pattern) for pattern in patterns)


def is_allowed_false_flag_path(path: str, key: str, value: Any) -> bool:
    if value is not False:
        return False
    if path == "$.propagated_input_guardrails.exact_public_scores_allowed":
        return True
    return (
        key in REPORT_PUBLIC_USER_FLAG_NAMES
        and (
            path.startswith("$.status_flags.")
            or path.startswith("$.upstream_status_flags.")
            or path.startswith("$.stage_creation_audit.")
        )
    )


def is_allowed_code_index_key_path(path: str) -> bool:
    comparative_prefixes = (
        "$.comparative_issue_code_summary.blocked_claim_codes.",
        "$.comparative_issue_code_summary.risk_reason_codes.",
        "$.comparative_issue_code_summary.confidence_reason_codes.",
        "$.comparative_issue_code_summary.eligibility_reason_codes.",
        "$.code_propagation.comparative_issue_code_summary.blocked_claim_codes.",
        "$.code_propagation.comparative_issue_code_summary.risk_reason_codes.",
        "$.code_propagation.comparative_issue_code_summary.confidence_reason_codes.",
        "$.code_propagation.comparative_issue_code_summary.eligibility_reason_codes.",
    )
    if path.startswith(comparative_prefixes):
        return True
    component_prefixes = (
        "$.component_issue_code_summary.components.",
        "$.code_propagation.component_issue_code_summary.components.",
    )
    component_families = (".statuses.", ".reason_codes.", ".caveat_codes.")
    return path.startswith(component_prefixes) and any(family in path for family in component_families)


def collect_forbidden_field_paths(value: Any) -> list[str]:
    paths: list[str] = []
    for path, key, item in iter_keys_values(value):
        if is_allowed_false_flag_path(path, key, item):
            continue
        if is_allowed_code_index_key_path(path):
            continue
        if key_matches_any(key, FORBIDDEN_RECURSIVE_FIELD_PATTERNS):
            paths.append(path)
        if key_matches_any(key, DISPLAY_LABEL_FIELD_PATTERNS):
            paths.append(path)
    return sorted(set(paths))


def web_url_hits(value: Any, label: str) -> list[str]:
    return [f"{label}:{path}" for path, text in iter_strings(value) if WEB_URL_RE.search(text)]


def mojibake_hits(value: Any, label: str) -> list[str]:
    return [f"{label}:{path}" for path, text in iter_strings(value) if any(marker in text for marker in MOJIBAKE_MARKERS)]


def normalized_claim_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def is_claim_scan_exempt_path(path: str) -> bool:
    return (
        path.startswith("$.prompt_boundary.forbidden_transforms[")
        or path.startswith("$.validation_contract.forbidden_transforms[")
        or path.startswith("$.validation_contract.forbidden_positive_claim_categories[")
        or path.startswith("$.offline_validation_task_ids[")
        or path.startswith("$.required_caveat_concepts[")
        or ".disabled_signals[" in path
    )


def is_claim_key_exempt(key: str) -> bool:
    return key in {
        "access_convenience",
        "commercial_environment",
        "competition_balance",
        "customer_pain_opportunity",
        "demand_activity",
        "forbidden_positive_claim_categories",
        "forbidden_transforms",
        "required_caveat_concepts",
        "offline_validation_task_ids",
    }


def unsafe_positive_claim_hits(value: Any, label: str) -> list[str]:
    hits: list[str] = []
    for path, text in iter_strings(value):
        if is_claim_scan_exempt_path(path):
            continue
        normalized = normalized_claim_text(text)
        if not normalized:
            continue
        if any(token in normalized for token in SAFE_NEGATION_TOKENS):
            continue
        for category in FORBIDDEN_POSITIVE_CLAIM_CATEGORIES:
            if category in normalized:
                hits.append(f"{label}:{path}:{category}")
                break
    for path, key, _ in iter_keys_values(value):
        if is_claim_key_exempt(key):
            continue
        normalized = normalized_claim_text(key)
        if any(token in normalized for token in SAFE_NEGATION_TOKENS):
            continue
        for category in FORBIDDEN_POSITIVE_CLAIM_CATEGORIES:
            if category in normalized and not (
                key in REPORT_PUBLIC_USER_FLAG_NAMES or key in LOCKED_ZONE_REF_FIELDS or key in CODE_FAMILY_FIELDS
            ):
                hits.append(f"{label}:{path}:{category}")
                break
    return sorted(set(hits))


def true_report_public_flag_paths(value: Any, label: str) -> list[str]:
    hits: list[str] = []
    for path, key, item in iter_keys_values(value):
        if key in REPORT_PUBLIC_USER_FLAG_NAMES and item is True:
            hits.append(f"{label}:{path}")
    return hits


def ordered_structured_zones(structured_review: dict[str, Any]) -> list[dict[str, Any]]:
    zones = structured_review.get("selected_internal_zones", [])
    if not isinstance(zones, list) or not all(isinstance(zone, dict) for zone in zones):
        return []
    return list(zones)


def locked_zone_refs(structured_review: dict[str, Any]) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    for zone in ordered_structured_zones(structured_review):
        refs.append(
            {
                "zone_id": zone.get("zone_id"),
                "h3_index": zone.get("h3_index"),
                "dedup_rank_internal": zone.get("dedup_rank_internal"),
                "confidence_ceiling": zone.get("confidence_ceiling"),
            }
        )
    return refs


def zone_code_families(structured_review: dict[str, Any]) -> dict[str, dict[str, list[str]]]:
    by_zone: dict[str, dict[str, list[str]]] = {}
    for zone in ordered_structured_zones(structured_review):
        zone_id = str(zone.get("zone_id"))
        by_zone[zone_id] = {field: as_code_list(zone.get(field)) for field in CODE_FAMILY_FIELDS}
    return by_zone


def expected_blocked_claims(structured_review: dict[str, Any]) -> dict[str, Any]:
    blocked_claims = structured_review.get("blocked_claims", {})
    structured_global = as_code_list(blocked_claims.get("global_claims")) if isinstance(blocked_claims, dict) else []
    packet_claims = blocked_claims.get("packet_claims_by_zone", {}) if isinstance(blocked_claims, dict) else {}
    return {
        "global_claims": merge_codes(structured_global, PREFLIGHT_BLOCKED_CLAIMS),
        "packet_claims_by_zone": deep_copy(packet_claims) if isinstance(packet_claims, dict) else {},
    }


def base_validation_contract(errors: list[str] | None = None) -> dict[str, Any]:
    return {
        "validator_contract_version": VALIDATOR_CONTRACT_VERSION,
        "required_gate_ids": [
            "structured_review_input_boundary",
            "structured_review_validation_ok",
            "structured_review_manifest_consistency",
            "optional_evidence_packet_audit_consistency",
            "status_flags_fail_closed",
            "locked_zone_refs_preserved",
            "blocked_claim_code_propagation",
            "forbidden_transform_denylist_non_empty",
            "no_later_stage_created",
            "forbidden_field_absence",
            "unsafe_positive_claim_absence",
            "path_url_mojibake_hygiene",
        ],
        "forbidden_recursive_field_patterns": FORBIDDEN_RECURSIVE_FIELD_PATTERNS,
        "forbidden_display_label_field_patterns": DISPLAY_LABEL_FIELD_PATTERNS,
        "forbidden_positive_claim_categories": FORBIDDEN_POSITIVE_CLAIM_CATEGORIES,
        "forbidden_transforms": FORBIDDEN_TRANSFORMS,
        "required_exact_false_flags": SUCCESS_FALSE_FLAGS,
        "required_exact_true_flags": SUCCESS_TRUE_FLAGS,
        "errors": errors or [],
    }


def build_failure_artifact(
    wrapper_run_id: str,
    generated_at: str,
    structured_review: dict[str, Any] | None,
    upstream_validation: dict[str, Any] | None,
    evidence_audit_performed: bool,
    issues: gates.IssueLog,
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_kind": ARTIFACT_KIND,
        "status": FAILURE_STATUS,
        "generated_at": generated_at,
        "wrapper_run_id": wrapper_run_id,
        "input_trace": {
            "structured_review_artifact_kind": safe_trace_value(structured_review.get("artifact_kind"))
            if isinstance(structured_review, dict)
            else None,
            "structured_review_status": safe_trace_value(structured_review.get("status"))
            if isinstance(structured_review, dict)
            else None,
            "structured_review_validation_ok": upstream_validation.get("ok") if isinstance(upstream_validation, dict) else None,
            "structured_review_zone_count": len(ordered_structured_zones(structured_review))
            if isinstance(structured_review, dict)
            else None,
            "evidence_packet_audit_performed": evidence_audit_performed,
            "new_facts_created": False,
            "llm_called": False,
        },
        "status_flags": base_status_flags(success=False),
        "blocked_claims": {
            "global_claims": list(PREFLIGHT_BLOCKED_CLAIMS),
            "packet_claims_by_zone": {},
        },
        "prompt_boundary": {
            "llm_call_allowed": False,
            "prompt_envelope_allowed": False,
            "forbidden_transforms": list(FORBIDDEN_TRANSFORMS),
        },
        "renderer_boundary": {
            "renderer_allowed": False,
            "public_output_allowed": False,
            "allowed_output_mode": "none_until_report_stage_qa",
        },
        "stage_creation_audit": expected_stage_creation_audit(),
        "validation_contract": base_validation_contract(
            sorted({str(issue["code"]) for issue in issues.issues if issue["severity"] == "blocker"})
        ),
    }


def validate_upstream_validation(validation: dict[str, Any] | None, structured_review: dict[str, Any] | None, issues: gates.IssueLog) -> bool:
    if validation is None:
        issues.add("blocker", "structured_review_validation_missing", "Structured review validation JSON is required.")
        return False
    counts = validation.get("issue_counts", {})
    ok = validation.get("ok") is True and int(counts.get("blockers", 0) or 0) == 0
    if not ok:
        issues.add("blocker", "structured_review_validation_not_ok", "Structured review validation must be ok=true with 0 blockers.")
    if validation.get("schema_version") != review.SCHEMA_VERSION:
        issues.add("blocker", "structured_review_validation_schema_mismatch", "Structured review validation schema_version mismatch.")
        ok = False
    gates_map = validation.get("gates", {})
    if isinstance(gates_map, dict):
        required_true_gates = [
            "selected_internal_zones_count_5",
            "status_flags_exact",
            "forbidden_fields_absent",
            "path_hygiene_structured_review",
        ]
        for gate_id in required_true_gates:
            if gates_map.get(gate_id) is not True:
                issues.add("blocker", f"structured_review_validation_gate_{gate_id}_not_true", f"{gate_id} must be true.")
                ok = False
        if gates_map.get("confidence_upgraded") is not False:
            issues.add("blocker", "structured_review_validation_confidence_upgraded", "Structured review validation must prove confidence_upgraded=false.")
            ok = False
    else:
        issues.add("blocker", "structured_review_validation_gates_missing", "Structured review validation.gates must be an object.")
        ok = False
    readback = validation.get("artifact_readback", {})
    if isinstance(structured_review, dict) and isinstance(readback, dict):
        if readback.get("structured_review_status") not in {None, structured_review.get("status")}:
            issues.add("blocker", "structured_review_validation_status_mismatch", "Validation readback status does not match structured review.")
            ok = False
        if readback.get("selected_internal_zone_count") not in {None, len(ordered_structured_zones(structured_review))}:
            issues.add("blocker", "structured_review_validation_count_mismatch", "Validation readback zone count does not match structured review.")
            ok = False
    return ok


def validate_structured_review_status_flags(status_flags: Any, issues: gates.IssueLog) -> bool:
    if not isinstance(status_flags, dict):
        issues.add("blocker", "structured_review_status_flags_not_object", "Structured review status_flags must be an object.")
        return False
    ok = set(status_flags) == set(review.STATUS_FLAG_KEYS)
    if not ok:
        issues.add(
            "blocker",
            "structured_review_status_flags_keys_invalid",
            "Structured review status_flags must use the exact upstream keys.",
            sorted(set(status_flags) ^ set(review.STATUS_FLAG_KEYS)),
        )
    for flag in UPSTREAM_TRUE_FLAGS:
        if status_flags.get(flag) is not True:
            issues.add("blocker", f"structured_review_status_flag_{flag}_not_true", f"{flag} must be true.")
            ok = False
    for flag in UPSTREAM_FALSE_FLAGS:
        if status_flags.get(flag) is not False:
            issues.add("blocker", f"structured_review_status_flag_{flag}_not_false", f"{flag} must be false.")
            ok = False
    return ok


def validate_structured_review_manifest(
    manifest: dict[str, Any] | None,
    structured_review: dict[str, Any] | None,
    issues: gates.IssueLog,
) -> bool | None:
    if manifest is None:
        return None
    ok = True
    if manifest.get("schema_version") != review.SCHEMA_VERSION:
        issues.add("blocker", "structured_review_manifest_schema_mismatch", "Structured review manifest schema_version mismatch.")
        ok = False
    if manifest.get("artifact_kind") != INPUT_ARTIFACT_KIND:
        issues.add("blocker", "structured_review_manifest_artifact_kind_mismatch", "Structured review manifest artifact_kind mismatch.")
        ok = False
    if isinstance(structured_review, dict):
        status = manifest.get("status")
        if status != structured_review.get("status_flags"):
            issues.add("blocker", "structured_review_manifest_status_mismatch", "Manifest status flags must match structured review status_flags.")
            ok = False
        counts = manifest.get("record_counts", {})
        zone_count = len(ordered_structured_zones(structured_review))
        if isinstance(counts, dict):
            for key in ("input_packet_rows", "output_selected_internal_zone_rows"):
                if key in counts and counts.get(key) != zone_count:
                    issues.add("blocker", f"structured_review_manifest_{key}_mismatch", f"Manifest {key} must match structured review zone count.")
                    ok = False
        else:
            issues.add("blocker", "structured_review_manifest_record_counts_missing", "Manifest record_counts must be an object.")
            ok = False
    return ok


def validate_structured_review_input(
    structured_review: dict[str, Any] | None,
    manifest: dict[str, Any] | None,
    upstream_validation: dict[str, Any] | None,
    issues: gates.IssueLog,
) -> dict[str, Any]:
    validation_ok = validate_upstream_validation(upstream_validation, structured_review, issues)
    manifest_ok = validate_structured_review_manifest(manifest, structured_review, issues)
    if structured_review is None:
        return {
            "structured_review_present": False,
            "structured_review_validation_ok": validation_ok,
            "structured_review_manifest_ok": manifest_ok,
            "structured_review_artifact_kind_ok": False,
            "structured_review_status_ok": False,
            "selected_zone_count_5": False,
            "structured_review_status_flags_exact": False,
            "blocked_claims_non_empty": False,
            "forbidden_fields_absent_in_structured_review": False,
            "path_url_mojibake_hygiene_inputs": False,
        }

    artifact_kind_ok = structured_review.get("artifact_kind") == INPUT_ARTIFACT_KIND
    status_ok = structured_review.get("status") == INPUT_STATUS
    if not artifact_kind_ok:
        issues.add("blocker", "structured_review_artifact_kind_invalid", "Structured review artifact_kind is not accepted.")
    if not status_ok:
        issues.add("blocker", "structured_review_status_invalid", "Structured review status must be ready_for_internal_review.")

    top_level_ok = set(structured_review) == review.SUCCESS_TOP_LEVEL_FIELDS
    if not top_level_ok:
        issues.add(
            "blocker",
            "structured_review_top_level_fields_invalid",
            "Structured review top-level fields must match the accepted success artifact.",
            sorted(set(structured_review) ^ review.SUCCESS_TOP_LEVEL_FIELDS),
        )

    status_flags_ok = validate_structured_review_status_flags(structured_review.get("status_flags"), issues)
    zones = ordered_structured_zones(structured_review)
    selected_zone_count_ok = len(zones) == SELECTED_ZONE_COUNT
    if not selected_zone_count_ok:
        issues.add("blocker", "structured_review_selected_zone_count_not_5", "Structured review must contain exactly 5 selected zones.")

    zone_ids: set[str] = set()
    h3_indexes: set[str] = set()
    dedup_ranks: list[int] = []
    zone_code_families_ok = True
    for index, zone in enumerate(zones):
        zone_id = zone.get("zone_id")
        h3_index = zone.get("h3_index")
        if not is_machine_string(zone_id):
            issues.add("blocker", "structured_review_zone_id_invalid", "Every selected zone needs a safe zone_id.", [f"zone_index={index}"])
        elif zone_id in zone_ids:
            issues.add("blocker", "structured_review_zone_id_duplicate", "Selected zone IDs must be unique.", [str(zone_id)])
        else:
            zone_ids.add(str(zone_id))
        if not is_machine_string(h3_index):
            issues.add("blocker", "structured_review_h3_index_invalid", "Every selected zone needs a safe h3_index.", [str(zone_id)])
        elif h3_index in h3_indexes:
            issues.add("blocker", "structured_review_h3_index_duplicate", "Selected H3 indexes must be unique.", [str(h3_index)])
        else:
            h3_indexes.add(str(h3_index))
        try:
            dedup_ranks.append(int(zone.get("dedup_rank_internal")))
        except (TypeError, ValueError):
            issues.add("blocker", "structured_review_dedup_rank_invalid", "dedup_rank_internal must be integer 1..5.", [str(zone_id)])
        if zone.get("confidence_ceiling") not in review.CONFIDENCE_ORDER:
            issues.add("blocker", "structured_review_confidence_ceiling_invalid", "confidence_ceiling must be an accepted confidence code.", [str(zone_id)])
        if not is_code_list(zone.get("blocked_claims"), allow_empty=False):
            zone_code_families_ok = False
            issues.add("blocker", "structured_review_zone_blocked_claims_missing", "Every selected zone must preserve non-empty blocked_claims.", [str(zone_id)])
        if not is_code_list(zone.get("risk_reason_codes"), allow_empty=False):
            zone_code_families_ok = False
            issues.add("blocker", "structured_review_zone_risk_reason_codes_missing", "Every selected zone must preserve non-empty risk_reason_codes.", [str(zone_id)])
        for field in ("confidence_reason_codes", "eligibility_reason_codes"):
            if not is_code_list(zone.get(field), allow_empty=True):
                zone_code_families_ok = False
                issues.add("blocker", f"structured_review_zone_{field}_invalid", f"{field} must be a code list.", [str(zone_id)])

    if dedup_ranks != list(range(1, SELECTED_ZONE_COUNT + 1)):
        issues.add("blocker", "structured_review_dedup_order_invalid", "Selected zones must be in dedup_rank_internal order 1..5.")

    blocked_claims = structured_review.get("blocked_claims")
    blocked_claims_non_empty = False
    if isinstance(blocked_claims, dict):
        global_claims = blocked_claims.get("global_claims")
        packet_claims = blocked_claims.get("packet_claims_by_zone")
        blocked_claims_non_empty = (
            is_code_list(global_claims, allow_empty=False)
            and isinstance(packet_claims, dict)
            and bool(packet_claims)
            and all(is_code_list(value, allow_empty=False) for value in packet_claims.values())
        )
    if not blocked_claims_non_empty:
        issues.add("blocker", "structured_review_blocked_claims_not_propagated", "Structured review must carry non-empty global and per-zone blocked claims.")

    propagated_guardrails = structured_review.get("propagated_input_guardrails")
    if propagated_guardrails != INPUT_GUARDRAIL_VALUES:
        issues.add("blocker", "structured_review_guardrails_invalid", "Structured review propagated input guardrails must match current blocked values.")

    forbidden_paths = collect_forbidden_field_paths(structured_review)
    if forbidden_paths:
        issues.add("blocker", "forbidden_field_in_structured_review_input", "Structured review input contains forbidden report-stage fields.", forbidden_paths[:10])

    true_flag_paths = true_report_public_flag_paths(structured_review, "structured_review")
    if true_flag_paths:
        issues.add("blocker", "true_report_public_flag_in_structured_review", "Report/public/user-facing flags must remain false upstream.", true_flag_paths[:10])

    path_hits = gates.absolute_path_hits(structured_review, "structured_review")
    if manifest is not None:
        path_hits.extend(gates.absolute_path_hits(manifest, "structured_review_manifest"))
    if upstream_validation is not None:
        path_hits.extend(gates.absolute_path_hits(upstream_validation, "structured_review_validation"))
    add_redacted_path_issue(issues, "absolute_path_leak_in_structured_review_inputs", "Structured review inputs contain real local paths.", len(path_hits))

    url_hits = (
        web_url_hits(structured_review, "structured_review")
        + (web_url_hits(manifest, "structured_review_manifest") if manifest is not None else [])
        + (web_url_hits(upstream_validation, "structured_review_validation") if upstream_validation is not None else [])
    )
    if url_hits:
        issues.add("blocker", "web_url_leak_in_structured_review_inputs", "Structured review inputs must not contain web URLs.", url_hits[:10])

    mojibake = (
        mojibake_hits(structured_review, "structured_review")
        + (mojibake_hits(manifest, "structured_review_manifest") if manifest is not None else [])
        + (mojibake_hits(upstream_validation, "structured_review_validation") if upstream_validation is not None else [])
    )
    if mojibake:
        issues.add("blocker", "mojibake_in_structured_review_inputs", "Structured review inputs must not contain mojibake markers.", mojibake[:10])

    unsafe_claims = unsafe_positive_claim_hits(structured_review, "structured_review")
    if unsafe_claims:
        issues.add("blocker", "unsafe_positive_claim_in_structured_review_input", "Structured review input contains unsafe positive claim categories.", unsafe_claims[:10])

    return {
        "structured_review_present": True,
        "structured_review_validation_ok": validation_ok,
        "structured_review_manifest_ok": manifest_ok,
        "structured_review_artifact_kind_ok": artifact_kind_ok,
        "structured_review_status_ok": status_ok,
        "structured_review_top_level_shape_ok": top_level_ok,
        "selected_zone_count_5": selected_zone_count_ok,
        "structured_review_status_flags_exact": status_flags_ok,
        "blocked_claims_non_empty": blocked_claims_non_empty and zone_code_families_ok,
        "forbidden_fields_absent_in_structured_review": not forbidden_paths,
        "path_url_mojibake_hygiene_inputs": not path_hits and not url_hits and not mojibake,
        "unsafe_positive_claims_absent_in_structured_review": not unsafe_claims,
    }


def validate_evidence_packet_validation(validation: dict[str, Any] | None, issues: gates.IssueLog) -> bool:
    if validation is None:
        issues.add("blocker", "evidence_packets_validation_missing", "Evidence packet validation JSON is required when evidence audit is provided.")
        return False
    counts = validation.get("issue_counts", {})
    ok = validation.get("ok") is True and int(counts.get("blockers", 0) or 0) == 0
    if not ok:
        issues.add("blocker", "evidence_packets_validation_not_ok", "Evidence packet validation must be ok=true with 0 blockers.")
    return ok


def validate_evidence_packet_manifest(manifest: dict[str, Any] | None, evidence: dict[str, Any] | None, issues: gates.IssueLog) -> bool | None:
    if manifest is None:
        return None
    ok = True
    if manifest.get("artifact_kind") != "evidence_packet_internal_dry_run":
        issues.add("blocker", "evidence_packets_manifest_artifact_kind_mismatch", "Evidence packet manifest artifact_kind mismatch.")
        ok = False
    counts = manifest.get("record_counts", {})
    if isinstance(evidence, dict) and isinstance(counts, dict):
        packet_count = len(evidence.get("packets", [])) if isinstance(evidence.get("packets"), list) else None
        for key in ("output_packet_rows", "selected_zone_count", "packet_rows"):
            if key in counts and packet_count is not None and counts.get(key) != packet_count:
                issues.add("blocker", f"evidence_packets_manifest_{key}_mismatch", f"Evidence packet manifest {key} mismatch.")
                ok = False
    return ok


def validate_optional_evidence_packet_audit(
    evidence: dict[str, Any] | None,
    manifest: dict[str, Any] | None,
    validation: dict[str, Any] | None,
    structured_review: dict[str, Any] | None,
    issues: gates.IssueLog,
) -> dict[str, Any]:
    audit_requested = evidence is not None or manifest is not None or validation is not None
    if not audit_requested:
        return {
            "evidence_packet_audit_performed": False,
            "evidence_packet_validation_ok": None,
            "evidence_packet_manifest_ok": None,
            "evidence_packet_zone_alignment_ok": None,
            "evidence_packet_guardrail_alignment_ok": None,
            "evidence_packet_blocked_claim_alignment_ok": None,
        }
    evidence_validation_ok = validate_evidence_packet_validation(validation, issues)
    evidence_manifest_ok = validate_evidence_packet_manifest(manifest, evidence, issues)
    if evidence is None:
        issues.add("blocker", "evidence_packets_missing", "Evidence packet JSON is required when evidence audit is requested.")
        return {
            "evidence_packet_audit_performed": True,
            "evidence_packet_validation_ok": evidence_validation_ok,
            "evidence_packet_manifest_ok": evidence_manifest_ok,
            "evidence_packet_zone_alignment_ok": False,
            "evidence_packet_guardrail_alignment_ok": False,
            "evidence_packet_blocked_claim_alignment_ok": False,
        }
    if structured_review is None:
        return {
            "evidence_packet_audit_performed": True,
            "evidence_packet_validation_ok": evidence_validation_ok,
            "evidence_packet_manifest_ok": evidence_manifest_ok,
            "evidence_packet_zone_alignment_ok": False,
            "evidence_packet_guardrail_alignment_ok": False,
            "evidence_packet_blocked_claim_alignment_ok": False,
        }

    if evidence.get("artifact_kind") != "evidence_packet_internal_dry_run":
        issues.add("blocker", "evidence_packets_artifact_kind_invalid", "Evidence packet audit input artifact_kind is not accepted.")
    if evidence.get("packet_scope") != "offline_pilot_internal_only":
        issues.add("blocker", "evidence_packets_scope_invalid", "Evidence packet audit input packet_scope is not accepted.")
    packets = evidence.get("packets")
    structured_zones = ordered_structured_zones(structured_review)
    packets_are_list = isinstance(packets, list) and all(isinstance(packet, dict) for packet in packets)
    if not packets_are_list:
        issues.add("blocker", "evidence_packets_not_list", "Evidence packet audit packets must be a list of objects.")
        packets = []

    packet_refs = [
        {
            "zone_id": packet.get("zone_id"),
            "h3_index": packet.get("h3_index"),
            "dedup_rank_internal": packet.get("dedup_rank_internal"),
            "confidence_ceiling": packet.get("confidence_ceiling"),
        }
        for packet in packets
    ]
    structured_refs = locked_zone_refs(structured_review)
    zone_alignment_ok = packet_refs == structured_refs and len(packet_refs) == SELECTED_ZONE_COUNT
    if not zone_alignment_ok:
        issues.add("blocker", "evidence_packet_zone_alignment_mismatch", "Evidence packet audit must match structured-review zone count, order, IDs, H3 IDs, ranks, and confidence ceilings.")

    guardrail_alignment_ok = structured_review.get("propagated_input_guardrails") == {
        key: evidence.get(key) for key in INPUT_GUARDRAIL_VALUES
    }
    if not guardrail_alignment_ok:
        issues.add("blocker", "evidence_packet_guardrail_alignment_mismatch", "Evidence packet top-level guardrails must match structured review propagated guardrails.")
    structured_global_guardrails = structured_review.get("propagated_guardrails", {}).get("global_guardrails")
    if not deep_equal(structured_global_guardrails, evidence.get("global_guardrails")):
        guardrail_alignment_ok = False
        issues.add("blocker", "evidence_packet_global_guardrails_mismatch", "Evidence packet global guardrails must match structured review propagated global guardrails.")

    structured_claims = structured_review.get("blocked_claims", {}).get("packet_claims_by_zone", {})
    packet_claims = {str(packet.get("zone_id")): packet.get("blocked_claims") for packet in packets}
    blocked_claim_alignment_ok = packet_claims == structured_claims and bool(packet_claims)
    if not blocked_claim_alignment_ok:
        issues.add("blocker", "evidence_packet_blocked_claims_mismatch", "Evidence packet blocked claims must match structured review packet claims by zone.")

    structured_guardrails_by_zone = {
        str(zone.get("zone_id")): zone.get("llm_instruction_guardrails") for zone in structured_zones
    }
    packet_guardrails_by_zone = {
        str(packet.get("zone_id")): packet.get("llm_instruction_guardrails") for packet in packets
    }
    if packet_guardrails_by_zone != structured_guardrails_by_zone:
        guardrail_alignment_ok = False
        issues.add("blocker", "evidence_packet_llm_guardrails_mismatch", "Evidence packet LLM guardrails must match structured review zone guardrails.")

    path_hits = gates.absolute_path_hits(evidence, "evidence_packets")
    if manifest is not None:
        path_hits.extend(gates.absolute_path_hits(manifest, "evidence_packets_manifest"))
    if validation is not None:
        path_hits.extend(gates.absolute_path_hits(validation, "evidence_packets_validation"))
    add_redacted_path_issue(issues, "absolute_path_leak_in_evidence_packet_audit", "Evidence packet audit inputs contain real local paths.", len(path_hits))

    url_hits = (
        web_url_hits(evidence, "evidence_packets")
        + (web_url_hits(manifest, "evidence_packets_manifest") if manifest is not None else [])
        + (web_url_hits(validation, "evidence_packets_validation") if validation is not None else [])
    )
    if url_hits:
        issues.add("blocker", "web_url_leak_in_evidence_packet_audit", "Evidence packet audit inputs must not contain web URLs.", url_hits[:10])

    mojibake = (
        mojibake_hits(evidence, "evidence_packets")
        + (mojibake_hits(manifest, "evidence_packets_manifest") if manifest is not None else [])
        + (mojibake_hits(validation, "evidence_packets_validation") if validation is not None else [])
    )
    if mojibake:
        issues.add("blocker", "mojibake_in_evidence_packet_audit", "Evidence packet audit inputs must not contain mojibake markers.", mojibake[:10])

    return {
        "evidence_packet_audit_performed": True,
        "evidence_packet_validation_ok": evidence_validation_ok,
        "evidence_packet_manifest_ok": evidence_manifest_ok,
        "evidence_packet_zone_alignment_ok": zone_alignment_ok,
        "evidence_packet_guardrail_alignment_ok": guardrail_alignment_ok,
        "evidence_packet_blocked_claim_alignment_ok": blocked_claim_alignment_ok,
        "evidence_packet_path_url_mojibake_hygiene": not path_hits and not url_hits and not mojibake,
    }


def build_preflight_artifact(
    wrapper_run_id: str,
    generated_at: str,
    structured_review: dict[str, Any],
    evidence_packet_audit_performed: bool,
) -> dict[str, Any]:
    zones = ordered_structured_zones(structured_review)
    refs = locked_zone_refs(structured_review)
    structured_status_flags = structured_review.get("status_flags", {})
    blocked_claims = expected_blocked_claims(structured_review)
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_kind": ARTIFACT_KIND,
        "status": SUCCESS_STATUS,
        "generated_at": generated_at,
        "wrapper_run_id": wrapper_run_id,
        "input_trace": {
            "structured_review_schema_version": structured_review.get("schema_version"),
            "structured_review_artifact_kind": structured_review.get("artifact_kind"),
            "structured_review_status": structured_review.get("status"),
            "structured_review_validation_ok": True,
            "structured_review_zone_count": len(zones),
            "evidence_packet_audit_performed": evidence_packet_audit_performed,
            "packet_order_preserved": [zone.get("zone_id") for zone in zones] == [ref["zone_id"] for ref in refs],
            "new_facts_created": False,
            "llm_called": False,
        },
        "status_flags": base_status_flags(success=True),
        "upstream_status_flags": {key: structured_status_flags.get(key) for key in review.STATUS_FLAG_KEYS},
        "scope_ids": {
            "district_code": structured_review.get("scope_ids", {}).get("district_code"),
            "profile": structured_review.get("scope_ids", {}).get("profile"),
            "scope_display_metadata_source": "not_available_in_current_structured_review",
            "display_metadata_required_for_current_artifact": False,
        },
        "locked_zone_refs": refs,
        "code_propagation": {
            "by_zone": zone_code_families(structured_review),
            "comparative_issue_code_summary": deep_copy(structured_review.get("comparative_issue_code_summary", {})),
            "component_issue_code_summary": deep_copy(structured_review.get("component_issue_code_summary", {})),
        },
        "blocked_claims": blocked_claims,
        "display_metadata_status": {
            "available": False,
            "source": "not_propagated_in_current_structured_review",
            "public_render_blocked_if_missing": True,
            "hard_coded_display_metadata_created": False,
            "fallback_display_values_created": False,
        },
        "prompt_boundary": {
            "llm_call_allowed": False,
            "prompt_envelope_allowed": False,
            "allowed_input_summary": "structured_code_refs_only_after_future_qa",
            "forbidden_transforms": list(FORBIDDEN_TRANSFORMS),
        },
        "renderer_boundary": {
            "renderer_allowed": False,
            "public_output_allowed": False,
            "allowed_output_mode": "none_until_report_stage_qa",
        },
        "stage_creation_audit": expected_stage_creation_audit(),
        "validation_contract": base_validation_contract(),
    }


def validate_status_flags(status_flags: Any, issues: gates.IssueLog) -> bool:
    if not isinstance(status_flags, dict):
        issues.add("blocker", "status_flags_not_object", "status_flags must be an object.")
        return False
    ok = set(status_flags) == set(STATUS_FLAG_KEYS)
    if not ok:
        issues.add("blocker", "status_flags_keys_invalid", "status_flags must use the exact preflight keys.", sorted(set(status_flags) ^ set(STATUS_FLAG_KEYS)))
    for flag in SUCCESS_TRUE_FLAGS:
        if status_flags.get(flag) is not True:
            ok = False
            issues.add("blocker", f"status_flag_{flag}_not_true", f"{flag} must be true.")
    for flag in SUCCESS_FALSE_FLAGS:
        if status_flags.get(flag) is not False:
            ok = False
            issues.add("blocker", f"status_flag_{flag}_not_false", f"{flag} must be false.")
    true_flags = [flag for flag, value in status_flags.items() if value is True]
    if sorted(true_flags) != sorted(SUCCESS_TRUE_FLAGS):
        ok = False
        issues.add("blocker", "status_flags_true_set_invalid", "Only structured_review_created and report_stage_preflight_created may be true.", sorted(true_flags))
    return ok


def validate_validation_contract(contract: Any, issues: gates.IssueLog) -> bool:
    expected = base_validation_contract()
    if not isinstance(contract, dict):
        issues.add("blocker", "validation_contract_not_object", "validation_contract must be an object.")
        return False
    ok = contract == expected
    if not ok:
        issues.add("blocker", "validation_contract_invalid", "validation_contract must match the report-stage preflight validator contract.")
    return ok


def validate_display_metadata_status(status: Any, issues: gates.IssueLog) -> bool:
    expected = {
        "available": False,
        "source": "not_propagated_in_current_structured_review",
        "public_render_blocked_if_missing": True,
        "hard_coded_display_metadata_created": False,
        "fallback_display_values_created": False,
    }
    if status != expected:
        issues.add("blocker", "display_metadata_status_invalid", "Display metadata must be unavailable and public rendering must remain blocked.")
        return False
    return True


def validate_preflight_output(
    artifact: dict[str, Any],
    structured_review: dict[str, Any],
    input_gates: dict[str, Any] | None,
    issues: gates.IssueLog,
) -> dict[str, Any]:
    required_shape_ok = set(artifact) == SUCCESS_TOP_LEVEL_FIELDS
    if not required_shape_ok:
        issues.add("blocker", "preflight_top_level_fields_invalid", "Preflight top-level fields must match the internal success contract.", sorted(set(artifact) ^ SUCCESS_TOP_LEVEL_FIELDS))
    if artifact.get("schema_version") != SCHEMA_VERSION:
        issues.add("blocker", "preflight_schema_version_invalid", "Preflight schema_version is invalid.")
    if artifact.get("artifact_kind") != ARTIFACT_KIND:
        issues.add("blocker", "preflight_artifact_kind_invalid", "Preflight artifact_kind is invalid.")
    if artifact.get("status") != SUCCESS_STATUS:
        issues.add("blocker", "preflight_status_not_fail_closed", "Preflight status must remain blocked_until_report_stage_qa.")

    status_flags_ok = validate_status_flags(artifact.get("status_flags"), issues)
    stage_audit_ok = artifact.get("stage_creation_audit") == expected_stage_creation_audit()
    if not stage_audit_ok:
        issues.add("blocker", "stage_creation_audit_invalid", "Stage creation audit must prove no later stage was created.")

    upstream_status_flags = artifact.get("upstream_status_flags")
    upstream_status_flags_ok = upstream_status_flags == structured_review.get("status_flags")
    if not upstream_status_flags_ok:
        issues.add("blocker", "upstream_status_flags_not_preserved", "Preflight must preserve structured review status flags for audit.")

    expected_trace = {
        "structured_review_schema_version": structured_review.get("schema_version"),
        "structured_review_artifact_kind": structured_review.get("artifact_kind"),
        "structured_review_status": structured_review.get("status"),
        "structured_review_validation_ok": True,
        "structured_review_zone_count": len(ordered_structured_zones(structured_review)),
        "evidence_packet_audit_performed": artifact.get("input_trace", {}).get("evidence_packet_audit_performed")
        if isinstance(artifact.get("input_trace"), dict)
        else None,
        "packet_order_preserved": True,
        "new_facts_created": False,
        "llm_called": False,
    }
    input_trace_ok = isinstance(artifact.get("input_trace"), dict) and {
        **artifact["input_trace"],
        "evidence_packet_audit_performed": expected_trace["evidence_packet_audit_performed"],
    } == expected_trace
    if not input_trace_ok:
        issues.add("blocker", "input_trace_invalid", "Preflight input_trace must preserve structured-review boundary and no-LLM audit.")

    expected_scope = {
        "district_code": structured_review.get("scope_ids", {}).get("district_code"),
        "profile": structured_review.get("scope_ids", {}).get("profile"),
        "scope_display_metadata_source": "not_available_in_current_structured_review",
        "display_metadata_required_for_current_artifact": False,
    }
    scope_ok = artifact.get("scope_ids") == expected_scope
    if not scope_ok:
        issues.add("blocker", "scope_ids_invalid", "Preflight scope IDs must be copied code-only without display labels.")

    refs = locked_zone_refs(structured_review)
    locked_refs_ok = artifact.get("locked_zone_refs") == refs and len(refs) == SELECTED_ZONE_COUNT
    if not locked_refs_ok:
        issues.add("blocker", "locked_zone_refs_not_preserved", "Preflight must preserve exactly 5 locked zone refs.")

    code_propagation = artifact.get("code_propagation")
    expected_code_propagation = {
        "by_zone": zone_code_families(structured_review),
        "comparative_issue_code_summary": deep_copy(structured_review.get("comparative_issue_code_summary", {})),
        "component_issue_code_summary": deep_copy(structured_review.get("component_issue_code_summary", {})),
    }
    code_propagation_ok = code_propagation == expected_code_propagation
    if not code_propagation_ok:
        issues.add("blocker", "code_propagation_not_preserved", "Preflight must preserve structured-review code families.")
    by_zone = code_propagation.get("by_zone") if isinstance(code_propagation, dict) else {}
    blocked_code_maps_non_empty = (
        isinstance(by_zone, dict)
        and bool(by_zone)
        and all(is_code_list(value.get("blocked_claims"), allow_empty=False) for value in by_zone.values() if isinstance(value, dict))
    )
    if not blocked_code_maps_non_empty:
        issues.add("blocker", "blocked_claim_propagation_empty", "Current Yunusobod preflight requires non-empty blocked-claim propagation.")

    expected_claims = expected_blocked_claims(structured_review)
    blocked_claims_ok = artifact.get("blocked_claims") == expected_claims and bool(expected_claims["global_claims"]) and bool(expected_claims["packet_claims_by_zone"])
    if not blocked_claims_ok:
        issues.add("blocker", "blocked_claims_not_preserved", "Preflight blocked_claims must combine structured-review claims and preflight stage blocks.")

    display_metadata_ok = validate_display_metadata_status(artifact.get("display_metadata_status"), issues)

    prompt_boundary = artifact.get("prompt_boundary")
    prompt_boundary_ok = (
        isinstance(prompt_boundary, dict)
        and prompt_boundary.get("llm_call_allowed") is False
        and prompt_boundary.get("prompt_envelope_allowed") is False
        and prompt_boundary.get("allowed_input_summary") == "structured_code_refs_only_after_future_qa"
        and prompt_boundary.get("forbidden_transforms") == FORBIDDEN_TRANSFORMS
        and bool(prompt_boundary.get("forbidden_transforms"))
    )
    if not prompt_boundary_ok:
        issues.add("blocker", "prompt_boundary_invalid", "Prompt boundary must be blocked and carry a non-empty forbidden-transform denylist.")

    renderer_boundary = artifact.get("renderer_boundary")
    renderer_boundary_ok = renderer_boundary == {
        "renderer_allowed": False,
        "public_output_allowed": False,
        "allowed_output_mode": "none_until_report_stage_qa",
    }
    if not renderer_boundary_ok:
        issues.add("blocker", "renderer_boundary_invalid", "Renderer boundary must keep public output blocked.")

    validation_contract_ok = validate_validation_contract(artifact.get("validation_contract"), issues)

    forbidden_paths = collect_forbidden_field_paths(artifact)
    if forbidden_paths:
        issues.add("blocker", "forbidden_field_in_preflight_output", "Preflight output contains forbidden fields.", forbidden_paths[:10])

    true_flag_paths = true_report_public_flag_paths(artifact, "preflight")
    if true_flag_paths:
        issues.add("blocker", "true_report_public_flag_in_preflight_output", "Preflight output report/public/user-facing flags must remain false.", true_flag_paths[:10])

    path_hits = gates.absolute_path_hits(artifact, "preflight")
    add_redacted_path_issue(issues, "absolute_path_leak_in_preflight_output", "Preflight output contains real local paths.", len(path_hits))

    url_hits = web_url_hits(artifact, "preflight")
    if url_hits:
        issues.add("blocker", "web_url_leak_in_preflight_output", "Preflight output must not contain web URLs.", url_hits[:10])

    mojibake = mojibake_hits(artifact, "preflight")
    if mojibake:
        issues.add("blocker", "mojibake_in_preflight_output", "Preflight output must not contain mojibake markers.", mojibake[:10])

    unsafe_claims = unsafe_positive_claim_hits(artifact, "preflight")
    if unsafe_claims:
        issues.add("blocker", "unsafe_positive_claim_in_preflight_output", "Preflight output contains unsafe positive claim categories.", unsafe_claims[:10])

    return {
        **(input_gates or {}),
        "preflight_top_level_shape_ok": required_shape_ok,
        "preflight_status_fail_closed": artifact.get("status") == SUCCESS_STATUS,
        "status_flags_exact": status_flags_ok,
        "upstream_status_flags_preserved": upstream_status_flags_ok,
        "stage_creation_audit_all_false": stage_audit_ok,
        "input_trace_preserved": input_trace_ok,
        "scope_ids_code_only": scope_ok,
        "locked_zone_refs_count_5": locked_refs_ok,
        "code_propagation_preserved": code_propagation_ok,
        "blocked_claims_non_empty": blocked_code_maps_non_empty and blocked_claims_ok,
        "forbidden_transform_denylist_non_empty": prompt_boundary_ok,
        "display_metadata_unavailable": display_metadata_ok,
        "renderer_boundary_blocked": renderer_boundary_ok,
        "validation_contract_exact": validation_contract_ok,
        "forbidden_fields_absent": not forbidden_paths,
        "report_public_user_flags_false": not true_flag_paths,
        "path_hygiene_preflight_output": not path_hits,
        "web_urls_absent_preflight_output": not url_hits,
        "mojibake_absent_preflight_output": not mojibake,
        "unsafe_positive_claims_absent": not unsafe_claims,
    }


def validate_report_stage_preflight_contract(
    artifact: dict[str, Any],
    structured_review: dict[str, Any],
    input_gates: dict[str, Any] | None = None,
) -> dict[str, Any]:
    issues = gates.IssueLog()
    output_gates = validate_preflight_output(artifact, structured_review, input_gates, issues)
    counts = issue_counts(issues)
    return {
        "schema_version": SCHEMA_VERSION,
        "ok": counts["blockers"] == 0,
        "issue_counts": counts,
        "issues": issues.issues,
        "gates": output_gates,
    }


def build_manifest(
    args: argparse.Namespace,
    wrapper_run_id: str,
    generated_at: str,
    record_counts: dict[str, Any],
    status_flags: dict[str, bool],
    status: str,
) -> dict[str, Any]:
    input_artifacts = {
        "structured_review": gates.sanitize_artifact_ref(args.structured_review_json),
        "structured_review_validation": gates.sanitize_artifact_ref(args.structured_review_validation_json),
    }
    if args.structured_review_manifest_json:
        input_artifacts["structured_review_manifest"] = gates.sanitize_artifact_ref(args.structured_review_manifest_json)
    if args.evidence_packets_json:
        input_artifacts["evidence_packets_audit"] = gates.sanitize_artifact_ref(args.evidence_packets_json)
    if args.evidence_packets_manifest_json:
        input_artifacts["evidence_packets_audit_manifest"] = gates.sanitize_artifact_ref(args.evidence_packets_manifest_json)
    if args.evidence_packets_validation_json:
        input_artifacts["evidence_packets_audit_validation"] = gates.sanitize_artifact_ref(args.evidence_packets_validation_json)
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_kind": ARTIFACT_KIND,
        "status": status,
        "wrapper_run_id": wrapper_run_id,
        "generated_at": generated_at,
        "output_artifacts": {
            "report_stage_preflight": OUTPUT_FILENAME,
            "manifest": "manifest.json",
            "validation": "validation.json",
        },
        "input_artifacts": input_artifacts,
        "record_counts": record_counts,
        "status_flags": status_flags,
        "blocked_later_stage_codes": [
            "prompt_envelope_blocked",
            "llm_report_blocked",
            "report_text_blocked",
            "public_renderer_blocked",
            "public_top5_selection_blocked",
            "exact_public_score_blocked",
            "recommendation_levels_blocked",
            "user_facing_claims_blocked",
            "production_claims_blocked",
            "source_use_safe_claims_blocked",
        ],
        "validation_contract": {
            "validator_contract_version": VALIDATOR_CONTRACT_VERSION,
            "forbidden_recursive_field_patterns": FORBIDDEN_RECURSIVE_FIELD_PATTERNS,
            "forbidden_positive_claim_categories": FORBIDDEN_POSITIVE_CLAIM_CATEGORIES,
        },
    }


def append_warning(validation: dict[str, Any], code: str, message: str) -> None:
    validation["issues"].append({"severity": "warning", "code": code, "message": message, "examples": []})
    validation["issue_counts"] = {
        "blockers": sum(1 for issue in validation["issues"] if issue["severity"] == "blocker"),
        "warnings": sum(1 for issue in validation["issues"] if issue["severity"] == "warning"),
        "info": sum(1 for issue in validation["issues"] if issue["severity"] == "info"),
    }
    validation["ok"] = validation["issue_counts"]["blockers"] == 0


def add_manifest_hygiene_to_validation(manifest: dict[str, Any], validation: dict[str, Any]) -> None:
    path_hits = gates.absolute_path_hits(manifest, "manifest")
    url_hits = web_url_hits(manifest, "manifest")
    mojibake = mojibake_hits(manifest, "manifest")
    if path_hits:
        validation["issues"].append(
            {
                "severity": "blocker",
                "code": "absolute_path_leak_in_manifest",
                "message": "Report-stage preflight manifest contains real local paths.",
                "examples": [f"redacted_path_hit_count={len(path_hits)}"],
            }
        )
    if url_hits:
        validation["issues"].append(
            {
                "severity": "blocker",
                "code": "web_url_leak_in_manifest",
                "message": "Report-stage preflight manifest contains web URLs.",
                "examples": url_hits[:10],
            }
        )
    if mojibake:
        validation["issues"].append(
            {
                "severity": "blocker",
                "code": "mojibake_in_manifest",
                "message": "Report-stage preflight manifest contains mojibake markers.",
                "examples": mojibake[:10],
            }
        )
    validation["gates"]["path_hygiene_manifest"] = not path_hits
    validation["gates"]["web_urls_absent_manifest"] = not url_hits
    validation["gates"]["mojibake_absent_manifest"] = not mojibake
    validation["issue_counts"] = {
        "blockers": sum(1 for issue in validation["issues"] if issue["severity"] == "blocker"),
        "warnings": sum(1 for issue in validation["issues"] if issue["severity"] == "warning"),
        "info": sum(1 for issue in validation["issues"] if issue["severity"] == "info"),
    }
    validation["ok"] = validation["issue_counts"]["blockers"] == 0


def write_failure_outputs(
    args: argparse.Namespace,
    output_dir: Path,
    wrapper_run_id: str,
    generated_at: str,
    structured_review: dict[str, Any] | None,
    upstream_validation: dict[str, Any] | None,
    evidence_audit_performed: bool,
    input_gates: dict[str, Any],
    issues: gates.IssueLog,
) -> None:
    failure_artifact = build_failure_artifact(
        wrapper_run_id,
        generated_at,
        structured_review,
        upstream_validation,
        evidence_audit_performed,
        issues,
    )
    record_counts = {
        "input_selected_internal_zone_rows": len(ordered_structured_zones(structured_review)) if isinstance(structured_review, dict) else None,
        "output_locked_zone_ref_rows": 0,
    }
    manifest = build_manifest(args, wrapper_run_id, generated_at, record_counts, failure_artifact["status_flags"], FAILURE_STATUS)
    validation = {
        "schema_version": SCHEMA_VERSION,
        "ok": False,
        "issue_counts": issues.counts(),
        "issues": issues.issues,
        "gates": input_gates,
    }
    add_manifest_hygiene_to_validation(manifest, validation)
    gates.write_json(output_dir / OUTPUT_FILENAME, failure_artifact)
    gates.write_json(output_dir / "manifest.json", manifest)
    gates.write_json(output_dir / "validation.json", validation)


def build_report_stage_preflight(args: argparse.Namespace) -> dict[str, Any]:
    generated_at = utc_now_iso()
    wrapper_run_id = args.wrapper_run_id or f"yunusobod-report-stage-preflight-{generated_at.replace(':', '').replace('+', 'Z')}"
    output_dir = gates.output_dir_is_safe(Path(args.output_dir))

    input_issues = gates.IssueLog()
    structured_review = safe_read_json(Path(args.structured_review_json), "structured_review", input_issues)
    structured_manifest = (
        safe_read_json(Path(args.structured_review_manifest_json), "structured_review_manifest", input_issues)
        if args.structured_review_manifest_json
        else None
    )
    structured_validation = safe_read_json(Path(args.structured_review_validation_json), "structured_review_validation", input_issues)
    evidence_packets = (
        safe_read_json(Path(args.evidence_packets_json), "evidence_packets", input_issues)
        if args.evidence_packets_json
        else None
    )
    evidence_manifest = (
        safe_read_json(Path(args.evidence_packets_manifest_json), "evidence_packets_manifest", input_issues)
        if args.evidence_packets_manifest_json
        else None
    )
    evidence_validation = (
        safe_read_json(Path(args.evidence_packets_validation_json), "evidence_packets_validation", input_issues)
        if args.evidence_packets_validation_json
        else None
    )

    input_gates = validate_structured_review_input(
        structured_review,
        structured_manifest,
        structured_validation,
        input_issues,
    )
    audit_gates = validate_optional_evidence_packet_audit(
        evidence_packets,
        evidence_manifest,
        evidence_validation,
        structured_review,
        input_issues,
    )
    input_gates.update(audit_gates)
    if input_issues.counts()["blockers"]:
        write_failure_outputs(
            args,
            output_dir,
            wrapper_run_id,
            generated_at,
            structured_review,
            structured_validation,
            bool(audit_gates.get("evidence_packet_audit_performed")),
            input_gates,
            input_issues,
        )
        raise ReportStagePreflightError("Report-stage preflight input validation failed; see validation.json.")

    assert structured_review is not None
    artifact = build_preflight_artifact(
        wrapper_run_id,
        generated_at,
        structured_review,
        bool(audit_gates.get("evidence_packet_audit_performed")),
    )
    record_counts = {
        "input_selected_internal_zone_rows": int(len(ordered_structured_zones(structured_review))),
        "output_locked_zone_ref_rows": int(len(artifact["locked_zone_refs"])),
    }
    manifest = build_manifest(args, wrapper_run_id, generated_at, record_counts, artifact["status_flags"], artifact["status"])
    validation = validate_report_stage_preflight_contract(artifact, structured_review, input_gates)
    add_manifest_hygiene_to_validation(manifest, validation)
    append_warning(
        validation,
        "report_stage_preflight_internal_only",
        "Report-stage preflight is internal/offline and fail-closed until separate report-stage QA.",
    )
    append_warning(
        validation,
        "later_stage_generation_not_created",
        "No prompt envelope, LLM output, prose report, renderer output, public top-5, labels, or user-facing claims were created.",
    )

    if not validation["ok"]:
        output_issues = gates.IssueLog()
        output_issues.issues = validation["issues"]
        write_failure_outputs(
            args,
            output_dir,
            wrapper_run_id,
            generated_at,
            structured_review,
            structured_validation,
            bool(audit_gates.get("evidence_packet_audit_performed")),
            input_gates,
            output_issues,
        )
        raise ReportStagePreflightError("Report-stage preflight output validation failed; see validation.json.")

    gates.write_json(output_dir / OUTPUT_FILENAME, artifact)
    validation["artifact_readback"] = {
        "report_stage_preflight_status": gates.read_json(output_dir / OUTPUT_FILENAME, "report-stage preflight").get("status"),
        "locked_zone_ref_count": len(gates.read_json(output_dir / OUTPUT_FILENAME, "report-stage preflight").get("locked_zone_refs", [])),
    }
    gates.write_json(output_dir / "manifest.json", manifest)
    gates.write_json(output_dir / "validation.json", validation)
    return {
        "ok": True,
        "output_artifacts": manifest["output_artifacts"],
        "record_counts": record_counts,
        "issue_counts": validation["issue_counts"],
        "warnings": [issue for issue in validation["issues"] if issue["severity"] == "warning"],
    }


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        result = build_report_stage_preflight(args)
    except ReportStagePreflightError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.print_json:
        print(json.dumps(gates.json_ready(result), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
