"""Central null-free response normalization utility for YOJANASETU V5 APIs.

Rules:
- Strips None, empty strings, empty nested dicts/lists, and spreadsheet placeholders.
- Never serializes literal "None" or "null" as fallback text.
- Removes internal diagnostic, boilerplate, and raw import metadata keys.
- Never invents missing scheme content.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

PLACEHOLDER_STRINGS: frozenset[str] = frozenset(
    {
        "",
        "null",
        "none",
        "n/a",
        "na",
        "not required",
        "not applicable",
        "nil",
        "-",
        "not specified",
        "not specified in provided information",
        "not specified in provided information.",
        "not specified in the provided information",
        "not specified in the provided information.",
    }
)

INTERNAL_DIAGNOSTIC_KEYS: frozenset[str] = frozenset(
    {
        "is_suspected_boilerplate",
        "suspected_boilerplate_count",
        "raw_fields",
        "match_status",
        "match_method",
        "source_file",
        "source_sheet",
        "source_sha256",
        "source_row_number",
        "scheme_status_raw",
        "scheme_url_is_generic_fallback",
        "verification_notes",
        "created_at",
        "updated_at",
        "id",
    }
)


def is_placeholder_value(value: Any) -> bool:
    """Return True when a value is null, empty, or a spreadsheet placeholder."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip().lower() in PLACEHOLDER_STRINGS
    return False


def _normalize_value(value: Any, *, exclude_keys: frozenset[str]) -> Any:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, str):
        cleaned = value.strip()
        if cleaned.lower() in PLACEHOLDER_STRINGS:
            return None
        return cleaned
    if isinstance(value, dict):
        cleaned_dict: dict[str, Any] = {}
        for k, v in value.items():
            if k in exclude_keys:
                continue
            nv = _normalize_value(v, exclude_keys=exclude_keys)
            if nv is None or nv == "" or nv == {} or nv == []:
                continue
            cleaned_dict[k] = nv
        return cleaned_dict or None
    if isinstance(value, list):
        cleaned_list: list[Any] = []
        for item in value:
            ni = _normalize_value(item, exclude_keys=exclude_keys)
            if ni is None or ni == "" or ni == {} or ni == []:
                continue
            cleaned_list.append(ni)
        return cleaned_list or None
    return value


def normalize_v5_response(
    payload: dict[str, Any],
    *,
    preserve_empty_keys: frozenset[str] = frozenset(),
    extra_exclude_keys: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Return a clean, null-free, diagnostic-free JSON-serializable dict for V5 APIs.

    `preserve_empty_keys` keeps top-level collection keys (e.g., `schemes`, `criteria`,
    `criteria_groups`, `documents`) as `[]` so client code can always iterate safely.
    """
    exclude = INTERNAL_DIAGNOSTIC_KEYS | extra_exclude_keys
    result: dict[str, Any] = {}

    for key, val in payload.items():
        if key in exclude:
            continue
        if key in preserve_empty_keys and isinstance(val, list) and len(val) == 0:
            result[key] = []
            continue
        if key in preserve_empty_keys and isinstance(val, list):
            cleaned_items = []
            for item in val:
                ni = _normalize_value(item, exclude_keys=exclude)
                if ni is not None and ni != "" and ni != {} and ni != []:
                    cleaned_items.append(ni)
            result[key] = cleaned_items
            continue
        cleaned = _normalize_value(val, exclude_keys=exclude)
        if cleaned is None or cleaned == "" or cleaned == {} or cleaned == []:
            continue
        result[key] = cleaned

    return result
