from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:  # pragma: no cover - direct script execution path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.processing import yunusobod_scorecard_gates as gates


SCHEMA_VERSION = "bizmap_internal_structured_review.v0.3"
VALIDATOR_CONTRACT_VERSION = "structured_review_validator_contract.v0.3"
ARTIFACT_KIND = "structured_review_internal_dry_run"
INPUT_ARTIFACT_KIND = "evidence_packet_internal_dry_run"
PACKET_SCOPE = "offline_pilot_internal_only"
LANGUAGE_POLICY = "ru_phrase_ids_only_no_report_prose"
OUTPUT_FILENAME = "yunusobod_structured_review.json"
SELECTED_ZONE_COUNT = 5

COMPONENTS = [
    "demand_activity",
    "competition_balance",
    "access_convenience",
    "commercial_environment",
    "customer_pain_opportunity",
]

EXPECTED_COMPONENT_STATUSES = {
    "demand_activity": "restricted_proxy",
    "competition_balance": "restricted_proxy",
    "access_convenience": "restricted_proxy",
    "commercial_environment": "restricted_proxy",
    "customer_pain_opportunity": "disabled",
}

INPUT_GUARDRAIL_VALUES = {
    "public_claims_allowed": False,
    "exact_public_scores_allowed": False,
    "report_generation_allowed": False,
    "llm_must_not_rank": True,
    "llm_must_not_create_new_facts": True,
    "llm_must_preserve_caveats": True,
}

SUCCESS_TRUE_FLAGS = ["evidence_packet_created", "structured_review_created"]
SUCCESS_FALSE_FLAGS = [
    "report_created",
    "report_text_created",
    "llm_report_created",
    "user_facing_claims_created",
    "public_top5_selection_created",
    "top5_selection_created",
    "exact_public_score_created",
    "recommendation_levels_created",
]
STATUS_FLAG_KEYS = SUCCESS_TRUE_FLAGS + SUCCESS_FALSE_FLAGS

REPORT_STAGE_BLOCKED_CLAIMS = [
    "report_text_not_created",
    "public_top5_recommendations_blocked",
    "exact_public_score_blocked",
    "recommendation_levels_blocked_until_mapping_defined",
    "production_claims_blocked",
    "source_use_safe_claims_blocked",
    "revenue_profit_customer_count_prediction_blocked",
    "confidence_upgrade_blocked",
    "new_facts_blocked",
    "access_walkability_parking_claims_blocked",
    "review_pain_claims_blocked",
    "public_renderer_blocked",
    "display_metadata_not_available_in_current_packets",
]

REQUIRED_CAVEAT_CONCEPTS = [
    "CAVEAT_LIMITED_PROXY_EVIDENCE",
    "CAVEAT_SOURCE_USE_UNRESOLVED",
    "CAVEAT_DEMAND_COMPETITION_NOT_EXHAUSTIVE",
    "CAVEAT_ACCESS_FIELD_VERIFICATION_REQUIRED",
    "CAVEAT_CUSTOMER_PAIN_DISABLED",
    "CAVEAT_NO_SUCCESS_REVENUE_PROFIT_PREDICTION",
    "CAVEAT_CONFIDENCE_NOT_SUITABILITY",
    "CAVEAT_OFFLINE_VALIDATION_BEFORE_COMMITMENT",
    "CAVEAT_OSM_ABSENCE_NOT_REAL_WORLD_ABSENCE",
    "CAVEAT_OSM_YANDEX_DUPLICATE_POLICY_UNRESOLVED",
]

OFFLINE_VALIDATION_TASK_IDS = [
    "OFFLINE_VISIT_ZONE_ON_FOOT",
    "OFFLINE_CHECK_REAL_PEDESTRIAN_FLOW",
    "OFFLINE_CHECK_COMPETITOR_MIX_AND_CHAINS",
    "OFFLINE_CHECK_ACCESS_PARKING_CROSSINGS_VISIBILITY",
    "OFFLINE_CHECK_RENT_VACANCY_AND_FRONTAGE",
    "OFFLINE_CHECK_DELIVERY_TAKEAWAY_CONDITIONS",
    "OFFLINE_VERIFY_PEAK_HOURS",
    "OFFLINE_CONFIRM_SOURCE_AND_LEGAL_USE_BEFORE_PUBLICATION",
]

FORBIDDEN_TOP_LEVEL_FIELDS = [
    "zones",
    "comparative_summary",
    "component_summaries",
    "display_*",
    "*_ru",
    "report_text",
    "prose",
    "recommendations",
    "public_top5",
    "recommendation_levels",
]

FORBIDDEN_RECURSIVE_FIELD_PATTERNS = [
    "internal_diagnostics",
    "internal_formula_score_after_risk_0_100",
    "component_scores_0_100",
    "component_contributions",
    "max_possible_score_current_components_0_100",
    "row_risk_penalty_points",
    "*_component_score_0_100",
    "*_weighted_contribution",
    "*weight_share*",
    "*public_score*",
    "display_*",
    "*_ru",
    "report_text",
    "prose",
    "recommendations",
    "public_top5",
    "recommendation_levels",
]

REQUIRED_GATE_IDS = [
    "accepted_input_boundary",
    "required_top_level_shape",
    "status_flags_exact",
    "forbidden_path_absence",
    "free_text_path_guardrail",
    "code_family_path_propagation",
    "component_code_path_propagation",
    "blocked_claims_path_propagation",
    "global_guardrails_deep_copy",
    "confidence_no_upgrade",
    "path_hygiene",
]

ALLOWED_FREE_TEXT_PATHS = ["$.propagated_guardrails.global_guardrails"]
CONFIDENCE_ORDER = ["very_low", "low", "medium", "high"]
CONFIDENCE_INDEX = {label: index for index, label in enumerate(CONFIDENCE_ORDER)}

SUCCESS_TOP_LEVEL_FIELDS = {
    "schema_version",
    "artifact_kind",
    "status",
    "language_policy",
    "input_trace",
    "status_flags",
    "scope_ids",
    "selected_internal_zones",
    "comparative_issue_code_summary",
    "component_issue_code_summary",
    "required_caveat_concepts",
    "offline_validation_task_ids",
    "propagated_input_guardrails",
    "propagated_guardrails",
    "blocked_claims",
    "validation_contract",
}

FAILURE_TOP_LEVEL_FIELDS = {
    "schema_version",
    "artifact_kind",
    "status",
    "language_policy",
    "input_trace",
    "status_flags",
    "blocked_claims",
    "validation_contract",
}

SELECTED_ZONE_FIELDS = {
    "zone_id",
    "h3_index",
    "dedup_rank_internal",
    "pre_dedup_rank_internal",
    "anchor_lon",
    "anchor_lat",
    "confidence_ceiling",
    "score_band_internal",
    "component_statuses",
    "component_reason_codes",
    "component_caveat_codes",
    "source_proxy_snapshot",
    "confidence_reason_codes",
    "risk_reason_codes",
    "blocked_claims",
    "eligibility_reason_codes",
    "llm_instruction_guardrails",
}

