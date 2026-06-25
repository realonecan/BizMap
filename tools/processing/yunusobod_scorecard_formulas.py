from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

if __package__ in {None, ""}:  # pragma: no cover - direct script execution path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.processing import yunusobod_scorecard_gates as gates


SCHEMA_VERSION = "yunusobod_scorecard_formulas.v0.1"
FORMULA_CONFIG_VERSION = "quick_service_proxy_formulas.v0.1"
OUTPUT_FILENAME = "yunusobod_scorecard_formulas.geoparquet"
WGS84_CRS = "EPSG:4326"
METRIC_CRS = "EPSG:32642"

ADR_0002_REF = "docs/ai/decisions/ADR-0002-quick-service-pilot-scorecard.md"
ADR_0005_REF = "docs/ai/decisions/ADR-0005-scorecard-gates-before-ranking.md"
GATE_QA_REF = "docs/ai/data/yunusobod-scorecard-gates-data-qa-report.md"

MAX_POSSIBLE_SCORE_CURRENT_COMPONENTS = 90.0
MAX_ROW_RISK_PENALTY = 25.0

COMPONENT_WEIGHTS = gates.CONFIGURED_COMPONENT_WEIGHTS
DISABLED_COMPONENTS = {"customer_pain_opportunity"}
RESTRICTED_PROXY_COMPONENTS = {
    "demand_activity",
    "competition_balance",
    "access_convenience",
    "commercial_environment",
}

REQUIRED_FEATURE_COLUMNS = {
    "zone_id",
    "h3_index",
    "h3_resolution",
    "district_code",
    "anchor_lon",
    "anchor_lat",
    "candidate_clipped_area_ratio",
    "boundary_edge_flag",
    "boundary_disagreement_flag",
    "boundary_disagreement_area_ratio",
    "yandex_capped_business_count_500m",
    "osm_poi_count_500m",
    "osm_food_poi_count_500m",
    "osm_road_line_length_m_500m",
    "osm_major_road_proxy_length_m_500m",
    "osm_pedestrian_line_length_m_500m",
    "osm_pedestrian_crossing_proxy_count_500m",
    "osm_parking_count_500m",
    "osm_intersection_vertex_cluster_proxy_count_500m",
    "osm_building_footprint_area_m2_500m",
    "osm_parking_unknown_category_helper_count_500m",
    "osm_road_polygon_skipped_count_500m",
    "osm_building_non_polygon_skipped_count_500m",
    "social_population_area_weighted_proxy_estimate",
    "social_active_businesses_area_weighted_proxy_estimate",
    "social_rating_score_kpi_area_weighted_proxy_estimate",
    "social_context_coverage_ratio",
    "low_social_coverage_flag",
    "feature_layer_status",
    "scorecard_ready",
    "source_use_unresolved",
    "osm_poi_yandex_duplicate_policy_unresolved",
}

REQUIRED_GATE_COLUMNS = {
    "zone_id",
    "h3_index",
    "scorecard_input_status",
    "candidate_score_eligibility",
    "top5_eligibility",
    "confidence_ceiling",
    "component_status_json",
    "configured_component_weights_json",
    "enabled_weight_share",
    "restricted_proxy_weight_share",
    "disabled_weight_share",
    "rank_countable_weight_share",
    "eligibility_reason_codes_json",
    "confidence_reason_codes_json",
    "risk_reason_codes_json",
    "blocked_claims_json",
    "local_yandex_capped_demand_proxy_present",
    "local_osm_poi_anchor_context_present",
    "local_demand_activity_proxy_present",
    "official_geo_social_context_top5_sufficient",
    "gate_output_not_scoring",
    "formula_scores_created",
    "ranking_created",
    "recommendation_levels_created",
    "top5_selection_created",
    "user_facing_claims_created",
}

FORBIDDEN_OUTPUT_COLUMNS = {
    "rank",
    "top5_rank",
    "top_zone_rank",
    "top5_selected",
    "recommendation_level",
    "public_suitability_score",
    "public_score",
    "display_score",
    "evidence_packet_json",
    "report_json",
    "report_text",
}

DISABLED_SUBSIGNAL_SCORE_COLUMNS = {
    "direct_saturation_score",
    "direct_saturation_penalty",
    "chain_pressure_score",
    "chain_pressure_penalty",
    "competitor_quality_score",
    "review_pain_score",
    "review_freshness_score",
    "sentiment_score",
    "attendance_activity_score",
}

