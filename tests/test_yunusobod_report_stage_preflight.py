from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.processing import yunusobod_report_stage_preflight as preflight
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


def valid_structured_review_inputs() -> tuple[dict, dict, dict, dict, dict, dict]:
    evidence = evidence_artifact()
    structured = review.build_structured_artifact(
        "unit-test-structured-review",
        "2026-06-25T00:00:00+00:00",
        evidence,
    )
    validation = review.validate_structured_review_contract(structured, evidence)
    assert validation["ok"] is True
    validation["artifact_readback"] = {
        "structured_review_status": structured["status"],
        "selected_internal_zone_count": len(structured["selected_internal_zones"]),
    }
    manifest = {
        "schema_version": review.SCHEMA_VERSION,
        "artifact_kind": review.ARTIFACT_KIND,
        "status": structured["status_flags"],
        "record_counts": {
            "input_packet_rows": len(structured["selected_internal_zones"]),
            "output_selected_internal_zone_rows": len(structured["selected_internal_zones"]),
        },
    }
    evidence_manifest = {
        "schema_version": "yunusobod_scorecard_evidence_packets.v0.1",
        "artifact_kind": "evidence_packet_internal_dry_run",
        "record_counts": {"output_packet_rows": len(evidence["packets"])},
    }
    evidence_validation = {
        "schema_version": "yunusobod_scorecard_evidence_packets.v0.1",
        "ok": True,
        "issue_counts": {"blockers": 0, "warnings": 0, "info": 0},
        "issues": [],
    }
    return structured, manifest, validation, evidence, evidence_manifest, evidence_validation


def write_json(path: Path, value: dict) -> Path:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def write_inputs(
    base_dir: Path,
    *,
    structured: dict | None = None,
    manifest: dict | None = None,
    validation: dict | None = None,
    evidence: dict | None = None,
    evidence_manifest: dict | None = None,
    evidence_validation: dict | None = None,
) -> dict[str, Path]:
    (
        default_structured,
        default_manifest,
        default_validation,
        default_evidence,
        default_evidence_manifest,
        default_evidence_validation,
    ) = valid_structured_review_inputs()
    structured = structured if structured is not None else default_structured
    manifest = manifest if manifest is not None else default_manifest
    validation = validation if validation is not None else default_validation
    evidence = evidence if evidence is not None else default_evidence
    evidence_manifest = evidence_manifest if evidence_manifest is not None else default_evidence_manifest
    evidence_validation = evidence_validation if evidence_validation is not None else default_evidence_validation
    base_dir.mkdir(parents=True, exist_ok=True)
    return {
        "structured": write_json(base_dir / "yunusobod_structured_review.json", structured),
        "manifest": write_json(base_dir / "manifest.json", manifest),
        "validation": write_json(base_dir / "validation.json", validation),
        "evidence": write_json(base_dir / "yunusobod_scorecard_evidence_packets.json", evidence),
        "evidence_manifest": write_json(base_dir / "evidence_manifest.json", evidence_manifest),
        "evidence_validation": write_json(base_dir / "evidence_validation.json", evidence_validation),
    }


def run_tool(
    base_dir: Path,
    paths: dict[str, Path],
    *,
    expect_ok: bool,
    include_manifest: bool = True,
    include_evidence_audit: bool = False,
    validation_path: Path | None = None,
) -> Path:
    output_dir = base_dir / "preflight"
    args = [
        "--structured-review-json",
        str(paths["structured"]),
        "--structured-review-validation-json",
        str(validation_path or paths["validation"]),
        "--output-dir",
        str(output_dir),
        "--wrapper-run-id",
        "unit-test-report-stage-preflight",
    ]
    if include_manifest:
        args[2:2] = ["--structured-review-manifest-json", str(paths["manifest"])]
    if include_evidence_audit:
        args.extend(
            [
                "--evidence-packets-json",
                str(paths["evidence"]),
                "--evidence-packets-manifest-json",
                str(paths["evidence_manifest"]),
                "--evidence-packets-validation-json",
                str(paths["evidence_validation"]),
            ]
        )
    code = preflight.main(args)
    assert code == (0 if expect_ok else 1)
    return output_dir


