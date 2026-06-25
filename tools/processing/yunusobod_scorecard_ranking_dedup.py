from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from shapely.geometry import Point

if __package__ in {None, ""}:  # pragma: no cover - direct script execution path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.processing import yunusobod_scorecard_gates as gates


SCHEMA_VERSION = "yunusobod_scorecard_ranking_dedup.v0.1"
OUTPUT_FILENAME = "yunusobod_scorecard_ranking_dedup.geoparquet"

TOP_N = 5
DEDUP_MIN_DISTANCE_M = 800.0
MEASUREMENT_CRS = "EPSG:32642"
STORED_CRS = "EPSG:4326"

EXPECTED_FORMULA_ARTIFACT_KIND = "scorecard_formula_internal_dry_run"
ARTIFACT_KIND = "ranking_dedup_internal_dry_run"
RANKING_SCOPE = "offline_pilot_internal_only"

CONFIDENCE_ORDER = {"medium": 2, "low": 1, "very_low": 0}
REQUIRED_FORMULA_COLUMNS = {
    "zone_id",
    "h3_index",
    "geometry",
    "anchor_lon",
    "anchor_lat",
    "candidate_score_eligibility",
    "top5_eligibility",
    "formula_status",
    "confidence_ceiling",
    "candidate_clipped_area_ratio",
    "internal_formula_score_after_risk_0_100",
}
FALSE_LATER_STAGE_FLAGS = {
    "top5_selection_created",
    "evidence_packet_created",
    "report_created",
    "recommendation_levels_created",
    "exact_public_score_created",
    "user_facing_claims_created",
    "public_top5_selection_created",
}
OPTIONAL_FORBIDDEN_TRUE_INPUT_FLAGS = {
    "ranking_created",
    "top5_selection_created",
    "evidence_packet_created",
    "report_created",
    "recommendation_levels_created",
    "exact_public_score_created",
    "user_facing_claims_created",
}
SOURCE_COVERAGE_TIE_BREAKER_CANDIDATES = (
    "source_coverage_ratio",
    "overall_source_coverage_ratio",
    "social_context_coverage_ratio",
)


