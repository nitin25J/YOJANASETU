"""Unit tests for the header-driven YOJANASETU V5 workbook importer (zero DB writes)."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "backend" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from import_v5 import (  # noqa: E402
    DEFAULT_SOURCE_DIR,
    DOCS_ID_TO_MASTER,
    load_and_validate_v5,
    parse_excel_date,
    split_document_checklist,
)


def test_parse_excel_serial_and_iso_dates() -> None:
    assert parse_excel_date("46384") == date(2026, 12, 28)
    assert parse_excel_date("2026-12-28") == date(2026, 12, 28)
    assert parse_excel_date("Not Required") is None
    assert parse_excel_date("") is None
    assert parse_excel_date(None) is None


def test_v5_master_workbook_integrity() -> None:
    payload = load_and_validate_v5(DEFAULT_SOURCE_DIR)
    master = payload["master"]
    assert len(master) == 83
    ids = [r["scheme_id"] for r in master]
    assert len(set(ids)) == 83
    assert sum(1 for r in master if r["level"] == "CENTRAL") == 54
    assert sum(1 for r in master if r["level"] == "STATE") == 29
    # Excel serial converted cleanly; fail-closed safety flag enforced
    assert all(r["last_verified_date"] == date(2026, 12, 28) for r in master)
    assert all(r["eligibility_evaluation_allowed"] is False for r in master)
    # CEN-0042 keeps original verified=False
    pkvy = next(r for r in master if r["scheme_id"] == "CEN-0042")
    assert pkvy["verified"] is False


def test_v5_eligibility_placeholder_filtering_and_boilerplate_detection() -> None:
    payload = load_and_validate_v5(DEFAULT_SOURCE_DIR)
    elig = payload["eligibility"]
    assert len(elig) == 83  # blank trailing row 85 cleanly skipped
    assert all(r["eligibility_evaluation_allowed"] is False for r in elig)
    assert all(r["scheme_url_is_generic_fallback"] is True for r in elig)

    # No placeholder tokens enter normalized criteria_json
    placeholders = {"", "null", "none", "n/a", "not required", "not applicable"}
    for row in elig:
        for crit in row["criteria_json"]:
            assert crit["text"].strip().lower() not in placeholders
        # Raw source fields preserved intact (including 'Not Required')
        assert "additional_requirement_16" in row["raw_fields"]

    # Fill-down boilerplate must be explicitly flagged on contaminated rows (e.g., PM-KISAN)
    pmkisan = next(r for r in elig if r["source_scheme_id"] == "CEN-0038")
    income_crit = next(c for c in pmkisan["criteria_json"] if c["field_key"] == "annual_family_income")
    assert income_crit["is_suspected_boilerplate"] is True
    assert pmkisan["suspected_boilerplate_count"] >= 1


def test_v5_documents_splitting_and_crosswalk() -> None:
    payload = load_and_validate_v5(DEFAULT_SOURCE_DIR)
    docs = payload["documents"]
    assert len(docs) == 83

    matched = [d for d in docs if d["master_scheme_id"] is not None]
    unmatched = [d for d in docs if d["master_scheme_id"] is None]
    assert len(matched) == len(DOCS_ID_TO_MASTER) == 76
    assert len(unmatched) == 7

    # Verify multi-section splitting (YS-SCH-023: National Agriculture Market / e-NAM)
    enam = next(d for d in docs if d["source_scheme_id"] == "YS-SCH-023")
    assert enam["master_scheme_id"] == "CEN-0024"
    sections = {item["section"] for item in enam["checklist_items"]}
    assert "For Farmers" in sections
    assert "For Traders" in sections
    assert enam["checklist_item_count"] == 37

    # Verify sub-bullet alternative grouping (YS-SCH-009: ACABC alternative IDs)
    acabc = next(d for d in docs if d["source_scheme_id"] == "YS-SCH-009")
    alt_item = next(item for item in acabc["checklist_items"] if "Alternative Identity" in item["name"])
    assert len(alt_item["alternatives"]) >= 5


def test_split_document_checklist_edge_cases() -> None:
    # Empty / None
    assert split_document_checklist(None) == []
    assert split_document_checklist("   ") == []
    # Narrative-only description without numbered items
    narr = split_document_checklist("No specific list of documents has been provided.")
    assert len(narr) == 1
    assert narr[0]["item_type"] == "narrative"
    # Note preserved on previous item
    with_note = split_document_checklist("1. Photo\n2. Signature\nNote: Use black ink.")
    assert len(with_note) == 2
    assert "Use black ink" in with_note[1]["notes"]
