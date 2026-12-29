"""Tests for LGD geography dataset integrity and dynamic state-specific scheme coverage."""

from __future__ import annotations

from datetime import date
from typing import Any

from app.services.discovery_service import discover_schemes
from app.services.profile_service import validate_profile
from app.utils.geography import (
    DISTRICTS_BY_STATE,
    INDIAN_STATES_AND_UTS,
    get_districts_for_state,
    get_geography_metadata,
    is_valid_district_for_state,
    lookup_known_district_states,
)


def _sample_catalogue() -> list[dict[str, Any]]:
    return [
        {
            "scheme_id": "CEN-0001",
            "scheme_name": "Central Farmer Support",
            "description": "All-India farmer scheme",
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
            "verification_status": "PARTIALLY_VERIFIED",
            "data_completeness_status": "PARTIALLY_VERIFIED",
            "last_verified_at": date(2026, 12, 28),
            "has_evidence_record": True,
        },
        {
            "scheme_id": "MH-0001",
            "scheme_name": "Maharashtra Farmer Scheme",
            "description": "MH state scheme",
            "government_level": "STATE",
            "owner_state_code": "MH",
            "applicable_states_json": ["MH"],
            "scheme_category": "agriculture",
            "beneficiary_groups_json": ["farmers"],
            "scheme_status": "UNKNOWN",
            "rule_version": "v1",
            "benefits_is_null": False,
            "documents_is_null": False,
            "dependencies_is_null": True,
            "application_url_is_null": True,
            "verification_status": "PARTIALLY_VERIFIED",
            "data_completeness_status": "PARTIALLY_VERIFIED",
            "last_verified_at": None,
            "has_evidence_record": True,
        },
        {
            "scheme_id": "MP-0001",
            "scheme_name": "Madhya Pradesh Farmer Scheme",
            "description": "MP state scheme",
            "government_level": "STATE",
            "owner_state_code": "MP",
            "applicable_states_json": ["MP"],
            "scheme_category": "agriculture",
            "beneficiary_groups_json": ["farmers"],
            "scheme_status": "UNKNOWN",
            "rule_version": "v1",
            "benefits_is_null": False,
            "documents_is_null": False,
            "dependencies_is_null": True,
            "application_url_is_null": True,
            "verification_status": "PARTIALLY_VERIFIED",
            "data_completeness_status": "PARTIALLY_VERIFIED",
            "last_verified_at": None,
            "has_evidence_record": True,
        },
    ]


def test_lgd_dataset_completeness_and_ordering() -> None:
    meta = get_geography_metadata()
    assert meta["total_states_and_uts"] == 36
    assert meta["total_districts"] == 790
    assert len(INDIAN_STATES_AND_UTS) == 36
    assert sum(len(v) for v in DISTRICTS_BY_STATE.values()) == 790

    for code in INDIAN_STATES_AND_UTS:
        districts = get_districts_for_state(code)
        assert len(districts) >= 1
        names = [d["name"].lower() for d in districts]
        assert names == sorted(names), f"Districts not alphabetical for {code}"
        for d in districts:
            assert d["code"]
            assert d["name"]
            assert is_valid_district_for_state(d["name"], code)


def test_shared_district_names_across_states_handled_accurately() -> None:
    # Bilaspur exists in both Chhattisgarh (CG) and Himachal Pradesh (HP)
    assert lookup_known_district_states("Bilaspur") == frozenset({"CG", "HP"})
    assert validate_profile({"state": "CG", "district": "Bilaspur"}).valid is True
    assert validate_profile({"state": "HP", "district": "Bilaspur"}).valid is True
    bad = validate_profile({"state": "MH", "district": "Bilaspur"})
    assert bad.valid is False
    assert bad.conflicts[0].code == "STATE_DISTRICT_MISMATCH"

    # Cross-state mismatch for unique districts
    assert validate_profile({"state": "KA", "district": "Pune"}).valid is False
    assert validate_profile({"state": "MH", "district": "Bhopal"}).valid is False


