"""Citizen profile validation API router (/api/v1/profile)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, status

from app.models.profile import CitizenProfileInput, ProfileValidationResponse
from app.services.profile_service import validate_profile

router = APIRouter(prefix="/profile", tags=["Citizen Profile"])


@router.post(
    "/validate",
    response_model=ProfileValidationResponse,
    status_code=status.HTTP_200_OK,
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {
                    "schema": CitizenProfileInput.model_json_schema(),
                }
            },
            "required": True,
        }
    },
)
def validate_citizen_profile(payload: dict[str, Any] = Body(...)) -> ProfileValidationResponse:
    """Validate and normalize the 10-question citizen profile (stateless; no DB writes).

    Incomplete profiles remain valid with missing/declined answers preserved as UNKNOWN.
    Never logs raw citizen profile values.
    """
    return validate_profile(payload)
