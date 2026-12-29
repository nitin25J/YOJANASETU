"""Parameterized read-only repository for public.scheme_master_v5.

Source of truth: EXCLUSIVELY `public.scheme_master_v5` (zero V4.1 mixing).
"""

from __future__ import annotations

import math
from typing import Any

from app.core.database import get_connection
from app.utils.geography import normalize_state_code
from app.utils.response_normalizer import normalize_v5_response

_GENERIC_STEP_FIELDS_TO_EXCLUDE = frozenset({"item_id", "source_section"})


def _clean_benefit(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "benefit_id": item.get("item_id"),
        "benefit_type": item.get("benefit_type"),
        "title": item.get("title"),
        "description": item.get("description"),
        "amount": item.get("amount"),
        "unit": item.get("unit"),
        "frequency": item.get("frequency"),
        "source_url": item.get("source_url"),
    }


def _clean_step(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "step_id": item.get("step_id") or item.get("item_id"),
        "step_order": item.get("step_order") or item.get("step"),
        "title": item.get("title"),
        "instructions": item.get("instructions"),
        "portal_name": item.get("portal_name"),
        "url": item.get("url") or item.get("source_url"),
    }


def _format_summary(row: dict[str, Any]) -> dict[str, Any]:
    return normalize_v5_response(
        {
            "scheme_id": row["scheme_id"],
            "scheme_name": row["scheme_name"],
            "level": row["level"],
            "applicable_states": row["applicable_states"],
            "category": row["category"],
            "description": row["description"],
            "verified": row["verified"],
            "scheme_status": row["scheme_status"],
            "last_verified_date": row["last_verified_date"],
            "benefit_count": len(row["benefits"]) if isinstance(row.get("benefits"), list) else 0,
            "eligibility_evaluation_allowed": False,
        }
    )


def _format_detail(row: dict[str, Any]) -> dict[str, Any]:
    benefits = [_clean_benefit(b) for b in (row.get("benefits") or []) if isinstance(b, dict)]
    steps = [_clean_step(s) for s in (row.get("application_steps") or []) if isinstance(s, dict)]
    return normalize_v5_response(
        {
            "scheme_id": row["scheme_id"],
            "scheme_name": row["scheme_name"],
            "level": row["level"],
            "applicable_states": row["applicable_states"],
            "category": row["category"],
            "description": row["description"],
            "benefits": benefits,
            "application_steps": steps,
            "official_sources": row["official_sources"],
            "verified": row["verified"],
            "scheme_status": row["scheme_status"],
            "last_verified_date": row["last_verified_date"],
            "eligibility_evaluation_allowed": False,
        },
        preserve_empty_keys=frozenset({"benefits", "application_steps"}),
        extra_exclude_keys=_GENERIC_STEP_FIELDS_TO_EXCLUDE,
    )


class SchemeV5Repository:
    """Read-only repository over public.scheme_master_v5."""

    def list_schemes(
        self,
        *,
        search: str | None = None,
        level: str | None = None,
        state: str | None = None,
        category: str | None = None,
        verification: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        clauses: list[str] = []
        params: list[Any] = []

        if level:
            clauses.append("level = %s")
            params.append(level.strip().upper())

        if state:
            norm_state = normalize_state_code(state)
            if norm_state is None:
                return normalize_v5_response(
                    {
                        "schemes": [],
                        "total": 0,
                        "page": page,
                        "page_size": page_size,
                        "total_pages": 0,
                    },
                    preserve_empty_keys=frozenset({"schemes"}),
                )
            clauses.append(
                "(applicable_states @> %s::jsonb OR applicable_states @> %s::jsonb)"
            )
            params.append('["ALL"]')
            params.append(f'["{norm_state}"]')

        if category:
            clauses.append("lower(category) = lower(%s)")
            params.append(category.strip())

        if verification is not None:
            v_norm = verification.strip().lower()
            if v_norm in ("true", "verified", "1", "yes"):
                clauses.append("verified = true")
            elif v_norm in ("false", "unverified", "0", "no"):
                clauses.append("verified = false")
            else:
                return normalize_v5_response(
                    {
                        "schemes": [],
                        "total": 0,
                        "page": page,
                        "page_size": page_size,
                        "total_pages": 0,
                    },
                    preserve_empty_keys=frozenset({"schemes"}),
                )

        if search:
            pattern = f"%{search.strip()}%"
            clauses.append(
                "(scheme_name ILIKE %s OR scheme_id ILIKE %s OR description ILIKE %s)"
            )
            params.extend([pattern, pattern, pattern])

        where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        offset = (page - 1) * page_size

        with get_connection(autocommit=True, connect_timeout=10) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"SELECT COUNT(*) AS total FROM public.scheme_master_v5 {where_sql};",
                    params,
                )
                total = int(cur.fetchone()["total"])

                cur.execute(
                    f"""
                    SELECT
                        scheme_id,
                        scheme_name,
                        level,
                        applicable_states,
                        category,
                        description,
                        benefits,
                        verified,
                        scheme_status,
                        last_verified_date
                    FROM public.scheme_master_v5
                    {where_sql}
                    ORDER BY scheme_id ASC
                    LIMIT %s OFFSET %s;
                    """,
                    [*params, page_size, offset],
                )
                rows = cur.fetchall()

        total_pages = math.ceil(total / page_size) if total > 0 else 0
        return normalize_v5_response(
            {
                "schemes": [_format_summary(r) for r in rows],
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": total_pages,
            },
            preserve_empty_keys=frozenset({"schemes"}),
        )

    def get_scheme_by_id(self, scheme_id: str) -> dict[str, Any] | None:
        clean_id = scheme_id.strip().upper()
        with get_connection(autocommit=True, connect_timeout=10) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        scheme_id,
                        scheme_name,
                        level,
                        applicable_states,
                        category,
                        description,
                        application_steps,
                        official_sources,
                        benefits,
                        verified,
                        scheme_status,
                        last_verified_date
                    FROM public.scheme_master_v5
                    WHERE scheme_id = %s;
                    """,
                    (clean_id,),
                )
                row = cur.fetchone()
        if not row:
            return None
        return _format_detail(row)

    def scheme_exists(self, scheme_id: str) -> bool:
        clean_id = scheme_id.strip().upper()
        with get_connection(autocommit=True, connect_timeout=10) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM public.scheme_master_v5 WHERE scheme_id = %s;",
                    (clean_id,),
                )
                return cur.fetchone() is not None
