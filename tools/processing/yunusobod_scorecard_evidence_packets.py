from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

if __package__ in {None, ""}:  # pragma: no cover - direct script execution path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.processing import yunusobod_scorecard_gates as gates


SCHEMA_VERSION = "yunusobod_scorecard_evidence_packets.v0.1"
ARTIFACT_KIND = "evidence_packet_internal_dry_run"
PACKET_SCOPE = "offline_pilot_internal_only"
OUTPUT_FILENAME = "yunusobod_scorecard_evidence_packets.json"
EXPECTED_RANKING_ARTIFACT_KIND = "ranking_dedup_internal_dry_run"
EXPECTED_FORMULA_ARTIFACT_KIND = "scorecard_formula_internal_dry_run"
PROFILE = "quick_service_eatery_phase0"
SELECTED_ZONE_COUNT = 5

FALSE_PUBLIC_FLAGS = {
    "report_created",
    "report_text_created",
    "llm_report_created",
    "user_facing_claims_created",
    "public_top5_selection_created",
    "exact_public_score_created",
    "recommendation_levels_created",
    "top5_selection_created",
}

IDENTITY_FLAGS = {
    "report_created": False,
    "report_text_created": False,
    "llm_report_created": False,
    "user_facing_claims_created": False,
    "public_top5_selection_created": False,
    "top5_selection_created": False,
    "exact_public_score_created": False,
    "recommendation_levels_created": False,
    "evidence_packet_created": True,
}

REQUIRED_RANKING_COLUMNS = {
    "zone_id",
    "h3_index",
    "anchor_lon",
    "anchor_lat",
    "formula_status",
    "confidence_ceiling",
    "pre_dedup_rank_internal",
    "dedup_rank_internal",
    "selected_internal_top_zone",
    "dedup_selection_status",
    "nearest_accepted_zone_id",
    "nearest_accepted_distance_m",
    "deduped_by_zone_id",
    "deduped_by_pre_dedup_rank",
    "min_distance_to_any_higher_scored_candidate_m",
    "suppression_reason_codes_json",
    "rank_tie_breaker_trace_json",
}

REQUIRED_FORMULA_COLUMNS = {
    "zone_id",
    "h3_index",
    "district_code",
    "anchor_lon",
    "anchor_lat",
    "candidate_clipped_area_ratio",
    "boundary_edge_flag",
    "boundary_disagreement_flag",
    "social_context_coverage_ratio",
    "confidence_ceiling",
    "candidate_score_eligibility",
    "top5_eligibility",
    "component_status_json",
    "eligibility_reason_codes_json",
    "confidence_reason_codes_json",
    "risk_reason_codes_json",
    "blocked_claims_json",
    "formula_status",
    "formula_component_reason_codes_json",
    "formula_risk_reason_codes_json",
    "internal_formula_score_after_risk_0_100",
    "max_possible_score_current_components_0_100",
    "row_risk_penalty_points",
    "demand_activity_component_score_0_100",
    "competition_balance_component_score_0_100",
    "access_convenience_component_score_0_100",
    "commercial_environment_component_score_0_100",
    "customer_pain_opportunity_component_score_0_100",
    "demand_activity_weighted_contribution",
    "competition_balance_weighted_contribution",
    "access_convenience_weighted_contribution",
    "commercial_environment_weighted_contribution",
    "customer_pain_opportunity_weighted_contribution",
    "yandex_capped_business_count_500m",
    "osm_poi_count_500m",
    "osm_food_poi_count_500m",
    "local_yandex_capped_demand_proxy_present",
    "local_osm_poi_anchor_context_present",
    "local_demand_activity_proxy_present",
}

COMPONENTS = [
    "demand_activity",
    "competition_balance",
    "access_convenience",
    "commercial_environment",
    "customer_pain_opportunity",
]

COMPONENT_CAVEATS = {
    "demand_activity": [
        "limited_proxy_evidence_only",
        "capped_yandex_counts_are_not_exhaustive_measured_demand",
        "osm_poi_context_is_proxy_only",
    ],
    "competition_balance": [
        "competition_proxy_not_exhaustive",
        "direct_saturation_chain_pressure_and_quality_claims_blocked",
        "osm_and_yandex_food_counts_not_merged",
    ],
    "access_convenience": [
        "osm_access_fields_are_proxy_only",
        "walkability_parking_travel_time_claims_blocked",
        "field_verification_required",
    ],
    "commercial_environment": [
        "building_and_poi_context_are_proxy_only",
        "ground_floor_retail_rent_frontage_and_vacancy_claims_blocked",
        "field_verification_required",
    ],
    "customer_pain_opportunity": [
        "customer_pain_disabled",
        "review_pain_not_available_for_positive_evidence_claims",
        "review_freshness_and_sentiment_disabled",
    ],
}

