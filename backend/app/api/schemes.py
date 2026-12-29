"""Scheme catalogue & Top-10 discovery API router (/api/v1/schemes)."""

from __future__ import annotations

import logging
from typing import Any, Literal

import psycopg
from fastapi import APIRouter, Body, Depends, HTTPException, Query, status

from app.core.exceptions import DatabaseNotConfiguredError
from app.models.document import DocumentChecklistResponse
from app.models.profile import CitizenProfileInput
from app.models.scheme import DiscoveryResponse, SchemeDetailResponse, SchemeListResponse
from app.repositories.scheme_repository import SchemeRepository
from app.services.discovery_service import discover_schemes
from app.services.document_service import build_document_checklist
from app.services.profile_service import validate_profile

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/schemes", tags=["Schemes & Discovery"])


def get_scheme_repository() -> SchemeRepository:
    """Dependency provider for SchemeRepository (easily overridden in tests)."""
    return SchemeRepository()


@router.post(
    "/recommendations",
    response_model=DiscoveryResponse,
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
def recommend_schemes(
    payload: dict[str, Any] = Body(...),
    repo: SchemeRepository = Depends(get_scheme_repository),
) -> DiscoveryResponse:
    """Return deterministic, catalogue-only Top-10 potentially relevant schemes.

    Does NOT execute eligibility rules, calculate eligibility percentages,
    or mark any citizen eligible/ineligible.
    """
    profile_validation = validate_profile(payload)
    if not profile_validation.valid:
        return discover_schemes(profile_validation, [])

    try:
        catalogue = repo.list_current_schemes_for_discovery()
    except DatabaseNotConfiguredError:
        raise
    except psycopg.Error as exc:
        logger.warning("Scheme discovery query failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load schemes right now. Please try again shortly.",
        ) from None

    return discover_schemes(profile_validation, catalogue)


@router.get(
    "",
    response_model=SchemeListResponse,
    status_code=status.HTTP_200_OK,
)
def list_schemes(
    government_level: Literal["CENTRAL", "STATE"] | None = Query(
        default=None, description="Filter by CENTRAL or STATE."
    ),
    state: str | None = Query(
        default=None, description="Filter by Indian state name or 2-letter code (e.g., MH, MP)."
    ),
    scheme_category: str | None = Query(
        default=None, description="Filter by exact scheme category (case-insensitive)."
    ),
    keyword: str | None = Query(
        default=None, max_length=120, description="Search scheme name, description, or scheme ID."
    ),
    verification_status: Literal[
        "VERIFIED",
        "PARTIALLY_VERIFIED",
        "SOURCE_UNAVAILABLE",
        "NEEDS_REVIEW",
        "CONFLICT_FOUND",
    ]
    | None = Query(default=None, description="Filter by scheme-level verification status."),
    page: int = Query(default=1, ge=1, description="1-indexed page number."),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page (1–100)."),
    repo: SchemeRepository = Depends(get_scheme_repository),
) -> SchemeListResponse:
    """Browse the paginated scheme catalogue with transparent verification labels."""
    try:
        return repo.list_schemes(
            government_level=government_level,
            state=state,
            scheme_category=scheme_category,
            keyword=keyword,
            verification_status=verification_status,
            page=page,
            page_size=page_size,
        )
    except DatabaseNotConfiguredError:
        raise
    except psycopg.Error as exc:
        logger.warning("Scheme catalogue query failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load schemes right now. Please try again shortly.",
        ) from None


@router.get(
    "/{scheme_id}",
    response_model=SchemeDetailResponse,
    status_code=status.HTTP_200_OK,
)
def get_scheme_details(
    scheme_id: str,
    repo: SchemeRepository = Depends(get_scheme_repository),
) -> SchemeDetailResponse:
    """Retrieve transparent catalogue details for one scheme (current version)."""
    try:
        detail = repo.get_scheme_by_id(scheme_id)
    except DatabaseNotConfiguredError:
        raise
    except psycopg.Error as exc:
        logger.warning("Scheme detail query failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load scheme details right now. Please try again shortly.",
        ) from None

    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scheme '{scheme_id}' was not found.",
        )
    return detail


@router.get(
    "/{scheme_id}/documents",
    response_model=DocumentChecklistResponse,
    status_code=status.HTTP_200_OK,
)
def get_scheme_documents(
    scheme_id: str,
    repo: SchemeRepository = Depends(get_scheme_repository),
) -> DocumentChecklistResponse:
    """Retrieve required documents & verified dependency report (NULL != [])."""
    try:
        loaded = repo.get_scheme_for_evaluation(scheme_id)
    except DatabaseNotConfiguredError:
        raise
    except psycopg.Error as exc:
        logger.warning("Scheme documents query failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load required documents right now. Please try again shortly.",
        ) from None

    if loaded is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scheme '{scheme_id}' was not found.",
        )
    scheme, _, _ = loaded
    return build_document_checklist(scheme)