class RankingDedupError(RuntimeError):
    pass


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build Yunusobod internal/offline deterministic ranking and 800m geographic dedup artifact."
    )
    parser.add_argument("--scorecard-formulas-geoparquet", required=True)
    parser.add_argument("--scorecard-formulas-manifest-json", required=True)
    parser.add_argument("--scorecard-formulas-validation-json", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--wrapper-run-id", default=None)
    parser.add_argument("--print-json", action="store_true")
    return parser.parse_args(argv)


def require_dependencies() -> tuple[Any, Any]:
    try:
        import geopandas as gpd
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover - dependency gate for local runtime
        raise RankingDedupError("geopandas, pyarrow, pyproj, shapely, and pandas are required.") from exc
    return gpd, pq


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def numeric_or_none(value: Any) -> float | None:
    return gates.numeric_or_none(value)


def parse_bool(value: Any) -> bool:
    return gates.parse_bool(value)


def json_dumps(value: Any) -> str:
    return gates.json_dumps(value)


def read_geoparquet(path: Path) -> Any:
    gpd, _ = require_dependencies()
    if not path.exists():
        raise RankingDedupError(f"Scorecard formula GeoParquet is missing: {path}")
    try:
        layer = gpd.read_parquet(path)
    except Exception as exc:
        raise RankingDedupError(f"Unable to read scorecard formulas as GeoParquet: {exc}") from exc
    if "geometry" not in layer.columns:
        raise RankingDedupError("Scorecard formula artifact is missing geometry column.")
    return layer


def is_safe_optional_tie_breaker(layer: pd.DataFrame, column: str) -> bool:
    if column not in layer.columns:
        return False
    series = pd.to_numeric(layer[column], errors="coerce")
    return bool(series.notna().any() and not series.dropna().lt(0).any())


def selected_source_coverage_tie_breaker(layer: pd.DataFrame) -> str | None:
    for column in SOURCE_COVERAGE_TIE_BREAKER_CANDIDATES:
        if is_safe_optional_tie_breaker(layer, column):
            return column
    return None


def validate_formula_inputs(
    formula_layer: Any,
    formula_manifest: dict[str, Any],
    formula_validation: dict[str, Any],
    issues: gates.IssueLog,
) -> dict[str, Any]:
    missing_columns = sorted(REQUIRED_FORMULA_COLUMNS - set(formula_layer.columns))
    if missing_columns:
        issues.add("blocker", "missing_formula_columns", "Formula artifact is missing required ranking columns.", missing_columns)

    formula_issue_counts = formula_validation.get("issue_counts", {})
    validation_ok = bool(formula_validation.get("ok")) and int(formula_issue_counts.get("blockers", 0) or 0) == 0
    if not validation_ok:
        issues.add("blocker", "formula_validation_not_ok", "Formula validation must be ok with 0 blockers.")

    artifact_kind_ok = formula_manifest.get("artifact_kind") == EXPECTED_FORMULA_ARTIFACT_KIND
    if not artifact_kind_ok:
        issues.add(
            "blocker",
            "unexpected_formula_artifact_kind",
            "Input manifest must be the internal/offline scorecard formula artifact.",
            [str(formula_manifest.get("artifact_kind"))],
        )

    if "zone_id" in formula_layer and (formula_layer["zone_id"].isna().any() or formula_layer["zone_id"].duplicated().any()):
        issues.add("blocker", "zone_id_not_unique", "Formula zone_id must be non-null and unique.")
    if "h3_index" in formula_layer and (formula_layer["h3_index"].isna().any() or formula_layer["h3_index"].duplicated().any()):
        issues.add("blocker", "h3_index_not_unique", "Formula h3_index must be non-null and unique.")

    stored_crs_ok = formula_layer.crs is not None and formula_layer.crs.to_epsg() == 4326
    if not stored_crs_ok:
        issues.add("blocker", "stored_geometry_crs_not_epsg_4326", "Formula stored geometry CRS must be EPSG:4326.")

    if not missing_columns:
        invalid_anchor_rows: list[str] = []
        for _, row in formula_layer.iterrows():
            lon = numeric_or_none(row.get("anchor_lon"))
            lat = numeric_or_none(row.get("anchor_lat"))
            if lon is None or lat is None or not (-180.0 <= lon <= 180.0) or not (-90.0 <= lat <= 90.0):
                invalid_anchor_rows.append(str(row.get("zone_id")))
        if invalid_anchor_rows:
            issues.add(
                "blocker",
                "invalid_anchor_lon_lat",
                "All formula rows must carry valid anchor_lon/anchor_lat; centroids are not recomputed.",
                invalid_anchor_rows[:10],
            )

        if formula_layer["formula_status"].eq("diagnostic_score_only_not_top5_eligible").any():
            diagnostic_selected = formula_layer[
                formula_layer["formula_status"].eq("diagnostic_score_only_not_top5_eligible")
                & formula_layer["top5_eligibility"].map(parse_bool)
            ]
            if len(diagnostic_selected):
                issues.add("blocker", "diagnostic_rows_top5_eligible", "Diagnostic-only formula rows must not be top-5 eligible.")

        for flag in OPTIONAL_FORBIDDEN_TRUE_INPUT_FLAGS:
            if flag in formula_layer.columns and formula_layer[flag].map(parse_bool).any():
                issues.add("blocker", f"input_{flag}_true", f"Input formula artifact already has {flag}=true.")

        eligible = formula_layer.apply(eligible_for_ranking, axis=1)
        eligible_scores = pd.to_numeric(formula_layer.loc[eligible, "internal_formula_score_after_risk_0_100"], errors="coerce")
        if eligible_scores.isna().any():
            examples = formula_layer.loc[eligible].loc[eligible_scores.isna(), "zone_id"].astype(str).head(10).tolist()
            issues.add("blocker", "eligible_formula_score_missing", "Ranking-eligible formula rows must have numeric formula scores.", examples)

    manifest_counts = formula_manifest.get("record_counts", {})
    output_formula_rows = manifest_counts.get("output_formula_rows")
    row_count_matches = output_formula_rows is None or int(output_formula_rows) == len(formula_layer)
    if not row_count_matches:
        issues.add("blocker", "formula_row_count_mismatch", "Formula rows must match manifest output_formula_rows.")

    path_hits = (
        gates.absolute_path_hits(formula_manifest, "formula_manifest")
        + gates.absolute_path_hits(formula_validation, "formula_validation")
        + gates.dataframe_path_hits(formula_layer, "scorecard_formulas")
    )
    if path_hits:
        issues.add("blocker", "absolute_path_leak_in_formula_inputs", "Formula inputs contain real local paths.", path_hits[:10])

    return {
        "formula_validation_ok": validation_ok,
        "formula_artifact_kind_ok": artifact_kind_ok,
        "row_count_matches_manifest": row_count_matches,
        "zone_id_unique_non_null": "zone_id" in formula_layer and not formula_layer["zone_id"].isna().any() and not formula_layer["zone_id"].duplicated().any(),
        "h3_index_unique_non_null": "h3_index" in formula_layer and not formula_layer["h3_index"].isna().any() and not formula_layer["h3_index"].duplicated().any(),
        "stored_geometry_crs_epsg_4326": stored_crs_ok,
        "required_columns_present": not missing_columns,
        "path_hygiene_inputs": not path_hits,
    }


def eligible_for_ranking(row: pd.Series) -> bool:
    return (
        str(row.get("formula_status")) == "formula_eligible_after_gates"
        and parse_bool(row.get("top5_eligibility"))
        and str(row.get("formula_status")) != "diagnostic_score_only_not_top5_eligible"
        and str(row.get("formula_status")) != "blocked_no_formula"
    )


def rank_pool(layer: pd.DataFrame, coverage_column: str | None) -> pd.DataFrame:
    pool = layer[layer["_ranking_pool_eligible"]].copy()
    pool["_score_sort"] = pd.to_numeric(pool["internal_formula_score_after_risk_0_100"], errors="coerce")
    pool["_confidence_sort"] = pool["confidence_ceiling"].map(CONFIDENCE_ORDER).fillna(-1).astype(int)
    pool["_clipped_sort"] = pd.to_numeric(pool["candidate_clipped_area_ratio"], errors="coerce").fillna(-1.0)
    if coverage_column is not None:
        pool["_coverage_sort"] = pd.to_numeric(pool[coverage_column], errors="coerce").fillna(-1.0)
    else:
        pool["_coverage_sort"] = 0.0
    pool["_zone_sort"] = pool["zone_id"].astype(str)
    pool = pool.sort_values(
        by=["_score_sort", "_confidence_sort", "_clipped_sort", "_coverage_sort", "_zone_sort"],
        ascending=[False, False, False, False, True],
        kind="mergesort",
    )
    pool["pre_dedup_rank_internal"] = range(1, len(pool) + 1)
    return pool


def projected_anchor_points(layer: pd.DataFrame) -> dict[str, Any]:
    gpd, _ = require_dependencies()
    anchor_gdf = gpd.GeoDataFrame(
        {"zone_id": layer["zone_id"].astype(str).tolist()},
        geometry=[Point(float(row.anchor_lon), float(row.anchor_lat)) for row in layer.itertuples(index=False)],
        crs=STORED_CRS,
    ).to_crs(MEASUREMENT_CRS)
    return dict(zip(anchor_gdf["zone_id"], anchor_gdf.geometry, strict=True))


def min_distance_to_prior(zone_id: str, prior_zone_ids: list[str], anchor_points: dict[str, Any]) -> tuple[str | None, float | None]:
    if not prior_zone_ids:
        return None, None
    current = anchor_points[zone_id]
    distances = [(prior_id, float(current.distance(anchor_points[prior_id]))) for prior_id in prior_zone_ids]
    nearest_zone, nearest_distance = min(distances, key=lambda item: (item[1], item[0]))
    return nearest_zone, round(nearest_distance, 6)


def deduplicate(pool: pd.DataFrame, anchor_points: dict[str, Any]) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {}
    accepted_zone_ids: list[str] = []
    prior_pool_zone_ids: list[str] = []

    for row in pool.itertuples(index=False):
        zone_id = str(row.zone_id)
        pre_rank = int(row.pre_dedup_rank_internal)
        nearest_higher_zone, nearest_higher_distance = min_distance_to_prior(zone_id, prior_pool_zone_ids, anchor_points)
        nearest_accepted_zone, nearest_accepted_distance = min_distance_to_prior(zone_id, accepted_zone_ids, anchor_points)

        if len(accepted_zone_ids) >= TOP_N:
            status = "eligible_not_selected_after_limit"
            selected = False
            dedup_rank = None
            deduped_by_zone_id = None
            deduped_by_pre_rank = None
            suppression_reasons = ["top_n_limit_reached"]
        elif nearest_accepted_distance is not None and nearest_accepted_distance < DEDUP_MIN_DISTANCE_M:
            status = "suppressed_near_duplicate"
            selected = False
            dedup_rank = None
            deduped_by_zone_id = nearest_accepted_zone
            deduped_by_pre_rank = int(results[nearest_accepted_zone]["pre_dedup_rank_internal"]) if nearest_accepted_zone else None
            suppression_reasons = ["distance_to_accepted_zone_below_800m"]
        else:
            accepted_zone_ids.append(zone_id)
            status = "accepted_internal_top_zone"
            selected = True
            dedup_rank = len(accepted_zone_ids)
            deduped_by_zone_id = None
            deduped_by_pre_rank = None
            suppression_reasons = [] if dedup_rank > 1 else ["first_eligible_candidate_accepted"]

        results[zone_id] = {
            "pre_dedup_rank_internal": pre_rank,
            "dedup_rank_internal": dedup_rank,
            "selected_internal_top_zone": selected,
            "dedup_selection_status": status,
            "nearest_accepted_zone_id": nearest_accepted_zone,
            "nearest_accepted_distance_m": nearest_accepted_distance,
            "deduped_by_zone_id": deduped_by_zone_id,
            "deduped_by_pre_dedup_rank": deduped_by_pre_rank,
            "min_distance_to_any_higher_scored_candidate_m": nearest_higher_distance,
            "nearest_higher_scored_candidate_zone_id": nearest_higher_zone,
            "suppression_reason_codes_json": json_dumps(suppression_reasons),
        }
        prior_pool_zone_ids.append(zone_id)

    return results


def excluded_status(row: pd.Series) -> tuple[str, list[str]]:
    formula_status = str(row.get("formula_status"))
    if formula_status == "blocked_no_formula" or str(row.get("candidate_score_eligibility")) == "blocked":
        return "blocked", ["blocked_no_formula_or_gate_blocked"]
    return "diagnostic_excluded", ["not_in_hard_ranking_pool", f"formula_status_{formula_status}"]


def tie_breaker_trace(row: pd.Series, coverage_column: str | None, eligible: bool) -> str:
    trace = {
        "ranking_pool_eligible": eligible,
        "score_desc": numeric_or_none(row.get("internal_formula_score_after_risk_0_100")),
        "confidence_ceiling_order": CONFIDENCE_ORDER.get(str(row.get("confidence_ceiling")), -1),
        "candidate_clipped_area_ratio_desc": numeric_or_none(row.get("candidate_clipped_area_ratio")),
        "source_coverage_tie_breaker_column": coverage_column,
        "source_coverage_tie_breaker_value_desc": numeric_or_none(row.get(coverage_column)) if coverage_column else None,
        "zone_id_asc": str(row.get("zone_id")),
    }
    return json_dumps(trace)


def output_row(row: pd.Series, dedup_values: dict[str, Any], coverage_column: str | None, eligible: bool) -> dict[str, Any]:
    payload = {
        "zone_id": str(row["zone_id"]),
        "h3_index": str(row["h3_index"]),
        "anchor_lon": numeric_or_none(row.get("anchor_lon")),
        "anchor_lat": numeric_or_none(row.get("anchor_lat")),
        "anchor_method": "input_anchor_lon_lat",
        "candidate_score_eligibility": row.get("candidate_score_eligibility"),
        "top5_eligibility": parse_bool(row.get("top5_eligibility")),
        "formula_status": row.get("formula_status"),
        "confidence_ceiling": row.get("confidence_ceiling"),
        "internal_formula_score_after_risk_0_100": numeric_or_none(row.get("internal_formula_score_after_risk_0_100")),
        "pre_dedup_rank_internal": dedup_values.get("pre_dedup_rank_internal"),
        "dedup_rank_internal": dedup_values.get("dedup_rank_internal"),
        "selected_internal_top_zone": bool(dedup_values.get("selected_internal_top_zone", False)),
        "dedup_selection_status": dedup_values["dedup_selection_status"],
        "nearest_accepted_zone_id": dedup_values.get("nearest_accepted_zone_id"),
        "nearest_accepted_distance_m": dedup_values.get("nearest_accepted_distance_m"),
        "deduped_by_zone_id": dedup_values.get("deduped_by_zone_id"),
        "deduped_by_pre_dedup_rank": dedup_values.get("deduped_by_pre_dedup_rank"),
        "min_distance_to_any_higher_scored_candidate_m": dedup_values.get("min_distance_to_any_higher_scored_candidate_m"),
        "suppression_reason_codes_json": dedup_values["suppression_reason_codes_json"],
        "rank_tie_breaker_trace_json": tie_breaker_trace(row, coverage_column, eligible),
        "ranking_created": True,
        "deduplication_created": True,
        "internal_top_zone_selection_created": True,
        "top5_selection_created": False,
        "evidence_packet_created": False,
        "report_created": False,
        "recommendation_levels_created": False,
        "exact_public_score_created": False,
        "user_facing_claims_created": False,
        "public_top5_selection_created": False,
        "ranking_scope": RANKING_SCOPE,
        "dedup_min_distance_m": DEDUP_MIN_DISTANCE_M,
        "measurement_crs": MEASUREMENT_CRS,
        "stored_crs": STORED_CRS,
    }
    for optional_column in ("risk_reason_codes_json", "blocked_claims_json"):
        if optional_column in row.index:
            payload[optional_column] = row.get(optional_column)
    return payload


def build_manifest(
    args: argparse.Namespace,
    wrapper_run_id: str,
    generated_at: str,
    record_counts: dict[str, Any],
    summary_counts: dict[str, Any],
    coverage_column: str | None,
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_kind": ARTIFACT_KIND,
        "ranking_scope": RANKING_SCOPE,
        "wrapper_run_id": wrapper_run_id,
        "generated_at": generated_at,
        "output_artifacts": {
            "ranking_dedup": OUTPUT_FILENAME,
            "manifest": "manifest.json",
            "validation": "validation.json",
        },
        "input_artifacts": {
            "scorecard_formulas": gates.sanitize_artifact_ref(args.scorecard_formulas_geoparquet),
            "scorecard_formulas_manifest": gates.sanitize_artifact_ref(args.scorecard_formulas_manifest_json),
            "scorecard_formulas_validation": gates.sanitize_artifact_ref(args.scorecard_formulas_validation_json),
        },
        "record_counts": record_counts,
        "summary_counts": summary_counts,
        "ranking_config": {
            "top_n": TOP_N,
            "dedup_min_distance_m": DEDUP_MIN_DISTANCE_M,
            "measurement_crs": MEASUREMENT_CRS,
            "stored_crs": STORED_CRS,
            "source_coverage_tie_breaker_column": coverage_column,
            "sort_order": [
                "internal_formula_score_after_risk_0_100_desc",
                "confidence_ceiling_medium_low_very_low",
                "candidate_clipped_area_ratio_desc",
                "safe_source_coverage_proxy_desc_if_present",
                "zone_id_asc",
            ],
        },
        "status": {
            "ranking_created": True,
            "deduplication_created": True,
            "internal_top_zone_selection_created": True,
            "top5_selection_created": False,
            "evidence_packet_created": False,
            "report_created": False,
            "recommendation_levels_created": False,
            "exact_public_score_created": False,
            "user_facing_claims_created": False,
            "public_top5_selection_created": False,
        },
    }


def build_validation(manifest: dict[str, Any], output_gdf: Any, expected_rows: int, issues: gates.IssueLog) -> dict[str, Any]:
    selected = output_gdf[output_gdf["selected_internal_top_zone"].map(parse_bool)]
    diagnostic_selected = selected[selected["formula_status"].eq("diagnostic_score_only_not_top5_eligible")]
    if len(diagnostic_selected):
        issues.add("blocker", "diagnostic_row_selected", "Diagnostic-only rows must never be selected.", diagnostic_selected["zone_id"].astype(str).tolist())

    if len(selected) < TOP_N:
        issues.add("warning", "fewer_than_5_accepted_zones", "Fewer than 5 zones were accepted after 800m deduplication.")
    if len(selected) < 3:
        issues.add("blocker", "fewer_than_3_accepted_zones", "Fewer than 3 accepted zones makes this ranking/dedup artifact invalid.")

    if len(output_gdf) != expected_rows:
        issues.add("blocker", "ranking_output_row_count_mismatch", "Ranking output row count must preserve every formula row.")

    for flag in FALSE_LATER_STAGE_FLAGS:
        if output_gdf[flag].map(parse_bool).any():
            issues.add("blocker", f"{flag}_true", f"{flag} must remain false in the ranking/dedup artifact.")
        if manifest.get("status", {}).get(flag) is True:
            issues.add("blocker", f"manifest_{flag}_true", f"Manifest status {flag} must remain false.")

    selected_distances = pd.to_numeric(selected["nearest_accepted_distance_m"], errors="coerce").dropna()
    if len(selected_distances) and selected_distances.lt(DEDUP_MIN_DISTANCE_M).any():
        issues.add("blocker", "accepted_zones_too_close", "Accepted internal top zones must be at least 800m apart.")

    path_hits = gates.absolute_path_hits(manifest, "manifest") + gates.dataframe_path_hits(output_gdf, "ranking_dedup")
    if path_hits:
        issues.add("blocker", "absolute_path_leak", "Real local paths are present in ranking manifest or rows.", path_hits[:10])

    issues.add("warning", "ranking_dedup_internal_only", "Ranking/deduplication is internal/offline only and not a user-facing recommendation.")
    issues.add("warning", "later_stage_outputs_absent", "Evidence packets, reports, recommendation levels, exact public scores, and user-facing claims remain absent.")

    issue_counts = issues.counts()
    validation = {
        "schema_version": SCHEMA_VERSION,
        "ok": issue_counts["blockers"] == 0,
        "issue_counts": issue_counts,
        "issues": issues.issues,
        "gates": {
            "output_row_count_equals_formula_rows": len(output_gdf) == expected_rows,
            "stored_geometry_crs_epsg_4326": output_gdf.crs is not None and output_gdf.crs.to_epsg() == 4326,
            "diagnostic_rows_not_selected": len(diagnostic_selected) == 0,
            "accepted_count_at_least_3": len(selected) >= 3,
            "accepted_count_at_most_top_n": len(selected) <= TOP_N,
            "accepted_zones_projected_distance_ge_800m": not len(selected_distances) or not selected_distances.lt(DEDUP_MIN_DISTANCE_M).any(),
            "evidence_report_user_facing_public_flags_absent": not any(
                output_gdf[flag].map(parse_bool).any() for flag in FALSE_LATER_STAGE_FLAGS
            ),
            "path_hygiene_manifest_and_rows": not path_hits,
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
        raise RankingDedupError(f"{path.name} missing GeoParquet geo metadata.")


def build_ranking_dedup(args: argparse.Namespace) -> dict[str, Any]:
    gpd, pq = require_dependencies()
    generated_at = utc_now_iso()
    wrapper_run_id = args.wrapper_run_id or f"yunusobod-scorecard-ranking-dedup-{generated_at.replace(':', '').replace('+', 'Z')}"
    output_dir = gates.output_dir_is_safe(Path(args.output_dir))

    formula_layer = read_geoparquet(Path(args.scorecard_formulas_geoparquet))
    formula_manifest = gates.read_json(Path(args.scorecard_formulas_manifest_json), "scorecard formula manifest")
    formula_validation = gates.read_json(Path(args.scorecard_formulas_validation_json), "scorecard formula validation")

    issues = gates.IssueLog()
    input_summary = validate_formula_inputs(formula_layer, formula_manifest, formula_validation, issues)
    if issues.counts()["blockers"]:
        validation = {
            "schema_version": SCHEMA_VERSION,
            "ok": False,
            "issue_counts": issues.counts(),
            "issues": issues.issues,
            "gates": input_summary,
        }
        gates.write_json(output_dir / "validation.json", validation)
        raise RankingDedupError("Ranking/dedup input validation failed before output; see validation.json.")

    layer = formula_layer.copy()
    layer["_ranking_pool_eligible"] = layer.apply(eligible_for_ranking, axis=1)
    coverage_column = selected_source_coverage_tie_breaker(layer)
    ranked_pool = rank_pool(layer, coverage_column)
    anchor_points = projected_anchor_points(ranked_pool) if len(ranked_pool) else {}
    dedup_results = deduplicate(ranked_pool, anchor_points)

    output_rows: list[dict[str, Any]] = []
    output_geometries: list[Any] = []
    for _, row in layer.iterrows():
        zone_id = str(row["zone_id"])
        eligible = bool(row["_ranking_pool_eligible"])
        if zone_id in dedup_results:
            dedup_values = dedup_results[zone_id]
        else:
            status, reasons = excluded_status(row)
            dedup_values = {
                "pre_dedup_rank_internal": None,
                "dedup_rank_internal": None,
                "selected_internal_top_zone": False,
                "dedup_selection_status": status,
                "nearest_accepted_zone_id": None,
                "nearest_accepted_distance_m": None,
                "deduped_by_zone_id": None,
                "deduped_by_pre_dedup_rank": None,
                "min_distance_to_any_higher_scored_candidate_m": None,
                "suppression_reason_codes_json": json_dumps(reasons),
            }
        output_rows.append(output_row(row, dedup_values, coverage_column, eligible))
        output_geometries.append(row.geometry)

    output_gdf = gpd.GeoDataFrame(output_rows, geometry=output_geometries, crs=STORED_CRS)
    accepted_count = int(output_gdf["selected_internal_top_zone"].map(parse_bool).sum())
    record_counts = {
        "input_formula_rows": int(len(formula_layer)),
        "output_ranking_rows": int(len(output_gdf)),
        "eligible_ranking_pool_rows": int(layer["_ranking_pool_eligible"].sum()),
        "diagnostic_excluded_rows": int(output_gdf["dedup_selection_status"].eq("diagnostic_excluded").sum()),
        "blocked_rows": int(output_gdf["dedup_selection_status"].eq("blocked").sum()),
        "accepted_internal_top_zone_rows": accepted_count,
        "suppressed_near_duplicate_rows": int(output_gdf["dedup_selection_status"].eq("suppressed_near_duplicate").sum()),
        "eligible_not_selected_after_limit_rows": int(output_gdf["dedup_selection_status"].eq("eligible_not_selected_after_limit").sum()),
    }
    summary_counts = {
        **record_counts,
        "top_n": TOP_N,
        "dedup_min_distance_m": DEDUP_MIN_DISTANCE_M,
    }
    manifest = build_manifest(args, wrapper_run_id, generated_at, record_counts, summary_counts, coverage_column)
    validation = build_validation(manifest, output_gdf, len(formula_layer), issues)
    if not validation["ok"]:
        gates.write_json(output_dir / "validation.json", validation)
        raise RankingDedupError("Ranking/dedup artifact validation failed; see validation.json.")

    ranking_path = output_dir / OUTPUT_FILENAME
    write_geoparquet(ranking_path, output_gdf)
    if b"geo" not in (pq.read_metadata(ranking_path).metadata or {}):
        raise RankingDedupError("Ranking/dedup output is missing GeoParquet metadata.")
    validation["artifact_readback"] = {
        "ranking_dedup_row_count": int(len(gpd.read_parquet(ranking_path))),
        "ranking_dedup_geo_metadata_present": True,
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
        result = build_ranking_dedup(args)
    except RankingDedupError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.print_json:
        print(json.dumps(gates.json_ready(result), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
