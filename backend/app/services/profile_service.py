"""Stateless citizen profile validation service (10 core questions only).

Responsibilities:
- Validate types, ranges, and normalized formats.
- Preserve missing/null/declined values as UNKNOWN (never convert to false).
- Detect ONLY authoritatively supported contradictions (e.g., MH + Bhopal).
- Reject sensitive fields (Aadhaar, bank details, document uploads).
- Never persist citizen profiles to PostgreSQL and never evaluate scheme eligibility.
"""

from __future__ import annotations

import math
from typing import Any

from app.models.profile import (
    ALLOWED_DISABILITY_STATUSES,
    ALLOWED_EDUCATION_LEVELS,
    ALLOWED_GENDERS,
    ALLOWED_MARITAL_STATUSES,
    ALLOWED_OCCUPATIONS,
    CORE_PROFILE_FIELDS,
    DISALLOWED_SENSITIVE_FIELDS,
    MAX_AGE,
    MAX_HOUSEHOLD_SIZE,
    NormalizedCitizenProfile,
    ProfileConflict,
    ProfileValidationError,
    ProfileValidationResponse,
)
from app.utils.geography import (
    INDIAN_STATES_AND_UTS,
    lookup_known_district_states,
    normalize_state_code,
)


def _clean_str(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        return None
    collapsed = " ".join(value.strip().split())
    return collapsed if collapsed != "" else None


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_profile(raw_payload: dict[str, Any]) -> ProfileValidationResponse:
    """Validate and normalize the 10-question citizen profile without persistence."""
    errors: list[ProfileValidationError] = []
    conflicts: list[ProfileConflict] = []

    if not isinstance(raw_payload, dict):
        return ProfileValidationResponse(
            valid=False,
            normalized_profile=NormalizedCitizenProfile(),
            missing_fields=list(CORE_PROFILE_FIELDS),
            unknown_fields=list(CORE_PROFILE_FIELDS),
            conflicts=[],
            validation_errors=[
                ProfileValidationError(
                    field="profile",
                    code="INVALID_PAYLOAD_TYPE",
                    message="Profile payload must be a JSON object.",
                )
            ],
            next_action="Submit a valid JSON object containing citizen profile fields.",
        )

    # Check disallowed sensitive fields & unexpected extra keys (never echo raw values!)
    allowed_keys = set(CORE_PROFILE_FIELDS)
    for key in sorted(raw_payload.keys()):
        key_lower = key.strip().lower()
        if key_lower in DISALLOWED_SENSITIVE_FIELDS:
            errors.append(
                ProfileValidationError(
                    field=key,
                    code="SENSITIVE_FIELD_DISALLOWED",
                    message="Do not submit Aadhaar numbers, bank details, PAN, or uploaded documents.",
                )
            )
        elif key not in allowed_keys:
            errors.append(
                ProfileValidationError(
                    field=key,
                    code="UNEXPECTED_FIELD",
                    message=f"Field '{key}' is not part of the 10 core citizen profile questions.",
                )
            )

    normalized: dict[str, Any] = {}

    # 1. Age (non-negative strict int, 0..MAX_AGE)
    raw_age = raw_payload.get("age")
    if raw_age is None or (isinstance(raw_age, str) and raw_age.strip() == ""):
        normalized["age"] = None
    elif not _is_strict_int(raw_age):
        normalized["age"] = None
        errors.append(
            ProfileValidationError(
                field="age",
                code="INVALID_AGE_TYPE",
                message="Age must be a whole integer number of completed years.",
            )
        )
    elif raw_age < 0 or raw_age > MAX_AGE:
        normalized["age"] = None
        errors.append(
            ProfileValidationError(
                field="age",
                code="AGE_OUT_OF_RANGE",
                message=f"Age must be between 0 and {MAX_AGE}.",
            )
        )
    else:
        normalized["age"] = raw_age

    # 2. Residential state (2-letter code or official Indian state/UT name)
    raw_state = raw_payload.get("state")
    if raw_state is None or (isinstance(raw_state, str) and raw_state.strip() == ""):
        normalized["state"] = None
    elif not isinstance(raw_state, str):
        normalized["state"] = None
        errors.append(
            ProfileValidationError(
                field="state",
                code="INVALID_STATE_TYPE",
                message="State must be a text string (state name or 2-letter code).",
            )
        )
    else:
        state_code = normalize_state_code(raw_state)
        if state_code is None:
            normalized["state"] = None
            errors.append(
                ProfileValidationError(
                    field="state",
                    code="UNKNOWN_STATE",
                    message="State did not match a recognized Indian state or union territory.",
                )
            )
        else:
            normalized["state"] = state_code

    # 3. District (free text normalized; supports 'Other / Not listed')
    raw_district = raw_payload.get("district")
    if raw_district is None or (isinstance(raw_district, str) and raw_district.strip() == ""):
        normalized["district"] = None
    elif not isinstance(raw_district, str):
        normalized["district"] = None
        errors.append(
            ProfileValidationError(
                field="district",
                code="INVALID_DISTRICT_TYPE",
                message="District must be a text string.",
            )
        )
    else:
        cleaned_district = _clean_str(raw_district)
        if cleaned_district and cleaned_district.lower() in ("other", "other / not listed"):
            normalized["district"] = "Other / Not listed"
        else:
            normalized["district"] = cleaned_district

    # 4. Annual family income (INR, finite number >= 0)
    raw_income = raw_payload.get("annual_family_income")
    if raw_income is None or (isinstance(raw_income, str) and raw_income.strip() == ""):
        normalized["annual_family_income"] = None
    elif isinstance(raw_income, bool) or not isinstance(raw_income, (int, float)):
        normalized["annual_family_income"] = None
        errors.append(
            ProfileValidationError(
                field="annual_family_income",
                code="INVALID_INCOME_TYPE",
                message="Annual family income must be a numeric amount in INR.",
            )
        )
    elif not math.isfinite(float(raw_income)) or float(raw_income) < 0:
        normalized["annual_family_income"] = None
        errors.append(
            ProfileValidationError(
                field="annual_family_income",
                code="NEGATIVE_OR_INVALID_INCOME",
                message="Annual family income must be a non-negative finite number in INR.",
            )
        )
    else:
        normalized["annual_family_income"] = float(raw_income)

    # 5. Occupation / employment status
    raw_occ = raw_payload.get("occupation")
    if raw_occ is None or (isinstance(raw_occ, str) and raw_occ.strip() == ""):
        normalized["occupation"] = None
    elif not isinstance(raw_occ, str):
        normalized["occupation"] = None
        errors.append(
            ProfileValidationError(
                field="occupation",
                code="INVALID_OCCUPATION_TYPE",
                message="Occupation must be a text string.",
            )
        )
    else:
        cleaned_occ = _clean_str(raw_occ) or ""
        if cleaned_occ.lower() in ALLOWED_OCCUPATIONS:
            normalized["occupation"] = ALLOWED_OCCUPATIONS[cleaned_occ.lower()]
        else:
            # Support custom occupations safely as normalized free text without rejecting
            normalized["occupation"] = cleaned_occ

    # 6. Gender (supports 'Other / Not listed' and 'Prefer not to say')
    raw_gender = raw_payload.get("gender")
    if raw_gender is None or (isinstance(raw_gender, str) and raw_gender.strip() == ""):
        normalized["gender"] = None
    elif not isinstance(raw_gender, str):
        normalized["gender"] = None
        errors.append(
            ProfileValidationError(
                field="gender",
                code="INVALID_GENDER_TYPE",
                message="Gender must be a text string.",
            )
        )
    else:
        key = (_clean_str(raw_gender) or "").lower()
        if key in ALLOWED_GENDERS:
            normalized["gender"] = ALLOWED_GENDERS[key]
        else:
            normalized["gender"] = None
            errors.append(
                ProfileValidationError(
                    field="gender",
                    code="INVALID_GENDER_VALUE",
                    message="Gender must be Female, Male, Transgender, Other / Not listed, or Prefer not to say.",
                )
            )

    # 7. Marital status (supports 'Other / Not listed' and 'Prefer not to say')
    raw_marital = raw_payload.get("marital_status")
    if raw_marital is None or (isinstance(raw_marital, str) and raw_marital.strip() == ""):
        normalized["marital_status"] = None
    elif not isinstance(raw_marital, str):
        normalized["marital_status"] = None
        errors.append(
            ProfileValidationError(
                field="marital_status",
                code="INVALID_MARITAL_STATUS_TYPE",
                message="Marital status must be a text string.",
            )
        )
    else:
        key = (_clean_str(raw_marital) or "").lower()
        if key in ALLOWED_MARITAL_STATUSES:
            normalized["marital_status"] = ALLOWED_MARITAL_STATUSES[key]
        else:
            normalized["marital_status"] = None
            errors.append(
                ProfileValidationError(
                    field="marital_status",
                    code="INVALID_MARITAL_STATUS_VALUE",
                    message=(
                        "Marital status must be Unmarried, Married, Widowed, Divorced, Separated, "
                        "Other / Not listed, or Prefer not to say."
                    ),
                )
            )

    # 8. Highest education level (supports 'Other / Not listed')
    raw_edu = raw_payload.get("education_level")
    if raw_edu is None or (isinstance(raw_edu, str) and raw_edu.strip() == ""):
        normalized["education_level"] = None
    elif not isinstance(raw_edu, str):
        normalized["education_level"] = None
        errors.append(
            ProfileValidationError(
                field="education_level",
                code="INVALID_EDUCATION_TYPE",
                message="Education level must be a text string.",
            )
        )
    else:
        cleaned_edu = _clean_str(raw_edu) or ""
        if cleaned_edu.lower() in ALLOWED_EDUCATION_LEVELS:
            normalized["education_level"] = ALLOWED_EDUCATION_LEVELS[cleaned_edu.lower()]
        else:
            normalized["education_level"] = None
            errors.append(
                ProfileValidationError(
                    field="education_level",
                    code="INVALID_EDUCATION_VALUE",
                    message="Education level did not match a recognized option (use 'Other / Not listed' if unlisted).",
                )
            )

    # 9. Household size (positive strict int 1..MAX_HOUSEHOLD_SIZE)
    raw_hh = raw_payload.get("household_size")
    if raw_hh is None or (isinstance(raw_hh, str) and raw_hh.strip() == ""):
        normalized["household_size"] = None
    elif not _is_strict_int(raw_hh):
        normalized["household_size"] = None
        errors.append(
            ProfileValidationError(
                field="household_size",
                code="INVALID_HOUSEHOLD_SIZE_TYPE",
                message="Household size must be a positive whole integer.",
            )
        )
    elif raw_hh < 1 or raw_hh > MAX_HOUSEHOLD_SIZE:
        normalized["household_size"] = None
        errors.append(
            ProfileValidationError(
                field="household_size",
                code="HOUSEHOLD_SIZE_OUT_OF_RANGE",
                message=f"Household size must be between 1 and {MAX_HOUSEHOLD_SIZE}.",
            )
        )
    else:
        normalized["household_size"] = raw_hh

    # 10. Disability status (never coerce None/unknown to No!)
    raw_dis = raw_payload.get("disability_status")
    if raw_dis is None or (isinstance(raw_dis, str) and raw_dis.strip() == ""):
        normalized["disability_status"] = None
    elif isinstance(raw_dis, bool):
        normalized["disability_status"] = "Yes" if raw_dis else "No"
    elif not isinstance(raw_dis, str):
        normalized["disability_status"] = None
        errors.append(
            ProfileValidationError(
                field="disability_status",
                code="INVALID_DISABILITY_TYPE",
                message="Disability status must be 'Yes', 'No', 'Prefer not to say', or boolean.",
            )
        )
    else:
        key = (_clean_str(raw_dis) or "").lower()
        if key in ALLOWED_DISABILITY_STATUSES:
            normalized["disability_status"] = ALLOWED_DISABILITY_STATUSES[key]
        else:
            normalized["disability_status"] = None
            errors.append(
                ProfileValidationError(
                    field="disability_status",
                    code="INVALID_DISABILITY_VALUE",
                    message="Disability status must be 'Yes', 'No', or 'Prefer not to say'.",
                )
            )

    # Genuine jurisdiction contradiction check (authoritative LGD district->state(s) mapping)
    st = normalized["state"]
    dist = normalized["district"]
    if st and dist and dist != "Other / Not listed":
        expected_states = lookup_known_district_states(dist)
        if expected_states and st not in expected_states:
            sorted_codes = sorted(expected_states)
            actual_labels = ", ".join(
                f"{INDIAN_STATES_AND_UTS[c]} ({c})" for c in sorted_codes
            )
            verb = "is located in" if len(sorted_codes) == 1 else "exists in"
            conflicts.append(
                ProfileConflict(
                    fields=["state", "district"],
                    code="STATE_DISTRICT_MISMATCH",
                    message=(
                        f"District '{dist}' {verb} {actual_labels}, "
                        f"which conflicts with selected state "
                        f"{INDIAN_STATES_AND_UTS[st]} ({st})."
                    ),
                )
            )

    missing_fields = [f for f in CORE_PROFILE_FIELDS if normalized[f] is None]
    declined_fields = [
        f
        for f in ("gender", "marital_status", "disability_status")
        if normalized[f] == "Prefer not to say"
    ]
    unknown_fields = [
        f for f in CORE_PROFILE_FIELDS if f in missing_fields or f in declined_fields
    ]

    valid = len(errors) == 0 and len(conflicts) == 0

    if errors:
        next_action = "Fix the invalid profile fields reported in validation_errors before discovery."
    elif conflicts:
        next_action = "Resolve the conflicting state/district information before proceeding."
    elif missing_fields:
        next_action = (
            "Profile is valid so far with missing fields left UNKNOWN. "
            "Provide the missing details if available, or continue to catalogue-based scheme discovery."
        )
    elif declined_fields:
        next_action = (
            "Profile is valid with declined fields preserved as UNKNOWN. "
            "Proceed to catalogue-based scheme discovery."
        )
    else:
        next_action = "Profile is complete and valid. Proceed to catalogue-based scheme discovery."

    return ProfileValidationResponse(
        valid=valid,
        normalized_profile=NormalizedCitizenProfile(**normalized),
        missing_fields=missing_fields,
        unknown_fields=unknown_fields,
        conflicts=conflicts,
        validation_errors=errors,
        next_action=next_action,
    )
