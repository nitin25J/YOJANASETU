"""Automated tests for geography, catalogue API, and Top-10 discovery (no DB writes)."""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi.testclient import TestClient

from app.api.schemes import get_scheme_repository
from app.main import app
from app.models.scheme import CollectionStatus, SchemeDetailResponse, SchemeListResponse, SchemeSummary
from app.repositories.scheme_repository import _collection_status
from app.services.discovery_service import (
    EVALUATION_STATUS_LABEL,
    MAX_DISCOVERY_RESULTS,
    RELEVANCE_LABELS,
    discover_schemes,
)
from app.services.profile_service import validate_profile
from app.utils.geography import evaluate_geographic_applicability


def _sample_discovery_catalogue() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    # 12 Central farmer schemes (to test max 10 cap)
    for i in range(1, 13):
        rows.append(
            {
                "scheme_id": f"CEN-{i:04d}",
                "scheme_name": f"Central Farmer Scheme {i}",
                "description": "Support for farmers",
                "government_level": "CENTRAL",
                "owner_state_code": None,
                "applicable_states_json": ["ALL"],
                "scheme_category": "agriculture",
                "beneficiary_groups_json": ["farmers"],
                "scheme_status": "UNKNOWN",
                "rule_version": "v1",
                "benefits_is_null": False,
                "documents_is_null": False,
                "dependencies_is_null": True,
                "application_url_is_null": True,
                "verification_status": "PARTIALLY_VERIFIED" if i % 2 == 0 else "SOURCE_UNAVAILABLE",
                "data_completeness_status": "PARTIALLY_VERIFIED" if i % 2 == 0 else "CATALOGUE_ONLY",
                "last_verified_at": date(2026, 12, 27) if i % 2 == 0 else None,
                "has_evidence_record": i % 2 == 0,
            }
        )
    # Central scheme with NULL applicable_states_json
    rows.append(
        {
            "scheme_id": "CEN-0099",
            "scheme_name": "Unknown Applicability Agri Scheme",
            "description": "Farmer scheme with NULL applicable_states",
            "government_level": "CENTRAL",
            "owner_state_code": None,
            "applicable_states_json": None,
            "scheme_category": "agriculture",
            "beneficiary_groups_json": ["farmers"],
            "scheme_status": "UNKNOWN",
            "rule_version": "v1",
            "benefits_is_null": False,
            "documents_is_null": True,
            "dependencies_is_null": True,
            "application_url_is_null": True,
            "verification_status": "SOURCE_UNAVAILABLE",
            "data_completeness_status": "CATALOGUE_ONLY",
            "last_verified_at": None,
            "has_evidence_record": False,
        }
    )
    # Maharashtra scheme (farmer + women)
    rows.append(
        {
            "scheme_id": "MH-0001",
            "scheme_name": "Maharashtra Farmer & Women Support",
            "description": "State scheme",
            "government_level": "STATE",
            "owner_state_code": "MH",
            "applicable_states_json": ["MH"],
            "scheme_category": "agriculture",
            "beneficiary_groups_json": ["farmers", "women"],
            "scheme_status": "UNKNOWN",
            "rule_version": "v1",
            "benefits_is_null": True,
            "documents_is_null": True,
            "dependencies_is_null": True,
            "application_url_is_null": True,
            "verification_status": "CONFLICT_FOUND",
            "data_completeness_status": "NEEDS_REVIEW",
            "last_verified_at": None,
            "has_evidence_record": True,
        }
    )
    # Madhya Pradesh scheme (farmer)
    rows.append(
        {
            "scheme_id": "MP-0001",
            "scheme_name": "MP Farmer Scheme",
            "description": "MP only",
            "government_level": "STATE",
            "owner_state_code": "MP",
            "applicable_states_json": ["MP"],
            "scheme_category": "agriculture",
            "beneficiary_groups_json": ["farmers"],
            "scheme_status": "ACTIVE",
            "rule_version": "v1",
            "benefits_is_null": False,
            "documents_is_null": False,
            "dependencies_is_null": True,
            "application_url_is_null": False,
            "verification_status": "PARTIALLY_VERIFIED",
            "data_completeness_status": "PARTIALLY_VERIFIED",
            "last_verified_at": date(2026, 12, 28),
            "has_evidence_record": True,
        }
    )
    # Unrelated housing scheme
    rows.append(
        {
            "scheme_id": "CEN-0200",
            "scheme_name": "Generic Institutional Regulation",
            "description": "Institutions only",
            "government_level": "CENTRAL",
            "owner_state_code": None,
            "applicable_states_json": ["ALL"],
            "scheme_category": "housing",
            "beneficiary_groups_json": ["institutions"],
            "scheme_status": "UNKNOWN",
            "rule_version": "v1",
            "benefits_is_null": False,
            "documents_is_null": False,
            "dependencies_is_null": True,
            "application_url_is_null": True,
            "verification_status": "SOURCE_UNAVAILABLE",
            "data_completeness_status": "CATALOGUE_ONLY",
            "last_verified_at": None,
            "has_evidence_record": False,
        }
    )
    return rows