def validation_issue_codes(output_dir: Path) -> set[str]:
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    return {issue["code"] for issue in validation["issues"]}


def test_valid_structured_review_creates_fail_closed_internal_preflight_without_later_outputs(tmp_path: Path) -> None:
    paths = write_inputs(tmp_path / "case")
    output_dir = run_tool(tmp_path / "case", paths, expect_ok=True, include_evidence_audit=True)

    artifact = json.loads((output_dir / preflight.OUTPUT_FILENAME).read_text(encoding="utf-8"))
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))

    assert validation["ok"] is True
    assert artifact["schema_version"] == "bizmap_report_stage_preflight.v0.1"
    assert artifact["artifact_kind"] == "report_stage_preflight_internal"
    assert artifact["status"] == "blocked_until_report_stage_qa"
    assert artifact["status_flags"]["structured_review_created"] is True
    assert artifact["status_flags"]["report_stage_preflight_created"] is True
    for flag in preflight.SUCCESS_FALSE_FLAGS:
        assert artifact["status_flags"][flag] is False
    assert all(value is False for value in artifact["stage_creation_audit"].values())
    assert artifact["input_trace"]["evidence_packet_audit_performed"] is True
    assert len(artifact["locked_zone_refs"]) == 5
    assert all(set(ref) == preflight.LOCKED_ZONE_REF_FIELDS for ref in artifact["locked_zone_refs"])
    assert artifact["code_propagation"]["by_zone"]
    assert all(zone["blocked_claims"] for zone in artifact["code_propagation"]["by_zone"].values())
    assert artifact["blocked_claims"]["global_claims"]
    assert artifact["blocked_claims"]["packet_claims_by_zone"]
    assert artifact["prompt_boundary"]["llm_call_allowed"] is False
    assert artifact["prompt_boundary"]["prompt_envelope_allowed"] is False
    assert artifact["prompt_boundary"]["forbidden_transforms"]
    assert artifact["renderer_boundary"]["renderer_allowed"] is False
    assert artifact["display_metadata_status"]["available"] is False
    assert manifest["status"] == artifact["status"]
    assert validation["gates"]["report_public_user_flags_false"] is True
    assert validation["gates"]["unsafe_positive_claims_absent"] is True


@pytest.mark.parametrize("validation_mutation", ["missing_file", "not_ok", "blockers"])
def test_missing_or_failed_upstream_validation_blocks(tmp_path: Path, validation_mutation: str) -> None:
    structured, manifest, validation, *_ = valid_structured_review_inputs()
    if validation_mutation == "not_ok":
        validation["ok"] = False
    elif validation_mutation == "blockers":
        validation["issue_counts"]["blockers"] = 1
    paths = write_inputs(tmp_path / validation_mutation, structured=structured, manifest=manifest, validation=validation)
    validation_path = paths["validation"]
    if validation_mutation == "missing_file":
        validation_path = tmp_path / validation_mutation / "missing_validation.json"

    output_dir = run_tool(
        tmp_path / validation_mutation,
        paths,
        expect_ok=False,
        validation_path=validation_path,
    )
    assert json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))["ok"] is False


def test_manifest_or_validation_mismatch_blocks(tmp_path: Path) -> None:
    structured, manifest, validation, *_ = valid_structured_review_inputs()
    manifest["record_counts"]["output_selected_internal_zone_rows"] = 4
    validation["artifact_readback"]["selected_internal_zone_count"] = 4
    paths = write_inputs(tmp_path / "mismatch", structured=structured, manifest=manifest, validation=validation)

    output_dir = run_tool(tmp_path / "mismatch", paths, expect_ok=False)
    codes = validation_issue_codes(output_dir)
    assert "structured_review_manifest_output_selected_internal_zone_rows_mismatch" in codes
    assert "structured_review_validation_count_mismatch" in codes