def test_discovery_case_a_state_schemes_available() -> None:
    pv = validate_profile({"age": 35, "state": "MH", "district": "Pune", "occupation": "Farmer"})
    res = discover_schemes(pv, _sample_catalogue())
    ids = [r.scheme_id for r in res.recommendations]
    assert "CEN-0001" in ids
    assert "MH-0001" in ids
    assert "MP-0001" not in ids
    assert res.state_schemes_available is True
    assert res.state_specific_schemes_count == 1
    assert res.state_coverage_message is None


def test_discovery_case_b_state_schemes_unavailable_shows_central_and_message() -> None:
    pv = validate_profile({"age": 35, "state": "KA", "district": "Bengaluru Urban", "occupation": "Farmer"})
    res = discover_schemes(pv, _sample_catalogue())
    ids = [r.scheme_id for r in res.recommendations]
    assert ids == ["CEN-0001"]
    assert "MH-0001" not in ids
    assert "MP-0001" not in ids
    assert res.selected_state == "KA"
    assert res.selected_state_name == "Karnataka"
    assert res.state_schemes_available is False
    assert res.state_specific_schemes_count == 0
    assert res.state_coverage_message == (
        "State-specific schemes for Karnataka are currently being added to YOJANASETU. "
        "In the meantime, you can explore Central Government schemes available in your region."
    )


def test_discovery_case_c_no_state_prompts_location_and_returns_central() -> None:
    pv = validate_profile({"occupation": "Farmer"})
    res = discover_schemes(pv, _sample_catalogue())
    ids = [r.scheme_id for r in res.recommendations]
    assert ids == ["CEN-0001"]
    assert res.state_schemes_available is None
    assert res.state_coverage_message is not None
    assert "State" in res.state_coverage_message


def _rich_ranking_catalogue() -> list[dict[str, Any]]:
    base = {
        "government_level": "CENTRAL",
        "owner_state_code": None,
        "applicable_states_json": ["ALL"],
        "scheme_status": "UNKNOWN",
        "rule_version": "v1",
        "benefits_is_null": False,
        "documents_is_null": False,
        "dependencies_is_null": True,
        "application_url_is_null": True,
        "verification_status": "PARTIALLY_VERIFIED",
        "data_completeness_status": "PARTIALLY_VERIFIED",
        "last_verified_at": date(2026, 12, 28),
        "has_evidence_record": True,
    }
    return [
        {**base, "scheme_id": "CEN-0038", "scheme_name": "PM-KISAN", "description": "Income support to farmers.", "scheme_category": "agriculture", "beneficiary_groups_json": ["farmers"]},
        {**base, "scheme_id": "CEN-0005", "scheme_name": "IASRI Scholarship for M.Sc and Ph.D", "description": "Scholarship for postgraduate and Ph.D students.", "scheme_category": "education", "beneficiary_groups_json": ["students"]},
        {**base, "scheme_id": "CEN-0023", "scheme_name": "National Talent Scholarship Undergraduate", "description": "UG agriculture scholarship.", "scheme_category": "education", "beneficiary_groups_json": ["students"]},
        {**base, "scheme_id": "CEN-0027", "scheme_name": "Namo Drone Didi", "description": "Providing drones to women SHGs.", "scheme_category": "women_child", "beneficiary_groups_json": ["women", "SHGs"]},
        {**base, "scheme_id": "CEN-0051", "scheme_name": "AOGUSY Accreditation", "description": "Support for institutional accreditation.", "scheme_category": "health", "beneficiary_groups_json": ["institutions"]},
        {**base, "scheme_id": "CEN-0011", "scheme_name": "Coconut Palm Insurance Scheme", "description": "Insurance for coconut growers.", "scheme_category": "agriculture", "beneficiary_groups_json": ["farmers", "coconut growers"], "applicable_states_json": None, "benefits_is_null": True, "documents_is_null": True},
        {"scheme_id": "MH-0001", "scheme_name": "MH Exclusive", "description": "MH state only", "government_level": "STATE", "owner_state_code": "MH", "applicable_states_json": ["MH"], "scheme_category": "agriculture", "beneficiary_groups_json": ["farmers"], "scheme_status": "UNKNOWN", "rule_version": "v1", "benefits_is_null": False, "documents_is_null": False, "dependencies_is_null": True, "application_url_is_null": True, "verification_status": "PARTIALLY_VERIFIED", "data_completeness_status": "PARTIALLY_VERIFIED", "last_verified_at": None, "has_evidence_record": True},
    ]


