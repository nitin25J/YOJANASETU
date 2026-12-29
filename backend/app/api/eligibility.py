"""Deterministic eligibility evaluation API router (/api/v1/eligibility)."""

from __future__ import annotations

import logging
from typing import Any

import psycopg
from fastapi import APIRouter, Body, Depends, HTTPException, status

from app.core.exceptions import DatabaseNotConfiguredError
from app.models.eligibility import EligibilityEvaluationRequest, EligibilityEvaluationResponse
from app.models.followup import FollowUpRequest, FollowUpResponse
from app.repositories.scheme_repository import SchemeRepository
from app.services.eligibility_engine import evaluate_scheme_eligibility
from app.services.followup_service import resolve_scheme_follow_ups
from app.services.profile_service import validate_profile

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/eligibility", tags=["Eligibility Engine"])


def get_scheme_repository() -> SchemeRepository:
    """Dependency provider for SchemeRepository (easily overridden in tests)."""
    return SchemeRepository()


@router.post(
    "/evaluate",
    response_model=EligibilityEvaluationResponse,
    status_code=status.HTTP_200_OK,
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {
                    "schema": EligibilityEvaluationRequest.model_json_schema(),
                }
            },
            "required": True,
        }
    },
)
def evaluate_eligibility(
    payload: dict[str, Any] = Body(...),
    repo: SchemeRepository = Depends(get_scheme_repository),
) -> EligibilityEvaluationResponse:
    """Evaluate eligibility deterministically ONLY after all required gates pass.

    For all 83 current V4.1 catalogue schemes, returns:
    `evaluation_available = false` and `overall_status = "NOT_EVALUATED"`.
    Never invokes the rule evaluator on blocked catalogue rules.
    Never logs raw citizen profile values.
    """
    scheme_id = payload.get("scheme_id")
    if not isinstance(scheme_id, str) or not scheme_id.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="scheme_id must be a non-empty string.",
        )

    raw_profile = payload.get("citizen_profile", {})
    if raw_profile is None:
        raw_profile = {}
    if not isinstance(raw_profile, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="citizen_profile must be a JSON object.",
        )

    try:
        loaded = repo.get_scheme_for_evaluation(scheme_id)
    except DatabaseNotConfiguredError:
        raise
    except psycopg.Error as exc:
        logger.warning("Eligibility scheme lookup failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load scheme information right now. Please try again shortly.",
        ) from None

    if loaded is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scheme '{scheme_id}' was not found.",
        )

    scheme, evidence_record, date_estimates_by_rule = loaded

    # Normalize citizen profile without logging PII; attach any authoritative conflict field names
    profile_validation = validate_profile(raw_profile)
    profile_dict = profile_validation.normalized_profile.model_dump()
    conflict_fields = [f for c in profile_validation.conflicts for f in c.fields]
    if conflict_fields:
        profile_dict["conflicts"] = conflict_fields

    return evaluate_scheme_eligibility(
        scheme,
        evidence_record,
        date_estimates_by_rule,
        profile_dict,
    )


@router.post(
    "/follow-ups",
    response_model=FollowUpResponse,
    status_code=status.HTTP_200_OK,
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {
                    "schema": FollowUpRequest.model_json_schema(),
                }
            },
            "required": True,
        }
    },
)
def resolve_follow_ups(
    payload: dict[str, Any] = Body(...),
    repo: SchemeRepository = Depends(get_scheme_repository),
) -> FollowUpResponse:
    """Resolve unanswered scheme-specific follow-up questions (stateless & fail-closed).

    For all 83 currently blocked V4.1 schemes, returns follow_ups_available=False.
    Never logs raw citizen profile answers.
    """
    scheme_id = payload.get("scheme_id")
    if not isinstance(scheme_id, str) or not scheme_id.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="scheme_id must be a non-empty string.",
        )

    raw_profile = payload.get("citizen_profile", {})
    if raw_profile is None:
        raw_profile = {}
    if not isinstance(raw_profile, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="citizen_profile must be a JSON object.",
        )

    additional_answers = payload.get("additional_answers", {})
    if additional_answers is None:
        additional_answers = {}
    if not isinstance(additional_answers, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="additional_answers must be a JSON object.",
        )

    try:
        loaded = repo.get_scheme_for_evaluation(scheme_id)
    except DatabaseNotConfiguredError:
        raise
    except psycopg.Error as exc:
        logger.warning("Follow-up scheme lookup failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load scheme information right now. Please try again shortly.",
        ) from None

    if loaded is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scheme '{scheme_id}' was not found.",
        )

    scheme, evidence_record, date_estimates_by_rule = loaded
    pv = validate_profile(raw_profile)
    profile_dict = pv.normalized_profile.model_dump()
    conflict_fields = {f for c in pv.conflicts for f in c.fields}

    return resolve_scheme_follow_ups(
        scheme,
        evidence_record,
        date_estimates_by_rule,
        profile_dict,
        additional_answers=additional_answers,
        conflicts=conflict_fields,
    )