COMPARATIVE_SUMMARY_FIELDS = {
    "zone_count",
    "zone_ids_in_dedup_order",
    "blocked_claim_codes",
    "risk_reason_codes",
    "confidence_reason_codes",
    "eligibility_reason_codes",
    "report_stage_block_codes",
}

COMPONENT_SUMMARY_FIELDS = {"statuses", "reason_codes", "caveat_codes"}

VALIDATION_CONTRACT_FIELDS = {
    "validator_contract_version",
    "required_gate_ids",
    "forbidden_top_level_fields",
    "forbidden_recursive_field_patterns",
    "allowed_free_text_paths",
    "required_exact_false_flags",
    "required_exact_true_flags",
    "confidence_order",
    "errors",
}

REQUIRED_PACKET_BLOCKED_CLAIMS = {
    "source_use_unresolved",
    "exact_public_score_blocked",
    "production_claims_blocked",
    "access_walkability_parking_claims_blocked",
    "review_pain_claims_blocked",
}

REQUIRED_PACKET_LLM_TRUE_GUARDRAILS = {
    "must_not_call_it_guaranteed",
    "must_not_call_it_best",
    "must_not_call_it_profitable",
    "must_mention_limited_proxy_evidence",
    "must_include_offline_validation_if_later_rendered",
}

MACHINE_STRING_RE = re.compile(r"^[A-Za-z0-9_.$:/+\-<>\[\]*]+$")
MOJIBAKE_MARKERS = ["Р\u00a0", "РЎРѓ", "РЎРЊ", "РЎвЂљ", "РЎвЂЎ", "пїЅ", "\ufffd"]


class StructuredReviewError(RuntimeError):
    pass


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a Yunusobod internal structured-review artifact from evidence packets without report generation."
    )
    parser.add_argument("--evidence-packets-json", required=True)
    parser.add_argument("--evidence-packets-manifest-json", default=None)
    parser.add_argument("--evidence-packets-validation-json", default=None)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--wrapper-run-id", default=None)
    parser.add_argument("--print-json", action="store_true")
    return parser.parse_args(argv)


def utc_now_iso() -> str:
    return gates.utc_now_iso()


def add_redacted_path_issue(issues: gates.IssueLog, code: str, message: str, hit_count: int) -> None:
    if hit_count:
        issues.add("blocker", code, message, [f"redacted_path_hit_count={hit_count}"])


def canonical_json(value: Any) -> str:
    return json.dumps(gates.json_ready(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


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


def is_bool(value: Any, expected: bool) -> bool:
    return isinstance(value, bool) and value is expected


def is_machine_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value) and bool(MACHINE_STRING_RE.fullmatch(value))


def is_code_list(value: Any, *, allow_empty: bool) -> bool:
    return isinstance(value, list) and (allow_empty or bool(value)) and all(is_machine_string(item) for item in value)


def numeric_or_none(value: Any) -> float | None:
    return gates.numeric_or_none(value)


def ordered_packets(evidence: dict[str, Any]) -> list[dict[str, Any]]:
    packets = evidence.get("packets", [])
    if not isinstance(packets, list):
        return []
    if not all(isinstance(packet, dict) for packet in packets):
        return []
    return sorted(packets, key=lambda packet: int(packet.get("dedup_rank_internal", 10**9)))


def base_status_flags(*, success: bool) -> dict[str, bool]:
    flags = {flag: False for flag in STATUS_FLAG_KEYS}
    if success:
        flags["evidence_packet_created"] = True
        flags["structured_review_created"] = True
    return flags


def base_validation_contract(errors: list[str] | None = None) -> dict[str, Any]:
    return {
        "validator_contract_version": VALIDATOR_CONTRACT_VERSION,
        "required_gate_ids": REQUIRED_GATE_IDS,
        "forbidden_top_level_fields": FORBIDDEN_TOP_LEVEL_FIELDS,
        "forbidden_recursive_field_patterns": FORBIDDEN_RECURSIVE_FIELD_PATTERNS,
        "allowed_free_text_paths": ALLOWED_FREE_TEXT_PATHS,
        "required_exact_false_flags": SUCCESS_FALSE_FLAGS,
        "required_exact_true_flags": SUCCESS_TRUE_FLAGS,
        "confidence_order": CONFIDENCE_ORDER,
        "errors": errors or [],
    }


def safe_trace_value(value: Any) -> Any:
    if isinstance(value, (bool, int, float)) or value is None:
        return value
    if is_machine_string(value) and not gates.looks_like_absolute_path(value):
        return value
    return None


def build_failure_artifact(evidence: dict[str, Any] | None, issues: gates.IssueLog) -> dict[str, Any]:
    packet_count = None
    if isinstance(evidence, dict) and isinstance(evidence.get("packets"), list):
        packet_count = len(evidence["packets"])
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_kind": ARTIFACT_KIND,
        "status": "blocked_internal_error",
        "language_policy": LANGUAGE_POLICY,
        "input_trace": {
            "input_schema_version": safe_trace_value(evidence.get("schema_version")) if isinstance(evidence, dict) else None,
            "input_artifact_kind": safe_trace_value(evidence.get("artifact_kind")) if isinstance(evidence, dict) else None,
            "input_packet_scope": safe_trace_value(evidence.get("packet_scope")) if isinstance(evidence, dict) else None,
            "input_wrapper_run_id": safe_trace_value(evidence.get("wrapper_run_id")) if isinstance(evidence, dict) else None,
            "input_packet_count": safe_trace_value(evidence.get("selected_zone_count")) if isinstance(evidence, dict) else None,
            "observed_packets_length": packet_count,
            "packet_order_preserved": False,
            "llm_reranking_performed": False,
            "new_zone_ids_created": False,
            "removed_packet_zones": [],
        },
        "status_flags": base_status_flags(success=False),
        "blocked_claims": {
            "global_claims": REPORT_STAGE_BLOCKED_CLAIMS,
            "packet_claims_by_zone": {},
        },
        "validation_contract": base_validation_contract(
            sorted({str(issue["code"]) for issue in issues.issues if issue["severity"] == "blocker"})
        ),
    }


def issue_codes(issues: gates.IssueLog, severity: str | None = None) -> list[str]:
    return [issue["code"] for issue in issues.issues if severity is None or issue["severity"] == severity]


def validate_upstream_validation(
    validation: dict[str, Any] | None,
    issues: gates.IssueLog,
) -> bool | None:
    if validation is None:
        return None
    counts = validation.get("issue_counts", {})
    ok = validation.get("ok") is True and int(counts.get("blockers", 0) or 0) == 0
    if not ok:
        issues.add("blocker", "upstream_evidence_packet_validation_not_ok", "Evidence packet validation must be ok=true with 0 blockers.")
    return ok