GLOBAL_GUARDRAILS = {
    "source_use_unresolved": True,
    "capped_yandex_caveat": "Yandex-like counts are capped/prototype proxy signals, not exhaustive measured demand or competition.",
    "osm_proxy_caveat": "OSM/access fields are proxy-only context and absence must not be interpreted as real-world absence.",
    "disabled_signals": [
        "direct_saturation",
        "chain_pressure",
        "competitor_quality",
        "attendance_activity",
        "review_pain",
        "review_freshness",
        "sentiment",
        "ground_floor_retail",
        "rent",
        "frontage",
        "verified_vacancy",
    ],
    "no_revenue_or_success_prediction": True,
    "field_verification_required": True,
    "offline_validation_required_before_any_rendered_report": True,
}


class EvidencePacketError(RuntimeError):
    pass


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build Yunusobod internal/offline evidence packets without report or public claims."
    )
    parser.add_argument("--scorecard-ranking-dedup-geoparquet", required=True)
    parser.add_argument("--scorecard-ranking-dedup-manifest-json", required=True)
    parser.add_argument("--scorecard-ranking-dedup-validation-json", required=True)
    parser.add_argument("--scorecard-formulas-geoparquet", required=True)
    parser.add_argument("--scorecard-formulas-manifest-json", required=True)
    parser.add_argument("--scorecard-formulas-validation-json", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--wrapper-run-id", default=None)
    parser.add_argument("--print-json", action="store_true")
    return parser.parse_args(argv)


def require_dependencies() -> Any:
    try:
        import geopandas as gpd
    except ImportError as exc:  # pragma: no cover - dependency gate for local runtime
        raise EvidencePacketError("geopandas and pandas are required for evidence packet inputs.") from exc
    return gpd


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_bool(value: Any) -> bool:
    return gates.parse_bool(value)


def numeric_or_none(value: Any) -> float | None:
    return gates.numeric_or_none(value)


def json_dumps(value: Any) -> str:
    return gates.json_dumps(value)


def read_geoparquet(path: Path, label: str) -> Any:
    gpd = require_dependencies()
    if not path.exists():
        raise EvidencePacketError(f"{label} GeoParquet is missing: {path}")
    try:
        return gpd.read_parquet(path)
    except Exception as exc:
        raise EvidencePacketError(f"Unable to read {label} as GeoParquet: {exc}") from exc


def parse_json_cell(value: Any, default: Any) -> Any:
    if value is None or value is pd.NA:
        return default
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, float) and pd.isna(value):
        return default
    if not isinstance(value, str) or not value.strip():
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


def issue_codes(issues: list[dict[str, Any]], severity: str | None = None) -> list[str]:
    return [issue["code"] for issue in issues if severity is None or issue["severity"] == severity]


def add_path_hygiene_issue(issues: gates.IssueLog, code: str, message: str, hit_count: int) -> None:
    if hit_count:
        issues.add("blocker", code, message, [f"redacted_path_hit_count={hit_count}"])


def validate_validation_json(validation: dict[str, Any], code_prefix: str, label: str, issues: gates.IssueLog) -> bool:
    issue_counts = validation.get("issue_counts", {})
    ok = bool(validation.get("ok")) and int(issue_counts.get("blockers", 0) or 0) == 0
    if not ok:
        issues.add("blocker", f"{code_prefix}_validation_not_ok", f"{label} validation must be ok=true with 0 blockers.")
    return ok


def validate_manifest_kind(
    manifest: dict[str, Any], expected_kind: str, code_prefix: str, label: str, issues: gates.IssueLog
) -> bool:
    ok = manifest.get("artifact_kind") == expected_kind
    if not ok:
        issues.add("blocker", f"unexpected_{code_prefix}_artifact_kind", f"{label} manifest artifact_kind is not accepted.")
    return ok


def validate_unique_ids(layer: pd.DataFrame, label: str, issues: gates.IssueLog) -> None:
    for column in ("zone_id", "h3_index"):
        if column not in layer.columns:
            issues.add("blocker", f"{label}_{column}_missing", f"{label} is missing {column}.")
        elif layer[column].isna().any() or layer[column].astype(str).eq("").any() or layer[column].duplicated().any():
            issues.add("blocker", f"{label}_{column}_not_unique_non_null", f"{label} {column} must be unique and non-null.")


def selected_rows(ranking_layer: pd.DataFrame) -> pd.DataFrame:
    return ranking_layer[ranking_layer["selected_internal_top_zone"].map(parse_bool)].copy()


