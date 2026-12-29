"""Application preparation readiness API router (/api/v1/readiness)."""

from __future__ import annotations

import logging
from typing import Any

import psycopg
from fastapi import APIRouter, Body, Depends, HTTPException, status

from app.core.exceptions import DatabaseNotConfiguredError
from app.models.readiness import ReadinessCheckRequest, ReadinessCheckResponse
from app.repositories.scheme_repository import SchemeRepository
from app.services.readiness_service import assess_application_readiness

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/readiness", tags=["Application Readiness"])


def get_scheme_repository() -> SchemeRepository:
    """Dependency provider for SchemeRepository (easily overridden in tests)."""
    return SchemeRepository()


@router.post(
    "/check",
    response_model=ReadinessCheckResponse,
    status_code=status.HTTP_200_OK,
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {
                    "schema": ReadinessCheckRequest.model_json_schema(),
                }
            },
            "required": True,
        }
    },
)
def check_readiness(
    payload: dict[str, Any] = Body(...),
    repo: SchemeRepository = Depends(get_scheme_repository),
) -> ReadinessCheckResponse:
    """Assess application preparation readiness conservatively (stateless; no DB writes).

    Never claims READY when eligibility is NOT_EVALUATED or document requirements
    are unknown/unverified. Never logs raw citizen inputs.
    """
    scheme_id = payload.get("scheme_id")
    if not isinstance(scheme_id, str) or not scheme_id.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="scheme_id must be a non-empty string.",
        )

    citizen_profile = payload.get("citizen_profile", {})
    if citizen_profile is None:
        citizen_profile = {}
    if not isinstance(citizen_profile, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="citizen_profile must be a JSON object.",
        )

    document_statuses = payload.get("document_statuses", {})
    if document_statuses is None:
        document_statuses = {}
    if not isinstance(document_statuses, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="document_statuses must be a JSON object.",
        )

    followup_answers = payload.get("followup_answers", {})
    if followup_answers is None:
        followup_answers = {}
    if not isinstance(followup_answers, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="followup_answers must be a JSON object.",
        )

    try:
        loaded = repo.get_scheme_for_evaluation(scheme_id)
    except DatabaseNotConfiguredError:
        raise
    except psycopg.Error as exc:
        logger.warning("Readiness scheme lookup failed: %s", type(exc).__name__)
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
    return assess_application_readiness(
        scheme,
        evidence_record,
        date_estimates_by_rule,
        citizen_profile,
        document_statuses=document_statuses,
        followup_answers=followup_answers,
    )