def validate_input_boundary(
    evidence: dict[str, Any] | None,
    manifest: dict[str, Any] | None,
    validation: dict[str, Any] | None,
    issues: gates.IssueLog,
) -> dict[str, Any]:
    if evidence is None:
        return {
            "input_artifact_kind_ok": False,
            "input_packet_scope_ok": False,
            "upstream_validation_ok": validate_upstream_validation(validation, issues),
            "selected_zone_count_equals_5": False,
            "packets_length_equals_5": False,
            "guardrail_booleans_ok": False,
            "packet_code_families_present": False,
            "path_hygiene_inputs": False,
        }

    artifact_kind_ok = evidence.get("artifact_kind") == INPUT_ARTIFACT_KIND
    packet_scope_ok = evidence.get("packet_scope") == PACKET_SCOPE
    if not artifact_kind_ok:
        issues.add("blocker", "input_artifact_kind_invalid", "Input artifact_kind is not accepted.")
    if not packet_scope_ok:
        issues.add("blocker", "input_packet_scope_invalid", "Input packet_scope is not accepted.")

    manifest_kind_ok = None
    if manifest is not None:
        manifest_kind_ok = manifest.get("artifact_kind") == INPUT_ARTIFACT_KIND
        if not manifest_kind_ok:
            issues.add("blocker", "input_manifest_artifact_kind_invalid", "Evidence packet manifest artifact_kind is not accepted.")

    upstream_validation_ok = validate_upstream_validation(validation, issues)

    selected_count_ok = evidence.get("selected_zone_count") == SELECTED_ZONE_COUNT
    packets = evidence.get("packets")
    packets_length_ok = isinstance(packets, list) and len(packets) == SELECTED_ZONE_COUNT
    if not selected_count_ok:
        issues.add("blocker", "input_selected_zone_count_not_5", "selected_zone_count must equal 5.")
    if not packets_length_ok:
        issues.add("blocker", "input_packets_length_not_5", "packets length must equal 5.")

    guardrail_booleans_ok = True
    for key, expected in INPUT_GUARDRAIL_VALUES.items():
        if not is_bool(evidence.get(key), expected):
            guardrail_booleans_ok = False
            issues.add("blocker", f"input_guardrail_{key}_invalid", f"{key} must be {expected}.")

    input_status_flags_ok = True
    if evidence.get("evidence_packet_created") is not True:
        input_status_flags_ok = False
        issues.add("blocker", "input_evidence_packet_created_not_true", "Input evidence_packet_created must be true.")
    for flag in SUCCESS_FALSE_FLAGS:
        if evidence.get(flag) is not False:
            input_status_flags_ok = False
            issues.add("blocker", f"input_{flag}_not_false", f"Input {flag} must remain false.")

    if not isinstance(evidence.get("global_guardrails"), dict):
        issues.add("blocker", "input_global_guardrails_missing", "Input global_guardrails must be an object.")

    packet_code_families_present = True
    dedup_ranks: list[int] = []
    seen_zone_ids: set[str] = set()
    seen_h3_indexes: set[str] = set()
    if isinstance(packets, list):
        for index, packet in enumerate(packets):
            if not isinstance(packet, dict):
                packet_code_families_present = False
                issues.add("blocker", "input_packet_not_object", "Every input packet must be an object.", [f"packet_index={index}"])
                continue
            zone_id = packet.get("zone_id")
            h3_index = packet.get("h3_index")
            if not is_machine_string(zone_id):
                issues.add("blocker", "input_packet_zone_id_invalid", "Every packet needs a machine-readable zone_id.", [f"packet_index={index}"])
            elif zone_id in seen_zone_ids:
                issues.add("blocker", "input_packet_zone_id_duplicate", "Packet zone_id values must be unique.", [str(zone_id)])
            else:
                seen_zone_ids.add(str(zone_id))
            if not is_machine_string(h3_index):
                issues.add("blocker", "input_packet_h3_index_invalid", "Every packet needs a machine-readable h3_index.", [f"packet_index={index}"])
            elif h3_index in seen_h3_indexes:
                issues.add("blocker", "input_packet_h3_index_duplicate", "Packet h3_index values must be unique.", [str(h3_index)])
            else:
                seen_h3_indexes.add(str(h3_index))

            try:
                dedup_rank = int(packet.get("dedup_rank_internal"))
                dedup_ranks.append(dedup_rank)
            except (TypeError, ValueError):
                issues.add("blocker", "input_packet_dedup_rank_invalid", "Every packet needs integer dedup_rank_internal.", [str(zone_id)])
            try:
                int(packet.get("pre_dedup_rank_internal"))
            except (TypeError, ValueError):
                issues.add("blocker", "input_packet_pre_dedup_rank_invalid", "Every packet needs integer pre_dedup_rank_internal.", [str(zone_id)])

            if numeric_or_none(packet.get("anchor_lon")) is None or numeric_or_none(packet.get("anchor_lat")) is None:
                issues.add("blocker", "input_packet_anchor_invalid", "Every packet needs numeric anchor_lon and anchor_lat.", [str(zone_id)])
            if packet.get("confidence_ceiling") not in CONFIDENCE_INDEX:
                issues.add("blocker", "input_packet_confidence_ceiling_invalid", "Packet confidence_ceiling must be known.", [str(zone_id)])
            if not is_machine_string(packet.get("score_band_internal")):
                issues.add("blocker", "input_packet_score_band_invalid", "score_band_internal must be an internal machine code.", [str(zone_id)])
            if not isinstance(packet.get("source_proxy_snapshot"), dict):
                issues.add("blocker", "input_packet_source_proxy_snapshot_missing", "source_proxy_snapshot must be an object.", [str(zone_id)])

            blocked_claims = packet.get("blocked_claims")
            risk_codes = packet.get("risk_reason_codes")
            confidence_codes = packet.get("confidence_reason_codes")
            eligibility_codes = packet.get("eligibility_reason_codes")
            if not is_code_list(blocked_claims, allow_empty=False):
                packet_code_families_present = False
                issues.add("blocker", "input_packet_blocked_claims_missing", "Every packet must have non-empty blocked_claims.", [str(zone_id)])
            elif not REQUIRED_PACKET_BLOCKED_CLAIMS <= set(blocked_claims):
                packet_code_families_present = False
                issues.add("blocker", "input_packet_required_blocked_claims_missing", "Packet blocked_claims are missing required current blocks.", [str(zone_id)])
            if not is_code_list(risk_codes, allow_empty=False):
                packet_code_families_present = False
                issues.add("blocker", "input_packet_risk_reason_codes_missing", "Every packet must have non-empty risk_reason_codes.", [str(zone_id)])
            if not is_code_list(confidence_codes, allow_empty=True):
                packet_code_families_present = False
                issues.add("blocker", "input_packet_confidence_reason_codes_invalid", "confidence_reason_codes must be a code list.", [str(zone_id)])
            if not is_code_list(eligibility_codes, allow_empty=True):
                packet_code_families_present = False
                issues.add("blocker", "input_packet_eligibility_reason_codes_invalid", "eligibility_reason_codes must be a code list.", [str(zone_id)])

            llm_guardrails = packet.get("llm_instruction_guardrails")
            if not isinstance(llm_guardrails, dict):
                packet_code_families_present = False
                issues.add("blocker", "input_packet_llm_guardrails_missing", "llm_instruction_guardrails must be present.", [str(zone_id)])
            else:
                for key in REQUIRED_PACKET_LLM_TRUE_GUARDRAILS:
                    if llm_guardrails.get(key) is not True:
                        packet_code_families_present = False
                        issues.add("blocker", f"input_packet_llm_guardrail_{key}_not_true", f"{key} must be true.", [str(zone_id)])

            component_evidence = packet.get("component_evidence")
            if not isinstance(component_evidence, dict):
                packet_code_families_present = False
                issues.add("blocker", "input_packet_component_evidence_missing", "component_evidence must be an object.", [str(zone_id)])
                continue
            for component in COMPONENTS:
                component_value = component_evidence.get(component)
                if not isinstance(component_value, dict):
                    packet_code_families_present = False
                    issues.add("blocker", "input_packet_component_missing", "Every component must be present.", [f"{zone_id}:{component}"])
                    continue
                if component_value.get("status") != EXPECTED_COMPONENT_STATUSES[component]:
                    packet_code_families_present = False
                    issues.add("blocker", "input_packet_component_status_invalid", "Component status is not accepted for current contract.", [f"{zone_id}:{component}"])
                if not is_code_list(component_value.get("reason_codes"), allow_empty=True):
                    packet_code_families_present = False
                    issues.add("blocker", "input_packet_component_reason_codes_invalid", "Component reason_codes must be a code list.", [f"{zone_id}:{component}"])
                if not is_code_list(component_value.get("caveats"), allow_empty=False):
                    packet_code_families_present = False
                    issues.add("blocker", "input_packet_component_caveats_missing", "Component caveats must be non-empty code lists.", [f"{zone_id}:{component}"])

    if dedup_ranks and sorted(dedup_ranks) != list(range(1, SELECTED_ZONE_COUNT + 1)):
        issues.add("blocker", "input_packet_dedup_ranks_not_1_to_5", "dedup_rank_internal values must be exactly 1..5.")

    path_hits = gates.absolute_path_hits(evidence, "evidence_packets")
    if manifest is not None:
        path_hits.extend(gates.absolute_path_hits(manifest, "evidence_manifest"))
    if validation is not None:
        path_hits.extend(gates.absolute_path_hits(validation, "evidence_validation"))
    add_redacted_path_issue(issues, "absolute_path_leak_in_inputs", "Input evidence artifacts contain real local paths.", len(path_hits))

    return {
        "input_artifact_kind_ok": artifact_kind_ok,
        "input_packet_scope_ok": packet_scope_ok,
        "input_manifest_artifact_kind_ok": manifest_kind_ok,
        "upstream_validation_ok": upstream_validation_ok,
        "selected_zone_count_equals_5": selected_count_ok,
        "packets_length_equals_5": packets_length_ok,
        "guardrail_booleans_ok": guardrail_booleans_ok,
        "input_status_flags_ok": input_status_flags_ok,
        "packet_code_families_present": packet_code_families_present,
        "path_hygiene_inputs": not path_hits,
    }


