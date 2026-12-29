"""Automated tests for FastAPI startup and health endpoints."""

from __future__ import annotations

from unittest.mock import patch

import psycopg
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import DatabaseNotConfiguredError
from app.main import app


def test_app_health_returns_ok() -> None:
    """GET /health returns 200 even when DATABASE_URL is not configured."""
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "service" in body
    assert "environment" in body


def test_database_health_unconfigured_returns_503() -> None:
    """GET /health/database fails safely with 503 when DATABASE_URL is unset."""
    with patch(
        "app.api.health.check_database_connectivity",
        side_effect=DatabaseNotConfiguredError("unset"),
    ):
        with TestClient(app) as client:
            response = client.get("/health/database")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "error"
    assert body["database"] == "not_configured"
    assert "password" not in str(body).lower()


def test_database_health_connected_returns_200() -> None:
    """GET /health/database returns 200 when PostgreSQL probe succeeds."""
    with patch(
        "app.api.health.check_database_connectivity",
        return_value={
            "database": "connected",
            "database_name": "postgres",
            "schema": "public",
        },
    ):
        with TestClient(app) as client:
            response = client.get("/health/database")
    assert response.status_code == 200
    assert response.json()["database"] == "connected"


def test_database_health_unreachable_returns_safe_503() -> None:
    """GET /health/database masks raw DB driver errors and returns 503."""
    with patch(
        "app.api.health.check_database_connectivity",
        side_effect=psycopg.OperationalError("secret host/password detail"),
    ):
        with TestClient(app) as client:
            response = client.get("/health/database")
    assert response.status_code == 503
    body = response.json()
    assert body["database"] == "unreachable"
    assert "secret" not in str(body).lower()


def test_settings_repr_hides_database_url() -> None:
    """Settings repr must never expose DATABASE_URL credentials."""
    cfg = Settings(database_url="postgresql://user:supersecret@host/db")
    assert "supersecret" not in repr(cfg)
    assert cfg.database_configured is True