def validate_false_flags(layer: pd.DataFrame, manifest: dict[str, Any], label: str, issues: gates.IssueLog) -> None:
    for flag in FALSE_PUBLIC_FLAGS:
        if flag in layer.columns and layer[flag].map(parse_bool).any():
            issues.add("blocker", f"{label}_{flag}_true", f"{flag} must remain false in {label}.")
        if manifest.get("status", {}).get(flag) is True:
            issues.add("blocker", f"{label}_manifest_{flag}_true", f"{flag} must remain false in {label} manifest.")


def validate_inputs(
    ranking_layer: pd.DataFrame,
    ranking_manifest: dict[str, Any],
    ranking_validation: dict[str, Any],
    formula_layer: pd.DataFrame,
    formula_manifest: dict[str, Any],
    formula_validation: dict[str, Any],
    issues: gates.IssueLog,
) -> dict[str, Any]:
    missing_ranking = sorted(REQUIRED_RANKING_COLUMNS - set(ranking_layer.columns))
    missing_formula = sorted(REQUIRED_FORMULA_COLUMNS - set(formula_layer.columns))
    if missing_ranking:
        issues.add("blocker", "missing_ranking_columns", "Ranking/dedup input is missing required evidence packet columns.", missing_ranking)
    if missing_formula:
        issues.add("blocker", "missing_formula_columns", "Formula input is missing required evidence packet columns.", missing_formula)

    ranking_validation_ok = validate_validation_json(ranking_validation, "ranking", "Ranking/dedup", issues)
    formula_validation_ok = validate_validation_json(formula_validation, "formula", "Formula", issues)
    ranking_kind_ok = validate_manifest_kind(ranking_manifest, EXPECTED_RANKING_ARTIFACT_KIND, "ranking", "Ranking/dedup", issues)
    formula_kind_ok = validate_manifest_kind(formula_manifest, EXPECTED_FORMULA_ARTIFACT_KIND, "formula", "Formula", issues)

    validate_unique_ids(ranking_layer, "ranking", issues)
    validate_unique_ids(formula_layer, "formula", issues)
    validate_false_flags(ranking_layer, ranking_manifest, "ranking", issues)
    validate_false_flags(formula_layer, formula_manifest, "formula", issues)

    selected_count = 0
    selected_pairs_match = False
    diagnostic_selected = 0
    blocked_selected = 0
    selected_missing_formula_fields: list[str] = []
    customer_pain_disabled = False
    selected_have_guardrails = False

    if not missing_ranking and not missing_formula and {"zone_id", "h3_index"} <= set(formula_layer.columns):
        selected = selected_rows(ranking_layer)
        selected_count = int(len(selected))
        if selected_count != SELECTED_ZONE_COUNT:
            issues.add("blocker", "selected_count_not_5", "Ranking output must have exactly 5 selected internal zones.")

        formula_pairs = set(zip(formula_layer["zone_id"].astype(str), formula_layer["h3_index"].astype(str), strict=False))
        selected_pairs = set(zip(selected["zone_id"].astype(str), selected["h3_index"].astype(str), strict=False))
        missing_pairs = sorted(selected_pairs - formula_pairs)
        selected_pairs_match = not missing_pairs
        if missing_pairs:
            issues.add("blocker", "selected_ranking_formula_mismatch", "Selected ranking rows must exist in formula rows by zone_id/h3_index.")

        diagnostic_selected = int(selected["formula_status"].astype(str).eq("diagnostic_score_only_not_top5_eligible").sum())
        blocked_selected = int(selected["formula_status"].astype(str).eq("blocked_no_formula").sum())
        if diagnostic_selected:
            issues.add("blocker", "diagnostic_row_selected", "Diagnostic-only rows must not be selected for evidence packets.")
        if blocked_selected:
            issues.add("blocker", "blocked_formula_row_selected", "Blocked formula rows must not be selected for evidence packets.")

        if selected_pairs_match:
            selected_formula = formula_layer.set_index(["zone_id", "h3_index"]).loc[list(selected_pairs)].reset_index()
            for _, row in selected_formula.iterrows():
                zone_id = str(row["zone_id"])
                for component in COMPONENTS:
                    score_col = f"{component}_component_score_0_100"
                    contribution_col = f"{component}_weighted_contribution"
                    if score_col != "customer_pain_opportunity_component_score_0_100" and pd.isna(row.get(score_col)):
                        selected_missing_formula_fields.append(f"{zone_id}:{score_col}")
                    if pd.isna(row.get(contribution_col)):
                        selected_missing_formula_fields.append(f"{zone_id}:{contribution_col}")
            if selected_missing_formula_fields:
                issues.add(
                    "blocker",
                    "selected_zone_missing_formula_component_fields",
                    "Selected zones must include required formula component fields.",
                    selected_missing_formula_fields[:10],
                )

            customer_scores_null = selected_formula["customer_pain_opportunity_component_score_0_100"].isna().all()
            customer_contrib_zero = (
                pd.to_numeric(selected_formula["customer_pain_opportunity_weighted_contribution"], errors="coerce")
                .fillna(0)
                .eq(0)
                .all()
            )
            statuses = [parse_json_cell(value, {}) for value in selected_formula["component_status_json"].tolist()]
            customer_statuses_disabled = all(
                isinstance(status, dict)
                and status.get("customer_pain_opportunity", {}).get("status") == "disabled"
                for status in statuses
            )
            customer_pain_disabled = bool(customer_scores_null and customer_contrib_zero and customer_statuses_disabled)
            if not customer_pain_disabled:
                issues.add("blocker", "customer_pain_not_disabled", "Customer pain must remain disabled/null and non-claim evidence.")

            selected_have_guardrails = True
            for _, row in selected_formula.iterrows():
                zone_id = str(row["zone_id"])
                risk_codes = parse_json_cell(row.get("risk_reason_codes_json"), [])
                blocked_claims = parse_json_cell(row.get("blocked_claims_json"), [])
                confidence_codes = parse_json_cell(row.get("confidence_reason_codes_json"), [])
                if not risk_codes:
                    selected_have_guardrails = False
                    issues.add("blocker", "selected_zone_missing_risk_reason_codes", "Every packet must have non-empty risk reason codes.", [zone_id])
                if not blocked_claims:
                    selected_have_guardrails = False
                    issues.add("blocker", "selected_zone_missing_blocked_claims", "Every packet must have non-empty blocked claims.", [zone_id])
                required_caveats = {
                    "source_use_unresolved",
                    "exact_public_score_blocked",
                    "production_claims_blocked",
                }
                if not required_caveats <= set(map(str, blocked_claims)):
                    selected_have_guardrails = False
                    issues.add("blocker", "selected_zone_missing_required_blocked_claims", "Selected zones must preserve core blocked claims.", [zone_id])
                if not any("proxy" in str(code) or "capped" in str(code) for code in list(risk_codes) + list(confidence_codes)):
                    selected_have_guardrails = False
                    issues.add("blocker", "selected_zone_missing_proxy_caveat", "Selected zones must carry explicit source/proxy caveats.", [zone_id])

    path_hits = (
        gates.absolute_path_hits(ranking_manifest, "ranking_manifest")
        + gates.absolute_path_hits(ranking_validation, "ranking_validation")
        + gates.absolute_path_hits(formula_manifest, "formula_manifest")
        + gates.absolute_path_hits(formula_validation, "formula_validation")
        + gates.dataframe_path_hits(ranking_layer, "ranking_dedup")
        + gates.dataframe_path_hits(formula_layer, "scorecard_formulas")
    )
    add_path_hygiene_issue(
        issues,
        "absolute_path_leak_in_inputs",
        "Input manifests, validations, or rows contain real local paths.",
        len(path_hits),
    )

    return {
        "ranking_validation_ok": ranking_validation_ok,
        "ranking_artifact_kind_ok": ranking_kind_ok,
        "formula_validation_ok": formula_validation_ok,
        "formula_artifact_kind_ok": formula_kind_ok,
        "selected_zone_count": selected_count,
        "selected_count_equals_5": selected_count == SELECTED_ZONE_COUNT,
        "selected_pairs_match_formula_rows": selected_pairs_match,
        "diagnostic_selected_rows": diagnostic_selected,
        "blocked_selected_rows": blocked_selected,
        "selected_missing_formula_component_fields": len(selected_missing_formula_fields),
        "selected_have_required_guardrails": selected_have_guardrails,
        "customer_pain_disabled": customer_pain_disabled,
        "path_hygiene_inputs": not path_hits,
    }


