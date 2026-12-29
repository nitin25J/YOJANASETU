"""Parameterized read-only repository for public.scheme_eligibility_v5.

Responsibilities:
- Fetch eligibility criteria for a canonical master `scheme_id`.
- Exclude placeholder values and suspected spreadsheet fill-down boilerplate so
  citizens never see fabricated/contaminated income or degree checkboxes.
- Never return suspected-boilerplate flags, raw database fields, or import metadata.
- Never execute eligibility rules or compute eligibility decisions/percentages.
- Keep `eligibility_evaluation_allowed = false`.
"""

from __future__ import annotations

import re
from typing import Any

from app.core.database import get_connection
from app.utils.response_normalizer import is_placeholder_value, normalize_v5_response

_FIELD_TO_ATTRIBUTE: dict[str, str] = {
    "domicile": "residency",
    "minimum_academic_marks": "academic_marks",
    "merit_and_tie_breaking": "merit",
    "eligible_course": "education_course",
    "annual_family_income": "annual_family_income",
    "age_limit": "age",
    "institution_requirement": "institution",
    "gender_requirement": "gender",
    "category_requirement": "category",
}

_OR_PATTERN = re.compile(
    r"\b(at least one of|either\b.+\bor\b|any one of|alternative(?:s|ly)?|pathways?\s+a\s*,?\s*b)\b",
    re.I | re.S,
)

_PROSE_NOT_APPLICABLE_RE = re.compile(r"^not applicable\b[;:.,\s]", re.I)

_UNIT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("INR", re.compile(r"₹|rs\.?|rupees?", re.I)),
    ("percent", re.compile(r"\b\d+(?:\.\d+)?\s*%")),
    ("years", re.compile(r"\b\d+\s*(?:to|-|–)\s*\d+\s*years?\b|\b\d+\s*years?\b", re.I)),
    ("hectares", re.compile(r"\bhectares?\b", re.I)),
    ("OGPA", re.compile(r"\bOGPA\b|\bCGPA\b", re.I)),
]


def _detect_unit(text: str) -> str | None:
    for unit, pattern in _UNIT_PATTERNS:
        if pattern.search(text):
            return unit
    return None


def _detect_group_operator(text: str) -> str:
    return "OR" if _OR_PATTERN.search(text) else "AND"


def _build_citizen_criteria(
    master_scheme_id: str,
    raw_criteria: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Convert stored V5 criteria JSON into clean citizen-facing checkbox items + groups."""
    items: list[dict[str, Any]] = []
    groups_map: dict[str, dict[str, Any]] = {}
    idx = 0

    for entry in raw_criteria:
        if not isinstance(entry, dict):
            continue
        # Never expose suspected spreadsheet fill-down boilerplate as citizen checkboxes
        if entry.get("is_suspected_boilerplate") is True:
            continue

        text = str(entry.get("text") or "").strip()
        if is_placeholder_value(text):
            continue
        # Skip prose-only "Not applicable; ..." notes as checkbox items
        if _PROSE_NOT_APPLICABLE_RE.match(text):
            continue

        idx += 1
        field_key = str(entry.get("field_key") or "")
        is_additional = bool(entry.get("is_additional"))
        group_id = "additional_requirements" if is_additional else "core_requirements"
        group_label = "Additional Requirements" if is_additional else "Core Requirements"
        group_operator = _detect_group_operator(text)

        # If a single requirement explicitly states OR alternatives, give it its own OR group
        if group_operator == "OR":
            item_group_id = f"{group_id}_{idx:02d}_or"
            item_group_label = str(entry.get("label") or group_label)
        else:
            item_group_id = group_id
            item_group_label = group_label

        criterion_id = f"{master_scheme_id}-C{idx:02d}"
        attribute = _FIELD_TO_ATTRIBUTE.get(field_key, field_key or None)
        unit = _detect_unit(text)

        criterion = normalize_v5_response(
            {
                "criterion_id": criterion_id,
                "label": entry.get("label"),
                "criterion_text": text,
                "attribute": attribute,
                "unit": unit,
                "group_id": item_group_id,
                "group_operator": group_operator,
            }
        )
        items.append(criterion)

        grp = groups_map.setdefault(
            item_group_id,
            {
                "group_id": item_group_id,
                "group_label": item_group_label,
                "group_operator": group_operator,
                "criterion_ids": [],
            },
        )
        grp["criterion_ids"].append(criterion_id)

    return items, list(groups_map.values())


class EligibilityV5Repository:
    """Read-only repository over public.scheme_eligibility_v5."""

    def get_eligibility_by_scheme_id(self, scheme_id: str) -> dict[str, Any] | None:
        """Return citizen-facing criteria checklist for a canonical master `scheme_id`.

        Returns None ONLY when the scheme does not exist in `public.scheme_master_v5`.
        If the master scheme exists with no mapped eligibility row, returns an empty
        checklist response cleanly (never fails).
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
                        criteria_json,
                        scheme_url,
                        scheme_url_is_generic_fallback
                    FROM public.scheme_eligibility_v5
                    WHERE master_scheme_id = %s
                      AND match_status IN ('MATCHED_EXACT', 'MATCHED_CROSSWALK')
                    ORDER BY source_row_number ASC
                    LIMIT 1;
                    """,
                    (clean_id,),
                )
                elig_row = cur.fetchone()

        if not elig_row:
            return normalize_v5_response(
                {
                    "scheme_id": master["scheme_id"],
                    "scheme_name": master["scheme_name"],
                    "criteria": [],
                    "criteria_groups": [],
                    "eligibility_evaluation_allowed": False,
                },
                preserve_empty_keys=frozenset({"criteria", "criteria_groups"}),
            )

        criteria, groups = _build_citizen_criteria(
            master["scheme_id"], elig_row.get("criteria_json") or []
        )
        # Only expose non-generic source links as scheme reference URLs
        source_url = (
            elig_row.get("scheme_url")
            if not elig_row.get("scheme_url_is_generic_fallback")
            else None
        )

        return normalize_v5_response(
            {
                "scheme_id": master["scheme_id"],
                "scheme_name": master["scheme_name"],
                "criteria": criteria,
                "criteria_groups": groups,
                "source_url": source_url,
                "eligibility_evaluation_allowed": False,
            },
            preserve_empty_keys=frozenset({"criteria", "criteria_groups"}),
        )