FORMULA_CONFIG = {
    "version": FORMULA_CONFIG_VERSION,
    "score_units": "internal_0_100_not_public_display",
    "configured_component_weights": COMPONENT_WEIGHTS,
    "disabled_component_weight_not_redistributed": True,
    "max_possible_score_current_components": MAX_POSSIBLE_SCORE_CURRENT_COMPONENTS,
    "confidence_blended_into_suitability": False,
    "top5_selection_created": False,
    "ranking_created": False,
    "component_formulas": {
        "demand_activity": {
            "weight": COMPONENT_WEIGHTS["demand_activity"],
            "status": "restricted_proxy",
            "terms": {
                "yandex_capped_business_count_500m": {"weight": 0.40, "target": 6.0},
                "osm_poi_count_500m": {"weight": 0.20, "target": 60.0},
                "osm_food_poi_count_500m": {"weight": 0.15, "target": 12.0},
                "social_population_area_weighted_proxy_estimate": {"weight": 0.15, "target": 7500.0},
                "social_active_businesses_area_weighted_proxy_estimate": {"weight": 0.10, "target": 175.0},
            },
        },
        "competition_balance": {
            "weight": COMPONENT_WEIGHTS["competition_balance"],
            "status": "restricted_proxy",
            "terms": {
                "yandex_food_cluster_proxy_balance": {"weight": 0.50, "target": 5.0, "saturation": 16.0},
                "osm_food_cluster_proxy_balance": {"weight": 0.25, "target": 8.0, "saturation": 35.0},
                "osm_poi_anchor_support": {"weight": 0.25, "target": 80.0},
            },
            "disabled_subsignals": sorted(DISABLED_SUBSIGNAL_SCORE_COLUMNS),
        },
        "access_convenience": {
            "weight": COMPONENT_WEIGHTS["access_convenience"],
            "status": "restricted_proxy",
            "terms": {
                "osm_road_line_length_m_500m": {"weight": 0.15, "target": 12000.0},
                "osm_major_road_proxy_length_m_500m": {"weight": 0.15, "target": 4000.0},
                "osm_pedestrian_line_length_m_500m": {"weight": 0.25, "target": 10000.0},
                "osm_pedestrian_crossing_proxy_count_500m": {"weight": 0.20, "target": 20.0},
                "osm_parking_count_500m": {"weight": 0.15, "target": 8.0},
                "osm_intersection_vertex_cluster_proxy_count_500m": {"weight": 0.10, "target": 80.0},
            },
        },
        "commercial_environment": {
            "weight": COMPONENT_WEIGHTS["commercial_environment"],
            "status": "restricted_proxy",
            "terms": {
                "osm_building_footprint_area_m2_500m": {"weight": 0.35, "target": 170000.0},
                "osm_poi_count_500m": {"weight": 0.20, "target": 80.0},
                "social_active_businesses_area_weighted_proxy_estimate": {"weight": 0.25, "target": 175.0},
                "social_rating_score_kpi_area_weighted_proxy_estimate": {"weight": 0.20, "target": 100.0},
            },
        },
        "customer_pain_opportunity": {
            "weight": COMPONENT_WEIGHTS["customer_pain_opportunity"],
            "status": "disabled",
            "contribution": 0.0,
            "reason": "review_pain_disabled_capped_reviews_parser_join_only",
        },
    },
    "row_risk_penalties": {
        "max_total_penalty": MAX_ROW_RISK_PENALTY,
        "low_clipped_area_below_0_50": 20.0,
        "edge_clipped_area_0_50_to_0_80": "scaled up to 8.0",
        "boundary_disagreement_ge_0_10": 8.0,
        "boundary_disagreement_ge_0_02": 3.0,
        "social_coverage_below_0_50": 5.0,
        "social_coverage_below_0_80": 2.0,
        "no_local_demand_activity_proxy": 10.0,
        "geometry_exception_helpers": "small capped helper penalties only",
    },
}