def score_band(score: float | None) -> str:
    if score is None:
        return "unknown_internal_band"
    if score >= 75:
        return "strong_internal_proxy_band"
    if score >= 55:
        return "moderate_internal_proxy_band"
    return "limited_internal_proxy_band"


def component_status(component_status_json: Any, component: str) -> str | None:
    statuses = parse_json_cell(component_status_json, {})
    if isinstance(statuses, dict):
        value = statuses.get(component, {})
        if isinstance(value, dict):
            return value.get("status")
    return None


def component_reasons(reason_codes_json: Any, component: str) -> list[str]:
    reasons = parse_json_cell(reason_codes_json, {})
    if isinstance(reasons, dict):
        value = reasons.get(component, [])
        if isinstance(value, list):
            return [str(item) for item in value]
    return []


def list_codes(value: Any) -> list[str]:
    parsed = parse_json_cell(value, [])
    if isinstance(parsed, list):
        return [str(item) for item in parsed]
    return []


def packet_component_evidence(row: pd.Series) -> dict[str, Any]:
    evidence: dict[str, Any] = {}
    for component in COMPONENTS:
        evidence[component] = {
            "status": component_status(row.get("component_status_json"), component),
            "component_score_0_100": numeric_or_none(row.get(f"{component}_component_score_0_100")),
            "weighted_contribution": numeric_or_none(row.get(f"{component}_weighted_contribution")),
            "reason_codes": component_reasons(row.get("formula_component_reason_codes_json"), component),
            "caveats": COMPONENT_CAVEATS[component],
        }
    evidence["customer_pain_opportunity"]["component_score_0_100"] = None
    evidence["customer_pain_opportunity"]["positive_evidence_claim_created"] = False
    evidence["customer_pain_opportunity"]["disabled_reason"] = "review_pain_disabled_capped_reviews_parser_join_only"
    return evidence


