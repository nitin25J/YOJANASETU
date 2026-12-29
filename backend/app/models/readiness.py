"""Pydantic models for application readiness assessment."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.models.document import ChecklistAvailability, DependencyStatus, DocumentDeclarationStatus

ReadinessStatus = Literal["READY", "PARTIAL", "UNAVAILABLE"]


class ProfileCompletenessSummary(BaseModel):
    """Summary of citizen's 10-question profile completeness."""

    valid: bool
    answered_count: int
    total_core_fields: int = 10
    missing_fields: list[str] = Field(default_factory=list)
    unknown_fields: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    validation_errors: list[str] = Field(default_factory=list)


class DocumentProgress(BaseModel):
    """Conservative self-reported document preparation progress."""

    available: bool
    progress_percent: float | None = None
    mandatory_total: int | None = None
    mandatory_have_it: int = 0
    mandatory_need_to_obtain: int = 0
    mandatory_not_sure: int = 0
    mandatory_undeclared: int = 0
    optional_total: int | None = None
    self_reported_only: bool = True
    explanation: str


class ReadinessCheckRequest(BaseModel):
    """OpenAPI schema for POST /api/v1/readiness/check."""

    scheme_id: str = Field(..., description="Catalogued scheme ID.")
    citizen_profile: dict[str, Any] = Field(default_factory=dict)
    document_statuses: dict[str, DocumentDeclarationStatus] = Field(
        default_factory=dict,
        description="Self-reported statuses keyed by document_id (HAVE_IT, NEED_TO_OBTAIN, NOT_SURE).",
    )
    followup_answers: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional stateless follow-up answers.",
    )


class ReadinessCheckResponse(BaseModel):
    """Response contract for POST /api/v1/readiness/check."""

    scheme_id: str
    rule_version: str
    overall_readiness_status: ReadinessStatus
    profile_completeness: ProfileCompletenessSummary
    eligibility_evaluation_status: Literal["MET", "UNMET", "UNKNOWN", "NOT_EVALUATED"]
    eligibility_evaluation_available: bool
    document_checklist_status: ChecklistAvailability
    dependencies_status: DependencyStatus
    document_progress: DocumentProgress
    unresolved_information: list[str] = Field(default_factory=list)
    outstanding_actions: list[str] = Field(default_factory=list)
    next_recommended_step: str
    verification_status: str
    data_completeness_status: str
    disclaimer: str = (
        "Preparation readiness reflects self-reported document status only and is strictly "
        "separate from official eligibility approval or physical document verification."
    )
