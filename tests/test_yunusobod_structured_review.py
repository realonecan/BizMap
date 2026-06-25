from __future__ import annotations

import json
from pathlib import Path

from tools.processing import yunusobod_structured_review as review


def compact_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def all_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from all_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from all_strings(item)


def component_evidence() -> dict:
    return {
        "demand_activity": {
            "status": "restricted_proxy",
            "component_score_0_100": 80.0,
            "weighted_contribution": 24.0,
            "reason_codes": ["restricted_proxy_component", "capped_yandex_density_proxy"],
            "caveats": ["limited_proxy_evidence_only", "capped_yandex_counts_are_not_exhaustive_measured_demand"],
        },
        "competition_balance": {
            "status": "restricted_proxy",
            "component_score_0_100": 78.0,
            "weighted_contribution": 19.5,
            "reason_codes": [
                "restricted_proxy_component",
                "competition_proxy_not_exhaustive",
                "direct_saturation_disabled_missing_taxonomy",
                "chain_taxonomy_disabled",
            ],
            "caveats": ["competition_proxy_not_exhaustive", "osm_and_yandex_food_counts_not_merged"],
        },
        "access_convenience": {
            "status": "restricted_proxy",
            "component_score_0_100": 76.0,
            "weighted_contribution": 19.0,
            "reason_codes": ["restricted_proxy_component", "osm_access_proxy_only"],
            "caveats": ["osm_access_fields_are_proxy_only", "walkability_parking_travel_time_claims_blocked"],
        },
        "commercial_environment": {
            "status": "restricted_proxy",
            "component_score_0_100": 70.0,
            "weighted_contribution": 7.0,
            "reason_codes": ["restricted_proxy_component", "building_footprint_proxy"],
            "caveats": ["building_and_poi_context_are_proxy_only", "field_verification_required"],
        },
        "customer_pain_opportunity": {
            "status": "disabled",
            "component_score_0_100": None,
            "weighted_contribution": 0.0,
            "reason_codes": ["review_pain_disabled_capped_reviews_parser_join_only"],
            "caveats": ["customer_pain_disabled", "review_freshness_and_sentiment_disabled"],
        },
    }


def packet(zone_num: int, *, confidence: str = "medium") -> dict:
    return {
        "zone_id": f"zone-{zone_num}",
        "h3_index": f"h3-{zone_num}",
        "dedup_rank_internal": zone_num,
        "pre_dedup_rank_internal": zone_num,
        "anchor_lon": 69.24 + zone_num * 0.01,
        "anchor_lat": 41.33,
        "confidence_ceiling": confidence,
        "score_band_internal": "strong_internal_proxy_band",
        "internal_diagnostics": {
            "internal_formula_score_after_risk_0_100": 90.0 - zone_num,
            "component_scores_0_100": {"demand_activity": 80.0},
            "component_contributions": {"demand_activity": 24.0},
        },
        "component_evidence": component_evidence(),
        "source_proxy_snapshot": {
            "yandex_capped_business_count_500m": 4 + zone_num,
            "osm_poi_count_500m": 50 + zone_num,
            "osm_food_poi_count_500m": 5 + zone_num,
            "local_yandex_capped_demand_proxy_present": True,
            "local_osm_poi_anchor_context_present": True,
            "local_demand_activity_proxy_present": True,
            "social_context_coverage_ratio": 1.0,
            "candidate_clipped_area_ratio": 1.0,
            "boundary_edge_flag": False,
            "boundary_disagreement_flag": False,
        },
        "confidence_reason_codes": ["capped_yandex_restricted_proxy", "osm_proxy_only"],
        "risk_reason_codes": [
            "source_use_unresolved",
            "capped_yandex_restricted_proxy",
            "osm_proxy_only",
            "competition_proxy_not_exhaustive",
            "source_use_unresolved_blocks_claims_only",
        ],
        "blocked_claims": [
            "source_use_unresolved",
            "exact_public_score_blocked",
            "production_claims_blocked",
            "source_use_safe_claims_blocked",
            "access_walkability_parking_claims_blocked",
            "competitor_saturation_claims_blocked",
            "review_pain_claims_blocked",
            "chain_pressure_claims_blocked",
            "attendance_activity_claims_blocked",
        ],
        "eligibility_reason_codes": ["top5_eligible_after_gates", "local_yandex_capped_demand_proxy_present"],
        "llm_instruction_guardrails": {
            "must_not_call_it_guaranteed": True,
            "must_not_call_it_best": True,
            "must_not_call_it_profitable": True,
            "must_mention_limited_proxy_evidence": True,
            "must_include_offline_validation_if_later_rendered": True,
        },
    }


