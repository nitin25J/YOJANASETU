"""Automated tests for 10-question stateless citizen profile validation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.services.profile_service import validate_profile


def test_complete_valid_profile() -> None:
    payload = {
        "age": 35,
        "state": "Maharashtra",
        "district": "  pune  ",
        "annual_family_income": 120000,
        "occupation": "farmer",
        "gender": "Male",
        "marital_status": "Married",
        "education_level": "Secondary",
        "household_size": 4,
        "disability_status": "No",
    }
    res = validate_profile(payload)
    assert res.valid is True
    assert res.missing_fields == []
    assert res.unknown_fields == []
    assert res.conflicts == []
    assert res.validation_errors == []
    assert res.normalized_profile.state == "MH"
    assert res.normalized_profile.district == "pune"
    assert res.normalized_profile.occupation == "Farmer"
    assert res.normalized_profile.annual_family_income == 120000.0
    assert res.normalized_profile.income_currency == "INR"
    assert res.normalized_profile.income_period == "ANNUAL"
    assert res.normalized_profile.disability_status == "No"


def test_incomplete_profile_keeps_missing_unknown_not_false() -> None:
    payload = {"state": "MP", "occupation": "Farmer"}
    res = validate_profile(payload)
    assert res.valid is True
    assert "age" in res.missing_fields
    assert "annual_family_income" in res.missing_fields
    assert "disability_status" in res.missing_fields
    assert res.normalized_profile.disability_status is None
    assert res.normalized_profile.age is None
    assert res.unknown_fields == res.missing_fields


def test_negative_age_and_invalid_age_types_rejected() -> None:
    for bad_age in (-1, 150, "35", True, 22.5):
        res = validate_profile({"age": bad_age})
        assert res.valid is False
        assert any(e.field == "age" for e in res.validation_errors)


def test_negative_income_and_invalid_income_type_rejected() -> None:
    for bad_income in (-100, "10000", False, float("inf")):
        res = validate_profile({"annual_family_income": bad_income})
        assert res.valid is False
        assert any(e.field == "annual_family_income" for e in res.validation_errors)


def test_invalid_household_size_rejected() -> None:
    for bad_hh in (0, -2, "4", True, 99):
        res = validate_profile({"household_size": bad_hh})
        assert res.valid is False
        assert any(e.field == "household_size" for e in res.validation_errors)


def test_prefer_not_to_say_and_other_not_listed_supported() -> None:
    payload = {
        "age": 30,
        "state": "MP",
        "district": "Other",
        "occupation": "Other / Not listed",
        "gender": "Prefer not to say",
        "marital_status": "Prefer not to say",
        "education_level": "Other",
        "disability_status": "Prefer not to say",
    }
    res = validate_profile(payload)
    assert res.valid is True
    assert res.normalized_profile.district == "Other / Not listed"
    assert res.normalized_profile.occupation == "Other / Not listed"
    assert res.normalized_profile.education_level == "Other / Not listed"
    assert res.normalized_profile.gender == "Prefer not to say"
    assert res.normalized_profile.marital_status == "Prefer not to say"
    assert res.normalized_profile.disability_status == "Prefer not to say"
    assert "gender" in res.unknown_fields
    assert "marital_status" in res.unknown_fields
    assert "disability_status" in res.unknown_fields


def test_state_district_validation_authoritative_conflict_only() -> None:
    # Genuine contradiction (SYN-009 pattern: Bhopal is in MP, not MH)
    bad = validate_profile({"state": "MH", "district": "Bhopal"})
    assert bad.valid is False
    assert len(bad.conflicts) == 1
    assert bad.conflicts[0].code == "STATE_DISTRICT_MISMATCH"

    # Valid combination
    ok = validate_profile({"state": "MH", "district": "Pune"})
    assert ok.valid is True
    assert ok.conflicts == []

    # Unlisted district must NOT be falsely flagged
    unlisted = validate_profile({"state": "KA", "district": "Shimoga Rural Custom"})
    assert unlisted.valid is True
    assert unlisted.conflicts == []


def test_sensitive_fields_rejected() -> None:
    res = validate_profile({"state": "MH", "aadhaar_number": "123456789012", "bank_account_number": "9999"})
    assert res.valid is False
    codes = {e.code for e in res.validation_errors}
    assert "SENSITIVE_FIELD_DISALLOWED" in codes
    assert "123456789012" not in res.model_dump_json()


def test_profile_validate_http_endpoint() -> None:
    with TestClient(app) as client:
        r = client.post("/api/v1/profile/validate", json={"age": 24, "state": "MH", "occupation": "Student"})
    assert r.status_code == 200
    body = r.json()
    assert body["valid"] is True
    assert body["normalized_profile"]["income_currency"] == "INR"
    assert body["normalized_profile"]["income_period"] == "ANNUAL"
    assert "household_size" in body["missing_fields"]
