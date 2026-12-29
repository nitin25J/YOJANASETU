"""Tests for V5 response normalization, repositories, and /api/v1/v5/schemes endpoints."""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi.testclient import TestClient

from app.api.schemes_v5 import (
    get_documents_v5_repository,
    get_eligibility_v5_repository,
    get_scheme_v5_repository,
)
from app.main import app
from app.repositories.documents_v5_repository import _format_document_items
from app.repositories.eligibility_v5_repository import _build_citizen_criteria
from app.utils.response_normalizer import normalize_v5_response


def test_response_normalizer_strips_nulls_placeholders_and_internal_keys() -> None:
    raw = {
        "scheme_id": "CEN-0038",
        "scheme_name": "PM-KISAN",
        "empty_str": "   ",
        "null_val": None,
        "none_literal": "None",
        "placeholder_na": "N/A",
        "placeholder_nr": "Not Required",
        "placeholder_ns": "Not specified in provided information.",
        "empty_dict": {},
        "nested": {
            "keep": "hello",
            "drop": "NULL",
            "empty_arr": [],
            "raw_fields": {"leak": "no"},
            "is_suspected_boilerplate": True,
        },
        "source_sha256": "deadbeef",
        "match_status": "MATCHED_EXACT",
        "last_verified_date": date(2026, 12, 28),
        "documents": [],
    }
    cleaned = normalize_v5_response(raw, preserve_empty_keys=frozenset({"documents"}))

    assert cleaned["scheme_id"] == "CEN-0038"
    assert cleaned["last_verified_date"] == "2026-12-28"
    assert cleaned["documents"] == []
    assert cleaned["nested"] == {"keep": "hello"}
    for dropped in (
        "empty_str",
        "null_val",
        "none_literal",
        "placeholder_na",
        "placeholder_nr",
        "placeholder_ns",
        "empty_dict",
        "source_sha256",
        "match_status",
    ):
        assert dropped not in cleaned


def test_eligibility_builder_excludes_boilerplate_and_preserves_and_or_groups() -> None:
    raw_criteria = [
        {
            "field_key": "annual_family_income",
            "label": "Annual Family Income",
            "text": "Parents’ annual income must not exceed ₹1,00,000.",
            "is_additional": False,
            "is_suspected_boilerplate": True,
        },
        {
            "field_key": "eligible_course",
            "label": "Eligible Course / Qualification",
            "text": "Not applicable; the scheme is for farmers.",
            "is_additional": False,
            "is_suspected_boilerplate": False,
        },
        {
            "field_key": "gender_requirement",
            "label": "Gender Requirement",
            "text": "Applicant must be female.",
            "is_additional": False,
            "is_suspected_boilerplate": False,
        },
        {
            "field_key": "additional_requirement_1",
            "label": "Alternative Qualification",
            "text": "Applicants must satisfy at least one of the following: A or B.",
            "is_additional": True,
            "is_suspected_boilerplate": False,
        },
        {
            "field_key": "additional_requirement_2",
            "label": "Land Limit",
            "text": "Maximum landholding is 5 hectares.",
            "is_additional": True,
            "is_suspected_boilerplate": False,
        },
    ]

    criteria, groups = _build_citizen_criteria("CEN-TEST", raw_criteria)
    # Boilerplate + prose "Not applicable;" excluded cleanly
    assert len(criteria) == 3
    texts = [c["criterion_text"] for c in criteria]
    assert not any("1,00,000" in t for t in texts)
    assert not any("Not applicable" in t for t in texts)

    # No internal boilerplate flags exposed
    for c in criteria:
        assert "is_suspected_boilerplate" not in c
        assert "raw_fields" not in c

    # AND and OR groups both preserved
    ops = {g["group_operator"] for g in groups}
    assert ops == {"AND", "OR"}
    land = next(c for c in criteria if "5 hectares" in c["criterion_text"])
    assert land["unit"] == "hectares"


def test_documents_formatter_splits_items_and_omits_placeholder_authority() -> None:
    doc_row = {
        "requirement_type": "CONDITIONAL",
        "applicable_condition": "Applicable to farmers.",
        "issuing_authority": "Not specified in provided information.",
        "checklist_items": [
            {
                "item_order": 1,
                "section": "For Farmers",
                "name": "Identity Proof",
                "item_type": "document",
                "alternatives": ["Aadhaar Card", "Voter ID"],
            },
            {
                "item_order": 2,
                "section": None,
                "name": "Bank Passbook",
                "item_type": "document",
                "alternatives": [],
                "notes": "First page copy.",
            },
        ],
    }
    items = _format_document_items("CEN-0038", doc_row)
    assert len(items) == 2
    assert items[0]["document_id"] == "CEN-0038-D01"
    assert "Options: Aadhaar Card; Voter ID" in items[0]["description"]
    assert "issuing_authority" not in items[0]
    assert items[0]["status_options"] == ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"]


