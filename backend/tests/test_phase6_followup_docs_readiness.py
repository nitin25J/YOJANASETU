"""Comprehensive tests for Phase 6: follow-ups, documents, dependencies & readiness."""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi.testclient import TestClient

from app.api.eligibility import get_scheme_repository as get_elig_repo
from app.api.readiness import get_scheme_repository as get_ready_repo
from app.api.schemes import get_scheme_repository as get_scheme_repo
from app.main import app
from app.services.document_dependency_service import analyze_document_dependencies
from app.services.document_service import build_document_checklist
from app.services.followup_service import (
    BLOCKED_FOLLOWUP_REASON,
    resolve_follow_up_questions_from_rules,
    resolve_scheme_follow_ups,
)
from app.services.readiness_service import assess_application_readiness

EVAL_DATE = date(2026, 12, 28)


def _synthetic_ready_scheme() -> tuple[dict[str, Any], dict[str, Any], dict[str, dict[str, Any]]]:
    scheme = {
        "scheme_id": "SYN-P6-001",
        "rule_version": "v1",
        "scheme_name": "Synthetic Ready P6 Scheme",
        "government_level": "STATE",
        "owner_state_code": "MH",
        "applicable_states_json": ["MH"],
        "scheme_status": "ACTIVE",
        "is_current_version": True,
        "effective_from": "2025-01-01",
        "effective_to": "2027-12-31",
        "official_information_url": "https://example.gov.in/scheme",
        "verification_status": "VERIFIED",
        "data_completeness_status": "PARTIALLY_VERIFIED",
        "overall_eligibility_decision_allowed": True,
        "eligibility_rules_json": [
            {
                "rule_id": "SYN-P6-001-R01",
                "eligibility_path_id": "A",
                "rule_group": "G1",
                "group_logic": "AND",
                "path_logic": "OR",
                "attribute_key": "age",
                "operator": "GTE",
                "expected_value": 18,
                "mandatory": True,
                "question_text": "What is your age?",
                "input_type": "number",
                "unit": "years",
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
        "required_documents_json": [
            {
                "item_id": "SYN-P6-001-D01",
                "document_name": "Identity Proof",
                "mandatory": True,
                "condition": None,
                "notes": None,
                "verification_status": "VERIFIED",
                "source_url": "https://example.gov.in/docs.pdf",
                "source_title": "Doc Guide",
                "source_section": "Sec 2",
            },
            {
                "item_id": "SYN-P6-001-D02",
                "document_name": "Domicile Certificate",
                "mandatory": True,
                "condition": None,
                "notes": None,
                "verification_status": "VERIFIED",
            },
            {
                "item_id": "SYN-P6-001-D03",
                "document_name": "Disability Certificate",
                "mandatory": False,
                "condition": "If applying under disability quota",
                "notes": None,
                "verification_status": "VERIFIED",
            },
        ],
        "document_dependencies_json": [
            {
                "dependent_document_id": "SYN-P6-001-D02",
                "prerequisite_document_id": "SYN-P6-001-D01",
                "dependency_type": "PREREQUISITE",
                "verification_status": "VERIFIED",
            }
        ],
    }
    evidence = {
        "scheme_verification_status": "VERIFIED",
        "overall_eligibility_decision_allowed": True,
        "sources": [{"source_url": "https://example.gov.in/gazette.pdf", "source_type": "OFFICIAL"}],
    }
    rde = {
        "SYN-P6-001-R01": {
            "rule_id": "SYN-P6-001-R01",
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
# 1. Follow-up Resolver Tests
# ----------------------------------------------------------------------------
def test_followup_missing_answered_reuse_and_no_invented_question() -> None:
    rules = [
        {"rule_id": "R1", "attribute_key": "age", "question_text": "Your age?", "input_type": "number"},
        {"rule_id": "R2", "attribute_key": "owns_land", "question_text": "Own cultivable land?", "input_type": "boolean"},
        {"rule_id": "R3", "attribute_key": "no_meta_attr"},  # no question_text -> must NOT invent one
    ]
    qs, reused, unknown, conflicts = resolve_follow_up_questions_from_rules(
        rules, {"age": 30}, additional_answers={"owns_land": True}
    )
    assert qs == []
    assert "age" in reused
    assert "owns_land" in reused
    assert "no_meta_attr" in unknown  # tracked as unknown, NOT invented as a question
    assert conflicts == []

    qs2, reused2, unknown2, _ = resolve_follow_up_questions_from_rules(rules, {"age": 30})
    assert [q.attribute_key for q in qs2] == ["owns_land"]
    assert "age" in reused2
    assert "owns_land" in unknown2


def test_followup_preserves_prefer_not_to_say_and_conflicts() -> None:
    rules = [
        {"rule_id": "R1", "attribute_key": "gender", "question_text": "Gender?"},
        {"rule_id": "R2", "attribute_key": "income", "question_text": "Annual income?"},
    ]
    qs, _, unknown, conflicts = resolve_follow_up_questions_from_rules(
        rules,
        {"gender": "Prefer not to say", "income": 100000},
        additional_answers={"gender": "Female", "income": 500000},
    )
    assert qs == []
    assert "gender" in unknown
    assert "income" in conflicts
    assert "income" in unknown


def test_followup_blocked_for_unverified_scheme() -> None:
    scheme, ev, rde = _synthetic_ready_scheme()
    scheme["eligibility_rules_json"][0]["eligibility_evaluation_allowed"] = False
    res = resolve_scheme_follow_ups(scheme, ev, rde, {"state": "MH"}, evaluation_date=EVAL_DATE)
    assert res.follow_ups_available is False
    assert res.reason == BLOCKED_FOLLOWUP_REASON
    assert res.questions == []
    assert len(res.blocking_reasons) >= 1


# ----------------------------------------------------------------------------
# 2. Document Checklist Tests
# ----------------------------------------------------------------------------
def test_document_checklist_populated_null_and_empty() -> None:
    scheme, _, _ = _synthetic_ready_scheme()
    res = build_document_checklist(
        scheme,
        declared_statuses={"SYN-P6-001-D01": "HAVE_IT", "SYN-P6-001-D02": "NEED_TO_OBTAIN"},
    )
    assert res.checklist_status == "POPULATED"
    assert res.documents_count == 3
    assert res.verified_documents_count == 3
    assert res.documents is not None
    assert res.documents[0].declared_status == "HAVE_IT"
    assert res.documents[0].self_reported is True
    assert res.documents[0].source_reference is not None
    assert res.documents[1].source_reference is None
    assert res.documents[2].requirement_label == "OPTIONAL_CONDITIONAL"

    # NULL -> UNKNOWN_NULL (never empty!)
    scheme_null = dict(scheme, required_documents_json=None, document_dependencies_json=None)
    res_null = build_document_checklist(scheme_null)
    assert res_null.checklist_status == "UNKNOWN_NULL"
    assert res_null.documents is None
    assert res_null.documents_count is None
    assert res_null.dependencies.dependencies_status == "UNKNOWN_UNRESEARCHED"

    # Verified empty [] -> VERIFIED_EMPTY
    scheme_empty = dict(scheme, required_documents_json=[], document_dependencies_json=[])
    res_empty = build_document_checklist(scheme_empty)
    assert res_empty.checklist_status == "VERIFIED_EMPTY"
    assert res_empty.documents == []
    assert res_empty.documents_count == 0
    assert res_empty.dependencies.dependencies_status == "VERIFIED_EMPTY"


# ----------------------------------------------------------------------------
# 3. Document Dependency Engine Tests
# ----------------------------------------------------------------------------
def test_dependency_engine_null_empty_valid_missing_cycle_and_unverified() -> None:
    docs = {"D1", "D2", "D3"}

    assert analyze_document_dependencies(None, docs).dependencies_status == "UNKNOWN_UNRESEARCHED"
    assert analyze_document_dependencies([], docs).dependencies_status == "VERIFIED_EMPTY"

    # Valid DAG: D1 -> D2 -> D3
    valid_edges = [
        {"dependent_document_id": "D2", "prerequisite_document_id": "D1", "verification_status": "VERIFIED"},
        {"dependent_document_id": "D3", "prerequisite_document_id": "D2", "verification_status": "VERIFIED"},
        {"dependent_document_id": "D3", "prerequisite_document_id": "D1", "verification_status": "SOURCE_UNAVAILABLE"},
    ]
    rep = analyze_document_dependencies(valid_edges, docs)
    assert rep.dependencies_status == "VERIFIED_GRAPH"
    assert rep.recommended_order == ["D1", "D2", "D3"]
    assert rep.unverified_edges_excluded == 1

    # Missing reference
    missing_rep = analyze_document_dependencies(
        [{"dependent_document_id": "D2", "prerequisite_document_id": "D99", "verification_status": "VERIFIED"}],
        docs,
    )
    assert missing_rep.dependencies_status == "INVALID_GRAPH"
    assert "D99" in missing_rep.missing_references

    # Self-dependency
    self_rep = analyze_document_dependencies(
        [{"dependent_document_id": "D1", "prerequisite_document_id": "D1", "verification_status": "VERIFIED"}],
        docs,
    )
    assert self_rep.dependencies_status == "INVALID_GRAPH"
    assert "D1" in self_rep.self_dependencies

    # Cycle: D1 -> D2 -> D1
    cyc_rep = analyze_document_dependencies(
        [
            {"dependent_document_id": "D2", "prerequisite_document_id": "D1", "verification_status": "VERIFIED"},
            {"dependent_document_id": "D1", "prerequisite_document_id": "D2", "verification_status": "VERIFIED"},
        ],
        docs,
    )
    assert cyc_rep.dependencies_status == "INVALID_GRAPH"
    assert cyc_rep.cycle_detected is True
    assert cyc_rep.recommended_order == []


# ----------------------------------------------------------------------------
# 4. Application Readiness Tests
# ----------------------------------------------------------------------------
def test_readiness_all_verified_have_it_vs_need_and_not_sure() -> None:
    scheme, ev, rde = _synthetic_ready_scheme()
    profile = {"age": 25, "state": "MH"}

    # All mandatory HAVE_IT + eligibility MET + verified deps -> READY
    ready = assess_application_readiness(
        scheme, ev, rde, profile,
        document_statuses={"SYN-P6-001-D01": "HAVE_IT", "SYN-P6-001-D02": "HAVE_IT"},
        evaluation_date=EVAL_DATE,
    )
    assert ready.overall_readiness_status == "READY"
    assert ready.document_progress.available is True
    assert ready.document_progress.progress_percent == 100.0
    assert ready.document_progress.self_reported_only is True

    # NOT_SURE must NOT count as HAVE_IT!
    unsure = assess_application_readiness(
        scheme, ev, rde, profile,
        document_statuses={"SYN-P6-001-D01": "HAVE_IT", "SYN-P6-001-D02": "NOT_SURE"},
        evaluation_date=EVAL_DATE,
    )
    assert unsure.overall_readiness_status == "PARTIAL"
    assert unsure.document_progress.progress_percent == 50.0
    assert unsure.document_progress.mandatory_not_sure == 1

    # NEED_TO_OBTAIN
    need = assess_application_readiness(
        scheme, ev, rde, profile,
        document_statuses={"SYN-P6-001-D01": "NEED_TO_OBTAIN", "SYN-P6-001-D02": "NEED_TO_OBTAIN"},
        evaluation_date=EVAL_DATE,
    )
    assert need.overall_readiness_status == "PARTIAL"
    assert need.document_progress.progress_percent == 0.0


def test_readiness_blocks_misleading_100_on_unverified_or_null_or_not_evaluated() -> None:
    scheme, ev, rde = _synthetic_ready_scheme()
    # Unverified mandatory docs + blocked eligibility -> PARTIAL, progress_percent MUST be None
    scheme["eligibility_rules_json"][0]["eligibility_evaluation_allowed"] = False
    scheme["required_documents_json"][0]["verification_status"] = "SOURCE_UNAVAILABLE"
    res = assess_application_readiness(
        scheme, ev, rde, {"age": 25, "state": "MH"},
        document_statuses={"SYN-P6-001-D01": "HAVE_IT", "SYN-P6-001-D02": "HAVE_IT"},
        evaluation_date=EVAL_DATE,
    )
    assert res.overall_readiness_status != "READY"
    assert res.eligibility_evaluation_status == "NOT_EVALUATED"
    assert res.document_progress.available is False
    assert res.document_progress.progress_percent is None

    # NULL docs + NOT_EVALUATED -> UNAVAILABLE, progress_percent None
    scheme_null = dict(scheme, required_documents_json=None, document_dependencies_json=None)
    res_null = assess_application_readiness(
        scheme_null, ev, rde, {"state": "MH"}, evaluation_date=EVAL_DATE
    )
    assert res_null.overall_readiness_status == "UNAVAILABLE"
    assert res_null.document_progress.progress_percent is None
    assert res_null.dependencies_status == "UNKNOWN_UNRESEARCHED"

    # Profile conflict -> never READY
    scheme2, ev2, rde2 = _synthetic_ready_scheme()
    res_conflict = assess_application_readiness(
        scheme2, ev2, rde2, {"state": "MH", "district": "Bhopal", "age": 25},
        document_statuses={"SYN-P6-001-D01": "HAVE_IT", "SYN-P6-001-D02": "HAVE_IT"},
        evaluation_date=EVAL_DATE,
    )
    assert res_conflict.overall_readiness_status != "READY"
    assert len(res_conflict.profile_completeness.conflicts) == 1


# ----------------------------------------------------------------------------
# 5. API Endpoint Contract Tests
# ----------------------------------------------------------------------------
class _MockRepo:
    def get_scheme_for_evaluation(self, scheme_id: str) -> Any:
        if scheme_id.upper() == "MISSING-9999":
            return None
        scheme, ev, rde = _synthetic_ready_scheme()
        scheme["scheme_id"] = scheme_id.upper()
        scheme["eligibility_rules_json"][0]["eligibility_evaluation_allowed"] = False
        scheme["document_dependencies_json"] = None
        return scheme, ev, rde


def test_phase6_api_endpoints_contract() -> None:
    app.dependency_overrides[get_elig_repo] = _MockRepo
    app.dependency_overrides[get_scheme_repo] = _MockRepo
    app.dependency_overrides[get_ready_repo] = _MockRepo
    try:
        with TestClient(app) as client:
            r_fu = client.post(
                "/api/v1/eligibility/follow-ups",
                json={"scheme_id": "CEN-0038", "citizen_profile": {"state": "MH"}},
            )
            assert r_fu.status_code == 200
            assert r_fu.json()["follow_ups_available"] is False
            assert r_fu.json()["questions"] == []

            r_docs = client.get("/api/v1/schemes/CEN-0038/documents")
            assert r_docs.status_code == 200
            assert r_docs.json()["dependencies"]["dependencies_status"] == "UNKNOWN_UNRESEARCHED"

            r_rd = client.post(
                "/api/v1/readiness/check",
                json={
                    "scheme_id": "CEN-0038",
                    "citizen_profile": {"state": "MH", "age": 35},
                    "document_statuses": {"SYN-P6-001-D01": "HAVE_IT"},
                },
            )
            assert r_rd.status_code == 200
            assert r_rd.json()["overall_readiness_status"] == "PARTIAL"
            assert r_rd.json()["eligibility_evaluation_status"] == "NOT_EVALUATED"

            assert client.get("/api/v1/schemes/MISSING-9999/documents").status_code == 404
            assert client.post("/api/v1/eligibility/follow-ups", json={"scheme_id": "MISSING-9999"}).status_code == 404
            assert client.post("/api/v1/readiness/check", json={"scheme_id": "MISSING-9999"}).status_code == 404
    finally:
        app.dependency_overrides.clear()