def source_proxy_snapshot(row: pd.Series) -> dict[str, Any]:
    return {
        "yandex_capped_business_count_500m": numeric_or_none(row.get("yandex_capped_business_count_500m")),
        "osm_poi_count_500m": numeric_or_none(row.get("osm_poi_count_500m")),
        "osm_food_poi_count_500m": numeric_or_none(row.get("osm_food_poi_count_500m")),
        "local_yandex_capped_demand_proxy_present": parse_bool(row.get("local_yandex_capped_demand_proxy_present")),
        "local_osm_poi_anchor_context_present": parse_bool(row.get("local_osm_poi_anchor_context_present")),
        "local_demand_activity_proxy_present": parse_bool(row.get("local_demand_activity_proxy_present")),
        "social_context_coverage_ratio": numeric_or_none(row.get("social_context_coverage_ratio")),
        "candidate_clipped_area_ratio": numeric_or_none(row.get("candidate_clipped_area_ratio")),
        "boundary_edge_flag": parse_bool(row.get("boundary_edge_flag")),
        "boundary_disagreement_flag": parse_bool(row.get("boundary_disagreement_flag")),
    }


def build_packet(ranking_row: pd.Series, formula_row: pd.Series) -> dict[str, Any]:
    score = numeric_or_none(formula_row.get("internal_formula_score_after_risk_0_100"))
    risk_reason_codes = sorted(set(list_codes(formula_row.get("risk_reason_codes_json")) + list_codes(formula_row.get("formula_risk_reason_codes_json"))))
    return {
        "zone_id": str(ranking_row["zone_id"]),
        "h3_index": str(ranking_row["h3_index"]),
        "dedup_rank_internal": int(ranking_row["dedup_rank_internal"]),
        "pre_dedup_rank_internal": int(ranking_row["pre_dedup_rank_internal"]),
        "anchor_lon": numeric_or_none(ranking_row.get("anchor_lon")),
        "anchor_lat": numeric_or_none(ranking_row.get("anchor_lat")),
        "confidence_ceiling": formula_row.get("confidence_ceiling"),
        "score_band_internal": score_band(score),
        "internal_diagnostics": {
            "internal_formula_score_after_risk_0_100": score,
            "component_scores_0_100": {
                component: numeric_or_none(formula_row.get(f"{component}_component_score_0_100")) for component in COMPONENTS
            },
            "component_contributions": {
                component: numeric_or_none(formula_row.get(f"{component}_weighted_contribution")) for component in COMPONENTS
            },
            "max_possible_score_current_components_0_100": numeric_or_none(
                formula_row.get("max_possible_score_current_components_0_100")
            ),
            "row_risk_penalty_points": numeric_or_none(formula_row.get("row_risk_penalty_points")),
            "formula_status": formula_row.get("formula_status"),
            "ranking_status": ranking_row.get("dedup_selection_status"),
            "candidate_score_eligibility": formula_row.get("candidate_score_eligibility"),
            "top5_eligibility_internal": parse_bool(formula_row.get("top5_eligibility")),
            "nearest_accepted_distance_m": numeric_or_none(ranking_row.get("nearest_accepted_distance_m")),
            "dedup_audit": {
                "nearest_accepted_zone_id": ranking_row.get("nearest_accepted_zone_id"),
                "deduped_by_zone_id": ranking_row.get("deduped_by_zone_id"),
                "deduped_by_pre_dedup_rank": numeric_or_none(ranking_row.get("deduped_by_pre_dedup_rank")),
                "min_distance_to_any_higher_scored_candidate_m": numeric_or_none(
                    ranking_row.get("min_distance_to_any_higher_scored_candidate_m")
                ),
                "suppression_reason_codes": list_codes(ranking_row.get("suppression_reason_codes_json")),
                "rank_tie_breaker_trace": parse_json_cell(ranking_row.get("rank_tie_breaker_trace_json"), {}),
            },
        },
        "component_evidence": packet_component_evidence(formula_row),
        "source_proxy_snapshot": source_proxy_snapshot(formula_row),
        "confidence_reason_codes": list_codes(formula_row.get("confidence_reason_codes_json")),
        "risk_reason_codes": risk_reason_codes,
        "blocked_claims": list_codes(formula_row.get("blocked_claims_json")),
        "eligibility_reason_codes": list_codes(formula_row.get("eligibility_reason_codes_json")),
        "llm_instruction_guardrails": {
            "must_not_call_it_guaranteed": True,
            "must_not_call_it_best": True,
            "must_not_call_it_profitable": True,
            "must_mention_limited_proxy_evidence": True,
            "must_include_offline_validation_if_later_rendered": True,
        },
    }