def evidence_artifact() -> dict:
    packets = [packet(i, confidence="low" if i == 4 else "medium") for i in range(1, 6)]
    return {
        "schema_version": "yunusobod_scorecard_evidence_packets.v0.1",
        "artifact_kind": "evidence_packet_internal_dry_run",
        "packet_scope": "offline_pilot_internal_only",
        "generated_at": "2026-06-25T00:00:00+00:00",
        "wrapper_run_id": "unit-test-evidence",
        "district_code": "1726266",
        "profile": "quick_service_eatery_phase0",
        "selected_zone_count": 5,
        "public_claims_allowed": False,
        "exact_public_scores_allowed": False,
        "report_generation_allowed": False,
        "llm_must_not_rank": True,
        "llm_must_not_create_new_facts": True,
        "llm_must_preserve_caveats": True,
        "evidence_packet_created": True,
        "report_created": False,
        "report_text_created": False,
        "llm_report_created": False,
        "user_facing_claims_created": False,
        "public_top5_selection_created": False,
        "top5_selection_created": False,
        "exact_public_score_created": False,
        "recommendation_levels_created": False,
        "global_guardrails": {
            "source_use_unresolved": True,
            "capped_yandex_caveat": "Yandex-like counts are capped/prototype proxy signals, not exhaustive measured demand or competition.",
            "osm_proxy_caveat": "OSM/access fields are proxy-only context and absence must not be interpreted as real-world absence.",
            "disabled_signals": ["direct_saturation", "chain_pressure", "review_pain"],
            "no_revenue_or_success_prediction": True,
            "field_verification_required": True,
            "offline_validation_required_before_any_rendered_report": True,
        },
        "packets": packets,
    }