def component_statuses(packet: dict[str, Any]) -> dict[str, str | None]:
    evidence = packet.get("component_evidence", {})
    return {
        component: evidence.get(component, {}).get("status") if isinstance(evidence.get(component), dict) else None
        for component in COMPONENTS
    }


def component_reason_codes(packet: dict[str, Any]) -> dict[str, list[str]]:
    evidence = packet.get("component_evidence", {})
    return {
        component: list(evidence.get(component, {}).get("reason_codes", [])) if isinstance(evidence.get(component), dict) else []
        for component in COMPONENTS
    }


def component_caveat_codes(packet: dict[str, Any]) -> dict[str, list[str]]:
    evidence = packet.get("component_evidence", {})
    return {
        component: list(evidence.get(component, {}).get("caveats", [])) if isinstance(evidence.get(component), dict) else []
        for component in COMPONENTS
    }


def build_selected_zone(packet: dict[str, Any]) -> dict[str, Any]:
    return {
        "zone_id": packet["zone_id"],
        "h3_index": packet["h3_index"],
        "dedup_rank_internal": int(packet["dedup_rank_internal"]),
        "pre_dedup_rank_internal": int(packet["pre_dedup_rank_internal"]),
        "anchor_lon": numeric_or_none(packet.get("anchor_lon")),
        "anchor_lat": numeric_or_none(packet.get("anchor_lat")),
        "confidence_ceiling": packet["confidence_ceiling"],
        "score_band_internal": packet["score_band_internal"],
        "component_statuses": component_statuses(packet),
        "component_reason_codes": component_reason_codes(packet),
        "component_caveat_codes": component_caveat_codes(packet),
        "source_proxy_snapshot": json.loads(canonical_json(packet.get("source_proxy_snapshot", {}))),
        "confidence_reason_codes": list(packet.get("confidence_reason_codes", [])),
        "risk_reason_codes": list(packet.get("risk_reason_codes", [])),
        "blocked_claims": list(packet.get("blocked_claims", [])),
        "eligibility_reason_codes": list(packet.get("eligibility_reason_codes", [])),
        "llm_instruction_guardrails": json.loads(canonical_json(packet.get("llm_instruction_guardrails", {}))),
    }


def add_code_index(index: dict[str, set[str]], code: str, zone_id: str) -> None:
    index.setdefault(str(code), set()).add(str(zone_id))


def finalize_code_index(index: dict[str, set[str]]) -> dict[str, list[str]]:
    return {code: sorted(zone_ids) for code, zone_ids in sorted(index.items())}


def code_summary(selected_zones: list[dict[str, Any]], field: str) -> dict[str, list[str]]:
    index: dict[str, set[str]] = {}
    for zone in selected_zones:
        zone_id = str(zone["zone_id"])
        for code in zone.get(field, []):
            add_code_index(index, str(code), zone_id)
    return finalize_code_index(index)


def build_comparative_issue_code_summary(selected_zones: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "zone_count": len(selected_zones),
        "zone_ids_in_dedup_order": [zone["zone_id"] for zone in selected_zones],
        "blocked_claim_codes": code_summary(selected_zones, "blocked_claims"),
        "risk_reason_codes": code_summary(selected_zones, "risk_reason_codes"),
        "confidence_reason_codes": code_summary(selected_zones, "confidence_reason_codes"),
        "eligibility_reason_codes": code_summary(selected_zones, "eligibility_reason_codes"),
        "report_stage_block_codes": list(REPORT_STAGE_BLOCKED_CLAIMS),
    }


def build_component_issue_code_summary(selected_zones: list[dict[str, Any]]) -> dict[str, Any]:
    components: dict[str, Any] = {}
    for component in COMPONENTS:
        status_index: dict[str, set[str]] = {}
        reason_index: dict[str, set[str]] = {}
        caveat_index: dict[str, set[str]] = {}
        for zone in selected_zones:
            zone_id = str(zone["zone_id"])
            status = zone.get("component_statuses", {}).get(component)
            if status is not None:
                add_code_index(status_index, str(status), zone_id)
            for code in zone.get("component_reason_codes", {}).get(component, []):
                add_code_index(reason_index, str(code), zone_id)
            for code in zone.get("component_caveat_codes", {}).get(component, []):
                add_code_index(caveat_index, str(code), zone_id)
        components[component] = {
            "statuses": finalize_code_index(status_index),
            "reason_codes": finalize_code_index(reason_index),
            "caveat_codes": finalize_code_index(caveat_index),
        }
    return {"components": components}


