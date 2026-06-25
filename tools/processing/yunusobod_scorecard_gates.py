from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import pandas as pd


SCHEMA_VERSION = "yunusobod_scorecard_gates.v0.1"
OUTPUT_FILENAME = "yunusobod_scorecard_gates.geoparquet"
WGS84_CRS = "EPSG:4326"
METRIC_CRS = "EPSG:32642"

ADR_REF = "docs/ai/decisions/ADR-0005-scorecard-gates-before-ranking.md"
FEATURE_LAYER_QA_REF = "docs/ai/data/yunusobod-feature-layer-dry-run-data-qa-report.md"

TOP5_MIN_CLIPPED_AREA_RATIO = 0.50
LOW_CONFIDENCE_CLIPPED_AREA_RATIO = 0.80
LOW_SOCIAL_COVERAGE_THRESHOLD = 0.80
VERY_LOW_SOCIAL_COVERAGE_THRESHOLD = 0.50
BOUNDARY_DISAGREEMENT_DOWNGRADE_RATIO = 0.02
BOUNDARY_DISAGREEMENT_LOW_CONFIDENCE_RATIO = 0.10
MIN_RANK_COUNTABLE_WEIGHT_SHARE = 0.80
MAX_DISABLED_WEIGHT_SHARE = 0.20

CONFIGURED_COMPONENT_WEIGHTS = {
    "demand_activity": 0.30,
    "competition_balance": 0.25,
    "access_convenience": 0.25,
    "commercial_environment": 0.10,
    "customer_pain_opportunity": 0.10,
}

COMPONENT_STATUS = {
    "demand_activity": {
        "status": "restricted_proxy",
        "configured_weight": CONFIGURED_COMPONENT_WEIGHTS["demand_activity"],
        "reason_codes": [
            "capped_yandex_density_proxy",
            "osm_poi_context_proxy",
            "official_social_area_weighted_proxy",
            "attendance_disabled_missing_accepted_source",
        ],
    },
    "competition_balance": {
        "status": "restricted_proxy",
        "configured_weight": CONFIGURED_COMPONENT_WEIGHTS["competition_balance"],
        "reason_codes": [
            "capped_yandex_food_business_proxy",
            "osm_food_poi_context_separate_not_merged",
            "direct_saturation_disabled_missing_taxonomy",
            "chain_pressure_disabled_missing_taxonomy",
            "competitor_quality_disabled_missing_taxonomy",
            "competition_proxy_not_exhaustive",
        ],
    },
    "access_convenience": {
        "status": "restricted_proxy",
        "configured_weight": CONFIGURED_COMPONENT_WEIGHTS["access_convenience"],
        "reason_codes": [
            "osm_access_proxy_only",
            "walkability_claims_blocked",
            "parking_claims_blocked",
            "travel_time_claims_blocked",
        ],
    },
    "commercial_environment": {
        "status": "restricted_proxy",
        "configured_weight": CONFIGURED_COMPONENT_WEIGHTS["commercial_environment"],
        "reason_codes": [
            "building_footprint_proxy",
            "osm_poi_anchor_context_proxy",
            "ground_floor_retail_disabled_missing_validated_source",
            "frontage_rent_vacancy_disabled_missing_validated_source",
        ],
    },
    "customer_pain_opportunity": {
        "status": "disabled",
        "configured_weight": CONFIGURED_COMPONENT_WEIGHTS["customer_pain_opportunity"],
        "reason_codes": [
            "review_pain_disabled_capped_reviews_parser_join_only",
            "review_freshness_disabled",
            "sentiment_disabled",
        ],
    },
    "confidence": {
        "status": "enabled",
        "configured_weight": None,
        "excluded_from_weight_share": True,
        "reason_codes": [
            "confidence_separate_from_suitability",
            "confidence_ceiling_not_formula_input",
        ],
    },
}

BLOCKED_CLAIMS = [
    "source_use_unresolved",
    "exact_public_score_blocked",
    "production_claims_blocked",
    "access_walkability_parking_claims_blocked",
    "competitor_saturation_claims_blocked",
    "review_pain_claims_blocked",
    "chain_pressure_claims_blocked",
    "attendance_activity_claims_blocked",
    "top5_claims_blocked_until_formula_and_dedup_qa",
]

FORBIDDEN_SCORING_COLUMNS = {
    "suitability_score",
    "score",
    "rank",
    "recommendation_level",
    "top5_rank",
    "top_zone_rank",
    "top5_selected",
}

