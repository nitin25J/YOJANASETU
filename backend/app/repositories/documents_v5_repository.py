"""Parameterized read-only repository for public.scheme_documents_v5.

Responsibilities:
- Fetch normalized individual document checklist items using canonical `master_scheme_id`.
- Preserve document descriptions, requirement_type, applicable_condition, and
  issuing_authority (only when populated with non-placeholder values).
- Never return internal import metadata or raw diagnostics.
- Return a successful empty checklist when a master scheme has no mapped documents row.
"""

from __future__ import annotations

from typing import Any

from app.core.database import get_connection
from app.utils.response_normalizer import is_placeholder_value, normalize_v5_response

DOCUMENT_STATUS_OPTIONS: tuple[str, ...] = ("HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE")


def _format_document_items(
    master_scheme_id: str,
    doc_row: dict[str, Any],
) -> list[dict[str, Any]]:
    raw_items = doc_row.get("checklist_items") or []
    requirement_type = doc_row.get("requirement_type")
    applicable_condition = doc_row.get("applicable_condition")
    issuing_authority = doc_row.get("issuing_authority")

    # Omit non-informative boilerplate authority/condition strings
    clean_authority = None if is_placeholder_value(issuing_authority) else str(issuing_authority).strip()
    clean_condition = None if is_placeholder_value(applicable_condition) else str(applicable_condition).strip()

    formatted: list[dict[str, Any]] = []
    doc_num = 0
    for entry in raw_items:
        if not isinstance(entry, dict):
            continue
        item_type = str(entry.get("item_type") or "document").lower()
        name = str(entry.get("name") or "").strip()
        if is_placeholder_value(name):
            continue

        doc_num += 1
        desc_parts: list[str] = []
        section = entry.get("section")
        if section and not is_placeholder_value(section):
            desc_parts.append(str(section).strip())
        alts = [str(a).strip() for a in (entry.get("alternatives") or []) if not is_placeholder_value(a)]
        if alts:
            desc_parts.append("Options: " + "; ".join(alts))
        notes = entry.get("notes")
        if notes and not is_placeholder_value(notes):
            desc_parts.append(str(notes).strip())

        description = " — ".join(desc_parts) if desc_parts else None
        effective_req = requirement_type if item_type == "document" else "INFO"

        formatted.append(
            normalize_v5_response(
                {
                    "document_id": f"{master_scheme_id}-D{doc_num:02d}",
                    "document_name": name,
                    "description": description,
                    "requirement_type": effective_req,
                    "applicable_condition": clean_condition,
                    "issuing_authority": clean_authority,
                    "status_options": list(DOCUMENT_STATUS_OPTIONS),
                }
            )
        )

    return formatted


class DocumentsV5Repository:
    """Read-only repository over public.scheme_documents_v5."""

    def get_documents_by_scheme_id(self, scheme_id: str) -> dict[str, Any] | None:
        """Return individual normalized document checklist items for canonical `scheme_id`.

        Returns None ONLY when the scheme does not exist in `public.scheme_master_v5`.
        If the master scheme exists with no mapped documents row, returns a successful
        empty checklist response cleanly.
        """
        clean_id = scheme_id.strip().upper()
        with get_connection(autocommit=True, connect_timeout=10) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT scheme_id, scheme_name FROM public.scheme_master_v5 WHERE scheme_id = %s;",
                    (clean_id,),
                )
                master = cur.fetchone()
                if not master:
                    return None

                cur.execute(
                    """
                    SELECT
                        document_name,
                        description,
                        checklist_items,
                        requirement_type,
                        applicable_condition,
                        issuing_authority
                    FROM public.scheme_documents_v5
                    WHERE master_scheme_id = %s
                      AND match_status IN ('MATCHED_EXACT', 'MATCHED_CROSSWALK')
                    ORDER BY source_row_number ASC
                    LIMIT 1;
                    """,
                    (clean_id,),
                )
                doc_row = cur.fetchone()

        if not doc_row:
            return normalize_v5_response(
                {
                    "scheme_id": master["scheme_id"],
                    "scheme_name": master["scheme_name"],
                    "documents": [],
                    "status_options": list(DOCUMENT_STATUS_OPTIONS),
                },
                preserve_empty_keys=frozenset({"documents"}),
            )

        items = _format_document_items(master["scheme_id"], doc_row)
        return normalize_v5_response(
            {
                "scheme_id": master["scheme_id"],
                "scheme_name": master["scheme_name"],
                "checklist_title": doc_row.get("document_name"),
                "documents": items,
                "status_options": list(DOCUMENT_STATUS_OPTIONS),
            },
            preserve_empty_keys=frozenset({"documents"}),
        )
