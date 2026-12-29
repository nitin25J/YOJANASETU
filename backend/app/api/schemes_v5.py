"""V5 Scheme Overview FastAPI router (/api/v1/v5/schemes).

Exclusively backed by:
  - public.scheme_master_v5
  - public.scheme_eligibility_v5
  - public.scheme_documents_v5

Zero V4.1 mixing. Existing /api/v1/schemes routes remain untouched for
backward compatibility until the frontend transitions to V5.
"""

from __future__ import annotations

import logging
from typing import Any, Literal

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.exceptions import DatabaseNotConfiguredError
from app.repositories.documents_v5_repository import DocumentsV5Repository
from app.repositories.eligibility_v5_repository import EligibilityV5Repository
from app.repositories.scheme_v5_repository import SchemeV5Repository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v5/schemes", tags=["Schemes V5"])


def get_scheme_v5_repository() -> SchemeV5Repository:
    return SchemeV5Repository()


def get_eligibility_v5_repository() -> EligibilityV5Repository:
    return EligibilityV5Repository()


def get_documents_v5_repository() -> DocumentsV5Repository:
    return DocumentsV5Repository()


@router.get("", status_code=status.HTTP_200_OK)
def list_v5_schemes(
    search: str | None = Query(
        default=None, max_length=120, description="Search scheme name, ID, or description."
    ),
    level: Literal["CENTRAL", "STATE"] | None = Query(
        default=None, description="Filter by CENTRAL or STATE."
    ),
    state: str | None = Query(
        default=None, description="Filter by Indian state/UT name or 2-letter code."
    ),
    category: str | None = Query(
        default=None, description="Filter by scheme category (case-insensitive)."
    ),
    verification: str | None = Query(
        default=None, description="Filter by verification flag (true/false or verified/unverified)."
    ),
    page: int = Query(default=1, ge=1, description="1-indexed page number."),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page (1–100)."),
    repo: SchemeV5Repository = Depends(get_scheme_v5_repository),
) -> dict[str, Any]:
    """List paginated V5 schemes with null-free responses."""
    try:
        return repo.list_schemes(
            search=search,
            level=level,
            state=state,
            category=category,
            verification=verification,
            page=page,
            page_size=page_size,
        )
    except DatabaseNotConfiguredError:
        raise
    except psycopg.Error as exc:
        logger.warning("V5 scheme list query failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load schemes right now. Please try again shortly.",
        ) from None


@router.get("/{scheme_id}", status_code=status.HTTP_200_OK)
def get_v5_scheme_details(
    scheme_id: str,
    repo: SchemeV5Repository = Depends(get_scheme_v5_repository),
) -> dict[str, Any]:
    """Fetch complete V5 scheme overview details (benefits, steps, official sources)."""
    try:
        detail = repo.get_scheme_by_id(scheme_id)
    except DatabaseNotConfiguredError:
        raise
    except psycopg.Error as exc:
        logger.warning("V5 scheme detail query failed: %s", type(exc).__name__)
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


@router.get("/{scheme_id}/eligibility", status_code=status.HTTP_200_OK)
def get_v5_scheme_eligibility(
    scheme_id: str,
    repo: EligibilityV5Repository = Depends(get_eligibility_v5_repository),
) -> dict[str, Any]:
    """Return individual citizen-facing eligibility checklist criteria and AND/OR groups.

    Never executes rules, never computes eligibility decisions or percentages,
    and never exposes internal boilerplate flags or raw database metadata.
    """
    try:
        result = repo.get_eligibility_by_scheme_id(scheme_id)
    except DatabaseNotConfiguredError:
        raise
    except psycopg.Error as exc:
        logger.warning("V5 eligibility query failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load eligibility criteria right now. Please try again shortly.",
        ) from None

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scheme '{scheme_id}' was not found.",
        )
    return result


@router.get("/{scheme_id}/documents", status_code=status.HTTP_200_OK)
def get_v5_scheme_documents(
    scheme_id: str,
    repo: DocumentsV5Repository = Depends(get_documents_v5_repository),
) -> dict[str, Any]:
    """Return individual normalized required-document checklist items for a V5 scheme."""
    try:
        result = repo.get_documents_by_scheme_id(scheme_id)
    except DatabaseNotConfiguredError:
        raise
    except psycopg.Error as exc:
        logger.warning("V5 documents query failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load required documents right now. Please try again shortly.",
        ) from None

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scheme '{scheme_id}' was not found.",
        )
    return result