def build_structured_artifact(wrapper_run_id: str, generated_at: str, evidence: dict[str, Any]) -> dict[str, Any]:
    packets = ordered_packets(evidence)
    selected_zones = [build_selected_zone(packet) for packet in packets]
    packet_zone_ids = [str(packet["zone_id"]) for packet in packets]
    selected_zone_ids = [str(zone["zone_id"]) for zone in selected_zones]
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_kind": ARTIFACT_KIND,
        "status": "ready_for_internal_review",
        "language_policy": LANGUAGE_POLICY,
        "input_trace": {
            "input_schema_version": evidence.get("schema_version"),
            "input_artifact_kind": evidence.get("artifact_kind"),
            "input_packet_scope": evidence.get("packet_scope"),
            "input_wrapper_run_id": evidence.get("wrapper_run_id"),
            "input_packet_count": evidence.get("selected_zone_count"),
            "packet_order_preserved": selected_zone_ids == packet_zone_ids,
            "llm_reranking_performed": False,
            "new_zone_ids_created": False,
            "removed_packet_zones": [],
        },
        "status_flags": base_status_flags(success=True),
        "scope_ids": {
            "district_code": evidence.get("district_code"),
            "profile": evidence.get("profile"),
            "scope_display_metadata_source": "not_available_in_current_packets",
            "display_metadata_required_for_current_artifact": False,
        },
        "selected_internal_zones": selected_zones,
        "comparative_issue_code_summary": build_comparative_issue_code_summary(selected_zones),
        "component_issue_code_summary": build_component_issue_code_summary(selected_zones),
        "required_caveat_concepts": REQUIRED_CAVEAT_CONCEPTS,
        "offline_validation_task_ids": OFFLINE_VALIDATION_TASK_IDS,
        "propagated_input_guardrails": {key: evidence.get(key) for key in INPUT_GUARDRAIL_VALUES},
        "propagated_guardrails": {
            "global_guardrails": json.loads(canonical_json(evidence.get("global_guardrails", {}))),
        },
        "blocked_claims": {
            "global_claims": list(REPORT_STAGE_BLOCKED_CLAIMS),
            "packet_claims_by_zone": {
                str(packet["zone_id"]): list(packet.get("blocked_claims", [])) for packet in packets
            },
        },
        "validation_contract": base_validation_contract(),
    }


def key_matches_any(key: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(key, pattern) for pattern in patterns)


def is_forbidden_key_allowed(path: str, key: str, value: Any) -> bool:
    if path == "$.scope_ids.display_metadata_required_for_current_artifact":
        return True
    if path.startswith("$.propagated_guardrails.global_guardrails."):
        return True
    if path.startswith("$.comparative_issue_code_summary.") and any(
        path.startswith(f"$.comparative_issue_code_summary.{family}.")
        for family in (
            "blocked_claim_codes",
            "risk_reason_codes",
            "confidence_reason_codes",
            "eligibility_reason_codes",
        )
    ):
        return True
    if path.startswith("$.component_issue_code_summary.components.") and any(
        f".{family}." in path for family in ("statuses", "reason_codes", "caveat_codes")
    ):
        return True
    if path.startswith("$.blocked_claims.packet_claims_by_zone."):
        return True
    return (
        path == "$.status_flags.exact_public_score_created"
        and key == "exact_public_score_created"
        and value is False
    ) or (
        path == "$.propagated_input_guardrails.exact_public_scores_allowed"
        and key == "exact_public_scores_allowed"
        and value is False
    )


def is_allowed_free_text_path(path: str) -> bool:
    return any(path == allowed or path.startswith(f"{allowed}.") or path.startswith(f"{allowed}[") for allowed in ALLOWED_FREE_TEXT_PATHS)


def collect_forbidden_path_issues(value: Any, path: str = "$") -> tuple[list[str], list[str], list[str]]:
    forbidden_field_paths: list[str] = []
    free_text_paths: list[str] = []
    mojibake_paths: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            child_path = f"{path}.{key}"
            if key_matches_any(str(key), FORBIDDEN_RECURSIVE_FIELD_PATTERNS) and not is_forbidden_key_allowed(child_path, str(key), item):
                forbidden_field_paths.append(child_path)
            child_forbidden, child_free_text, child_mojibake = collect_forbidden_path_issues(item, child_path)
            forbidden_field_paths.extend(child_forbidden)
            free_text_paths.extend(child_free_text)
            mojibake_paths.extend(child_mojibake)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            child_forbidden, child_free_text, child_mojibake = collect_forbidden_path_issues(item, f"{path}[{index}]")
            forbidden_field_paths.extend(child_forbidden)
            free_text_paths.extend(child_free_text)
            mojibake_paths.extend(child_mojibake)
    elif isinstance(value, str):
        if any(marker in value for marker in MOJIBAKE_MARKERS):
            mojibake_paths.append(path)
        if not is_allowed_free_text_path(path) and not MACHINE_STRING_RE.fullmatch(value):
            free_text_paths.append(path)
    return forbidden_field_paths, free_text_paths, mojibake_paths


def expected_selected_zones(evidence: dict[str, Any]) -> list[dict[str, Any]]:
    return [build_selected_zone(packet) for packet in ordered_packets(evidence)]


def selected_zone_key(zone: dict[str, Any]) -> tuple[str, str]:
    return str(zone.get("zone_id")), str(zone.get("h3_index"))


def confidence_index(label: Any) -> int | None:
    if not isinstance(label, str):
        return None
    return CONFIDENCE_INDEX.get(label)


def validate_status_flags(status_flags: Any, issues: gates.IssueLog) -> bool:
    if not isinstance(status_flags, dict):
        issues.add("blocker", "status_flags_not_object", "status_flags must be an object.")
        return False
    ok = set(status_flags) == set(STATUS_FLAG_KEYS)
    if not ok:
        issues.add("blocker", "status_flags_keys_invalid", "status_flags must use the exact contract flag names.", sorted(set(status_flags) ^ set(STATUS_FLAG_KEYS)))
    for flag in SUCCESS_TRUE_FLAGS:
        if status_flags.get(flag) is not True:
            ok = False
            issues.add("blocker", f"status_flag_{flag}_not_true", f"{flag} must be true.")
    for flag in SUCCESS_FALSE_FLAGS:
        if status_flags.get(flag) is not False:
            ok = False
            issues.add("blocker", f"status_flag_{flag}_not_false", f"{flag} must be false.")
    return ok