def build_packets(ranking_layer: pd.DataFrame, formula_layer: pd.DataFrame) -> list[dict[str, Any]]:
    selected = selected_rows(ranking_layer).sort_values("dedup_rank_internal", kind="mergesort")
    formula_by_pair = formula_layer.set_index(["zone_id", "h3_index"])
    packets: list[dict[str, Any]] = []
    for _, ranking_row in selected.iterrows():
        pair = (ranking_row["zone_id"], ranking_row["h3_index"])
        formula_row = formula_by_pair.loc[pair]
        packets.append(build_packet(ranking_row, formula_row))
    return packets


def build_artifact(wrapper_run_id: str, generated_at: str, district_code: str | None, packets: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_kind": ARTIFACT_KIND,
        "packet_scope": PACKET_SCOPE,
        "generated_at": generated_at,
        "wrapper_run_id": wrapper_run_id,
        "district_code": district_code,
        "profile": PROFILE,
        "selected_zone_count": SELECTED_ZONE_COUNT,
        "public_claims_allowed": False,
        "exact_public_scores_allowed": False,
        "report_generation_allowed": False,
        "llm_must_not_rank": True,
        "llm_must_not_create_new_facts": True,
        "llm_must_preserve_caveats": True,
        **IDENTITY_FLAGS,
        "global_guardrails": GLOBAL_GUARDRAILS,
        "packets": packets,
    }


def build_manifest(args: argparse.Namespace, wrapper_run_id: str, generated_at: str, record_counts: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_kind": ARTIFACT_KIND,
        "packet_scope": PACKET_SCOPE,
        "wrapper_run_id": wrapper_run_id,
        "generated_at": generated_at,
        "output_artifacts": {
            "evidence_packets": OUTPUT_FILENAME,
            "manifest": "manifest.json",
            "validation": "validation.json",
        },
        "input_artifacts": {
            "scorecard_ranking_dedup": gates.sanitize_artifact_ref(args.scorecard_ranking_dedup_geoparquet),
            "scorecard_ranking_dedup_manifest": gates.sanitize_artifact_ref(args.scorecard_ranking_dedup_manifest_json),
            "scorecard_ranking_dedup_validation": gates.sanitize_artifact_ref(args.scorecard_ranking_dedup_validation_json),
            "scorecard_formulas": gates.sanitize_artifact_ref(args.scorecard_formulas_geoparquet),
            "scorecard_formulas_manifest": gates.sanitize_artifact_ref(args.scorecard_formulas_manifest_json),
            "scorecard_formulas_validation": gates.sanitize_artifact_ref(args.scorecard_formulas_validation_json),
        },
        "record_counts": record_counts,
        "status": {
            "evidence_packet_created": True,
            "report_created": False,
            "report_text_created": False,
            "llm_report_created": False,
            "user_facing_claims_created": False,
            "public_top5_selection_created": False,
            "top5_selection_created": False,
            "exact_public_score_created": False,
            "recommendation_levels_created": False,
        },
        "blocked_later_stages": [
            "public_top5_selection",
            "structured_report",
            "prose_report",
            "exact_public_scores",
            "recommendation_levels",
            "user_facing_claims",
        ],
        "guardrails": GLOBAL_GUARDRAILS,
    }


