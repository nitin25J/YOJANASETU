"""Pydantic models for the 10-question stateless citizen profile."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

MAX_AGE = 120
MAX_HOUSEHOLD_SIZE = 50

CORE_PROFILE_FIELDS: tuple[str, ...] = (
    "age",
    "state",
    "district",
    "annual_family_income",
    "occupation",
    "gender",
    "marital_status",
    "education_level",
    "household_size",
    "disability_status",
)

# Sensitive / disallowed fields that must NEVER be collected by the MVP profile API
DISALLOWED_SENSITIVE_FIELDS: frozenset[str] = frozenset(
    {
        "aadhaar",
        "aadhaar_number",
        "aadhar",
        "aadhar_number",
        "bank_account",
        "bank_account_number",
        "bank_details",
        "ifsc",
        "ifsc_code",
        "pan",
        "pan_number",
        "uploaded_documents",
        "documents",
        "document_uploads",
        "passport_number",
    }
)

ALLOWED_GENDERS: dict[str, str] = {
    "female": "Female",
    "male": "Male",
    "transgender": "Transgender",
    "other": "Other / Not listed",
    "other / not listed": "Other / Not listed",
    "prefer not to say": "Prefer not to say",
}

ALLOWED_MARITAL_STATUSES: dict[str, str] = {
    "unmarried": "Unmarried",
    "single": "Unmarried",
    "married": "Married",
    "widowed": "Widowed",
    "divorced": "Divorced",
    "separated": "Separated",
    "other": "Other / Not listed",
    "other / not listed": "Other / Not listed",
    "prefer not to say": "Prefer not to say",
}

ALLOWED_OCCUPATIONS: dict[str, str] = {
    "farmer": "Farmer",
    "student": "Student",
    "salaried": "Salaried",
    "self-employed": "Self-employed",
    "self employed": "Self-employed",
    "business": "Business",
    "daily wage worker": "Daily wage worker",
    "construction worker": "Construction worker",
    "artisan": "Artisan",
    "homemaker": "Homemaker",
    "researcher": "Researcher",
    "scientist": "Researcher",
    "retired": "Retired",
    "unemployed": "Unemployed",
    "other": "Other / Not listed",
    "other / not listed": "Other / Not listed",
}

ALLOWED_EDUCATION_LEVELS: dict[str, str] = {
    "no formal education": "No formal education",
    "primary": "Primary",
    "secondary": "Secondary",
    "higher secondary": "Higher Secondary",
    "diploma": "Diploma / Vocational",
    "diploma / vocational": "Diploma / Vocational",
    "vocational": "Diploma / Vocational",
    "undergraduate": "Undergraduate",
    "postgraduate": "Postgraduate",
    "doctorate": "Doctorate",
    "phd": "Doctorate",
    "other": "Other / Not listed",
    "other / not listed": "Other / Not listed",
}

ALLOWED_DISABILITY_STATUSES: dict[str, str] = {
    "yes": "Yes",
    "no": "No",
    "prefer not to say": "Prefer not to say",
}


class CitizenProfileInput(BaseModel):
    """OpenAPI schema for the 10 core citizen profile questions.

    All fields are optional so incomplete profiles remain valid inputs; missing
    answers stay None (UNKNOWN) and are never converted to false.
    """

    model_config = ConfigDict(extra="forbid")

    age: int | None = Field(
        default=None,
        description=f"Citizen age in completed years (0 to {MAX_AGE}).",
    )
    state: str | None = Field(
        default=None,
        description="Residential Indian state/UT name or 2-letter code (e.g., MH, MP).",
    )
    district: str | None = Field(
        default=None,
        description="Residential district name (supports 'Other / Not listed').",
    )
    annual_family_income: float | None = Field(
        default=None,
        description="Annual family income in INR (>= 0).",
    )
    occupation: str | None = Field(
        default=None,
        description="Primary occupation / employment status (supports 'Other / Not listed').",
    )
    gender: str | None = Field(
        default=None,
        description="Gender (supports 'Other / Not listed' and 'Prefer not to say').",
    )
    marital_status: str | None = Field(
        default=None,
        description="Marital status (supports 'Other / Not listed' and 'Prefer not to say').",
    )
    education_level: str | None = Field(
        default=None,
        description="Highest education level (supports 'Other / Not listed').",
    )
    household_size: int | None = Field(
        default=None,
        description=f"Number of people in the household (1 to {MAX_HOUSEHOLD_SIZE}).",
    )
    disability_status: str | None = Field(
        default=None,
        description="Disability status: Yes, No, or Prefer not to say (None = UNKNOWN).",
    )


class NormalizedCitizenProfile(BaseModel):
    """Normalized 10-question profile with explicit INR / annual income metadata."""

    age: int | None = None
    state: str | None = None
    district: str | None = None
    annual_family_income: float | None = None
    income_currency: Literal["INR"] = "INR"
    income_period: Literal["ANNUAL"] = "ANNUAL"
    occupation: str | None = None
    gender: str | None = None
    marital_status: str | None = None
    education_level: str | None = None
    household_size: int | None = None
    disability_status: Literal["Yes", "No", "Prefer not to say"] | None = None


class ProfileValidationError(BaseModel):
    """Field-level validation error."""

    field: str
    code: str
    message: str


class ProfileConflict(BaseModel):
    """Authoritative cross-field contradiction."""

    fields: list[str]
    code: str
    message: str


class ProfileValidationResponse(BaseModel):
    """Structured response for POST /api/v1/profile/validate."""

    valid: bool
    normalized_profile: NormalizedCitizenProfile
    missing_fields: list[str]
    unknown_fields: list[str]
    conflicts: list[ProfileConflict]
    validation_errors: list[ProfileValidationError]
    next_action: str


def build_raw_dict(payload: Any) -> dict[str, Any]:
    """Ensure API boundary passes a dictionary into stateless profile validation."""
    return payload if isinstance(payload, dict) else {}