REQUIRED_FEATURE_COLUMNS = {
    "zone_id",
    "h3_index",
    "anchor_lon",
    "anchor_lat",
    "candidate_clipped_area_ratio",
    "boundary_edge_flag",
    "boundary_disagreement_flag",
    "boundary_disagreement_area_ratio",
    "catchment_radius_m",
    "catchment_projected_crs",
    "yandex_capped_business_count_500m",
    "yandex_fields_are_capped_prototype_non_exhaustive",
    "yandex_candidate_filter_semantics",
    "osm_fields_are_proxy_only",
    "osm_poi_count_500m",
    "osm_food_poi_count_500m",
    "osm_poi_yandex_duplicate_policy_unresolved",
    "osm_poi_yandex_duplicate_policy_status",
    "source_use_unresolved",
    "social_context_coverage_ratio",
    "low_social_coverage_flag",
    "social_area_weighted_proxy_estimate",
    "social_nulls_preserved",
    "ai_insights_required_or_read",
    "feature_layer_status",
    "scorecard_ready",
    "user_facing_claims_blocked",
}

OPTIONAL_ACCESS_PROXY_COLUMNS = [
    "osm_road_line_count_500m",
    "osm_road_line_length_m_500m",
    "osm_major_road_proxy_count_500m",
    "osm_major_road_proxy_length_m_500m",
    "osm_pedestrian_line_count_500m",
    "osm_pedestrian_line_length_m_500m",
    "osm_pedestrian_crossing_proxy_count_500m",
    "osm_parking_count_500m",
    "osm_intersection_vertex_cluster_proxy_count_500m",
]


class ScorecardGateError(RuntimeError):
    pass