class _FakeSchemeV5Repo:
    def list_schemes(self, **kwargs: Any) -> dict[str, Any]:
        return {
            "schemes": [
                {
                    "scheme_id": "CEN-0038",
                    "scheme_name": "Pradhan Mantri Kisan Samman Nidhi",
                    "level": "CENTRAL",
                    "applicable_states": ["ALL"],
                    "category": "agriculture",
                    "verified": True,
                    "scheme_status": "ACTIVE",
                    "eligibility_evaluation_allowed": False,
                }
            ],
            "total": 1,
            "page": kwargs.get("page", 1),
            "page_size": kwargs.get("page_size", 20),
            "total_pages": 1,
        }

    def get_scheme_by_id(self, scheme_id: str) -> dict[str, Any] | None:
        if scheme_id.upper() == "MISSING-9999":
            return None
        return {
            "scheme_id": scheme_id.upper(),
            "scheme_name": "PM-KISAN",
            "level": "CENTRAL",
            "applicable_states": ["ALL"],
            "category": "agriculture",
            "description": "Income support to landholding farmer families by DBT.",
            "benefits": [{"title": "Annual income support"}],
            "application_steps": [{"step_order": 1, "title": "View scheme details"}],
            "official_sources": {"official_information_url": "https://www.myscheme.gov.in/schemes/pm-kisan"},
            "verified": True,
            "scheme_status": "ACTIVE",
            "last_verified_date": "2026-12-28",
            "eligibility_evaluation_allowed": False,
        }


class _FakeEligV5Repo:
    def get_eligibility_by_scheme_id(self, scheme_id: str) -> dict[str, Any] | None:
        if scheme_id.upper() == "MISSING-9999":
            return None
        return {
            "scheme_id": scheme_id.upper(),
            "scheme_name": "PM-KISAN",
            "criteria": [
                {
                    "criterion_id": f"{scheme_id.upper()}-C01",
                    "label": "Landholding Requirement",
                    "criterion_text": "Belong to a landholding farmer family.",
                    "group_id": "additional_requirements",
                    "group_operator": "AND",
                }
            ],
            "criteria_groups": [
                {
                    "group_id": "additional_requirements",
                    "group_label": "Additional Requirements",
                    "group_operator": "AND",
                    "criterion_ids": [f"{scheme_id.upper()}-C01"],
                }
            ],
            "eligibility_evaluation_allowed": False,
        }


class _FakeDocsV5Repo:
    def get_documents_by_scheme_id(self, scheme_id: str) -> dict[str, Any] | None:
        if scheme_id.upper() == "MISSING-9999":
            return None
        if scheme_id.upper() == "MP-0001":
            return {
                "scheme_id": "MP-0001",
                "scheme_name": "Shaikshanik Chatravriti Yojana",
                "documents": [],
                "status_options": ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
            }
        return {
            "scheme_id": scheme_id.upper(),
            "scheme_name": "PM-KISAN",
            "documents": [
                {
                    "document_id": f"{scheme_id.upper()}-D01",
                    "document_name": "Aadhaar Card",
                    "requirement_type": "OPTIONAL",
                    "status_options": ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
                }
            ],
            "status_options": ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
        }


def test_v5_api_routes_contracts_and_404() -> None:
    app.dependency_overrides[get_scheme_v5_repository] = _FakeSchemeV5Repo
    app.dependency_overrides[get_eligibility_v5_repository] = _FakeEligV5Repo
    app.dependency_overrides[get_documents_v5_repository] = _FakeDocsV5Repo
    try:
        with TestClient(app) as client:
            r_list = client.get("/api/v1/v5/schemes?search=kisan&level=CENTRAL&state=GJ&category=agriculture&verification=true")
            assert r_list.status_code == 200
            assert r_list.json()["total"] == 1
            assert r_list.json()["schemes"][0]["eligibility_evaluation_allowed"] is False

            r_detail = client.get("/api/v1/v5/schemes/CEN-0038")
            assert r_detail.status_code == 200
            assert r_detail.json()["benefits"][0]["title"] == "Annual income support"
            assert r_detail.json()["eligibility_evaluation_allowed"] is False

            r_elig = client.get("/api/v1/v5/schemes/CEN-0038/eligibility")
            assert r_elig.status_code == 200
            eb = r_elig.json()
            assert eb["eligibility_evaluation_allowed"] is False
            assert len(eb["criteria"]) == 1
            assert eb["criteria_groups"][0]["group_operator"] == "AND"

            r_docs = client.get("/api/v1/v5/schemes/CEN-0038/documents")
            assert r_docs.status_code == 200
            assert r_docs.json()["documents"][0]["document_id"] == "CEN-0038-D01"

            # Master-only scheme with no docs returns 200 OK empty checklist
            r_docs_empty = client.get("/api/v1/v5/schemes/MP-0001/documents")
            assert r_docs_empty.status_code == 200
            assert r_docs_empty.json()["documents"] == []

            # Unknown scheme returns proper 404 across all three endpoints
            for suffix in ("", "/eligibility", "/documents"):
                r_404 = client.get(f"/api/v1/v5/schemes/MISSING-9999{suffix}")
                assert r_404.status_code == 404
    finally:
        app.dependency_overrides.clear()
