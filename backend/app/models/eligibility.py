"""Pydantic models for the deterministic eligibility engine and 9-step gate."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

RuleStatus = Literal["MET", "UNMET", "UNKNOWN"]
OverallEligibilityStatus = Literal["MET", "UNMET", "UNKNOWN", "NOT_EVALUATED"]

SUPPORTED_OPERATORS: frozenset[str] = frozenset(
    {"EQ", "GTE", "LTE", "IN", "BETWEEN", "LT", "GT"}
)


class GateCheckResult(BaseModel):
    """Outcome of one step in the 9-step fail-closed evaluation gate."""

    step: int
    name: str
    passed: bool
    reason_code: str | None = None
    detail: str


class ConditionEvaluation(BaseModel):
    """Individual rule condition evaluation result."""

    rule_id: str
    eligibility_path_id: str = "A"
    rule_group: str = "G1"
    attribute_key: str
    operator: str
    expected_value: Any
    actual_value: Any = None
    mandatory: bool = True
    status: RuleStatus
    reason: str
    gate_blocked_reason: str | None = None
    verification_status: str | None = None
    source_reference_url: str | None = None
    source_reference_url_role: str | None = None
    source_reference_url_is_rule_evidence: bool = False
    date_class: str | None = None


class GroupEvaluation(BaseModel):
    """Aggregated evaluation result for a rule_group inside an eligibility path."""

    path_id: str
    group_id: str
    logic: Literal["AND", "OR"]
    status: RuleStatus
    conditions: list[ConditionEvaluation]


class PathEvaluation(BaseModel):
    """Aggregated evaluation result for one eligibility_path_id alternative."""

    path_id: str
    logic: Literal["AND", "OR"]
    status: RuleStatus
    groups: list[GroupEvaluation]


class SourceReference(BaseModel):
    """Transparent source citation preserving evidence vs navigation role."""

    url: str | None = None
    role: str
    is_rule_evidence: bool = False
    status: str | None = None
    title: str | None = None


class EligibilityEvaluationRequest(BaseModel):
    """OpenAPI schema for POST /api/v1/eligibility/evaluate."""

    scheme_id: str = Field(..., description="Catalogued scheme ID (e.g., CEN-0038, MH-0001).")
    citizen_profile: dict[str, Any] = Field(
        default_factory=dict,
        description="Citizen profile dictionary (stateless; never persisted).",
    )


class EligibilityEvaluationResponse(BaseModel):
    """Response contract for POST /api/v1/eligibility/evaluate."""

    scheme_id: str
    rule_version: str
    evaluation_available: bool
    overall_status: OverallEligibilityStatus
    conditions: list[ConditionEvaluation] = Field(default_factory=list)
    path_evaluations: list[PathEvaluation] = Field(default_factory=list)
    unknown_fields: list[str] = Field(default_factory=list)
    blocking_reasons: list[str] = Field(default_factory=list)
    gate_checks: list[GateCheckResult] = Field(default_factory=list)
    source_references: list[SourceReference] = Field(default_factory=list)
    verification_status: str
    data_completeness_status: str
    disclaimer: str = (
        "Eligibility decisions are computed exclusively by the deterministic rule engine. "
        "AI/LLM services never make eligibility decisions. Unverified, conflicting, "
        "fallback-only, or date-uncertain schemes return NOT_EVALUATED."
    )
