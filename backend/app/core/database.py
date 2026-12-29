"""PostgreSQL connection utilities built on psycopg v3.

Uses lazy connections so the FastAPI app can start and serve GET /health
even before DATABASE_URL is configured locally.
"""

from __future__ import annotations

import logging
import time
from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.rows import dict_row

from app.core.config import Settings, get_settings
from app.core.exceptions import DatabaseNotConfiguredError

logger = logging.getLogger(__name__)


def _require_database_url(settings: Settings | None = None) -> str:
    cfg = settings or get_settings()
    if not cfg.database_configured or not cfg.database_url:
        raise DatabaseNotConfiguredError("DATABASE_URL is not configured.")
    return cfg.database_url.strip()


@contextmanager
def get_connection(
    *,
    settings: Settings | None = None,
    autocommit: bool = False,
    connect_timeout: int = 5,
) -> Iterator[psycopg.Connection]:
    """Yield a psycopg PostgreSQL connection with safe transaction handling.

    - When autocommit is False, commits on clean exit and rolls back on exception.
    - Always closes the connection on exit.
    - Never logs the DATABASE_URL.
    """
    dsn = _require_database_url(settings)
    last_err: psycopg.OperationalError | None = None
    conn: psycopg.Connection | None = None
    for attempt in range(2):
        try:
            conn = psycopg.connect(
                dsn,
                autocommit=autocommit,
                connect_timeout=connect_timeout,
                row_factory=dict_row,
            )
            break
        except psycopg.OperationalError as exc:
            last_err = exc
            if attempt == 0:
                logger.warning("Transient database connection failure; retrying once.")
                time.sleep(0.4)
    if conn is None:
        assert last_err is not None
        raise last_err
    try:
        yield conn
        if not autocommit:
            conn.commit()
    except Exception:
        if not autocommit:
            conn.rollback()
        raise
    finally:
        conn.close()


def check_database_connectivity(settings: Settings | None = None) -> dict[str, object]:
    """Run a lightweight read-only connectivity probe against PostgreSQL."""
    with get_connection(settings=settings, autocommit=True, connect_timeout=5) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 AS ok, current_database() AS database_name, current_schema() AS schema_name;")
            row = cur.fetchone()
    if not row or row.get("ok") != 1:
        raise RuntimeError("Unexpected database health check response.")
    return {
        "database": "connected",
        "database_name": row.get("database_name"),
        "schema": row.get("schema_name"),
    }
