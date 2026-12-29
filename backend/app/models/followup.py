"""Pydantic models for scheme-specific follow-up questions."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class FollowUpQuestion(BaseModel):
    """Structured follow-up question derived strictly from existing rule metadata."""

    rule_id: str
    attribute_key: str
    question_text: str
    input_type: str | None = None
    options: list[Any] | None = None
    unit: str | None = None
    help_text: str | None = None
    mandatory: bool = True
    reason: str
    verification_status: str | None = None


class FollowUpRequest(BaseModel):
    """OpenAPI schema for POST /api/v1/eligibility/follow-ups."""

    scheme_id: str = Field(..., description="Catalogued scheme ID.")
    citizen_profile: dict[str, Any] = Field(default_factory=dict)
    additional_answers: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional stateless follow-up answers supplied in subsequent turns.",
    )


class FollowUpResponse(BaseModel):
    """Response contract for POST /api/v1/eligibility/follow-ups."""

    scheme_id: str
    rule_version: str
    follow_ups_available: bool
    reason: str
    questions: list[FollowUpQuestion] = Field(default_factory=list)
    reused_fields: list[str] = Field(default_factory=list)
    unknown_fields: list[str] = Field(default_factory=list)
    conflicting_fields: list[str] = Field(default_factory=list)
    blocking_reasons: list[str] = Field(default_factory=list)
    verification_status: str
    data_completeness_status: str
    disclaimer: str = (
        "Follow-up questions are generated strictly from verified, evaluation-enabled rule metadata. "
        "Citizen answers are stateless and never stored in PostgreSQL."
    )