class ScorecardFormulaError(RuntimeError):
    pass


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build Yunusobod Phase 0F deterministic formula scores without ranking, top-5 selection, or report claims."
    )
    parser.add_argument("--feature-layer-geoparquet", required=True)
    parser.add_argument("--feature-layer-manifest-json", required=True)
    parser.add_argument("--feature-layer-validation-json", required=True)
    parser.add_argument("--scorecard-gates-geoparquet", required=True)
    parser.add_argument("--scorecard-gates-manifest-json", required=True)
    parser.add_argument("--scorecard-gates-validation-json", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--wrapper-run-id", default=None)
    parser.add_argument("--print-json", action="store_true")
    return parser.parse_args(argv)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def require_dependencies() -> tuple[Any, Any]:
    try:
        import geopandas as gpd
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover - dependency gate for local runtime
        raise ScorecardFormulaError("geopandas, pyarrow, and pandas are required for scorecard formulas.") from exc
    return gpd, pq


def json_dumps(value: Any) -> str:
    return gates.json_dumps(value)


def numeric_or_none(value: Any) -> float | None:
    return gates.numeric_or_none(value)


def parse_bool(value: Any) -> bool:
    return gates.parse_bool(value)


def safe_number(row: pd.Series, column: str, default: float | None = None) -> float | None:
    value = numeric_or_none(row.get(column))
    return default if value is None else value


def saturating_score(value: float | None, target: float) -> float:
    if value is None:
        return 50.0
    if value <= 0:
        return 0.0
    return round(max(0.0, min(100.0, (value / target) * 100.0)), 6)


def direct_score_0_100(value: float | None) -> float:
    if value is None:
        return 50.0
    return round(max(0.0, min(100.0, value)), 6)


def cluster_balance_score(value: float | None, target: float, saturation: float, floor_after_saturation: float = 45.0) -> float:
    if value is None:
        return 50.0
    if value <= 0:
        return 0.0
    if value <= target:
        return round(max(0.0, min(100.0, (value / target) * 100.0)), 6)
    capped = min(value, saturation)
    decay = (capped - target) / max(1.0, saturation - target)
    return round(max(floor_after_saturation, 100.0 - ((100.0 - floor_after_saturation) * decay)), 6)


def weighted_score(terms: list[tuple[float, float]]) -> float:
    total_weight = sum(weight for weight, _ in terms)
    if not terms or total_weight <= 0:
        return 0.0
    return round(sum(weight * score for weight, score in terms) / total_weight, 6)


def add_missing_reason(row: pd.Series, column: str, reasons: list[str]) -> None:
    if numeric_or_none(row.get(column)) is None:
        reasons.append(f"{column}_missing_neutral_subscore_used")


def demand_activity_score(row: pd.Series, reasons: list[str]) -> float:
    add_missing_reason(row, "social_population_area_weighted_proxy_estimate", reasons)
    add_missing_reason(row, "social_active_businesses_area_weighted_proxy_estimate", reasons)
    return weighted_score(
        [
            (0.40, saturating_score(safe_number(row, "yandex_capped_business_count_500m"), 6.0)),
            (0.20, saturating_score(safe_number(row, "osm_poi_count_500m"), 60.0)),
            (0.15, saturating_score(safe_number(row, "osm_food_poi_count_500m"), 12.0)),
            (0.15, saturating_score(safe_number(row, "social_population_area_weighted_proxy_estimate"), 7500.0)),
            (0.10, saturating_score(safe_number(row, "social_active_businesses_area_weighted_proxy_estimate"), 175.0)),
        ]
    )


def competition_balance_score(row: pd.Series, local_demand_proxy: bool, demand_score: float, reasons: list[str]) -> float:
    yandex_cluster = cluster_balance_score(safe_number(row, "yandex_capped_business_count_500m"), 5.0, 16.0)
    osm_food_cluster = cluster_balance_score(safe_number(row, "osm_food_poi_count_500m"), 8.0, 35.0)
    anchor_support = saturating_score(safe_number(row, "osm_poi_count_500m"), 80.0)
    component = weighted_score(
        [
            (0.50, yandex_cluster),
            (0.25, osm_food_cluster),
            (0.25, anchor_support),
        ]
    )
    reasons.extend(
        [
            "direct_saturation_disabled_missing_taxonomy",
            "chain_pressure_disabled_missing_taxonomy",
            "competitor_quality_disabled_missing_taxonomy",
            "competition_proxy_not_exhaustive",
            "low_competition_not_rewarded_without_demand_proxy",
        ]
    )
    if not local_demand_proxy:
        reasons.append("competition_balance_capped_no_local_demand_proxy")
        return min(component, 20.0)
    if demand_score < 30.0:
        reasons.append("competition_balance_capped_low_demand_proxy")
        return min(component, 35.0)
    return component


def access_convenience_score(row: pd.Series, reasons: list[str]) -> float:
    access_columns = [
        "osm_road_line_length_m_500m",
        "osm_major_road_proxy_length_m_500m",
        "osm_pedestrian_line_length_m_500m",
        "osm_pedestrian_crossing_proxy_count_500m",
        "osm_parking_count_500m",
        "osm_intersection_vertex_cluster_proxy_count_500m",
    ]
    if not any((safe_number(row, column, 0.0) or 0.0) > 0.0 for column in access_columns):
        reasons.append("osm_access_observations_unknown_not_real_absence")
    return weighted_score(
        [
            (0.15, saturating_score(safe_number(row, "osm_road_line_length_m_500m"), 12000.0)),
            (0.15, saturating_score(safe_number(row, "osm_major_road_proxy_length_m_500m"), 4000.0)),
            (0.25, saturating_score(safe_number(row, "osm_pedestrian_line_length_m_500m"), 10000.0)),
            (0.20, saturating_score(safe_number(row, "osm_pedestrian_crossing_proxy_count_500m"), 20.0)),
            (0.15, saturating_score(safe_number(row, "osm_parking_count_500m"), 8.0)),
            (0.10, saturating_score(safe_number(row, "osm_intersection_vertex_cluster_proxy_count_500m"), 80.0)),
        ]
    )


def commercial_environment_score(row: pd.Series, reasons: list[str]) -> float:
    add_missing_reason(row, "social_active_businesses_area_weighted_proxy_estimate", reasons)
    add_missing_reason(row, "social_rating_score_kpi_area_weighted_proxy_estimate", reasons)
    return weighted_score(
        [
            (0.35, saturating_score(safe_number(row, "osm_building_footprint_area_m2_500m"), 170000.0)),
            (0.20, saturating_score(safe_number(row, "osm_poi_count_500m"), 80.0)),
            (0.25, saturating_score(safe_number(row, "social_active_businesses_area_weighted_proxy_estimate"), 175.0)),
            (0.20, direct_score_0_100(safe_number(row, "social_rating_score_kpi_area_weighted_proxy_estimate"))),
        ]
    )


def row_risk_penalty(row: pd.Series, local_demand_proxy: bool) -> tuple[float, list[str]]:
    penalty = 0.0
    reasons: list[str] = [
        "source_use_unresolved_blocks_claims_only",
        "capped_yandex_restricted_proxy",
        "osm_proxy_only",
        "osm_yandex_duplicate_policy_unresolved_blocks_merge",
        "confidence_not_blended_into_suitability",
    ]

    clipped_ratio = safe_number(row, "candidate_clipped_area_ratio")
    if clipped_ratio is not None:
        if clipped_ratio < 0.50:
            penalty += 20.0
            reasons.append("low_clipped_area_below_0_50_formula_guard_applied")
        elif clipped_ratio < 0.80:
            scaled = 8.0 * ((0.80 - clipped_ratio) / 0.30)
            penalty += max(0.0, min(8.0, scaled))
            reasons.append("edge_candidate_formula_guard_applied")

    boundary_ratio = safe_number(row, "boundary_disagreement_area_ratio", 0.0) or 0.0
    if boundary_ratio >= 0.10:
        penalty += 8.0
        reasons.append("boundary_disagreement_ge_0_10_formula_guard_applied")
    elif boundary_ratio >= 0.02 or parse_bool(row.get("boundary_disagreement_flag")):
        penalty += 3.0
        reasons.append("boundary_disagreement_formula_guard_applied")

    social_coverage = safe_number(row, "social_context_coverage_ratio")
    if social_coverage is not None:
        if social_coverage < 0.50:
            penalty += 5.0
            reasons.append("social_coverage_below_0_50_formula_guard_applied")
        elif social_coverage < 0.80:
            penalty += 2.0
            reasons.append("social_coverage_below_0_80_formula_guard_applied")
    elif parse_bool(row.get("low_social_coverage_flag")):
        penalty += 2.0
        reasons.append("social_coverage_missing_formula_guard_applied")

    if not local_demand_proxy:
        penalty += 10.0
        reasons.append("no_local_demand_activity_proxy_formula_guard_applied")

    parking_unknown = safe_number(row, "osm_parking_unknown_category_helper_count_500m", 0.0) or 0.0
    road_skipped = safe_number(row, "osm_road_polygon_skipped_count_500m", 0.0) or 0.0
    building_skipped = safe_number(row, "osm_building_non_polygon_skipped_count_500m", 0.0) or 0.0
    if parking_unknown > 0:
        penalty += min(2.0, parking_unknown * 0.25)
        reasons.append("parking_unknown_category_helper_formula_guard_applied")
    if road_skipped > 0:
        penalty += min(2.0, road_skipped * 0.50)
        reasons.append("road_polygon_skipped_formula_guard_applied")
    if building_skipped > 0:
        penalty += min(2.0, building_skipped * 0.50)
        reasons.append("building_non_polygon_skipped_formula_guard_applied")

    return round(min(MAX_ROW_RISK_PENALTY, penalty), 6), sorted(set(reasons))


def formula_values(row: pd.Series) -> dict[str, Any]:
    if row["candidate_score_eligibility"] == "blocked":
        return {
            "formula_status": "blocked_no_formula",
            "formula_score_created": False,
            "demand_activity_component_score_0_100": None,
            "competition_balance_component_score_0_100": None,
            "access_convenience_component_score_0_100": None,
            "commercial_environment_component_score_0_100": None,
            "customer_pain_opportunity_component_score_0_100": None,
            "demand_activity_weighted_contribution": None,
            "competition_balance_weighted_contribution": None,
            "access_convenience_weighted_contribution": None,
            "commercial_environment_weighted_contribution": None,
            "customer_pain_opportunity_weighted_contribution": 0.0,
            "positive_component_score_configured_weighted_0_100": None,
            "row_risk_penalty_points": None,
            "internal_formula_score_after_risk_0_100": None,
            "max_possible_score_current_components_0_100": MAX_POSSIBLE_SCORE_CURRENT_COMPONENTS,
            "disabled_component_weight_not_redistributed": True,
            "confidence_blended_into_suitability": False,
            "formula_component_reason_codes_json": json_dumps({"blocked": ["candidate_blocked_by_gates"]}),
            "formula_risk_reason_codes_json": json_dumps(["candidate_blocked_by_gates"]),
        }

    local_demand_proxy = bool(parse_bool(row.get("local_demand_activity_proxy_present")))
    component_reasons: dict[str, list[str]] = {
        "demand_activity": ["restricted_proxy_component"],
        "competition_balance": ["restricted_proxy_component"],
        "access_convenience": ["restricted_proxy_component"],
        "commercial_environment": ["restricted_proxy_component"],
        "customer_pain_opportunity": ["disabled_component_weight_not_redistributed"],
    }

    demand = demand_activity_score(row, component_reasons["demand_activity"])
    competition = competition_balance_score(
        row,
        local_demand_proxy,
        demand,
        component_reasons["competition_balance"],
    )
    access = access_convenience_score(row, component_reasons["access_convenience"])
    commercial = commercial_environment_score(row, component_reasons["commercial_environment"])
    customer_pain = None

    demand_contribution = demand * COMPONENT_WEIGHTS["demand_activity"]
    competition_contribution = competition * COMPONENT_WEIGHTS["competition_balance"]
    access_contribution = access * COMPONENT_WEIGHTS["access_convenience"]
    commercial_contribution = commercial * COMPONENT_WEIGHTS["commercial_environment"]
    customer_pain_contribution = 0.0

    positive_score = round(
        demand_contribution
        + competition_contribution
        + access_contribution
        + commercial_contribution
        + customer_pain_contribution,
        6,
    )
    risk_penalty, risk_reasons = row_risk_penalty(row, local_demand_proxy)
    score_after_risk = round(max(0.0, positive_score - risk_penalty), 6)

    formula_status = (
        "formula_eligible_after_gates"
        if row["candidate_score_eligibility"] == "score_eligible"
        else "diagnostic_score_only_not_top5_eligible"
    )

    return {
        "formula_status": formula_status,
        "formula_score_created": True,
        "demand_activity_component_score_0_100": round(demand, 6),
        "competition_balance_component_score_0_100": round(competition, 6),
        "access_convenience_component_score_0_100": round(access, 6),
        "commercial_environment_component_score_0_100": round(commercial, 6),
        "customer_pain_opportunity_component_score_0_100": customer_pain,
        "demand_activity_weighted_contribution": round(demand_contribution, 6),
        "competition_balance_weighted_contribution": round(competition_contribution, 6),
        "access_convenience_weighted_contribution": round(access_contribution, 6),
        "commercial_environment_weighted_contribution": round(commercial_contribution, 6),
        "customer_pain_opportunity_weighted_contribution": customer_pain_contribution,
        "positive_component_score_configured_weighted_0_100": positive_score,
        "row_risk_penalty_points": risk_penalty,
        "internal_formula_score_after_risk_0_100": score_after_risk,
        "max_possible_score_current_components_0_100": MAX_POSSIBLE_SCORE_CURRENT_COMPONENTS,
        "disabled_component_weight_not_redistributed": True,
        "confidence_blended_into_suitability": False,
        "formula_component_reason_codes_json": json_dumps({key: sorted(set(value)) for key, value in component_reasons.items()}),
        "formula_risk_reason_codes_json": json_dumps(risk_reasons),
    }


def read_geoparquet(path: Path, label: str, required_columns: set[str]) -> Any:
    gpd, _ = require_dependencies()
    if not path.exists():
        raise ScorecardFormulaError(f"{label} is missing: {path}")
    try:
        gdf = gpd.read_parquet(path)
    except Exception as exc:
        raise ScorecardFormulaError(f"Unable to read {label} as GeoParquet: {exc}") from exc
    if "geometry" not in gdf.columns:
        raise ScorecardFormulaError(f"{label} is missing geometry column.")
    missing = sorted(required_columns - set(gdf.columns))
    if missing:
        raise ScorecardFormulaError(f"{label} is missing required columns: {', '.join(missing)}")
    if gdf.crs is None:
        gdf = gdf.set_crs(WGS84_CRS)
    elif gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs(WGS84_CRS)
    return gdf


def id_pairs(gdf: Any) -> set[tuple[str, str]]:
    return set(zip(gdf["zone_id"].astype(str), gdf["h3_index"].astype(str)))


def validate_inputs(
    feature_layer: Any,
    gate_layer: Any,
    feature_manifest: dict[str, Any],
    feature_validation: dict[str, Any],
    gate_manifest: dict[str, Any],
    gate_validation: dict[str, Any],
    issues: gates.IssueLog,
) -> dict[str, Any]:
    feature_issue_counts = feature_validation.get("issue_counts", {})
    gate_issue_counts = gate_validation.get("issue_counts", {})
    if not feature_validation.get("ok") or int(feature_issue_counts.get("blockers", 0) or 0) > 0:
        issues.add("blocker", "feature_validation_not_ok", "Feature-layer validation must be ok with 0 blockers.")
    if not gate_validation.get("ok") or int(gate_issue_counts.get("blockers", 0) or 0) > 0:
        issues.add("blocker", "gate_validation_not_ok", "Scorecard gate validation must be ok with 0 blockers.")

    if feature_layer.crs is None or feature_layer.crs.to_epsg() != 4326:
        issues.add("blocker", "feature_crs_not_epsg_4326", "Feature-layer stored geometry CRS must be EPSG:4326.")
    if gate_layer.crs is None or gate_layer.crs.to_epsg() != 4326:
        issues.add("blocker", "gate_crs_not_epsg_4326", "Gate stored geometry CRS must be EPSG:4326.")

    feature_ids = id_pairs(feature_layer)
    gate_ids = id_pairs(gate_layer)
    if len(feature_ids) != len(feature_layer):
        issues.add("blocker", "feature_ids_not_unique", "Feature-layer zone_id/h3_index pairs must be unique.")
    if len(gate_ids) != len(gate_layer):
        issues.add("blocker", "gate_ids_not_unique", "Gate zone_id/h3_index pairs must be unique.")
    if feature_ids != gate_ids:
        examples = sorted((feature_ids ^ gate_ids))[:10]
        issues.add("blocker", "feature_gate_id_mismatch", "Feature-layer and gate outputs must have the same zone_id/h3_index pairs.", [str(item) for item in examples])

    if not feature_layer["feature_layer_status"].eq("dry_run_not_scoring").all():
        issues.add("blocker", "feature_layer_status_invalid", "Feature layer must remain dry_run_not_scoring.")
    if feature_layer["scorecard_ready"].astype(bool).any():
        issues.add("blocker", "feature_scorecard_ready_true", "Feature-layer scorecard_ready must stay false.")
    if not gate_layer["scorecard_input_status"].eq("passed_with_restrictions").all():
        issues.add("blocker", "gate_input_status_not_passed", "Gate output must have passed_with_restrictions status.")
    if gate_layer["formula_scores_created"].astype(bool).any():
        issues.add("blocker", "gate_already_has_formula_scores", "Input gate output must not already contain formula scores.")
    if gate_layer["ranking_created"].astype(bool).any() or gate_layer["top5_selection_created"].astype(bool).any():
        issues.add("blocker", "gate_has_later_stage_outputs", "Input gate output must not contain ranking or top-5 selection.")
    if gate_layer["user_facing_claims_created"].astype(bool).any():
        issues.add("blocker", "gate_has_user_facing_claims", "Input gate output must not contain user-facing claims.")

    measurement = feature_manifest.get("measurement", {})
    if measurement.get("projected_measurement_crs") != METRIC_CRS:
        issues.add("blocker", "measurement_crs_not_epsg_32642", "Feature-layer measurement CRS must be EPSG:32642.")

    path_hits = (
        gates.absolute_path_hits(feature_manifest, "feature_manifest")
        + gates.absolute_path_hits(feature_validation, "feature_validation")
        + gates.absolute_path_hits(gate_manifest, "gate_manifest")
        + gates.absolute_path_hits(gate_validation, "gate_validation")
        + gates.dataframe_path_hits(feature_layer, "feature_layer")
        + gates.dataframe_path_hits(gate_layer, "gate_layer")
    )
    if path_hits:
        issues.add("blocker", "absolute_path_leak_in_formula_inputs", "Formula inputs contain real local paths.", path_hits[:10])

    return {
        "feature_validation_ok": bool(feature_validation.get("ok")) and int(feature_issue_counts.get("blockers", 0) or 0) == 0,
        "gate_validation_ok": bool(gate_validation.get("ok")) and int(gate_issue_counts.get("blockers", 0) or 0) == 0,
        "feature_gate_id_pairs_match": feature_ids == gate_ids,
        "stored_geometry_crs_epsg_4326": (
            feature_layer.crs is not None
            and feature_layer.crs.to_epsg() == 4326
            and gate_layer.crs is not None
            and gate_layer.crs.to_epsg() == 4326
        ),
        "projected_measurement_crs_epsg_32642": measurement.get("projected_measurement_crs") == METRIC_CRS,
        "path_hygiene_inputs": not path_hits,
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
        "formula_config_version": FORMULA_CONFIG_VERSION,
        "artifact_kind": "scorecard_formula_internal_dry_run",
        "wrapper_run_id": wrapper_run_id,
        "generated_at": generated_at,
        "output_artifacts": {
            "scorecard_formulas": OUTPUT_FILENAME,
            "manifest": "manifest.json",
            "validation": "validation.json",
        },
        "input_artifacts": {
            "feature_layer": gates.sanitize_artifact_ref(args.feature_layer_geoparquet),
            "feature_layer_manifest": gates.sanitize_artifact_ref(args.feature_layer_manifest_json),
            "feature_layer_validation": gates.sanitize_artifact_ref(args.feature_layer_validation_json),
            "scorecard_gates": gates.sanitize_artifact_ref(args.scorecard_gates_geoparquet),
            "scorecard_gates_manifest": gates.sanitize_artifact_ref(args.scorecard_gates_manifest_json),
            "scorecard_gates_validation": gates.sanitize_artifact_ref(args.scorecard_gates_validation_json),
        },
        "record_counts": record_counts,
        "summary_counts": summary_counts,
        "formula_config": FORMULA_CONFIG,
        "contract_refs": [ADR_0002_REF, ADR_0005_REF, GATE_QA_REF],
        "status": {
            "formula_scores_created": True,
            "ranking_created": False,
            "top5_selection_created": False,
            "recommendation_levels_created": False,
            "evidence_packet_created": False,
            "report_created": False,
            "user_facing_claims_created": False,
            "exact_public_score_created": False,
            "formula_output_qa_required_before_ranking": True,
        },
        "blocked_later_stages": [
            "ranking",
            "top5_selection",
            "geographic_deduplication",
            "evidence_packet",
            "structured_report",
            "user_facing_claims",
        ],
    }


def build_validation(manifest: dict[str, Any], output_gdf: Any, expected_rows: int, issues: gates.IssueLog) -> dict[str, Any]:
    forbidden_present = sorted(FORBIDDEN_OUTPUT_COLUMNS & set(output_gdf.columns))
    disabled_subsignals_present = sorted(DISABLED_SUBSIGNAL_SCORE_COLUMNS & set(output_gdf.columns))
    if forbidden_present:
        issues.add("blocker", "forbidden_later_stage_columns_present", "Formula output must not contain ranking/top-5/report/public display fields.", forbidden_present)
    if disabled_subsignals_present:
        issues.add("blocker", "disabled_subsignal_scores_present", "Disabled sub-signals must not be emitted as formula scores.", disabled_subsignals_present)
    if len(output_gdf) != expected_rows:
        issues.add("blocker", "formula_output_row_count_mismatch", "Formula output row count must match input gate row count.")
    if output_gdf["ranking_created"].astype(bool).any():
        issues.add("blocker", "ranking_created", "Formula output must not create ranking.")
    if output_gdf["top5_selection_created"].astype(bool).any():
        issues.add("blocker", "top5_selection_created", "Formula output must not create top-5 selection.")
    if output_gdf["recommendation_levels_created"].astype(bool).any():
        issues.add("blocker", "recommendation_levels_created", "Formula output must not create recommendation levels.")
    if output_gdf["user_facing_claims_created"].astype(bool).any():
        issues.add("blocker", "user_facing_claims_created", "Formula output must not create user-facing claims.")
    if output_gdf["exact_public_score_created"].astype(bool).any():
        issues.add("blocker", "exact_public_score_created", "Formula output must not create exact public scores.")
    if output_gdf["confidence_blended_into_suitability"].astype(bool).any():
        issues.add("blocker", "confidence_blended_into_suitability", "Confidence must remain separate from formula score.")
    if not output_gdf["disabled_component_weight_not_redistributed"].astype(bool).all():
        issues.add("blocker", "disabled_weight_redistributed", "Disabled component weight must not be redistributed.")

    score_series = pd.to_numeric(output_gdf["internal_formula_score_after_risk_0_100"], errors="coerce")
    valid_scores = score_series.dropna()
    if len(valid_scores) and ((valid_scores < 0).any() or (valid_scores > MAX_POSSIBLE_SCORE_CURRENT_COMPONENTS).any()):
        issues.add("blocker", "formula_score_out_of_expected_range", "Internal formula scores must stay within the current 0..90 configured-weight range.")

    customer_pain_non_null = output_gdf["customer_pain_opportunity_component_score_0_100"].notna().any()
    if customer_pain_non_null or pd.to_numeric(output_gdf["customer_pain_opportunity_weighted_contribution"], errors="coerce").fillna(0).ne(0).any():
        issues.add("blocker", "customer_pain_enabled_unexpectedly", "Customer pain must remain disabled with zero weighted contribution.")

    path_hits = gates.absolute_path_hits(manifest, "manifest") + gates.dataframe_path_hits(output_gdf, "scorecard_formulas")
    if path_hits:
        issues.add("blocker", "absolute_path_leak", "Real local paths are present in formula manifest or output rows.", path_hits[:10])

    issue_counts = issues.counts()
    validation = {
        "schema_version": SCHEMA_VERSION,
        "ok": issue_counts["blockers"] == 0,
        "issue_counts": issue_counts,
        "issues": issues.issues,
        "gates": {
            "output_row_count_equals_gate_rows": len(output_gdf) == expected_rows,
            "stored_geometry_crs_epsg_4326": output_gdf.crs is not None and output_gdf.crs.to_epsg() == 4326,
            "formula_scores_created": output_gdf["formula_score_created"].astype(bool).any(),
            "ranking_absent": not output_gdf["ranking_created"].astype(bool).any(),
            "top5_selection_absent": not output_gdf["top5_selection_created"].astype(bool).any(),
            "recommendation_levels_absent": not output_gdf["recommendation_levels_created"].astype(bool).any(),
            "user_facing_claims_absent": not output_gdf["user_facing_claims_created"].astype(bool).any(),
            "exact_public_score_absent": not output_gdf["exact_public_score_created"].astype(bool).any(),
            "confidence_not_blended_into_suitability": not output_gdf["confidence_blended_into_suitability"].astype(bool).any(),
            "disabled_component_weight_not_redistributed": output_gdf["disabled_component_weight_not_redistributed"].astype(bool).all(),
            "disabled_subsignal_scores_absent": not disabled_subsignals_present,
            "customer_pain_disabled": not customer_pain_non_null,
            "score_range_current_components_0_to_90": not len(valid_scores)
            or ((valid_scores >= 0).all() and (valid_scores <= MAX_POSSIBLE_SCORE_CURRENT_COMPONENTS).all()),
            "path_hygiene_manifest_and_rows": not path_hits,
            "formula_output_qa_required_before_ranking": True,
        },
    }
    validation_hits = gates.absolute_path_hits(validation, "validation")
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
        raise ScorecardFormulaError(f"{path.name} missing GeoParquet geo metadata.")


def build_scorecard_formulas(args: argparse.Namespace) -> dict[str, Any]:
    gpd, pq = require_dependencies()
    generated_at = utc_now_iso()
    wrapper_run_id = args.wrapper_run_id or f"yunusobod-scorecard-formulas-{generated_at.replace(':', '').replace('+', 'Z')}"
    output_dir = gates.output_dir_is_safe(Path(args.output_dir))

    feature_layer = read_geoparquet(Path(args.feature_layer_geoparquet), "feature layer", REQUIRED_FEATURE_COLUMNS)
    gate_layer = read_geoparquet(Path(args.scorecard_gates_geoparquet), "scorecard gates", REQUIRED_GATE_COLUMNS)
    feature_manifest = gates.read_json(Path(args.feature_layer_manifest_json), "feature-layer manifest")
    feature_validation = gates.read_json(Path(args.feature_layer_validation_json), "feature-layer validation")
    gate_manifest = gates.read_json(Path(args.scorecard_gates_manifest_json), "scorecard gates manifest")
    gate_validation = gates.read_json(Path(args.scorecard_gates_validation_json), "scorecard gates validation")

    issues = gates.IssueLog()
    input_gate_summary = validate_inputs(
        feature_layer,
        gate_layer,
        feature_manifest,
        feature_validation,
        gate_manifest,
        gate_validation,
        issues,
    )
    if issues.counts()["blockers"]:
        validation = {
            "schema_version": SCHEMA_VERSION,
            "ok": False,
            "issue_counts": issues.counts(),
            "issues": issues.issues,
            "gates": input_gate_summary,
        }
        gates.write_json(output_dir / "validation.json", validation)
        raise ScorecardFormulaError("Scorecard formula input validation failed before output; see validation.json.")

    gate_columns = [
        "zone_id",
        "h3_index",
        "scorecard_input_status",
        "candidate_score_eligibility",
        "top5_eligibility",
        "confidence_ceiling",
        "component_status_json",
        "configured_component_weights_json",
        "enabled_weight_share",
        "restricted_proxy_weight_share",
        "disabled_weight_share",
        "rank_countable_weight_share",
        "eligibility_reason_codes_json",
        "confidence_reason_codes_json",
        "risk_reason_codes_json",
        "blocked_claims_json",
        "local_yandex_capped_demand_proxy_present",
        "local_osm_poi_anchor_context_present",
        "local_demand_activity_proxy_present",
        "official_geo_social_context_top5_sufficient",
    ]
    merged = feature_layer.merge(
        gate_layer[gate_columns].copy(),
        on=["zone_id", "h3_index"],
        how="inner",
        validate="one_to_one",
        suffixes=("", "_gate"),
    )

    output_rows: list[dict[str, Any]] = []
    output_geometries: list[Any] = []
    for _, row in merged.iterrows():
        values = formula_values(row)
        output_rows.append(
            {
                "zone_id": str(row["zone_id"]),
                "h3_index": str(row["h3_index"]),
                "h3_resolution": int(row["h3_resolution"]) if pd.notna(row.get("h3_resolution")) else None,
                "district_code": str(row["district_code"]) if pd.notna(row.get("district_code")) else None,
                "anchor_lon": numeric_or_none(row.get("anchor_lon")),
                "anchor_lat": numeric_or_none(row.get("anchor_lat")),
                "candidate_clipped_area_ratio": numeric_or_none(row.get("candidate_clipped_area_ratio")),
                "boundary_edge_flag": parse_bool(row.get("boundary_edge_flag")),
                "boundary_disagreement_flag": parse_bool(row.get("boundary_disagreement_flag")),
                "boundary_disagreement_area_ratio": numeric_or_none(row.get("boundary_disagreement_area_ratio")),
                "social_context_coverage_ratio": numeric_or_none(row.get("social_context_coverage_ratio")),
                "candidate_score_eligibility": row["candidate_score_eligibility"],
                "top5_eligibility": parse_bool(row["top5_eligibility"]),
                "confidence_ceiling": row["confidence_ceiling"],
                "scorecard_input_status": row["scorecard_input_status"],
                "component_status_json": row["component_status_json"],
                "configured_component_weights_json": row["configured_component_weights_json"],
                "enabled_weight_share": numeric_or_none(row.get("enabled_weight_share")),
                "restricted_proxy_weight_share": numeric_or_none(row.get("restricted_proxy_weight_share")),
                "disabled_weight_share": numeric_or_none(row.get("disabled_weight_share")),
                "rank_countable_weight_share": numeric_or_none(row.get("rank_countable_weight_share")),
                "eligibility_reason_codes_json": row["eligibility_reason_codes_json"],
                "confidence_reason_codes_json": row["confidence_reason_codes_json"],
                "risk_reason_codes_json": row["risk_reason_codes_json"],
                "blocked_claims_json": row["blocked_claims_json"],
                "local_yandex_capped_demand_proxy_present": parse_bool(row["local_yandex_capped_demand_proxy_present"]),
                "local_osm_poi_anchor_context_present": parse_bool(row["local_osm_poi_anchor_context_present"]),
                "local_demand_activity_proxy_present": parse_bool(row["local_demand_activity_proxy_present"]),
                "yandex_capped_business_count_500m": numeric_or_none(row.get("yandex_capped_business_count_500m")),
                "osm_poi_count_500m": numeric_or_none(row.get("osm_poi_count_500m")),
                "osm_food_poi_count_500m": numeric_or_none(row.get("osm_food_poi_count_500m")),
                "formula_config_json": json_dumps(FORMULA_CONFIG),
                "ranking_created": False,
                "top5_selection_created": False,
                "recommendation_levels_created": False,
                "evidence_packet_created": False,
                "report_created": False,
                "user_facing_claims_created": False,
                "exact_public_score_created": False,
                "formula_output_qa_required_before_ranking": True,
                "ranking_allowed_before_formula_qa": False,
                **values,
            }
        )
        output_geometries.append(row.geometry)

    output_gdf = gpd.GeoDataFrame(output_rows, geometry=output_geometries, crs=WGS84_CRS)
    summary_counts = {
        "formula_eligible_rows": int(output_gdf["formula_status"].eq("formula_eligible_after_gates").sum()),
        "diagnostic_score_only_rows": int(output_gdf["formula_status"].eq("diagnostic_score_only_not_top5_eligible").sum()),
        "blocked_no_formula_rows": int(output_gdf["formula_status"].eq("blocked_no_formula").sum()),
        "formula_score_created_rows": int(output_gdf["formula_score_created"].astype(bool).sum()),
        "ranking_created_rows": int(output_gdf["ranking_created"].astype(bool).sum()),
        "top5_selection_created_rows": int(output_gdf["top5_selection_created"].astype(bool).sum()),
        "user_facing_claims_created_rows": int(output_gdf["user_facing_claims_created"].astype(bool).sum()),
    }
    score_values = pd.to_numeric(output_gdf["internal_formula_score_after_risk_0_100"], errors="coerce").dropna()
    if len(score_values):
        summary_counts.update(
            {
                "min_internal_formula_score_after_risk": float(score_values.min()),
                "median_internal_formula_score_after_risk": float(score_values.median()),
                "max_internal_formula_score_after_risk": float(score_values.max()),
            }
        )

    record_counts = {
        "input_feature_layer_rows": int(len(feature_layer)),
        "input_gate_rows": int(len(gate_layer)),
        "output_formula_rows": int(len(output_gdf)),
    }
    manifest = build_manifest(args, wrapper_run_id, generated_at, record_counts, summary_counts)
    issues.add("warning", "formula_output_internal_only", "Formula scores are internal/offline Phase 0 diagnostics, not public display scores.")
    issues.add("warning", "ranking_not_created", "Ranking, top-5 selection, deduplication, evidence packets, and reports remain absent.")
    issues.add("warning", "restricted_proxy_formula_inputs", "Most formula inputs are restricted proxy evidence, not validated production evidence.")
    issues.add("warning", "customer_pain_disabled", "Customer pain opportunity remains disabled and its weight is not redistributed.")
    issues.add("warning", "formula_output_qa_required", "Formula output requires Data QA or critique before ranking or top-5 selection.")

    validation = build_validation(manifest, output_gdf, len(gate_layer), issues)
    if not validation["ok"]:
        gates.write_json(output_dir / "validation.json", validation)
        raise ScorecardFormulaError("Scorecard formula artifact validation failed; see validation.json.")

    formula_path = output_dir / OUTPUT_FILENAME
    write_geoparquet(formula_path, output_gdf)
    if b"geo" not in (pq.read_metadata(formula_path).metadata or {}):
        raise ScorecardFormulaError("Scorecard formula output is missing GeoParquet metadata.")
    validation["artifact_readback"] = {
        "scorecard_formula_row_count": int(len(gpd.read_parquet(formula_path))),
        "scorecard_formula_geo_metadata_present": True,
    }
    gates.write_json(output_dir / "manifest.json", manifest)
    gates.write_json(output_dir / "validation.json", validation)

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
        result = build_scorecard_formulas(args)
    except ScorecardFormulaError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.print_json:
        print(json.dumps(gates.json_ready(result), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