def write_inputs(tmp_path: Path, evidence: dict | None = None, validation_ok: bool = True) -> dict[str, Path]:
    evidence = evidence or evidence_artifact()
    paths = {
        "evidence": tmp_path / "yunusobod_scorecard_evidence_packets.json",
        "manifest": tmp_path / "manifest.json",
        "validation": tmp_path / "validation.json",
    }
    paths["evidence"].write_text(json.dumps(evidence, ensure_ascii=False), encoding="utf-8")
    paths["manifest"].write_text(
        json.dumps(
            {
                "schema_version": "yunusobod_scorecard_evidence_packets.v0.1",
                "artifact_kind": "evidence_packet_internal_dry_run",
                "record_counts": {"output_packet_rows": len(evidence.get("packets", []))},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    paths["validation"].write_text(
        json.dumps(
            {
                "schema_version": "yunusobod_scorecard_evidence_packets.v0.1",
                "ok": validation_ok,
                "issue_counts": {"blockers": 0 if validation_ok else 1, "warnings": 0, "info": 0},
                "issues": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return paths


def run_tool(tmp_path: Path, paths: dict[str, Path], *, expect_ok: bool = True) -> Path:
    output_dir = tmp_path / "structured_review"
    code = review.main(
        [
            "--evidence-packets-json",
            str(paths["evidence"]),
            "--evidence-packets-manifest-json",
            str(paths["manifest"]),
            "--evidence-packets-validation-json",
            str(paths["validation"]),
            "--output-dir",
            str(output_dir),
            "--wrapper-run-id",
            "unit-test-structured-review",
        ]
    )
    assert code == (0 if expect_ok else 1)
    return output_dir


def load_success(tmp_path: Path) -> tuple[dict, dict, dict]:
    evidence = evidence_artifact()
    output_dir = run_tool(tmp_path, write_inputs(tmp_path, evidence))
    artifact = json.loads((output_dir / "yunusobod_structured_review.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    return evidence, artifact, validation


def test_writes_success_artifact_shape_and_propagates_codes_without_scores_or_prose(tmp_path: Path) -> None:
    evidence, artifact, validation = load_success(tmp_path)

    assert validation["ok"] is True
    assert artifact["schema_version"] == review.SCHEMA_VERSION
    assert artifact["artifact_kind"] == "structured_review_internal_dry_run"
    assert artifact["status"] == "ready_for_internal_review"
    assert set(artifact) == review.SUCCESS_TOP_LEVEL_FIELDS
    assert artifact["language_policy"] == "ru_phrase_ids_only_no_report_prose"
    assert artifact["status_flags"]["structured_review_created"] is True
    for flag in review.SUCCESS_FALSE_FLAGS:
        assert artifact["status_flags"][flag] is False

    assert artifact["propagated_input_guardrails"] == review.INPUT_GUARDRAIL_VALUES
    assert artifact["propagated_guardrails"]["global_guardrails"] == evidence["global_guardrails"]
    assert [zone["dedup_rank_internal"] for zone in artifact["selected_internal_zones"]] == [1, 2, 3, 4, 5]
    selected_zone_json = compact_json(artifact["selected_internal_zones"])
    assert "internal_diagnostics" not in selected_zone_json
    assert "internal_formula_score_after_risk_0_100" not in selected_zone_json
    assert "component_score_0_100" not in selected_zone_json

    first_zone = artifact["selected_internal_zones"][0]
    first_packet = evidence["packets"][0]
    assert first_zone["blocked_claims"] == first_packet["blocked_claims"]
    assert first_zone["risk_reason_codes"] == first_packet["risk_reason_codes"]
    assert first_zone["llm_instruction_guardrails"] == first_packet["llm_instruction_guardrails"]
    assert artifact["blocked_claims"]["packet_claims_by_zone"]["zone-1"] == first_packet["blocked_claims"]
    assert set(review.REPORT_STAGE_BLOCKED_CLAIMS) <= set(artifact["blocked_claims"]["global_claims"])
    assert artifact["comparative_issue_code_summary"]["blocked_claim_codes"]["source_use_unresolved"] == [
        "zone-1",
        "zone-2",
        "zone-3",
        "zone-4",
        "zone-5",
    ]
    assert artifact["component_issue_code_summary"]["components"]["customer_pain_opportunity"]["statuses"]["disabled"] == [
        "zone-1",
        "zone-2",
        "zone-3",
        "zone-4",
        "zone-5",
    ]
    assert validation["gates"]["overall_confidence_ceiling"] == "low"
    assert validation["gates"]["confidence_upgraded"] is False


def test_changed_required_input_guardrail_writes_blocked_error_without_selected_zones(tmp_path: Path) -> None:
    evidence = evidence_artifact()
    evidence["llm_must_not_create_new_facts"] = False
    output_dir = run_tool(tmp_path, write_inputs(tmp_path, evidence), expect_ok=False)

    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    failure = json.loads((output_dir / "yunusobod_structured_review.json").read_text(encoding="utf-8"))
    assert validation["ok"] is False
    assert any(issue["code"] == "input_guardrail_llm_must_not_create_new_facts_invalid" for issue in validation["issues"])
    assert failure["status"] == "blocked_internal_error"
    assert "selected_internal_zones" not in failure
    assert failure["status_flags"]["structured_review_created"] is False
    for flag in review.SUCCESS_FALSE_FLAGS:
        assert failure["status_flags"][flag] is False


def test_moved_or_missing_risk_and_blocked_codes_fail_path_specific_validator(tmp_path: Path) -> None:
    evidence, artifact, _ = load_success(tmp_path)
    artifact["selected_internal_zones"][0]["blocked_claims"].append("capped_yandex_restricted_proxy")
    artifact["selected_internal_zones"][0]["risk_reason_codes"] = []
    artifact["blocked_claims"]["packet_claims_by_zone"]["zone-1"] = []

    validation = review.validate_structured_review_contract(artifact, evidence)
    codes = {issue["code"] for issue in validation["issues"]}
    assert validation["ok"] is False
    assert "selected_zone_blocked_claims_not_preserved" in codes
    assert "selected_zone_risk_reason_codes_not_preserved" in codes
    assert "blocked_claims_not_preserved" in codes


def test_forbidden_exact_score_leakage_and_forbidden_field_fail_validator(tmp_path: Path) -> None:
    evidence, artifact, _ = load_success(tmp_path)
    artifact["zones"] = []
    artifact["selected_internal_zones"][0]["internal_formula_score_after_risk_0_100"] = 88.1

    validation = review.validate_structured_review_contract(artifact, evidence)
    codes = {issue["code"] for issue in validation["issues"]}
    assert validation["ok"] is False
    assert "forbidden_top_level_field_present" in codes
    assert "forbidden_field_present" in codes
    assert "selected_zone_fields_invalid" in codes


def test_generated_free_text_outside_global_guardrails_fails_validator(tmp_path: Path) -> None:
    evidence, artifact, _ = load_success(tmp_path)
    artifact["selected_internal_zones"][0]["generated_summary"] = "This generated public sentence is forbidden."

    validation = review.validate_structured_review_contract(artifact, evidence)
    codes = {issue["code"] for issue in validation["issues"]}
    assert validation["ok"] is False
    assert "free_text_outside_allowed_path" in codes
    assert "selected_zone_fields_invalid" in codes


def test_confidence_upgrade_fails_validator(tmp_path: Path) -> None:
    evidence, artifact, _ = load_success(tmp_path)
    artifact["selected_internal_zones"][3]["confidence_ceiling"] = "high"

    validation = review.validate_structured_review_contract(artifact, evidence)
    codes = {issue["code"] for issue in validation["issues"]}
    assert validation["ok"] is False
    assert validation["gates"]["confidence_upgraded"] is True
    assert "selected_zone_confidence_ceiling_not_preserved" in codes
    assert "confidence_upgraded" in codes


def test_upstream_validation_not_ok_blocks_cli(tmp_path: Path) -> None:
    output_dir = run_tool(tmp_path, write_inputs(tmp_path, validation_ok=False), expect_ok=False)
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    assert validation["ok"] is False
    assert any(issue["code"] == "upstream_evidence_packet_validation_not_ok" for issue in validation["issues"])


def test_path_hygiene_blocks_input_and_redacts_validation_and_failure_artifact(tmp_path: Path) -> None:
    evidence = evidence_artifact()
    fake_windows_path = "C:" + "\\Us" + "ers\\someone\\secret\\source.json"
    evidence["global_guardrails"]["leaked_path"] = fake_windows_path

    output_dir = run_tool(tmp_path, write_inputs(tmp_path, evidence), expect_ok=False)
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    failure = json.loads((output_dir / "yunusobod_structured_review.json").read_text(encoding="utf-8"))

    assert any(issue["code"] == "absolute_path_leak_in_inputs" for issue in validation["issues"])
    assert fake_windows_path not in list(all_strings(validation))
    assert fake_windows_path not in list(all_strings(failure))
    assert "selected_internal_zones" not in failure