def test_relevance_ranking_varies_by_occupation_gender_and_education() -> None:
    cat = _rich_ranking_catalogue()

    # 1. Farmer vs Student in Gujarat (no state schemes -> Central fallback)
    farmer = discover_schemes(
        validate_profile({"age": 38, "state": "GJ", "district": "Ahmedabad", "occupation": "Farmer", "annual_family_income": 120000}),
        cat,
    )
    student_pg = discover_schemes(
        validate_profile({"age": 23, "state": "GJ", "district": "Ahmedabad", "occupation": "Student", "education_level": "Postgraduate"}),
        cat,
    )

    assert farmer.recommendations[0].scheme_id == "CEN-0038"
    assert student_pg.recommendations[0].scheme_id == "CEN-0005"  # PG/Ph.D matches education metadata
    assert farmer.recommendations[0].scheme_id != student_pg.recommendations[0].scheme_id

    # All 6 Central schemes accessible (none dropped, MH-0001 excluded!)
    farmer_all_ids = [r.scheme_id for r in farmer.recommendations + farmer.other_schemes]
    assert len(farmer_all_ids) == 6
    assert farmer.confirmed_applicable_count == 5
    assert farmer.unknown_applicability_count == 1
    assert "MH-0001" not in farmer_all_ids
    assert "CEN-0051" in farmer_all_ids  # institutional-only still accessible
    assert "CEN-0011" in farmer_all_ids  # NULL applicable_states still accessible with UNKNOWN flag
    c11 = next(r for r in farmer.recommendations + farmer.other_schemes if r.scheme_id == "CEN-0011")
    assert c11.geographic_applicability_status == "UNKNOWN"
    assert "Geographical applicability not verified" in c11.discovery_reason

    # Age & income never fabricate matches; reported honestly as unknown criteria
    top_farmer = farmer.recommendations[0]
    assert any("Age criteria are not sufficiently documented" in u for u in top_farmer.unknown_details)
    assert any("Income criteria are not sufficiently documented" in u for u in top_farmer.unknown_details)
    assert top_farmer.relevance_label == "Strong catalogue relevance"
    assert "occupation" in top_farmer.matched_attributes
    assert "%" not in top_farmer.discovery_reason

    # 2. Gender ranking difference: Namo Drone Didi prioritized for Female, lowered for Male
    female = discover_schemes(
        validate_profile({"age": 30, "state": "GJ", "district": "Surat", "gender": "Female"}),
        cat,
    )
    male = discover_schemes(
        validate_profile({"age": 30, "state": "GJ", "district": "Surat", "gender": "Male"}),
        cat,
    )
    assert female.recommendations[0].scheme_id == "CEN-0027"
    assert female.recommendations[0].relevance_label == "Strong catalogue relevance"
    assert "gender" in female.recommendations[0].matched_attributes

    male_rec_ids = [r.scheme_id for r in male.recommendations]
    assert "CEN-0027" not in male_rec_ids  # lowered out of Top recommendations
    male_other_ids = [r.scheme_id for r in male.other_schemes]
    assert "CEN-0027" in male_other_ids  # still accessible transparently!
    drone_male = next(r for r in male.other_schemes if r.scheme_id == "CEN-0027")
    assert drone_male.relevance_label == "Limited information available"