def validate_validation_contract(contract: Any, issues: gates.IssueLog) -> bool:
    if not isinstance(contract, dict):
        issues.add("blocker", "validation_contract_not_object", "validation_contract must be an object.")
        return False
    ok = set(contract) == VALIDATION_CONTRACT_FIELDS
    if not ok:
        issues.add("blocker", "validation_contract_keys_invalid", "validation_contract keys must match the contract.", sorted(set(contract) ^ VALIDATION_CONTRACT_FIELDS))
    expected_values = {
        "validator_contract_version": VALIDATOR_CONTRACT_VERSION,
        "required_gate_ids": REQUIRED_GATE_IDS,
        "forbidden_top_level_fields": FORBIDDEN_TOP_LEVEL_FIELDS,
        "forbidden_recursive_field_patterns": FORBIDDEN_RECURSIVE_FIELD_PATTERNS,
        "allowed_free_text_paths": ALLOWED_FREE_TEXT_PATHS,
        "required_exact_false_flags": SUCCESS_FALSE_FLAGS,
        "required_exact_true_flags": SUCCESS_TRUE_FLAGS,
        "confidence_order": CONFIDENCE_ORDER,
        "errors": [],
    }
    for key, expected in expected_values.items():
        if contract.get(key) != expected:
            ok = False
            issues.add("blocker", f"validation_contract_{key}_invalid", f"validation_contract.{key} does not match the accepted contract.")
    return ok