class IssueLog:
    def __init__(self) -> None:
        self.issues: list[dict[str, Any]] = []

    def add(self, severity: str, code: str, message: str, examples: list[str] | None = None) -> None:
        self.issues.append(
            {
                "severity": severity,
                "code": code,
                "message": message,
                "examples": examples or [],
            }
        )

    def counts(self) -> dict[str, int]:
        return {
            "blockers": sum(1 for issue in self.issues if issue["severity"] == "blocker"),
            "warnings": sum(1 for issue in self.issues if issue["severity"] == "warning"),
            "info": sum(1 for issue in self.issues if issue["severity"] == "info"),
        }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build Yunusobod Phase 0F scorecard gates without score formulas or ranking."
    )
    parser.add_argument("--feature-layer-geoparquet", required=True)
    parser.add_argument("--feature-layer-manifest-json", required=True)
    parser.add_argument("--feature-layer-validation-json", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--wrapper-run-id", default=None)
    parser.add_argument("--print-json", action="store_true")
    return parser.parse_args(argv)


def require_dependencies() -> tuple[Any, Any]:
    try:
        import geopandas as gpd
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover - dependency gate for local runtime
        raise ScorecardGateError("geopandas, pyarrow, and pandas are required for scorecard gates.") from exc
    return gpd, pq


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def looks_like_absolute_path(value: str) -> bool:
    return bool(
        re.search(r"[A-Za-z]:[\\/]", value)
        or value.startswith("\\\\")
        or value.startswith("/home/")
        or value.startswith("/Users/")
        or value.startswith("/mnt/")
        or value.startswith("/tmp/")
    )


def sanitize_artifact_ref(path_or_ref: str | Path) -> str:
    text = str(path_or_ref).replace("\\", "/")
    known_prefixes = (
        "local_yandex_scraper/",
        "local_osm_pipeline/",
        "cerr_runs/",
        "geo/",
        "<outside-repo-temp-output>/",
    )
    if text.startswith(known_prefixes):
        return text
    if looks_like_absolute_path(text):
        return f"<outside-repo-temp-output>/{Path(text).name}"
    return text


def json_ready(value: Any) -> Any:
    if value is None:
        return None
    if value is pd.NA:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, dict):
        return {str(key): json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [json_ready(item) for item in value]
    if hasattr(value, "item"):
        try:
            return json_ready(value.item())
        except (TypeError, ValueError):
            pass
    return value


def json_dumps(value: Any) -> str:
    return json.dumps(json_ready(value), ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False)


def write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(json_ready(payload), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def read_json(path: Path, label: str) -> dict[str, Any]:
    if not path.exists():
        raise ScorecardGateError(f"{label} is missing: {path}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ScorecardGateError(f"Unable to read {label} as JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise ScorecardGateError(f"{label} must be a JSON object.")
    return value


def iter_strings(value: Any, path: str = "$") -> Iterable[tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from iter_strings(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from iter_strings(item, f"{path}[{index}]")


def absolute_path_hits(value: Any, label: str) -> list[str]:
    return [f"{label}:{path}={text}" for path, text in iter_strings(value) if looks_like_absolute_path(text)]


def dataframe_path_hits(dataframe: pd.DataFrame, label: str) -> list[str]:
    hits: list[str] = []
    string_columns = dataframe.select_dtypes(include=["object", "string"]).columns
    for column in string_columns:
        for index, value in dataframe[column].dropna().items():
            if isinstance(value, str) and looks_like_absolute_path(value):
                hits.append(f"{label}.{column}[{index}]={value}")
                if len(hits) >= 25:
                    return hits
    return hits


def output_dir_is_safe(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def numeric_or_none(value: Any) -> float | None:
    if value is None or value is pd.NA:
        return None
    try:
        converted = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
    except Exception:
        return None
    if pd.isna(converted):
        return None
    return float(converted)


def parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None or value is pd.NA:
        return False
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes", "y"}
    if isinstance(value, float) and math.isnan(value):
        return False
    return bool(value)


def positive_value(row: pd.Series, column: str) -> bool:
    value = numeric_or_none(row.get(column))
    return bool(value is not None and value > 0)


def component_weight_shares() -> dict[str, float]:
    enabled_weight = 0.0
    restricted_weight = 0.0
    disabled_weight = 0.0
    for component in COMPONENT_STATUS.values():
        weight = component.get("configured_weight")
        if weight is None:
            continue
        status = component["status"]
        if status == "enabled":
            enabled_weight += float(weight)
        elif status == "restricted_proxy":
            restricted_weight += float(weight)
        elif status == "disabled":
            disabled_weight += float(weight)
        else:  # pragma: no cover - static contract guard
            raise ScorecardGateError(f"Unknown component status: {status}")
    return {
        "enabled_weight_share": round(enabled_weight, 10),
        "restricted_proxy_weight_share": round(restricted_weight, 10),
        "disabled_weight_share": round(disabled_weight, 10),
        "rank_countable_weight_share": round(enabled_weight + restricted_weight, 10),
    }


def validate_source_artifacts(
    feature_layer: Any,
    feature_manifest: dict[str, Any],
    feature_validation: dict[str, Any],
    issues: IssueLog,
) -> dict[str, Any]:
    missing_columns = sorted(REQUIRED_FEATURE_COLUMNS - set(feature_layer.columns))
    if missing_columns:
        issues.add("blocker", "missing_feature_columns", "Feature layer is missing required gate columns.", missing_columns)

    scoring_columns_present = sorted(FORBIDDEN_SCORING_COLUMNS & set(feature_layer.columns))
    if scoring_columns_present:
        issues.add(
            "blocker",
            "scoring_columns_present_in_input",
            "Scorecard gate input must not already contain score/rank/recommendation fields.",
            scoring_columns_present,
        )

    issue_counts = feature_validation.get("issue_counts", {})
    if not feature_validation.get("ok") or int(issue_counts.get("blockers", 0) or 0) > 0:
        issues.add("blocker", "feature_validation_not_ok", "Feature-layer validation must be ok with 0 blockers.")

    manifest_counts = feature_manifest.get("record_counts", {})
    candidate_rows = manifest_counts.get("candidate_rows")
    output_rows = manifest_counts.get("output_rows")
    if candidate_rows is not None and int(candidate_rows) != len(feature_layer):
        issues.add("blocker", "candidate_row_count_mismatch", "Feature-layer rows must match manifest candidate rows.")
    if output_rows is not None and int(output_rows) != len(feature_layer):
        issues.add("blocker", "output_row_count_mismatch", "Feature-layer rows must match manifest output rows.")

    if "zone_id" in feature_layer and (feature_layer["zone_id"].isna().any() or feature_layer["zone_id"].duplicated().any()):
        issues.add("blocker", "zone_id_not_unique", "Feature-layer zone_id must be non-null and unique.")
    if "h3_index" in feature_layer and (feature_layer["h3_index"].isna().any() or feature_layer["h3_index"].duplicated().any()):
        issues.add("blocker", "h3_index_not_unique", "Feature-layer h3_index must be non-null and unique.")

    stored_crs_ok = feature_layer.crs is not None and feature_layer.crs.to_epsg() == 4326
    if not stored_crs_ok:
        issues.add("blocker", "stored_geometry_crs_not_epsg_4326", "Feature-layer stored geometry CRS must be EPSG:4326.")

    measurement = feature_manifest.get("measurement", {})
    measurement_crs_ok = measurement.get("projected_measurement_crs") == METRIC_CRS
    if not measurement_crs_ok:
        issues.add("blocker", "measurement_crs_not_epsg_32642", "Feature-layer measurement CRS must be EPSG:32642.")

    path_hits = (
        absolute_path_hits(feature_manifest, "feature_manifest")
        + absolute_path_hits(feature_validation, "feature_validation")
        + dataframe_path_hits(feature_layer, "feature_layer")
    )
    if path_hits:
        issues.add("blocker", "absolute_path_leak_in_feature_input", "Feature-layer inputs contain real local paths.", path_hits[:10])

    if not missing_columns:
        if not feature_layer["feature_layer_status"].eq("dry_run_not_scoring").all():
            issues.add("blocker", "feature_layer_status_invalid", "Input feature layer must remain dry_run_not_scoring.")
        if feature_layer["scorecard_ready"].astype(bool).any():
            issues.add("blocker", "scorecard_ready_true_in_input", "Input feature layer must have scorecard_ready=false.")
        if not feature_layer["yandex_fields_are_capped_prototype_non_exhaustive"].astype(bool).all():
            issues.add("blocker", "yandex_capped_flags_missing", "Yandex capped/prototype flags must be visible on all rows.")
        if not feature_layer["osm_fields_are_proxy_only"].astype(bool).all():
            issues.add("blocker", "osm_proxy_flags_missing", "OSM proxy flags must be visible on all rows.")
        if not feature_layer["social_area_weighted_proxy_estimate"].astype(bool).all():
            issues.add("blocker", "social_area_weighting_flags_missing", "Social area-weighting proxy flags must be visible.")
        if not feature_layer["social_nulls_preserved"].astype(bool).all():
            issues.add("blocker", "social_null_preservation_missing", "Social null-preservation flags must be visible.")
        if feature_layer["ai_insights_required_or_read"].astype(bool).any():
            issues.add("blocker", "ai_insights_present_in_scorecard_input", "CERR AI insight text must not enter scorecard gates.")

    return {
        "row_count_matches_manifest": candidate_rows is None or int(candidate_rows) == len(feature_layer),
        "stored_geometry_crs_epsg_4326": stored_crs_ok,
        "measurement_crs_epsg_32642": measurement_crs_ok,
        "path_hygiene_feature_inputs": not path_hits,
        "scoring_columns_absent_in_input": not scoring_columns_present,
        "feature_validation_ok": bool(feature_validation.get("ok")) and int(issue_counts.get("blockers", 0) or 0) == 0,
    }


def row_blocked_reasons(row: pd.Series) -> list[str]:
    reasons: list[str] = []
    if not row.get("geometry") or row.geometry.is_empty or not row.geometry.is_valid:
        reasons.append("blocked_invalid_or_empty_geometry")
    if numeric_or_none(row.get("anchor_lon")) is None or numeric_or_none(row.get("anchor_lat")) is None:
        reasons.append("blocked_missing_anchor")
    catchment_radius = numeric_or_none(row.get("catchment_radius_m"))
    if catchment_radius is None or catchment_radius <= 0:
        reasons.append("blocked_invalid_catchment_radius")
    if str(row.get("catchment_projected_crs")) != METRIC_CRS:
        reasons.append("blocked_invalid_catchment_crs")
    if not row.get("zone_id") or not row.get("h3_index"):
        reasons.append("blocked_missing_zone_or_h3_id")
    if numeric_or_none(row.get("candidate_clipped_area_ratio")) is None:
        reasons.append("blocked_missing_clipped_area_ratio")
    return reasons


def classify_row(row: pd.Series, shares: dict[str, float]) -> dict[str, Any]:
    eligibility_reasons = ["gate_output_not_scoring"]
    confidence_reasons = [
        "capped_yandex_restricted_proxy",
        "osm_proxy_only",
        "confidence_ceiling_not_suitability_input",
    ]
    risk_reasons = [
        "source_use_unresolved",
        "osm_yandex_duplicate_policy_unresolved",
        "attendance_disabled_missing_accepted_source",
        "review_pain_disabled_capped_reviews_parser_join_only",
        "chain_taxonomy_disabled",
        "direct_saturation_disabled_missing_taxonomy",
        "competition_proxy_not_exhaustive",
    ]

    blocked_reasons = row_blocked_reasons(row)
    local_yandex_proxy = positive_value(row, "yandex_capped_business_count_500m")
    local_osm_poi_proxy = positive_value(row, "osm_poi_count_500m")
    local_demand_proxy_present = local_yandex_proxy or local_osm_poi_proxy
    social_coverage = numeric_or_none(row.get("social_context_coverage_ratio"))
    clipped_ratio = numeric_or_none(row.get("candidate_clipped_area_ratio"))
    boundary_disagreement_ratio = numeric_or_none(row.get("boundary_disagreement_area_ratio")) or 0.0

    if local_yandex_proxy:
        eligibility_reasons.append("local_yandex_capped_demand_proxy_present")
    if local_osm_poi_proxy:
        eligibility_reasons.append("local_osm_poi_anchor_context_present")
    if not local_demand_proxy_present:
        eligibility_reasons.append("top5_blocked_no_local_demand_activity_proxy")
        if social_coverage is not None and social_coverage > 0:
            eligibility_reasons.append("official_social_context_not_sufficient_for_top5")

    if clipped_ratio is not None and clipped_ratio < TOP5_MIN_CLIPPED_AREA_RATIO:
        eligibility_reasons.append("top5_blocked_low_clipped_area_ratio")
        risk_reasons.append("low_clipped_area_candidate")
    elif clipped_ratio is not None and clipped_ratio < LOW_CONFIDENCE_CLIPPED_AREA_RATIO:
        eligibility_reasons.append("top5_allowed_only_with_low_clipped_area_confidence_cap")
        confidence_reasons.append("clipped_area_below_0_80_confidence_cap")
        risk_reasons.append("edge_candidate_clipped_area_formula_guard_required")

    if parse_bool(row.get("boundary_edge_flag")):
        confidence_reasons.append("edge_candidate_confidence_downgrade")
        risk_reasons.append("edge_candidate")
    if parse_bool(row.get("boundary_disagreement_flag")) or boundary_disagreement_ratio >= BOUNDARY_DISAGREEMENT_DOWNGRADE_RATIO:
        confidence_reasons.append("boundary_disagreement_confidence_downgrade")
        risk_reasons.append("boundary_disagreement")
    if boundary_disagreement_ratio >= BOUNDARY_DISAGREEMENT_LOW_CONFIDENCE_RATIO:
        confidence_reasons.append("boundary_disagreement_low_confidence_cap")

    if parse_bool(row.get("low_social_coverage_flag")) or (
        social_coverage is not None and social_coverage < LOW_SOCIAL_COVERAGE_THRESHOLD
    ):
        confidence_reasons.append("low_social_coverage_confidence_downgrade")
        risk_reasons.append("low_social_coverage")
    if social_coverage is not None and social_coverage < VERY_LOW_SOCIAL_COVERAGE_THRESHOLD:
        confidence_reasons.append("social_coverage_below_0_50_low_confidence_cap")

    if parse_bool(row.get("source_use_unresolved")):
        risk_reasons.append("source_use_unresolved_blocks_claims")
    if parse_bool(row.get("osm_poi_yandex_duplicate_policy_unresolved")):
        risk_reasons.append("osm_yandex_duplicate_policy_unresolved_blocks_merge")

    access_values = [numeric_or_none(row.get(column)) for column in OPTIONAL_ACCESS_PROXY_COLUMNS if column in row.index]
    if access_values and not any(value is not None and value > 0 for value in access_values):
        risk_reasons.append("osm_access_observations_unknown_not_absence")

    if positive_value(row, "osm_parking_unknown_category_helper_count_500m"):
        risk_reasons.append("parking_unknown_category_helpers")
    if positive_value(row, "osm_road_polygon_skipped_count_500m"):
        risk_reasons.append("road_polygon_rows_skipped_for_length_metrics")
    if positive_value(row, "osm_building_non_polygon_skipped_count_500m"):
        risk_reasons.append("building_non_polygon_rows_skipped_for_footprint_metrics")

    top5_eligible = (
        not blocked_reasons
        and clipped_ratio is not None
        and clipped_ratio >= TOP5_MIN_CLIPPED_AREA_RATIO
        and local_demand_proxy_present
        and shares["rank_countable_weight_share"] >= MIN_RANK_COUNTABLE_WEIGHT_SHARE
        and shares["disabled_weight_share"] <= MAX_DISABLED_WEIGHT_SHARE
    )

    if blocked_reasons:
        candidate_score_eligibility = "blocked"
        eligibility_reasons.extend(blocked_reasons)
        confidence_ceiling = "very_low"
    elif top5_eligible:
        candidate_score_eligibility = "score_eligible"
        eligibility_reasons.append("top5_eligible_after_gates")
        confidence_ceiling = "medium"
    else:
        candidate_score_eligibility = "score_only_not_top5_eligible"
        confidence_ceiling = "very_low"

    if confidence_ceiling == "medium":
        if clipped_ratio is not None and clipped_ratio < LOW_CONFIDENCE_CLIPPED_AREA_RATIO:
            confidence_ceiling = "low"
        if social_coverage is not None and social_coverage < VERY_LOW_SOCIAL_COVERAGE_THRESHOLD:
            confidence_ceiling = "low"
        if boundary_disagreement_ratio >= BOUNDARY_DISAGREEMENT_LOW_CONFIDENCE_RATIO:
            confidence_ceiling = "low"
        if not local_demand_proxy_present:
            confidence_ceiling = "low"

    if confidence_ceiling == "low" and candidate_score_eligibility == "score_only_not_top5_eligible":
        confidence_ceiling = "very_low"

    return {
        "scorecard_input_status": "passed_with_restrictions",
        "scorecard_scope": "offline_pilot_internal_only",
        "candidate_score_eligibility": candidate_score_eligibility,
        "top5_eligibility": bool(top5_eligible),
        "confidence_ceiling": confidence_ceiling,
        "component_status_json": json_dumps(COMPONENT_STATUS),
        "configured_component_weights_json": json_dumps(CONFIGURED_COMPONENT_WEIGHTS),
        "enabled_weight_share": shares["enabled_weight_share"],
        "restricted_proxy_weight_share": shares["restricted_proxy_weight_share"],
        "disabled_weight_share": shares["disabled_weight_share"],
        "rank_countable_weight_share": shares["rank_countable_weight_share"],
        "eligibility_reason_codes_json": json_dumps(sorted(set(eligibility_reasons))),
        "confidence_reason_codes_json": json_dumps(sorted(set(confidence_reasons))),
        "risk_reason_codes_json": json_dumps(sorted(set(risk_reasons))),
        "blocked_claims_json": json_dumps(BLOCKED_CLAIMS),
        "local_yandex_capped_demand_proxy_present": bool(local_yandex_proxy),
        "local_osm_poi_anchor_context_present": bool(local_osm_poi_proxy),
        "local_demand_activity_proxy_present": bool(local_demand_proxy_present),
        "official_geo_social_context_top5_sufficient": False,
        "gate_output_not_scoring": True,
        "formula_scores_created": False,
        "ranking_created": False,
        "recommendation_levels_created": False,
        "top5_selection_created": False,
        "user_facing_claims_created": False,
        "inherited_feature_layer_status": row.get("feature_layer_status"),
        "inherited_scorecard_ready": bool(parse_bool(row.get("scorecard_ready"))),
    }


def build_manifest(
    args: argparse.Namespace,
    wrapper_run_id: str,
    generated_at: str,
    record_counts: dict[str, Any],
    summary_counts: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_kind": "scorecard_gate_dry_run",
        "wrapper_run_id": wrapper_run_id,
        "generated_at": generated_at,
        "output_artifacts": {
            "scorecard_gates": OUTPUT_FILENAME,
            "manifest": "manifest.json",
            "validation": "validation.json",
        },
        "input_artifacts": {
            "feature_layer": sanitize_artifact_ref(args.feature_layer_geoparquet),
            "feature_layer_manifest": sanitize_artifact_ref(args.feature_layer_manifest_json),
            "feature_layer_validation": sanitize_artifact_ref(args.feature_layer_validation_json),
        },
        "record_counts": record_counts,
        "summary_counts": summary_counts,
        "gate_policy": {
            "adr": ADR_REF,
            "feature_layer_qa": FEATURE_LAYER_QA_REF,
            "top5_min_clipped_area_ratio": TOP5_MIN_CLIPPED_AREA_RATIO,
            "low_confidence_clipped_area_ratio": LOW_CONFIDENCE_CLIPPED_AREA_RATIO,
            "low_social_coverage_threshold": LOW_SOCIAL_COVERAGE_THRESHOLD,
            "very_low_social_coverage_threshold": VERY_LOW_SOCIAL_COVERAGE_THRESHOLD,
            "min_rank_countable_weight_share": MIN_RANK_COUNTABLE_WEIGHT_SHARE,
            "max_disabled_weight_share": MAX_DISABLED_WEIGHT_SHARE,
        },
        "status": {
            "gate_status": "passed_with_restrictions",
            "score_formula_created": False,
            "ranking_created": False,
            "top5_created": False,
            "user_facing_claims_created": False,
        },
        "component_status": COMPONENT_STATUS,
        "component_weight_shares": component_weight_shares(),
        "blocked_claims": BLOCKED_CLAIMS,
    }


def build_validation(
    manifest: dict[str, Any],
    output_gdf: Any,
    expected_rows: int,
    issues: IssueLog,
) -> dict[str, Any]:
    output_forbidden = sorted(FORBIDDEN_SCORING_COLUMNS & set(output_gdf.columns))
    if output_forbidden:
        issues.add("blocker", "scoring_columns_present_in_gate_output", "Gate output must not contain score/rank fields.", output_forbidden)

    if len(output_gdf) != expected_rows:
        issues.add("blocker", "gate_output_row_count_mismatch", "Gate output row count must equal feature-layer row count.")

    if output_gdf["top5_selection_created"].astype(bool).any():
        issues.add("blocker", "top5_selection_created", "Gate output must not create top-5 selection.")
    if output_gdf["formula_scores_created"].astype(bool).any():
        issues.add("blocker", "formula_scores_created", "Gate output must not create formula scores.")
    if output_gdf["ranking_created"].astype(bool).any():
        issues.add("blocker", "ranking_created", "Gate output must not create ranking.")
    if output_gdf["user_facing_claims_created"].astype(bool).any():
        issues.add("blocker", "user_facing_claims_created", "Gate output must not create user-facing claims.")
    if output_gdf["official_geo_social_context_top5_sufficient"].astype(bool).any():
        issues.add("blocker", "official_social_top5_sufficient", "Official geo/social context alone must not be top-5 sufficient.")

    social_only_top5 = output_gdf[
        output_gdf["top5_eligibility"].astype(bool)
        & ~output_gdf["local_yandex_capped_demand_proxy_present"].astype(bool)
        & ~output_gdf["local_osm_poi_anchor_context_present"].astype(bool)
    ]
    if len(social_only_top5):
        issues.add("blocker", "social_only_top5_eligible", "Top-5 eligibility requires a local demand/activity proxy.")

    if output_gdf["confidence_ceiling"].eq("high").any():
        issues.add("blocker", "high_confidence_created", "Current capped/proxy evidence cannot produce high confidence.")

    path_hits = absolute_path_hits(manifest, "manifest") + dataframe_path_hits(output_gdf, "scorecard_gates")
    if path_hits:
        issues.add("blocker", "absolute_path_leak", "Real local paths are present in gate manifest or output rows.", path_hits[:10])

    issue_counts = issues.counts()
    validation = {
        "schema_version": SCHEMA_VERSION,
        "ok": issue_counts["blockers"] == 0,
        "issue_counts": issue_counts,
        "issues": issues.issues,
        "gates": {
            "output_row_count_equals_feature_layer": len(output_gdf) == expected_rows,
            "stored_geometry_crs_epsg_4326": output_gdf.crs is not None and output_gdf.crs.to_epsg() == 4326,
            "scoring_columns_absent": not output_forbidden,
            "formula_scores_absent": not output_gdf["formula_scores_created"].astype(bool).any(),
            "ranking_absent": not output_gdf["ranking_created"].astype(bool).any(),
            "top5_selection_absent": not output_gdf["top5_selection_created"].astype(bool).any(),
            "user_facing_claims_absent": not output_gdf["user_facing_claims_created"].astype(bool).any(),
            "official_social_not_top5_sufficient": not output_gdf["official_geo_social_context_top5_sufficient"].astype(bool).any(),
            "top5_requires_local_demand_proxy": len(social_only_top5) == 0,
            "high_confidence_absent": not output_gdf["confidence_ceiling"].eq("high").any(),
            "path_hygiene_manifest_and_rows": not path_hits,
        },
    }
    validation_hits = absolute_path_hits(validation, "validation")
    if validation_hits:
        issues.add("blocker", "absolute_path_leak_in_validation", "Real local paths are present in validation.", validation_hits[:10])
        validation["issue_counts"] = issues.counts()
        validation["issues"] = issues.issues
        validation["ok"] = False
        validation["gates"]["path_hygiene_manifest_and_rows"] = False
    return validation


def write_geoparquet(path: Path, gdf: Any) -> None:
    _, pq = require_dependencies()
    try:
        gdf.to_parquet(path, index=False, schema_version="1.0.0")
    except TypeError:
        gdf.to_parquet(path, index=False)
    metadata = pq.read_metadata(path).metadata or {}
    if b"geo" not in metadata:
        raise ScorecardGateError(f"{path.name} missing GeoParquet geo metadata.")


def build_scorecard_gates(args: argparse.Namespace) -> dict[str, Any]:
    gpd, pq = require_dependencies()
    generated_at = utc_now_iso()
    wrapper_run_id = args.wrapper_run_id or f"yunusobod-scorecard-gates-{generated_at.replace(':', '').replace('+', 'Z')}"
    output_dir = output_dir_is_safe(Path(args.output_dir))

    feature_path = Path(args.feature_layer_geoparquet)
    if not feature_path.exists():
        raise ScorecardGateError(f"Feature-layer GeoParquet is missing: {feature_path}")
    try:
        feature_layer = gpd.read_parquet(feature_path)
    except Exception as exc:
        raise ScorecardGateError(f"Unable to read feature layer as GeoParquet: {exc}") from exc
    if "geometry" not in feature_layer.columns:
        raise ScorecardGateError("Feature layer is missing geometry column.")
    if feature_layer.crs is None:
        feature_layer = feature_layer.set_crs(WGS84_CRS)
    elif feature_layer.crs.to_epsg() != 4326:
        feature_layer = feature_layer.to_crs(WGS84_CRS)

    feature_manifest = read_json(Path(args.feature_layer_manifest_json), "feature-layer manifest")
    feature_validation = read_json(Path(args.feature_layer_validation_json), "feature-layer validation")

    issues = IssueLog()
    artifact_gate_summary = validate_source_artifacts(feature_layer, feature_manifest, feature_validation, issues)
    if issues.counts()["blockers"]:
        validation = {
            "schema_version": SCHEMA_VERSION,
            "ok": False,
            "issue_counts": issues.counts(),
            "issues": issues.issues,
            "gates": artifact_gate_summary,
        }
        write_json(output_dir / "validation.json", validation)
        raise ScorecardGateError("Scorecard gate artifact validation failed before output; see validation.json.")

    shares = component_weight_shares()
    output_rows: list[dict[str, Any]] = []
    output_geometries: list[Any] = []
    for _, row in feature_layer.iterrows():
        gate_values = classify_row(row, shares)
        output_rows.append(
            {
                "zone_id": str(row["zone_id"]),
                "h3_index": str(row["h3_index"]),
                "h3_resolution": int(row["h3_resolution"]) if "h3_resolution" in feature_layer.columns and pd.notna(row.get("h3_resolution")) else None,
                "district_code": str(row["district_code"]) if "district_code" in feature_layer.columns and pd.notna(row.get("district_code")) else None,
                "anchor_lon": numeric_or_none(row.get("anchor_lon")),
                "anchor_lat": numeric_or_none(row.get("anchor_lat")),
                "candidate_clipped_area_ratio": numeric_or_none(row.get("candidate_clipped_area_ratio")),
                "boundary_edge_flag": parse_bool(row.get("boundary_edge_flag")),
                "boundary_disagreement_flag": parse_bool(row.get("boundary_disagreement_flag")),
                "boundary_disagreement_area_ratio": numeric_or_none(row.get("boundary_disagreement_area_ratio")),
                "social_context_coverage_ratio": numeric_or_none(row.get("social_context_coverage_ratio")),
                "low_social_coverage_flag": parse_bool(row.get("low_social_coverage_flag")),
                "yandex_capped_business_count_500m": numeric_or_none(row.get("yandex_capped_business_count_500m")),
                "osm_poi_count_500m": numeric_or_none(row.get("osm_poi_count_500m")),
                "osm_food_poi_count_500m": numeric_or_none(row.get("osm_food_poi_count_500m")),
                "source_use_unresolved": parse_bool(row.get("source_use_unresolved")),
                "osm_poi_yandex_duplicate_policy_unresolved": parse_bool(row.get("osm_poi_yandex_duplicate_policy_unresolved")),
                **gate_values,
            }
        )
        output_geometries.append(row.geometry)

    output_gdf = gpd.GeoDataFrame(output_rows, geometry=output_geometries, crs=WGS84_CRS)
    summary_counts = {
        "score_eligible_rows": int(output_gdf["candidate_score_eligibility"].eq("score_eligible").sum()),
        "score_only_not_top5_eligible_rows": int(output_gdf["candidate_score_eligibility"].eq("score_only_not_top5_eligible").sum()),
        "blocked_rows": int(output_gdf["candidate_score_eligibility"].eq("blocked").sum()),
        "top5_eligible_rows": int(output_gdf["top5_eligibility"].astype(bool).sum()),
        "medium_confidence_ceiling_rows": int(output_gdf["confidence_ceiling"].eq("medium").sum()),
        "low_confidence_ceiling_rows": int(output_gdf["confidence_ceiling"].eq("low").sum()),
        "very_low_confidence_ceiling_rows": int(output_gdf["confidence_ceiling"].eq("very_low").sum()),
    }
    record_counts = {
        "input_feature_layer_rows": int(len(feature_layer)),
        "output_gate_rows": int(len(output_gdf)),
    }
    manifest = build_manifest(args, wrapper_run_id, generated_at, record_counts, summary_counts)
    issues.add("warning", "gate_output_not_scoring", "Gate artifact contains eligibility and confidence ceilings only; formulas and ranks are absent.")
    issues.add("warning", "source_use_unresolved", "Production source-use status remains unresolved and blocks production/user-facing claims.")
    issues.add("warning", "restricted_proxy_evidence", "Most current component evidence is restricted proxy evidence, not validated production evidence.")
    issues.add("warning", "customer_pain_disabled", "Customer pain opportunity is disabled for the current capped review handoff.")

    validation = build_validation(manifest, output_gdf, len(feature_layer), issues)
    if not validation["ok"]:
        write_json(output_dir / "validation.json", validation)
        raise ScorecardGateError("Scorecard gate artifact validation failed; see validation.json.")

    gate_path = output_dir / OUTPUT_FILENAME
    write_geoparquet(gate_path, output_gdf)
    if b"geo" not in (pq.read_metadata(gate_path).metadata or {}):
        raise ScorecardGateError("Scorecard gate output is missing GeoParquet metadata.")
    validation["artifact_readback"] = {
        "scorecard_gate_row_count": int(len(gpd.read_parquet(gate_path))),
        "scorecard_gate_geo_metadata_present": True,
    }
    write_json(output_dir / "manifest.json", manifest)
    write_json(output_dir / "validation.json", validation)

    return {
        "ok": True,
        "output_dir": str(output_dir),
        "output_artifacts": manifest["output_artifacts"],
        "record_counts": record_counts,
        "summary_counts": summary_counts,
        "issue_counts": validation["issue_counts"],
        "warnings": [issue for issue in validation["issues"] if issue["severity"] == "warning"],
    }


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        result = build_scorecard_gates(args)
    except ScorecardGateError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.print_json:
        print(json.dumps(json_ready(result), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
