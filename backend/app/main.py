"""FastAPI application entrypoint for YOJANASETU (Phase 3 foundation)."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.eligibility import router as eligibility_router
from app.api.health import router as health_router
from app.api.profile import router as profile_router
from app.api.readiness import router as readiness_router
from app.api.schemes import router as schemes_router
from app.api.schemes_v5 import router as schemes_v5_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Log startup and shutdown cleanly without touching the database eagerly."""
    settings = get_settings()
    logger.info(
        "Starting %s (env=%s, database_configured=%s)",
        settings.app_name,
        settings.app_env,
        settings.database_configured,
    )
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        description=(
            "YOJANASETU backend API foundation (Incursion 2027 — Track 4, GW-2). "
            "Eligibility decisions remain deterministic and fail-closed."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(health_router)
    app.include_router(profile_router, prefix="/api/v1")
    app.include_router(schemes_router, prefix="/api/v1")
    app.include_router(schemes_v5_router, prefix="/api/v1")
    app.include_router(eligibility_router, prefix="/api/v1")
    app.include_router(readiness_router, prefix="/api/v1")

    return app


app = create_app()