def validate_structured_review_output(
    artifact: dict[str, Any],
    evidence: dict[str, Any],
    issues: gates.IssueLog,
) -> dict[str, Any]:
    required_shape_ok = set(artifact) == SUCCESS_TOP_LEVEL_FIELDS
    if not required_shape_ok:
        issues.add("blocker", "top_level_fields_invalid", "Structured review top-level fields must match the success contract.", sorted(set(artifact) ^ SUCCESS_TOP_LEVEL_FIELDS))

    for pattern in FORBIDDEN_TOP_LEVEL_FIELDS:
        for key in artifact:
            if fnmatch.fnmatchcase(str(key), pattern):
                issues.add("blocker", "forbidden_top_level_field_present", "Forbidden top-level field is present.", [str(key)])

    if artifact.get("schema_version") != SCHEMA_VERSION:
        issues.add("blocker", "schema_version_invalid", "schema_version is not accepted.")
    if artifact.get("artifact_kind") != ARTIFACT_KIND:
        issues.add("blocker", "artifact_kind_invalid", "artifact_kind is not accepted.")
    if artifact.get("status") != "ready_for_internal_review":
        issues.add("blocker", "status_invalid", "Successful structured review status must be ready_for_internal_review.")
    if artifact.get("language_policy") != LANGUAGE_POLICY:
        issues.add("blocker", "language_policy_invalid", "language_policy must block report prose.")

    status_flags_ok = validate_status_flags(artifact.get("status_flags"), issues)

    expected_trace = {
        "input_schema_version": evidence.get("schema_version"),
        "input_artifact_kind": evidence.get("artifact_kind"),
        "input_packet_scope": evidence.get("packet_scope"),
        "input_wrapper_run_id": evidence.get("wrapper_run_id"),
        "input_packet_count": evidence.get("selected_zone_count"),
        "packet_order_preserved": True,
        "llm_reranking_performed": False,
        "new_zone_ids_created": False,
        "removed_packet_zones": [],
    }
    if artifact.get("input_trace") != expected_trace:
        issues.add("blocker", "input_trace_not_preserved", "input_trace must match the accepted packet boundary and no-reranking audit.")

    expected_scope = {
        "district_code": evidence.get("district_code"),
        "profile": evidence.get("profile"),
        "scope_display_metadata_source": "not_available_in_current_packets",
        "display_metadata_required_for_current_artifact": False,
    }
    if artifact.get("scope_ids") != expected_scope:
        issues.add("blocker", "scope_ids_invalid", "scope_ids must be copied ID-only metadata without display labels.")

    propagated_input_guardrails = artifact.get("propagated_input_guardrails")
    if propagated_input_guardrails != INPUT_GUARDRAIL_VALUES:
        issues.add("blocker", "propagated_input_guardrails_invalid", "Top-level input guardrails must be copied exactly.")
    for key, expected in INPUT_GUARDRAIL_VALUES.items():
        if evidence.get(key) != expected:
            issues.add("blocker", f"source_guardrail_{key}_invalid", f"Source guardrail {key} does not match the accepted boundary.")

    global_guardrails = artifact.get("propagated_guardrails", {}).get("global_guardrails") if isinstance(artifact.get("propagated_guardrails"), dict) else None
    global_guardrails_deep_copied = deep_equal(global_guardrails, evidence.get("global_guardrails"))
    if not global_guardrails_deep_copied:
        issues.add("blocker", "global_guardrails_not_deep_copied", "global_guardrails must be an immutable deep copy of input global_guardrails.")

    selected_zones = artifact.get("selected_internal_zones")
    expected_zones = expected_selected_zones(evidence)
    selected_zones_ok = isinstance(selected_zones, list) and len(selected_zones) == SELECTED_ZONE_COUNT
    if not selected_zones_ok:
        issues.add("blocker", "selected_internal_zones_length_invalid", "selected_internal_zones must contain exactly 5 zones.")
        selected_zones = []

    packet_order_preserved = False
    confidence_upgraded = False
    invalid_confidence = False
    if isinstance(selected_zones, list):
        output_keys = [selected_zone_key(zone) for zone in selected_zones if isinstance(zone, dict)]
        expected_keys = [selected_zone_key(zone) for zone in expected_zones]
        packet_order_preserved = output_keys == expected_keys
        if not packet_order_preserved:
            issues.add("blocker", "packet_order_not_preserved", "Selected zones must preserve dedup_rank_internal order with no reranking.")

        for index, expected_zone in enumerate(expected_zones):
            if index >= len(selected_zones) or not isinstance(selected_zones[index], dict):
                continue
            actual_zone = selected_zones[index]
            extra_or_missing = set(actual_zone) ^ SELECTED_ZONE_FIELDS
            if extra_or_missing:
                issues.add("blocker", "selected_zone_fields_invalid", "Selected zone fields must match the contract.", sorted(extra_or_missing))
            for field in SELECTED_ZONE_FIELDS:
                if actual_zone.get(field) != expected_zone.get(field):
                    issues.add("blocker", f"selected_zone_{field}_not_preserved", f"Selected zone {field} must be copied from the input packet.", [str(expected_zone.get("zone_id"))])
            actual_confidence = confidence_index(actual_zone.get("confidence_ceiling"))
            expected_confidence = confidence_index(expected_zone.get("confidence_ceiling"))
            if actual_confidence is None or expected_confidence is None:
                invalid_confidence = True
            elif actual_confidence > expected_confidence:
                confidence_upgraded = True

    if invalid_confidence:
        issues.add("blocker", "confidence_ceiling_invalid", "confidence_ceiling must use the accepted confidence order.")
    if confidence_upgraded:
        issues.add("blocker", "confidence_upgraded", "Structured review must not upgrade packet confidence ceilings.")

    expected_comparative = build_comparative_issue_code_summary(expected_zones)
    comparative = artifact.get("comparative_issue_code_summary")
    if not isinstance(comparative, dict):
        issues.add("blocker", "comparative_issue_code_summary_not_object", "comparative_issue_code_summary must be an object.")
    else:
        if set(comparative) != COMPARATIVE_SUMMARY_FIELDS:
            issues.add("blocker", "comparative_issue_code_summary_keys_invalid", "comparative_issue_code_summary has invalid keys.", sorted(set(comparative) ^ COMPARATIVE_SUMMARY_FIELDS))
        if comparative != expected_comparative:
            issues.add("blocker", "comparative_issue_code_summary_not_code_only_derivation", "comparative_issue_code_summary must be the code-only derivation from selected zones.")
        if not comparative.get("blocked_claim_codes") or not comparative.get("risk_reason_codes"):
            issues.add("blocker", "comparative_issue_code_summary_empty_required_maps", "Current packets require non-empty blocked and risk code maps.")

    expected_component_summary = build_component_issue_code_summary(expected_zones)
    component_summary = artifact.get("component_issue_code_summary")
    if not isinstance(component_summary, dict) or not isinstance(component_summary.get("components"), dict):
        issues.add("blocker", "component_issue_code_summary_invalid", "component_issue_code_summary.components must be an object.")
    else:
        components = component_summary["components"]
        if set(components) != set(COMPONENTS):
            issues.add("blocker", "component_issue_code_summary_components_invalid", "Component summary must use the accepted component keys.", sorted(set(components) ^ set(COMPONENTS)))
        for component, summary in components.items():
            if not isinstance(summary, dict) or set(summary) != COMPONENT_SUMMARY_FIELDS:
                issues.add("blocker", "component_issue_code_summary_component_keys_invalid", "Component summary keys are invalid.", [str(component)])
        if component_summary != expected_component_summary:
            issues.add("blocker", "component_issue_code_summary_not_code_only_derivation", "component_issue_code_summary must preserve status/reason/caveat code families by component.")

    if artifact.get("required_caveat_concepts") != REQUIRED_CAVEAT_CONCEPTS:
        issues.add("blocker", "required_caveat_concepts_invalid", "Required caveat concept IDs must match the contract.")
    if artifact.get("offline_validation_task_ids") != OFFLINE_VALIDATION_TASK_IDS:
        issues.add("blocker", "offline_validation_task_ids_invalid", "Offline validation task IDs must match the contract.")

    blocked_claims = artifact.get("blocked_claims")
    expected_packet_claims = {str(packet["zone_id"]): list(packet.get("blocked_claims", [])) for packet in ordered_packets(evidence)}
    blocked_claims_ok = False
    if isinstance(blocked_claims, dict):
        global_claims = blocked_claims.get("global_claims")
        packet_claims = blocked_claims.get("packet_claims_by_zone")
        blocked_claims_ok = (
            isinstance(global_claims, list)
            and set(REPORT_STAGE_BLOCKED_CLAIMS) <= set(global_claims)
            and isinstance(packet_claims, dict)
            and packet_claims == expected_packet_claims
        )
        if not blocked_claims_ok:
            issues.add("blocker", "blocked_claims_not_preserved", "blocked_claims must contain report-stage blocks and exact packet claims by zone.")
    else:
        issues.add("blocker", "blocked_claims_not_object", "blocked_claims must be an object.")

    if isinstance(comparative, dict) and isinstance(blocked_claims, dict):
        if comparative.get("report_stage_block_codes") != blocked_claims.get("global_claims"):
            issues.add("blocker", "report_stage_block_codes_not_global_claims_copy", "report_stage_block_codes must equal blocked_claims.global_claims.")

    validation_contract_ok = validate_validation_contract(artifact.get("validation_contract"), issues)

    forbidden_field_paths, free_text_paths, mojibake_paths = collect_forbidden_path_issues(artifact)
    if forbidden_field_paths:
        issues.add("blocker", "forbidden_field_present", "Forbidden field names are present in structured review output.", forbidden_field_paths[:10])
    if free_text_paths:
        issues.add("blocker", "free_text_outside_allowed_path", "Free text is allowed only under propagated_guardrails.global_guardrails.", free_text_paths[:10])
    if mojibake_paths:
        issues.add("blocker", "mojibake_marker_present", "Mojibake markers are not allowed in structured review output.", mojibake_paths[:10])

    path_hits = gates.absolute_path_hits(artifact, "structured_review")
    add_redacted_path_issue(issues, "absolute_path_leak_in_structured_review", "Structured review output contains real local paths.", len(path_hits))

    input_confidences = [confidence_index(packet.get("confidence_ceiling")) for packet in ordered_packets(evidence)]
    output_confidences = [
        confidence_index(zone.get("confidence_ceiling"))
        for zone in selected_zones
        if isinstance(selected_zones, list) and isinstance(zone, dict)
    ]
    packet_min_confidence = None
    output_min_confidence = None
    if input_confidences and all(value is not None for value in input_confidences):
        packet_min_confidence = CONFIDENCE_ORDER[min(value for value in input_confidences if value is not None)]
    if output_confidences and all(value is not None for value in output_confidences):
        output_min_confidence = CONFIDENCE_ORDER[min(value for value in output_confidences if value is not None)]
    if packet_min_confidence is not None and output_min_confidence is not None:
        if CONFIDENCE_INDEX[output_min_confidence] > CONFIDENCE_INDEX[packet_min_confidence]:
            confidence_upgraded = True
            issues.add("blocker", "overall_confidence_ceiling_upgraded", "Overall confidence ceiling must not exceed the lowest packet confidence ceiling.")

    return {
        "required_top_level_shape": required_shape_ok,
        "status_flags_exact": status_flags_ok,
        "scope_ids_id_only": artifact.get("scope_ids") == expected_scope,
        "selected_internal_zones_count_5": selected_zones_ok,
        "packet_order_preserved": packet_order_preserved,
        "llm_reranking_performed": artifact.get("input_trace", {}).get("llm_reranking_performed") is True,
        "new_zone_ids_created": artifact.get("input_trace", {}).get("new_zone_ids_created") is True,
        "removed_packet_zones_empty": artifact.get("input_trace", {}).get("removed_packet_zones") == [],
        "propagated_input_guardrails_exact": propagated_input_guardrails == INPUT_GUARDRAIL_VALUES,
        "global_guardrails_deep_copied": global_guardrails_deep_copied,
        "blocked_claims_preserved": blocked_claims_ok,
        "comparative_summary_code_only": comparative == expected_comparative,
        "component_summary_code_only": component_summary == expected_component_summary,
        "validation_contract_exact": validation_contract_ok,
        "forbidden_fields_absent": not forbidden_field_paths,
        "free_text_paths_valid": not free_text_paths,
        "mojibake_absent": not mojibake_paths,
        "path_hygiene_structured_review": not path_hits,
        "overall_confidence_ceiling": output_min_confidence,
        "packet_min_confidence_ceiling": packet_min_confidence,
        "confidence_upgraded": confidence_upgraded,
    }


