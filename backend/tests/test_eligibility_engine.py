"""Comprehensive tests for the deterministic eligibility engine and 9-step gate."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.eligibility import get_scheme_repository
from app.main import app
from app.services.eligibility_engine import (
    aggregate_and,
    aggregate_or,
    evaluate_operator,
    evaluate_rules_deterministic,
    evaluate_scheme_eligibility,
)
from app.services.eligibility_gate import is_generic_myscheme_homepage

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "YOJANASETU_BACKEND_REMEDIATED_V4_1"
EVAL_DATE = date(2026, 12, 28)


def _rule_ready_fixture() -> tuple[dict[str, Any], dict[str, Any], dict[str, dict[str, Any]]]:
    """Synthetic fully-gate-cleared scheme used solely to test each gate independently."""
    scheme = {
        "scheme_id": "SYN-READY-001",
        "rule_version": "v1",
        "scheme_name": "Synthetic Ready Scheme",
        "government_level": "STATE",
        "owner_state_code": "MH",
        "applicable_states_json": ["MH"],
        "scheme_status": "ACTIVE",
        "is_current_version": True,
        "effective_from": "2025-01-01",
        "effective_to": "2027-12-31",
        "official_information_url": "https://example.gov.in/scheme",
        "official_guidelines_url": "https://example.gov.in/guidelines.pdf",
        "verification_status": "VERIFIED",
        "verification_source": "Official Gazette",
        "verification_source_url": "https://example.gov.in/gazette.pdf",
        "data_completeness_status": "PARTIALLY_VERIFIED",
        "overall_eligibility_decision_allowed": True,
        "eligibility_rules_json": [
            {
                "rule_id": "SYN-READY-001-R01",
                "eligibility_path_id": "A",
                "rule_group": "G1",
                "group_logic": "AND",
                "path_logic": "OR",
                "attribute_key": "age",
                "operator": "GTE",
                "expected_value": 18,
                "mandatory": True,
                "verification_status": "VERIFIED",
                "eligibility_evaluation_allowed": True,
                "source_reference_url": "https://example.gov.in/rule-proof.pdf",
                "source_reference_url_role": "RULE_LEVEL_OFFICIAL_SOURCE",
                "source_reference_url_is_rule_evidence": True,
                "source_reference_status": "VERIFIED",
                "effective_from": "2025-01-01",
                "effective_to": "2027-12-31",
                "effective_from_period": None,
                "estimated_effective_from_usable_for_evaluation": False,
                "temporal_validity_status": "CURRENT_APPLICABILITY_CONFIRMED",
            }
        ],
    }
    evidence = {
        "scheme_verification_status": "VERIFIED",
        "overall_eligibility_decision_allowed": True,
        "sources": [{"source_url": "https://example.gov.in/gazette.pdf", "source_title": "Gazette", "source_type": "OFFICIAL"}],
    }
    rde = {
        "SYN-READY-001-R01": {
            "rule_id": "SYN-READY-001-R01",
            "date_class": "EXACT_RULE_VERSION_DATE",
            "effective_from": "2025-01-01",
            "estimated_effective_from": None,
            "estimated_effective_from_raw": None,
            "effective_from_period": None,
            "is_verified": True,
            "usable_for_evaluation": True,
        }
    }
    return scheme, evidence, rde


# ----------------------------------------------------------------------------
# 1. All 7 Operators + Type Safety + Missing/Invalid Handling
# ----------------------------------------------------------------------------
def test_operator_eq_strict_types() -> None:
    assert evaluate_operator("EQ", True, True)[0] == "MET"
    assert evaluate_operator("EQ", False, True)[0] == "UNMET"
    assert evaluate_operator("EQ", 1, True)[0] == "UNKNOWN"  # bool != number
    assert evaluate_operator("EQ", True, 1)[0] == "UNKNOWN"
    assert evaluate_operator("EQ", 10, 10.0)[0] == "MET"
    assert evaluate_operator("EQ", "  Maharashtra ", "maharashtra")[0] == "MET"
    assert evaluate_operator("EQ", "MH", "MP")[0] == "UNMET"
    assert evaluate_operator("EQ", None, "MH")[0] == "UNKNOWN"
    assert evaluate_operator("EQ", "Prefer not to say", "Female")[0] == "UNKNOWN"


def test_operators_gte_lte_lt_gt_boundaries_and_types() -> None:
    # GTE & LTE
    assert evaluate_operator("GTE", 18, 18)[0] == "MET"
    assert evaluate_operator("GTE", 17, 18)[0] == "UNMET"
    assert evaluate_operator("LTE", 250000, 250000)[0] == "MET"
    assert evaluate_operator("LTE", 250001, 250000)[0] == "UNMET"
    # Explicit LT & GT synthetic tests (missing from upstream fixture set)
    assert evaluate_operator("LT", 59, 60)[0] == "MET"
    assert evaluate_operator("LT", 60, 60)[0] == "UNMET"
    assert evaluate_operator("LT", 61, 60)[0] == "UNMET"
    assert evaluate_operator("GT", 19, 18)[0] == "MET"
    assert evaluate_operator("GT", 18, 18)[0] == "UNMET"
    assert evaluate_operator("GT", 17, 18)[0] == "UNMET"
    # Reject bools & strings on numeric operators
    for op in ("GTE", "LTE", "LT", "GT"):
        assert evaluate_operator(op, True, 1)[0] == "UNKNOWN"
        assert evaluate_operator(op, "20", 18)[0] == "UNKNOWN"
        assert evaluate_operator(op, 20, "18")[0] == "UNKNOWN"


def test_operator_between_inclusive_and_invalid_bounds() -> None:
    assert evaluate_operator("BETWEEN", 18, [18, 25])[0] == "MET"
    assert evaluate_operator("BETWEEN", 25, [18, 25])[0] == "MET"
    assert evaluate_operator("BETWEEN", 17, [18, 25])[0] == "UNMET"
    assert evaluate_operator("BETWEEN", 26, [18, 25])[0] == "UNMET"
    assert evaluate_operator("BETWEEN", 20, [25, 18])[0] == "UNKNOWN"  # reversed
    assert evaluate_operator("BETWEEN", 20, [18])[0] == "UNKNOWN"  # wrong length
    assert evaluate_operator("BETWEEN", True, [0, 2])[0] == "UNKNOWN"


def test_operator_in_and_unsupported() -> None:
    assert evaluate_operator("IN", "st", ["SC", "ST", "OBC"])[0] == "MET"
    assert evaluate_operator("IN", "General", ["SC", "ST", "OBC"])[0] == "UNMET"
    assert evaluate_operator("IN", "SC", [])[0] == "UNKNOWN"
    assert evaluate_operator("IN", "SC", "SC")[0] == "UNKNOWN"
    assert evaluate_operator("IN", 1, ["SC", "ST"])[0] == "UNKNOWN"
    assert evaluate_operator("REGEX", "abc", "a.*")[0] == "UNKNOWN"
    assert evaluate_operator("NEQ", 1, 2)[0] == "UNKNOWN"


# ----------------------------------------------------------------------------
# 2. Exhaustive Three-Valued AND / OR Truth Tables
# ----------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("MET", "MET", "MET"),
        ("MET", "UNMET", "UNMET"),
        ("MET", "UNKNOWN", "UNKNOWN"),
        ("UNMET", "MET", "UNMET"),
        ("UNMET", "UNMET", "UNMET"),
        ("UNMET", "UNKNOWN", "UNMET"),
        ("UNKNOWN", "MET", "UNKNOWN"),
        ("UNKNOWN", "UNMET", "UNMET"),
        ("UNKNOWN", "UNKNOWN", "UNKNOWN"),
    ],
)
def test_three_valued_and_truth_table(a: str, b: str, expected: str) -> None:
    assert aggregate_and([a, b]) == expected  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("MET", "MET", "MET"),
        ("MET", "UNMET", "MET"),
        ("MET", "UNKNOWN", "MET"),
        ("UNMET", "MET", "MET"),
        ("UNMET", "UNMET", "UNMET"),
        ("UNMET", "UNKNOWN", "UNKNOWN"),
        ("UNKNOWN", "MET", "MET"),
        ("UNKNOWN", "UNMET", "UNKNOWN"),
        ("UNKNOWN", "UNKNOWN", "UNKNOWN"),
    ],
)
def test_three_valued_or_truth_table(a: str, b: str, expected: str) -> None:
    assert aggregate_or([a, b]) == expected  # type: ignore[arg-type]


def test_empty_aggregation_is_unknown() -> None:
    assert aggregate_and([]) == "UNKNOWN"
    assert aggregate_or([]) == "UNKNOWN"


def test_optional_condition_never_rejects_mandatory_met_path() -> None:
    rules = [
        {"rule_id": "R1", "eligibility_path_id": "A", "rule_group": "G1", "attribute_key": "age", "operator": "GTE", "expected_value": 18, "mandatory": True},
        {"rule_id": "R2", "eligibility_path_id": "A", "rule_group": "G1", "attribute_key": "income", "operator": "LTE", "expected_value": 100000, "mandatory": False},
    ]
    overall, conds, _, _ = evaluate_rules_deterministic(rules, {"age": 25, "income": 500000})
    assert overall == "MET"
    assert conds[0].status == "MET"
    assert conds[1].status == "UNMET"
    assert conds[1].mandatory is False


def test_optional_only_rules_return_unknown() -> None:
    rules = [
        {"rule_id": "R1", "eligibility_path_id": "A", "rule_group": "G1", "attribute_key": "age", "operator": "GTE", "expected_value": 18, "mandatory": False},
    ]
    overall, _, _, _ = evaluate_rules_deterministic(rules, {"age": 25})
    assert overall == "UNKNOWN"


def test_nested_groups_and_or_with_lt_and_gt() -> None:
    rules = [
        # Path A: (age GT 18 AND income LT 100000)
        {"rule_id": "R1", "eligibility_path_id": "A", "rule_group": "G1", "group_logic": "AND", "path_logic": "OR", "attribute_key": "age", "operator": "GT", "expected_value": 18, "mandatory": True},
        {"rule_id": "R2", "eligibility_path_id": "A", "rule_group": "G2", "group_logic": "AND", "path_logic": "OR", "attribute_key": "income", "operator": "LT", "expected_value": 100000, "mandatory": True},
        # Path B: (disability EQ True)
        {"rule_id": "R3", "eligibility_path_id": "B", "rule_group": "G1", "group_logic": "AND", "path_logic": "OR", "attribute_key": "disability", "operator": "EQ", "expected_value": True, "mandatory": True},
    ]
    assert evaluate_rules_deterministic(rules, {"age": 18, "income": 50000, "disability": False})[0] == "UNMET"
    assert evaluate_rules_deterministic(rules, {"age": 19, "income": 99999, "disability": False})[0] == "MET"
    assert evaluate_rules_deterministic(rules, {"age": 19, "income": 100000, "disability": True})[0] == "MET"
    assert evaluate_rules_deterministic(rules, {"age": 19, "income": None, "disability": False})[0] == "UNKNOWN"


# ----------------------------------------------------------------------------
# 3. Upstream V4.1 Synthetic Fixtures (14 rule-engine tests + 24 personas)
# ----------------------------------------------------------------------------
def test_all_14_upstream_synthetic_rule_engine_cases() -> None:
    fixture = json.loads((DATA_DIR / "synthetic_rule_engine_tests.json").read_text(encoding="utf-8"))
    schemes_by_id = {s["test_scheme_id"]: s["rules"] for s in fixture["test_schemes"]}
    assert len(fixture["cases"]) == 14
    for case in fixture["cases"]:
        rules = schemes_by_id[case["test_scheme_id"]]
        actual, _, _, _ = evaluate_rules_deterministic(rules, case["profile"])
        assert actual == case["expected_outcome"], f"{case['test_case_id']} failed: {actual} != {case['expected_outcome']}"


def test_all_24_synthetic_personas_keep_expected_unknown_outcome() -> None:
    personas = json.loads((DATA_DIR / "synthetic_personas.json").read_text(encoding="utf-8"))
    assert len(personas) == 24
    for p in personas:
        assert p["is_synthetic"] is True
        assert p["expected_eligibility_outcome"] == "UNKNOWN"


# ----------------------------------------------------------------------------
# 4. Nine-Step Fail-Closed Gate — Every Gate Blocks Independently
# ----------------------------------------------------------------------------
def test_fully_cleared_synthetic_scheme_evaluates() -> None:
    scheme, ev, rde = _rule_ready_fixture()
    res = evaluate_scheme_eligibility(scheme, ev, rde, {"state": "MH", "age": 25}, evaluation_date=EVAL_DATE)
    assert res.evaluation_available is True
    assert res.overall_status == "MET"
    assert len(res.conditions) == 1
    assert res.conditions[0].status == "MET"

    # Step 9: missing attribute -> UNKNOWN (still evaluation_available=True, never UNMET)
    res_missing = evaluate_scheme_eligibility(scheme, ev, rde, {"state": "MH"}, evaluation_date=EVAL_DATE)
    assert res_missing.evaluation_available is True
    assert res_missing.overall_status == "UNKNOWN"
    assert "age" in res_missing.unknown_fields

    # Step 9: conflicting attribute -> UNKNOWN
    res_conflict = evaluate_scheme_eligibility(
        scheme, ev, rde, {"state": "MH", "age": 25, "conflicts": ["age"]}, evaluation_date=EVAL_DATE
    )
    assert res_conflict.evaluation_available is True
    assert res_conflict.overall_status == "UNKNOWN"


@pytest.mark.parametrize("mutator_name", [
    "step1_status_unknown",
    "step1_not_current_version",
    "step2_scheme_flag_false",
    "step2_scheme_unverified",
    "step2_evidence_absent",
    "step2_evidence_conflict",
    "step3_applicable_states_null",
    "step3_wrong_state",
    "step4_rule_needs_review",
    "step5_rule_flag_false",
    "step6_generic_homepage_fallback",
    "step6_is_rule_evidence_false",
    "step7_date_class_estimated",
    "step7_date_class_period_only",
    "step7_malformed_raw_date",
    "step7_missing_date_estimate",
    "step8_future_effective_from",
    "step8_expired_effective_to",
    "step8_null_effective_to_no_continuity",
    "step8_malformed_effective_from",
])
def test_each_gate_blocks_independently(mutator_name: str) -> None:
    scheme, ev, rde = _rule_ready_fixture()
    rule = scheme["eligibility_rules_json"][0]
    est = rde["SYN-READY-001-R01"]
    profile: dict[str, Any] = {"state": "MH", "age": 25}

    if mutator_name == "step1_status_unknown":
        scheme["scheme_status"] = "UNKNOWN"
    elif mutator_name == "step1_not_current_version":
        scheme["is_current_version"] = False
    elif mutator_name == "step2_scheme_flag_false":
        scheme["overall_eligibility_decision_allowed"] = False
    elif mutator_name == "step2_scheme_unverified":
        scheme["verification_status"] = "PARTIALLY_VERIFIED"
    elif mutator_name == "step2_evidence_absent":
        ev = None
    elif mutator_name == "step2_evidence_conflict":
        ev["scheme_verification_status"] = "CONFLICT_FOUND"
    elif mutator_name == "step3_applicable_states_null":
        scheme["applicable_states_json"] = None
    elif mutator_name == "step3_wrong_state":
        profile["state"] = "MP"
    elif mutator_name == "step4_rule_needs_review":
        rule["verification_status"] = "NEEDS_REVIEW"
    elif mutator_name == "step5_rule_flag_false":
        rule["eligibility_evaluation_allowed"] = False
    elif mutator_name == "step6_generic_homepage_fallback":
        rule["source_reference_url"] = "https://www.myscheme.gov.in/"
    elif mutator_name == "step6_is_rule_evidence_false":
        rule["source_reference_url_is_rule_evidence"] = False
    elif mutator_name == "step7_date_class_estimated":
        est["date_class"] = "ESTIMATED_START_DATE"
        est["usable_for_evaluation"] = False
    elif mutator_name == "step7_date_class_period_only":
        est["date_class"] = "PERIOD_ONLY"
        rule["effective_from_period"] = "KHARIF_2020"
    elif mutator_name == "step7_malformed_raw_date":
        est["estimated_effective_from_raw"] = "2015-16-01"
    elif mutator_name == "step7_missing_date_estimate":
        rde = {}
    elif mutator_name == "step8_future_effective_from":
        rule["effective_from"] = "2027-06-01"
        est["effective_from"] = "2027-06-01"
    elif mutator_name == "step8_expired_effective_to":
        rule["effective_to"] = "2026-01-01"
    elif mutator_name == "step8_null_effective_to_no_continuity":
        rule["effective_to"] = None
        rule["temporal_validity_status"] = "UNKNOWN_BLOCKED"
    elif mutator_name == "step8_malformed_effective_from":
        rule["effective_from"] = "2015-16-01"

    res = evaluate_scheme_eligibility(scheme, ev, rde, profile, evaluation_date=EVAL_DATE)
    assert res.evaluation_available is False
    assert res.overall_status == "NOT_EVALUATED"
    assert res.conditions == []
    assert len(res.blocking_reasons) >= 1


def test_is_generic_myscheme_homepage_helper() -> None:
    assert is_generic_myscheme_homepage("https://www.myscheme.gov.in/") is True
    assert is_generic_myscheme_homepage("https://myscheme.gov.in") is True
    assert is_generic_myscheme_homepage("https://www.myscheme.gov.in/schemes/pm-kisan") is False
    assert is_generic_myscheme_homepage("https://pmkisan.gov.in/") is False


# ----------------------------------------------------------------------------
# 5. API Endpoint Contract Tests
# ----------------------------------------------------------------------------
class _MockBlockedRepo:
    def get_scheme_for_evaluation(self, scheme_id: str) -> Any:
        if scheme_id.upper() == "MISSING-9999":
            return None
        scheme, _, rde = _rule_ready_fixture()
        scheme["scheme_id"] = scheme_id.upper()
        scheme["overall_eligibility_decision_allowed"] = False
        scheme["verification_status"] = "PARTIALLY_VERIFIED"
        scheme["eligibility_rules_json"][0]["eligibility_evaluation_allowed"] = False
        scheme["eligibility_rules_json"][0]["source_reference_url"] = "https://www.myscheme.gov.in/"
        scheme["eligibility_rules_json"][0]["source_reference_url_role"] = "GENERIC_MYSCHEME_PORTAL_FALLBACK"
        scheme["eligibility_rules_json"][0]["source_reference_url_is_rule_evidence"] = False
        rde["SYN-READY-001-R01"]["usable_for_evaluation"] = False
        return scheme, None, rde


def test_eligibility_evaluate_api_contract() -> None:
    app.dependency_overrides[get_scheme_repository] = _MockBlockedRepo
    try:
        with TestClient(app) as client:
            r = client.post(
                "/api/v1/eligibility/evaluate",
                json={"scheme_id": "CEN-0038", "citizen_profile": {"state": "MH", "age": 35}},
            )
            assert r.status_code == 200
            body = r.json()
            assert body["scheme_id"] == "CEN-0038"
            assert body["evaluation_available"] is False
            assert body["overall_status"] == "NOT_EVALUATED"
            assert body["conditions"] == []
            assert len(body["blocking_reasons"]) >= 1
            assert "disclaimer" in body

            assert client.post("/api/v1/eligibility/evaluate", json={"scheme_id": "MISSING-9999"}).status_code == 404
            assert client.post("/api/v1/eligibility/evaluate", json={"scheme_id": ""}).status_code == 422
            assert client.post("/api/v1/eligibility/evaluate", json={"scheme_id": "CEN-0038", "citizen_profile": "bad"}).status_code == 422
    finally:
        app.dependency_overrides.clear()