def test_any_upstream_report_public_user_flag_true_blocks(tmp_path: Path) -> None:
    structured, manifest, validation, *_ = valid_structured_review_inputs()
    structured["status_flags"]["report_created"] = True
    paths = write_inputs(tmp_path / "true-flag", structured=structured, manifest=manifest, validation=validation)

    output_dir = run_tool(tmp_path / "true-flag", paths, expect_ok=False)
    codes = validation_issue_codes(output_dir)
    assert "structured_review_status_flag_report_created_not_false" in codes
    assert "true_report_public_flag_in_structured_review" in codes


def test_internal_diagnostics_or_exact_score_fields_in_input_or_output_block(tmp_path: Path) -> None:
    structured, manifest, validation, *_ = valid_structured_review_inputs()
    structured["selected_internal_zones"][0]["internal_diagnostics"] = {
        "internal_formula_score_after_risk_0_100": 88.1
    }
    paths = write_inputs(tmp_path / "input-score", structured=structured, manifest=manifest, validation=validation)
    output_dir = run_tool(tmp_path / "input-score", paths, expect_ok=False)
    assert "forbidden_field_in_structured_review_input" in validation_issue_codes(output_dir)

    clean_structured, *_ = valid_structured_review_inputs()
    artifact = preflight.build_preflight_artifact(
        "unit-test-report-stage-preflight",
        "2026-06-25T00:00:00+00:00",
        clean_structured,
        False,
    )
    artifact["locked_zone_refs"][0]["component_score_0_100"] = 90.0
    output_validation = preflight.validate_report_stage_preflight_contract(artifact, clean_structured)
    assert output_validation["ok"] is False
    assert "forbidden_field_in_preflight_output" in {issue["code"] for issue in output_validation["issues"]}


def test_empty_blocked_claim_propagation_or_empty_forbidden_transform_denylist_blocks() -> None:
    structured, *_ = valid_structured_review_inputs()
    artifact = preflight.build_preflight_artifact(
        "unit-test-report-stage-preflight",
        "2026-06-25T00:00:00+00:00",
        structured,
        False,
    )
    artifact["code_propagation"]["by_zone"]["zone-1"]["blocked_claims"] = []
    artifact["blocked_claims"]["global_claims"] = []
    artifact["prompt_boundary"]["forbidden_transforms"] = []

    output_validation = preflight.validate_report_stage_preflight_contract(artifact, structured)
    codes = {issue["code"] for issue in output_validation["issues"]}
    assert output_validation["ok"] is False
    assert "blocked_claim_propagation_empty" in codes
    assert "blocked_claims_not_preserved" in codes
    assert "prompt_boundary_invalid" in codes


@pytest.mark.parametrize(
    ("case_name", "mutate"),
    [
        ("zone_count", lambda evidence: evidence["packets"].pop()),
        ("zone_order", lambda evidence: evidence["packets"].reverse()),
        ("zone_id", lambda evidence: evidence["packets"][0].update({"zone_id": "changed-zone"})),
        ("h3_index", lambda evidence: evidence["packets"][0].update({"h3_index": "changed-h3"})),
        ("blocked_claims", lambda evidence: evidence["packets"][0].update({"blocked_claims": ["source_use_unresolved"]})),
    ],
)
def test_optional_evidence_packet_audit_mismatches_block(tmp_path: Path, case_name: str, mutate) -> None:
    structured, manifest, validation, evidence, evidence_manifest, evidence_validation = valid_structured_review_inputs()
    mutate(evidence)
    if case_name == "zone_count":
        evidence_manifest["record_counts"]["output_packet_rows"] = len(evidence["packets"])
    paths = write_inputs(
        tmp_path / case_name,
        structured=structured,
        manifest=manifest,
        validation=validation,
        evidence=evidence,
        evidence_manifest=evidence_manifest,
        evidence_validation=evidence_validation,
    )

    output_dir = run_tool(tmp_path / case_name, paths, expect_ok=False, include_evidence_audit=True)
    codes = validation_issue_codes(output_dir)
    assert (
        "evidence_packet_zone_alignment_mismatch" in codes
        or "evidence_packet_blocked_claims_mismatch" in codes
    )


