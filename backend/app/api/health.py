"""Health check API endpoints."""

from __future__ import annotations

import logging

import psycopg
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.database import check_database_connectivity
from app.core.exceptions import DatabaseNotConfiguredError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", status_code=status.HTTP_200_OK)
def get_health() -> dict[str, str]:
    """Return basic application liveness status."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
    }


@router.get("/database", status_code=status.HTTP_200_OK)
def get_database_health() -> JSONResponse:
    """Check actual PostgreSQL connectivity with safe error reporting."""
    try:
        result = check_database_connectivity()
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"status": "ok", **result},
        )
    except DatabaseNotConfiguredError:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "error",
                "database": "not_configured",
                "message": "DATABASE_URL is not configured in backend/.env.",
            },
        )
    except (psycopg.OperationalError, psycopg.Error) as exc:
        logger.warning("Database health check failed: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "error",
                "database": "unreachable",
                "message": "Unable to reach PostgreSQL database.",
            },
        )
    except Exception as exc:
        logger.error("Unexpected error during database health check: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "error",
                "database": "error",
                "message": "Database health check failed.",
            },
        )