def test_geographic_applicability_rules() -> None:
    assert evaluate_geographic_applicability(["ALL"], None, "CENTRAL", "MH") == "APPLICABLE"
    assert evaluate_geographic_applicability(["ALL"], None, "CENTRAL", "KA") == "APPLICABLE"
    assert evaluate_geographic_applicability(["ALL"], None, "CENTRAL", None) == "APPLICABLE"
    assert evaluate_geographic_applicability(["MH"], "MH", "STATE", "MH") == "APPLICABLE"
    assert evaluate_geographic_applicability(["MH"], "MH", "STATE", "MP") == "NOT_APPLICABLE"
    assert evaluate_geographic_applicability(["MP"], "MP", "STATE", "MH") == "NOT_APPLICABLE"
    assert evaluate_geographic_applicability(["MH"], "MH", "STATE", None) == "UNKNOWN"
    assert evaluate_geographic_applicability(None, None, "CENTRAL", "MH") == "UNKNOWN"
    assert evaluate_geographic_applicability([], None, "CENTRAL", "MH") == "UNKNOWN"


def test_null_vs_empty_array_collection_status() -> None:
    null_status = _collection_status(None, entity_name="Required documents")
    empty_status = _collection_status([], entity_name="Required documents")
    pop_status = _collection_status([{"item_id": "D1"}], entity_name="Required documents")
    assert null_status.availability == "UNKNOWN_NULL"
    assert null_status.item_count is None
    assert "Do NOT assume none" in null_status.note
    assert empty_status.availability == "VERIFIED_EMPTY"
    assert empty_status.item_count == 0
    assert pop_status.availability == "POPULATED"
    assert pop_status.item_count == 1


def test_discovery_maharashtra_cap_10_and_excludes_mp() -> None:
    cat = _sample_discovery_catalogue()
    pv = validate_profile({"age": 35, "state": "MH", "district": "Pune", "occupation": "Farmer", "gender": "Female"})
    res = discover_schemes(pv, cat)

    assert len(res.recommendations) == MAX_DISCOVERY_RESULTS == 10
    rec_ids = [r.scheme_id for r in res.recommendations]
    assert "MP-0001" not in rec_ids
    assert "MH-0001" in rec_ids
    assert res.recommendations[0].scheme_id == "MH-0001"  # most matched signals + exact state match
    assert "CEN-0200" not in rec_ids

    for rec in res.recommendations:
        assert rec.relevance_label in RELEVANCE_LABELS
        assert rec.evaluation_status_label == EVALUATION_STATUS_LABEL
        assert rec.rule_evaluation_available is False
        assert rec.discovery_reason
        assert "eligible" not in rec.relevance_label.lower()
        assert "%" not in rec.discovery_reason


def test_discovery_mp_includes_mp_and_excludes_mh() -> None:
    cat = _sample_discovery_catalogue()
    pv = validate_profile({"state": "MP", "occupation": "Farmer"})
    res = discover_schemes(pv, cat)
    rec_ids = [r.scheme_id for r in res.recommendations]
    assert "MP-0001" in rec_ids
    assert "MH-0001" not in rec_ids
    assert res.recommendations[0].scheme_id == "MP-0001"


def test_discovery_preserves_null_applicability_as_unknown() -> None:
    cat = [_sample_discovery_catalogue()[12]]  # CEN-0099 with applicable_states_json = None
    pv = validate_profile({"state": "MH", "occupation": "Farmer"})
    res = discover_schemes(pv, cat)
    assert len(res.recommendations) == 1
    assert res.recommendations[0].geographic_applicability_status == "UNKNOWN"
    assert any("Applicable states unknown" in m for m in res.recommendations[0].missing_catalogue_info)