def exact_score_exposure_paths(value: Any, path: str = "$") -> list[str]:
    paths: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            child_path = f"{path}.{key}"
            if key == "internal_formula_score_after_risk_0_100" and ".internal_diagnostics." not in f"{child_path}.":
                paths.append(child_path)
            paths.extend(exact_score_exposure_paths(item, child_path))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            paths.extend(exact_score_exposure_paths(item, f"{path}[{index}]"))
    return paths


def validate_outputs(
    artifact: dict[str, Any],
    manifest: dict[str, Any],
    input_summary: dict[str, Any],
    issues: gates.IssueLog,
) -> dict[str, Any]:
    packets = artifact.get("packets", [])
    if len(packets) != SELECTED_ZONE_COUNT or artifact.get("selected_zone_count") != SELECTED_ZONE_COUNT:
        issues.add("blocker", "packets_length_not_selected_count_5", "Packets length and selected_zone_count must both equal 5.")

    for flag, expected in IDENTITY_FLAGS.items():
        if artifact.get(flag) is not expected:
            issues.add("blocker", f"artifact_{flag}_invalid", f"Artifact identity flag {flag} must be {expected}.")
        if manifest.get("status", {}).get(flag) is not expected:
            issues.add("blocker", f"manifest_{flag}_invalid", f"Manifest status {flag} must be {expected}.")

    if artifact.get("public_claims_allowed") is not False or artifact.get("exact_public_scores_allowed") is not False:
        issues.add("blocker", "public_claims_or_exact_scores_allowed", "Evidence packets must not allow public claims or exact public scores.")
    if artifact.get("report_generation_allowed") is not False:
        issues.add("blocker", "report_generation_allowed", "Evidence packets must not allow report generation at this stage.")

    exposed_paths = exact_score_exposure_paths(artifact)
    if exposed_paths:
        issues.add(
            "blocker",
            "exact_public_score_exposed_outside_internal_diagnostics",
            "Exact internal formula score may appear only under internal_diagnostics.",
            exposed_paths[:10],
        )

    for packet in packets:
        zone_id = str(packet.get("zone_id"))
        if not packet.get("blocked_claims"):
            issues.add("blocker", "packet_missing_blocked_claims", "Every packet must have non-empty blocked_claims.", [zone_id])
        if not packet.get("risk_reason_codes"):
            issues.add("blocker", "packet_missing_risk_reason_codes", "Every packet must have non-empty risk_reason_codes.", [zone_id])
        guardrails = packet.get("llm_instruction_guardrails", {})
        if guardrails.get("must_include_offline_validation_if_later_rendered") is not True:
            issues.add("blocker", "packet_missing_offline_validation_guardrail", "Every packet must require offline validation if later rendered.", [zone_id])
        snapshot = packet.get("source_proxy_snapshot", {})
        risk_text = " ".join(map(str, packet.get("risk_reason_codes", []) + packet.get("confidence_reason_codes", []))).lower()
        if not any(term in risk_text for term in ("proxy", "capped", "source_use")):
            issues.add("blocker", "packet_missing_source_proxy_caveat", "Every packet must carry explicit source/proxy caveats.", [zone_id])
        if "candidate_clipped_area_ratio" not in snapshot or "social_context_coverage_ratio" not in snapshot:
            issues.add("blocker", "packet_missing_source_proxy_snapshot_fields", "Every packet must include source/proxy snapshot fields.", [zone_id])
        customer_pain = packet.get("component_evidence", {}).get("customer_pain_opportunity", {})
        if customer_pain.get("status") != "disabled" or customer_pain.get("component_score_0_100") is not None:
            issues.add("blocker", "packet_customer_pain_positive_claim", "Customer pain must remain disabled/null in packet evidence.", [zone_id])

    issues.add("warning", "evidence_packet_internal_only", "Evidence packets are internal/offline dry-run artifacts only.")
    issues.add("warning", "report_generation_not_created", "No structured, prose, LLM, public, or user-facing report was created.")

    path_hits = gates.absolute_path_hits(artifact, "evidence_packets") + gates.absolute_path_hits(manifest, "manifest")
    add_path_hygiene_issue(issues, "absolute_path_leak_in_outputs", "Output artifact or manifest contains real local paths.", len(path_hits))

    issue_counts = issues.counts()
    validation = {
        "schema_version": SCHEMA_VERSION,
        "ok": issue_counts["blockers"] == 0,
        "issue_counts": issue_counts,
        "issues": issues.issues,
        "gates": {
            **input_summary,
            "packets_length_equals_selected_zone_count": len(packets) == artifact.get("selected_zone_count") == SELECTED_ZONE_COUNT,
            "report_user_facing_public_flags_false": all(artifact.get(flag, False) is False for flag in FALSE_PUBLIC_FLAGS),
            "evidence_packet_created_true": artifact.get("evidence_packet_created") is True,
            "exact_score_only_under_internal_diagnostics": not exposed_paths,
            "every_packet_has_blocked_claims": all(bool(packet.get("blocked_claims")) for packet in packets),
            "every_packet_has_risk_reason_codes": all(bool(packet.get("risk_reason_codes")) for packet in packets),
            "every_packet_has_offline_verification_guardrail": all(
                packet.get("llm_instruction_guardrails", {}).get("must_include_offline_validation_if_later_rendered") is True
                for packet in packets
            ),
            "customer_pain_disabled": all(
                packet.get("component_evidence", {}).get("customer_pain_opportunity", {}).get("status") == "disabled"
                and packet.get("component_evidence", {}).get("customer_pain_opportunity", {}).get("component_score_0_100") is None
                for packet in packets
            ),
            "path_hygiene_outputs": not path_hits,
        },
    }
    validation_hits = gates.absolute_path_hits(validation, "validation")
    if validation_hits:
        issues.add("blocker", "absolute_path_leak_in_validation", "Validation contains real local paths.", [f"redacted_path_hit_count={len(validation_hits)}"])
        validation["issue_counts"] = issues.counts()
        validation["issues"] = issues.issues
        validation["ok"] = False
        validation["gates"]["path_hygiene_outputs"] = False
    return validation


