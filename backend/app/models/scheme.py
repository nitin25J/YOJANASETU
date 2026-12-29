"""Pydantic response models for Scheme Catalogue and Top-10 Discovery."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.models.profile import ProfileValidationResponse
from app.utils.geography import GeographicApplicabilityStatus

CollectionAvailability = Literal["POPULATED", "VERIFIED_EMPTY", "UNKNOWN_NULL"]


class SchemeSummary(BaseModel):
    """Catalogue summary item returned by GET /api/v1/schemes."""

    scheme_id: str
    scheme_name: str
    government_level: str
    owner_state_code: str | None = None
    applicable_states: list[str] | None = None
    geographic_applicability_status: GeographicApplicabilityStatus | None = None
    scheme_category: str
    implementing_ministry_department: str
    beneficiary_groups: list[str]
    scheme_status: str
    rule_version: str
    verification_status: str
    data_completeness_status: str
    last_verified_at: date | None = None
    rule_evaluation_available: bool = False
    evaluation_status_label: str = "Catalogue only — eligibility not evaluated"


class SchemeListResponse(BaseModel):
    """Paginated response for GET /api/v1/schemes."""

    schemes: list[SchemeSummary]
    total: int
    page: int
    page_size: int
    total_pages: int
    state_filter: str | None = None
    state_filter_name: str | None = None
    state_specific_schemes_count: int | None = None
    state_schemes_available: bool | None = None
    state_coverage_message: str | None = None


class CollectionStatus(BaseModel):
    """Explicitly distinguishes SQL NULL (unknown) from verified empty [] arrays."""

    availability: CollectionAvailability
    item_count: int | None = None
    note: str


class SchemeDetailResponse(BaseModel):
    """Full transparent catalogue detail for GET /api/v1/schemes/{scheme_id}."""

    scheme_id: str
    scheme_name: str
    description: str
    rule_version: str
    government_level: str
    owner_state_code: str | None = None
    applicable_states: list[str] | None = None
    applicable_states_status: CollectionStatus
    scheme_category: str
    implementing_ministry_department: str
    beneficiary_groups: list[str]
    scheme_status: str
    effective_from: date | None = None
    effective_to: date | None = None

    benefits: list[dict[str, Any]] | None = None
    benefits_status: CollectionStatus

    eligibility_rules: list[dict[str, Any]]
    eligibility_rules_status: CollectionStatus

    required_documents: list[dict[str, Any]] | None = None
    required_documents_status: CollectionStatus

    document_dependencies: list[dict[str, Any]] | None = None
    document_dependencies_status: CollectionStatus

    application_steps: list[dict[str, Any]]

    official_information_url: str | None = None
    official_guidelines_url: str | None = None
    official_application_url: str | None = None
    official_url_trust_note: str

    verification_status: str
    data_completeness_status: str
    verification_source: str | None = None
    verification_source_url: str | None = None
    verification_checked_at: date | None = None
    verification_notes: str | None = None
    last_verified_at: date | None = None

    evidence_record: dict[str, Any] | None = None
    date_evidence: list[dict[str, Any]] = Field(default_factory=list)

    rule_evaluation_available: bool = False
    overall_eligibility_decision_allowed: bool = False
    eligibility_disclaimer: str = (
        "Catalogue information only — eligibility has not been evaluated. "
        "No scheme in the current V4.1 catalogue is enabled for authoritative eligibility decisions."
    )


class DiscoveryRecommendation(BaseModel):
    """Single explainable catalogue-discovery result (never an eligibility decision)."""

    scheme_id: str
    scheme_name: str
    description: str | None = None
    government_level: str
    owner_state_code: str | None = None
    applicable_states: list[str] | None = None
    geographic_applicability_status: GeographicApplicabilityStatus
    scheme_category: str
    beneficiary_groups: list[str]
    discovery_reason: str
    matched_signals: list[str]
    matched_attributes: list[str] = Field(default_factory=list)
    unknown_details: list[str] = Field(default_factory=list)
    missing_catalogue_info: list[str]
    relevance_tier: Literal["STRONG", "POTENTIAL", "LIMITED"] = "LIMITED"
    relevance_label: str = "Potential catalogue relevance"
    evaluation_status_label: str = "Catalogue only — eligibility not evaluated"
    verification_status: str
    data_completeness_status: str
    rule_version: str
    last_verified_at: date | None = None
    rule_evaluation_available: bool = False


class DiscoveryResponse(BaseModel):
    """Response for POST /api/v1/schemes/recommendations."""

    profile_validation: ProfileValidationResponse
    recommendations: list[DiscoveryRecommendation]
    other_schemes: list[DiscoveryRecommendation] = Field(default_factory=list)
    total_geographically_eligible: int
    confirmed_applicable_count: int = 0
    unknown_applicability_count: int = 0
    total_matched_before_limit: int
    max_results: int = 10
    selected_state: str | None = None
    selected_state_name: str | None = None
    state_specific_schemes_count: int | None = None
    state_schemes_available: bool | None = None
    state_coverage_message: str | None = None
    ranking_methodology: str
    disclaimer: str = (
        "Results are ranked deterministically using catalogue metadata only (beneficiary groups, "
        "category, target audience, and documented education stage where available). No eligibility "
        "rules were executed, no eligibility percentage was calculated, and no citizen is marked "
        "eligible or ineligible."
    )