def test_discovery_no_irrelevant_padding_and_invalid_profile_returns_empty() -> None:
    cat = _sample_discovery_catalogue()
    # State only, zero demographic/occupation match signals -> 0 padded results
    pv_state_only = validate_profile({"state": "MH"})
    res_empty = discover_schemes(pv_state_only, cat)
    assert res_empty.recommendations == []
    assert res_empty.total_matched_before_limit == 0

    # Conflicting profile -> 0 recommendations
    pv_conflict = validate_profile({"state": "MH", "district": "Bhopal", "occupation": "Farmer"})
    assert pv_conflict.valid is False
    res_conflict = discover_schemes(pv_conflict, cat)
    assert res_conflict.recommendations == []


class _FakeRepo:
    def list_schemes(self, **kwargs: Any) -> SchemeListResponse:
        return SchemeListResponse(
            schemes=[
                SchemeSummary(
                    scheme_id="MH-0002",
                    scheme_name="Sample MH Scheme",
                    government_level="STATE",
                    owner_state_code="MH",
                    applicable_states=["MH"],
                    geographic_applicability_status="APPLICABLE",
                    scheme_category="education",
                    implementing_ministry_department="Dept",
                    beneficiary_groups=["students"],
                    scheme_status="UNKNOWN",
                    rule_version="v1",
                    verification_status="PARTIALLY_VERIFIED",
                    data_completeness_status="PARTIALLY_VERIFIED",
                    last_verified_at=None,
                )
            ],
            total=1,
            page=kwargs.get("page", 1),
            page_size=kwargs.get("page_size", 20),
            total_pages=1,
        )

    def get_scheme_by_id(self, scheme_id: str) -> SchemeDetailResponse | None:
        if scheme_id.upper() == "MISSING-9999":
            return None
        null_st = CollectionStatus(availability="UNKNOWN_NULL", item_count=None, note="Unknown")
        pop_st = CollectionStatus(availability="POPULATED", item_count=1, note="1 entry")
        return SchemeDetailResponse(
            scheme_id=scheme_id.upper(),
            scheme_name="Sample",
            description="Desc",
            rule_version="v1",
            government_level="STATE",
            owner_state_code="MH",
            applicable_states=["MH"],
            applicable_states_status=pop_st,
            scheme_category="education",
            implementing_ministry_department="Dept",
            beneficiary_groups=["students"],
            scheme_status="UNKNOWN",
            benefits=None,
            benefits_status=null_st,
            eligibility_rules=[{"rule_id": "R1"}],
            eligibility_rules_status=pop_st,
            required_documents=None,
            required_documents_status=null_st,
            document_dependencies=None,
            document_dependencies_status=null_st,
            application_steps=[{"step_id": "S1"}],
            official_url_trust_note="Note",
            verification_status="CONFLICT_FOUND",
            data_completeness_status="NEEDS_REVIEW",
        )

    def list_current_schemes_for_discovery(self) -> list[dict[str, Any]]:
        return _sample_discovery_catalogue()


def test_catalogue_and_discovery_http_endpoints() -> None:
    app.dependency_overrides[get_scheme_repository] = _FakeRepo
    try:
        with TestClient(app) as client:
            r_list = client.get("/api/v1/schemes?state=MH&scheme_category=education&page=1&page_size=10")
            assert r_list.status_code == 200
            assert r_list.json()["total"] == 1

            r_detail = client.get("/api/v1/schemes/MH-0001")
            assert r_detail.status_code == 200
            body = r_detail.json()
            assert body["required_documents"] is None
            assert body["required_documents_status"]["availability"] == "UNKNOWN_NULL"
            assert body["rule_evaluation_available"] is False

            r_404 = client.get("/api/v1/schemes/MISSING-9999")
            assert r_404.status_code == 404

            r_rec = client.post("/api/v1/schemes/recommendations", json={"state": "MH", "occupation": "Farmer"})
            assert r_rec.status_code == 200
            rec_body = r_rec.json()
            assert len(rec_body["recommendations"]) == 10
            assert "eligibility_percentage" not in str(rec_body).lower()
    finally:
        app.dependency_overrides.clear()