def build_evidence_packets(args: argparse.Namespace) -> dict[str, Any]:
    generated_at = utc_now_iso()
    wrapper_run_id = args.wrapper_run_id or f"yunusobod-scorecard-evidence-packets-{generated_at.replace(':', '').replace('+', 'Z')}"
    output_dir = gates.output_dir_is_safe(Path(args.output_dir))

    ranking_layer = read_geoparquet(Path(args.scorecard_ranking_dedup_geoparquet), "ranking/dedup")
    ranking_manifest = gates.read_json(Path(args.scorecard_ranking_dedup_manifest_json), "ranking/dedup manifest")
    ranking_validation = gates.read_json(Path(args.scorecard_ranking_dedup_validation_json), "ranking/dedup validation")
    formula_layer = read_geoparquet(Path(args.scorecard_formulas_geoparquet), "scorecard formulas")
    formula_manifest = gates.read_json(Path(args.scorecard_formulas_manifest_json), "scorecard formulas manifest")
    formula_validation = gates.read_json(Path(args.scorecard_formulas_validation_json), "scorecard formulas validation")

    issues = gates.IssueLog()
    input_summary = validate_inputs(
        ranking_layer,
        ranking_manifest,
        ranking_validation,
        formula_layer,
        formula_manifest,
        formula_validation,
        issues,
    )
    if issues.counts()["blockers"]:
        validation = {
            "schema_version": SCHEMA_VERSION,
            "ok": False,
            "issue_counts": issues.counts(),
            "issues": issues.issues,
            "gates": input_summary,
        }
        gates.write_json(output_dir / "validation.json", validation)
        raise EvidencePacketError("Evidence packet input validation failed before output; see validation.json.")

    packets = build_packets(ranking_layer, formula_layer)
    selected_formula = formula_layer.set_index(["zone_id", "h3_index"]).loc[
        [(packet["zone_id"], packet["h3_index"]) for packet in packets]
    ]
    district_values = selected_formula["district_code"].dropna().astype(str).unique().tolist() if "district_code" in selected_formula else []
    district_code = district_values[0] if district_values else None
    artifact = build_artifact(wrapper_run_id, generated_at, district_code, packets)
    record_counts = {
        "input_ranking_rows": int(len(ranking_layer)),
        "input_formula_rows": int(len(formula_layer)),
        "selected_internal_top_zone_rows": int(len(packets)),
        "output_packet_rows": int(len(packets)),
    }
    manifest = build_manifest(args, wrapper_run_id, generated_at, record_counts)
    validation = validate_outputs(artifact, manifest, input_summary, issues)
    if not validation["ok"]:
        gates.write_json(output_dir / "validation.json", validation)
        raise EvidencePacketError("Evidence packet artifact validation failed; see validation.json.")

    gates.write_json(output_dir / OUTPUT_FILENAME, artifact)
    validation["artifact_readback"] = {
        "evidence_packet_count": len(gates.read_json(output_dir / OUTPUT_FILENAME, "evidence packets").get("packets", [])),
        "evidence_packet_json_present": True,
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
        result = build_evidence_packets(args)
    except EvidencePacketError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.print_json:
        print(json.dumps(gates.json_ready(result), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