def validate_structured_review_contract(
    artifact: dict[str, Any],
    evidence: dict[str, Any],
    input_gates: dict[str, Any] | None = None,
) -> dict[str, Any]:
    issues = gates.IssueLog()
    output_gates = validate_structured_review_output(artifact, evidence, issues)
    issue_counts = issues.counts()
    return {
        "schema_version": SCHEMA_VERSION,
        "ok": issue_counts["blockers"] == 0,
        "issue_counts": issue_counts,
        "issues": issues.issues,
        "gates": {
            **(input_gates or {}),
            **output_gates,
        },
    }


def build_manifest(args: argparse.Namespace, wrapper_run_id: str, generated_at: str, record_counts: dict[str, Any]) -> dict[str, Any]:
    input_artifacts = {
        "evidence_packets": gates.sanitize_artifact_ref(args.evidence_packets_json),
    }
    if args.evidence_packets_manifest_json:
        input_artifacts["evidence_packets_manifest"] = gates.sanitize_artifact_ref(args.evidence_packets_manifest_json)
    if args.evidence_packets_validation_json:
        input_artifacts["evidence_packets_validation"] = gates.sanitize_artifact_ref(args.evidence_packets_validation_json)
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_kind": ARTIFACT_KIND,
        "wrapper_run_id": wrapper_run_id,
        "generated_at": generated_at,
        "output_artifacts": {
            "structured_review": OUTPUT_FILENAME,
            "manifest": "manifest.json",
            "validation": "validation.json",
        },
        "input_artifacts": input_artifacts,
        "record_counts": record_counts,
        "status": base_status_flags(success=True),
        "blocked_later_stages": [
            "llm_report",
            "prose_report",
            "public_renderer",
            "public_top5_recommendations",
            "exact_public_scores",
            "recommendation_levels",
            "production_claims",
            "source_use_safe_claims",
            "user_facing_claims",
        ],
        "validation_contract": {
            "validator_contract_version": VALIDATOR_CONTRACT_VERSION,
            "allowed_free_text_paths": ALLOWED_FREE_TEXT_PATHS,
            "confidence_order": CONFIDENCE_ORDER,
        },
    }


def build_structured_review(args: argparse.Namespace) -> dict[str, Any]:
    generated_at = utc_now_iso()
    wrapper_run_id = args.wrapper_run_id or f"yunusobod-structured-review-{generated_at.replace(':', '').replace('+', 'Z')}"
    output_dir = gates.output_dir_is_safe(Path(args.output_dir))

    input_issues = gates.IssueLog()
    evidence = safe_read_json(Path(args.evidence_packets_json), "evidence_packets", input_issues)
    manifest = (
        safe_read_json(Path(args.evidence_packets_manifest_json), "evidence_packets_manifest", input_issues)
        if args.evidence_packets_manifest_json
        else None
    )
    upstream_validation = (
        safe_read_json(Path(args.evidence_packets_validation_json), "evidence_packets_validation", input_issues)
        if args.evidence_packets_validation_json
        else None
    )
    input_gates = validate_input_boundary(evidence, manifest, upstream_validation, input_issues)
    if input_issues.counts()["blockers"]:
        failure_artifact = build_failure_artifact(evidence, input_issues)
        validation = {
            "schema_version": SCHEMA_VERSION,
            "ok": False,
            "issue_counts": input_issues.counts(),
            "issues": input_issues.issues,
            "gates": input_gates,
        }
        gates.write_json(output_dir / OUTPUT_FILENAME, failure_artifact)
        gates.write_json(output_dir / "validation.json", validation)
        raise StructuredReviewError("Structured review input validation failed; see validation.json.")

    assert evidence is not None
    artifact = build_structured_artifact(wrapper_run_id, generated_at, evidence)
    record_counts = {
        "input_packet_rows": int(len(evidence.get("packets", []))),
        "output_selected_internal_zone_rows": int(len(artifact["selected_internal_zones"])),
    }
    manifest_out = build_manifest(args, wrapper_run_id, generated_at, record_counts)
    validation = validate_structured_review_contract(artifact, evidence, input_gates)
    output_path_hits = gates.absolute_path_hits(manifest_out, "manifest")
    if output_path_hits:
        validation["issues"].append(
            {
                "severity": "blocker",
                "code": "absolute_path_leak_in_manifest",
                "message": "Structured review manifest contains real local paths.",
                "examples": [f"redacted_path_hit_count={len(output_path_hits)}"],
            }
        )
        validation["issue_counts"] = {
            "blockers": sum(1 for issue in validation["issues"] if issue["severity"] == "blocker"),
            "warnings": sum(1 for issue in validation["issues"] if issue["severity"] == "warning"),
            "info": sum(1 for issue in validation["issues"] if issue["severity"] == "info"),
        }
        validation["ok"] = False
        validation["gates"]["path_hygiene_manifest"] = False
    else:
        validation["gates"]["path_hygiene_manifest"] = True

    validation["issues"].append(
        {
            "severity": "warning",
            "code": "structured_review_internal_only",
            "message": "Structured review is an internal/offline dry-run artifact only.",
            "examples": [],
        }
    )
    validation["issues"].append(
        {
            "severity": "warning",
            "code": "report_generation_not_created",
            "message": "No LLM, prose, public, or user-facing report was created.",
            "examples": [],
        }
    )
    validation["issue_counts"] = {
        "blockers": sum(1 for issue in validation["issues"] if issue["severity"] == "blocker"),
        "warnings": sum(1 for issue in validation["issues"] if issue["severity"] == "warning"),
        "info": sum(1 for issue in validation["issues"] if issue["severity"] == "info"),
    }
    validation["ok"] = validation["issue_counts"]["blockers"] == 0

    if not validation["ok"]:
        output_issues = gates.IssueLog()
        output_issues.issues = validation["issues"]
        failure_artifact = build_failure_artifact(evidence, output_issues)
        gates.write_json(output_dir / OUTPUT_FILENAME, failure_artifact)
        gates.write_json(output_dir / "validation.json", validation)
        raise StructuredReviewError("Structured review output validation failed; see validation.json.")

    gates.write_json(output_dir / OUTPUT_FILENAME, artifact)
    validation["artifact_readback"] = {
        "structured_review_status": gates.read_json(output_dir / OUTPUT_FILENAME, "structured review").get("status"),
        "selected_internal_zone_count": len(
            gates.read_json(output_dir / OUTPUT_FILENAME, "structured review").get("selected_internal_zones", [])
        ),
    }
    gates.write_json(output_dir / "manifest.json", manifest_out)
    gates.write_json(output_dir / "validation.json", validation)
    return {
        "ok": True,
        "output_artifacts": manifest_out["output_artifacts"],
        "record_counts": record_counts,
        "issue_counts": validation["issue_counts"],
        "warnings": [issue for issue in validation["issues"] if issue["severity"] == "warning"],
    }


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        result = build_structured_review(args)
    except StructuredReviewError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.print_json:
        print(json.dumps(gates.json_ready(result), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