def test_hard_coded_display_metadata_or_fallback_labels_block(tmp_path: Path) -> None:
    structured, manifest, validation, *_ = valid_structured_review_inputs()
    structured["scope_ids"]["city_name"] = "Tashkent"
    structured["selected_internal_zones"][0]["display_label"] = "Zone 1"
    paths = write_inputs(tmp_path / "display-input", structured=structured, manifest=manifest, validation=validation)
    output_dir = run_tool(tmp_path / "display-input", paths, expect_ok=False)
    assert "forbidden_field_in_structured_review_input" in validation_issue_codes(output_dir)

    clean_structured, *_ = valid_structured_review_inputs()
    artifact = preflight.build_preflight_artifact(
        "unit-test-report-stage-preflight",
        "2026-06-25T00:00:00+00:00",
        clean_structured,
        False,
    )
    artifact["display_metadata_status"]["fallback_display_values_created"] = True
    output_validation = preflight.validate_report_stage_preflight_contract(artifact, clean_structured)
    assert output_validation["ok"] is False
    assert "display_metadata_status_invalid" in {issue["code"] for issue in output_validation["issues"]}


@pytest.mark.parametrize(
    ("field_name", "value"),
    [
        ("prompt_envelope", {}),
        ("llm_output", {}),
        ("renderer_output", {}),
        ("summary_ru", "blocked"),
        ("prose", "blocked"),
        ("report_text", "blocked"),
        ("recommendation_label", "blocked"),
    ],
)
def test_prompt_llm_renderer_ru_prose_report_text_or_recommendation_label_blocks(
    tmp_path: Path,
    field_name: str,
    value,
) -> None:
    structured, manifest, validation, *_ = valid_structured_review_inputs()
    structured["selected_internal_zones"][0][field_name] = value
    paths = write_inputs(tmp_path / field_name, structured=structured, manifest=manifest, validation=validation)

    output_dir = run_tool(tmp_path / field_name, paths, expect_ok=False)
    assert "forbidden_field_in_structured_review_input" in validation_issue_codes(output_dir)


@pytest.mark.parametrize("category", preflight.FORBIDDEN_POSITIVE_CLAIM_CATEGORIES)
def test_positive_forbidden_claim_categories_block(tmp_path: Path, category: str) -> None:
    structured, manifest, validation, *_ = valid_structured_review_inputs()
    structured["propagated_guardrails"]["global_guardrails"]["unsafe_claim"] = f"{category}_validated_claim"
    paths = write_inputs(tmp_path / category, structured=structured, manifest=manifest, validation=validation)

    output_dir = run_tool(tmp_path / category, paths, expect_ok=False)
    assert "unsafe_positive_claim_in_structured_review_input" in validation_issue_codes(output_dir)


@pytest.mark.parametrize(
    ("case_name", "value", "expected_code"),
    [
        ("path", "C:" + "\\Us" + "ers\\someone\\secret\\source.json", "absolute_path_leak_in_structured_review_inputs"),
        ("web_url", "https" + "://example.com/source", "web_url_leak_in_structured_review_inputs"),
        (
            "mojibake",
            "\u0420\u045f\u0420\u00bb\u0420\u0455\u0421\u2026\u0420\u0455",
            "mojibake_in_structured_review_inputs",
        ),
    ],
)
def test_path_web_url_and_mojibake_block(tmp_path: Path, case_name: str, value: str, expected_code: str) -> None:
    structured, manifest, validation, *_ = valid_structured_review_inputs()
    structured["propagated_guardrails"]["global_guardrails"][f"{case_name}_leak"] = value
    paths = write_inputs(tmp_path / case_name, structured=structured, manifest=manifest, validation=validation)

    output_dir = run_tool(tmp_path / case_name, paths, expect_ok=False)
    output_validation = json.loads((output_dir / "validation.json").read_text(encoding="utf-8"))
    failure_artifact = json.loads((output_dir / preflight.OUTPUT_FILENAME).read_text(encoding="utf-8"))
    assert expected_code in {issue["code"] for issue in output_validation["issues"]}
    if case_name == "path":
        assert value not in list(all_strings(output_validation))
        assert value not in list(all_strings(failure_artifact))
