"""Authoritative Indian state/UT codes and LGD district helpers.

Single source of truth:
- Loads `data/geography/india_lgd_districts.json` (official LGD snapshot).
- Shared directly with the React + Vite frontend via `@geography` alias.
- Correctly supports district names shared legitimately across two states
  (e.g., Bilaspur in CG/HP, Hamirpur in HP/UP, Pratapgarh in RJ/UP).
- Unknown/unlisted custom districts are NEVER falsely rejected.
- `applicable_states_json = None` (SQL NULL) is ALWAYS classified as `UNKNOWN`,
  never coerced to `ALL`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

GeographicApplicabilityStatus = Literal["APPLICABLE", "NOT_APPLICABLE", "UNKNOWN"]

_GEOGRAPHY_JSON_PATH = (
    Path(__file__).resolve().parents[3] / "data" / "geography" / "india_lgd_districts.json"
)


def _load_lgd_dataset() -> dict[str, Any]:
    with _GEOGRAPHY_JSON_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


_LGD_DATASET: dict[str, Any] = _load_lgd_dataset()

# Official 2-letter codes -> canonical State/UT display names (all 28 States + 8 UTs)
INDIAN_STATES_AND_UTS: dict[str, str] = {
    entry["code"]: entry["name"] for entry in _LGD_DATASET["states"]
}

# Canonical 2-letter code -> alphabetically sorted list of official LGD districts
DISTRICTS_BY_STATE: dict[str, list[dict[str, str]]] = {
    entry["code"]: list(entry["districts"]) for entry in _LGD_DATASET["states"]
}

# Lowercase official district name -> frozenset of valid owning state/UT codes
_name_to_states: dict[str, set[str]] = {}
for _state in _LGD_DATASET["states"]:
    _code = _state["code"]
    for _dist in _state["districts"]:
        _key = " ".join(_dist["name"].strip().split()).lower()
        _name_to_states.setdefault(_key, set()).add(_code)

# Conservative legacy/former official aliases for conflict detection ONLY
# (never shown in the official LGD dropdown UI)
_LEGACY_DISTRICT_ALIASES: dict[str, tuple[str, ...]] = {
    "ahmednagar": ("MH",),
    "aurangabad": ("BR", "MH"),
    "bangalore": ("KA",),
    "bangalore rural": ("KA",),
    "bangalore urban": ("KA",),
    "bengaluru": ("KA",),
    "bhubaneswar": ("OD",),
    "guwahati": ("AS",),
    "hoshangabad": ("MP",),
    "kochi": ("KL",),
    "mumbai city": ("MH",),
    "noida": ("UP",),
    "osmanabad": ("MH",),
}
for _alias, _codes in _LEGACY_DISTRICT_ALIASES.items():
    _name_to_states.setdefault(_alias, set()).update(_codes)

DISTRICT_NAME_TO_STATES: dict[str, frozenset[str]] = {
    name: frozenset(codes) for name, codes in _name_to_states.items()
}

_STATE_NAME_TO_CODE: dict[str, str] = {
    name.lower(): code for code, name in INDIAN_STATES_AND_UTS.items()
}
for _state in _LGD_DATASET["states"]:
    _STATE_NAME_TO_CODE[_state["lgd_name"].strip().lower()] = _state["code"]

# Common official alias codes / names
_STATE_ALIASES: dict[str, str] = {
    "ct": "CG",
    "or": "OD",
    "tg": "TS",
    "ut": "UK",
    "dd": "DN",
    "nct of delhi": "DL",
    "orissa": "OD",
    "uttaranchal": "UK",
    "pondicherry": "PY",
}


def get_geography_metadata() -> dict[str, Any]:
    """Return provenance and counts for the bundled LGD geography dataset."""
    return {
        "dataset_version": _LGD_DATASET["dataset_version"],
        "snapshot_date": _LGD_DATASET["snapshot_date"],
        "downloaded_at": _LGD_DATASET["downloaded_at"],
        "primary_source_url": _LGD_DATASET["primary_source_url"],
        "total_states_and_uts": _LGD_DATASET["total_states_and_uts"],
        "total_districts": _LGD_DATASET["total_districts"],
    }


def get_districts_for_state(state: str) -> list[dict[str, str]]:
    """Return official LGD districts (alphabetical) for the given state code or name."""
    code = normalize_state_code(state)
    if code is None:
        return []
    return list(DISTRICTS_BY_STATE.get(code, []))


def normalize_state_code(raw: str) -> str | None:
    """Normalize an Indian state/UT name or 2-letter code to canonical code.

    Returns None when the input does not match a known Indian state or UT.
    """
    cleaned = " ".join(raw.strip().split())
    if not cleaned:
        return None
    upper = cleaned.upper()
    if upper in INDIAN_STATES_AND_UTS:
        return upper
    lower = cleaned.lower()
    if lower in _STATE_ALIASES:
        return _STATE_ALIASES[lower]
    if lower in _STATE_NAME_TO_CODE:
        return _STATE_NAME_TO_CODE[lower]
    return None


def lookup_known_district_states(district: str) -> frozenset[str]:
    """Return all canonical state codes known to contain this district name."""
    cleaned = " ".join(district.strip().split()).lower()
    return DISTRICT_NAME_TO_STATES.get(cleaned, frozenset())


def lookup_known_district_state(district: str) -> str | None:
    """Return canonical state code when district maps uniquely to one state, else None."""
    states = lookup_known_district_states(district)
    if len(states) == 1:
        return next(iter(states))
    return None


def is_valid_district_for_state(district: str, state: str) -> bool:
    """Return True if district is an official LGD district (or unambiguous alias) of state."""
    code = normalize_state_code(state)
    if code is None:
        return False
    return code in lookup_known_district_states(district)


def evaluate_geographic_applicability(
    applicable_states_json: list[str] | None,
    owner_state_code: str | None,
    government_level: str,
    citizen_state: str | None,
) -> GeographicApplicabilityStatus:
    """Classify scheme geographic applicability strictly without assuming ALL for NULL.

    Rules:
    - `applicable_states_json is None` -> ALWAYS `UNKNOWN` (never coerced to `ALL`).
    - Empty list `[]` -> `UNKNOWN` (no verified states in catalogue).
    - `"ALL"` in `applicable_states_json`:
        - Central scheme -> `APPLICABLE` for any Indian state (and even when citizen state is omitted).
    - Explicit state list (e.g., `["MH"]`, `["MP"]`):
        - Citizen state missing -> `UNKNOWN`.
        - Citizen state in list -> `APPLICABLE`.
        - Citizen state not in list -> `NOT_APPLICABLE`.
    - Additional guard: STATE schemes owned by `owner_state_code` must never appear
      `APPLICABLE` to a different citizen state.
    """
    if applicable_states_json is None:
        return "UNKNOWN"
    if not isinstance(applicable_states_json, list) or len(applicable_states_json) == 0:
        return "UNKNOWN"

    normalized_states = {str(s).strip().upper() for s in applicable_states_json if str(s).strip()}
    if not normalized_states:
        return "UNKNOWN"

    if government_level == "STATE" and owner_state_code:
        owner = owner_state_code.strip().upper()
        if citizen_state is None:
            return "UNKNOWN"
        if citizen_state.upper() != owner:
            return "NOT_APPLICABLE"
        return (
            "APPLICABLE"
            if (citizen_state.upper() in normalized_states or "ALL" in normalized_states)
            else "NOT_APPLICABLE"
        )

    if "ALL" in normalized_states:
        return "APPLICABLE"

    if citizen_state is None:
        return "UNKNOWN"

    return "APPLICABLE" if citizen_state.upper() in normalized_states else "NOT_APPLICABLE"
