"""Validation tests for V4.1 dataset integrity and Migration 001 structure."""

from __future__ import annotations

import re
from pathlib import Path

from scripts.import_v4_1 import (
    DEFAULT_DATA_DIR,
    DEFAULT_ZIP_PATH,
    EXPECTED_COLUMNS,
    EXPECTED_ZIP_SHA256,
    ValidationReport,
    load_and_validate_dataset,
    sha256_file,
    validate_iso_date,
)

BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATION_SQL = BACKEND_DIR / "migrations" / "001_initial_schema.sql"
ROLLBACK_SQL = BACKEND_DIR / "migrations" / "001_initial_schema_rollback.sql"


def test_original_zip_sha256_unchanged() -> None:
    assert DEFAULT_ZIP_PATH.exists()
    assert sha256_file(DEFAULT_ZIP_PATH) == EXPECTED_ZIP_SHA256


def test_v4_1_stage0_validation_passes_with_expected_counts() -> None:
    dataset = load_and_validate_dataset(data_dir=DEFAULT_DATA_DIR, zip_path=DEFAULT_ZIP_PATH)
    assert dataset.report.ok, f"Validation errors: {dataset.report.errors}"
    assert dataset.report.counts == {
        "schemes": 83,
        "nested_rules": 330,
        "nested_benefits": 146,
        "nested_documents": 431,
        "nested_steps": 183,
        "scheme_evidence": 34,
        "scheme_date_evidence": 62,
        "rule_date_estimates": 330,
        "synthetic_personas": 24,
        "synthetic_rule_engine_tests": 14,
    }


def test_unknown_and_null_values_preserved() -> None:
    dataset = load_and_validate_dataset(data_dir=DEFAULT_DATA_DIR, zip_path=DEFAULT_ZIP_PATH)
    assert sum(1 for s in dataset.schemes if s["applicable_states_json"] is None) == 3
    assert sum(1 for s in dataset.schemes if s["benefits_json"] is None) == 1
    assert sum(1 for s in dataset.schemes if s["required_documents_json"] is None) == 3
    assert sum(1 for s in dataset.schemes if s["document_dependencies_json"] is None) == 83
    assert sum(1 for s in dataset.schemes if s["effective_to"] is not None) == 0


def test_fail_closed_safety_invariants_on_v4_1() -> None:
    dataset = load_and_validate_dataset(data_dir=DEFAULT_DATA_DIR, zip_path=DEFAULT_ZIP_PATH)
    # No scheme or rule may be marked evaluable in V4.1
    assert all(s["overall_eligibility_decision_allowed"] is False for s in dataset.schemes)
    assert all(ev["overall_eligibility_decision_allowed"] is False for ev in dataset.scheme_evidence)
    assert all(r["usable_for_evaluation"] is False for r in dataset.rule_date_estimates)
    # Date classes mutually exclusive and exact counts preserved
    class_counts: dict[str, int] = {}
    for r in dataset.rule_date_estimates:
        class_counts[r["date_class"]] = class_counts.get(r["date_class"], 0) + 1
    assert class_counts == {
        "EXACT_RULE_VERSION_DATE": 15,
        "ESTIMATED_START_DATE": 105,
        "PERIOD_ONLY": 3,
        "NO_DATE_ESTIMATE": 207,
    }


def test_synthetic_fixtures_marked_isolated() -> None:
    dataset = load_and_validate_dataset(data_dir=DEFAULT_DATA_DIR, zip_path=DEFAULT_ZIP_PATH)
    assert all(p["is_synthetic"] is True for p in dataset.synthetic_personas)
    assert all(p["expected_eligibility_outcome"] == "UNKNOWN" for p in dataset.synthetic_personas)
    assert all(t["is_synthetic"] is True for t in dataset.synthetic_rule_engine_tests)
    assert all(t["verification_status"] == "TEST_ONLY" for t in dataset.synthetic_rule_engine_tests)


def test_migration_implements_exact_seven_tables_and_all_28_columns() -> None:
    sql = MIGRATION_SQL.read_text(encoding="utf-8")
    rollback_sql = ROLLBACK_SQL.read_text(encoding="utf-8")

    created_tables = re.findall(r"CREATE TABLE IF NOT EXISTS\s+([\w\.]+)", sql)
    assert created_tables == [
        "public.import_batches",
        "public.schemes",
        "public.scheme_evidence",
        "public.scheme_date_evidence",
        "public.rule_date_estimates",
        "test_fixtures.synthetic_personas",
        "test_fixtures.synthetic_rule_engine_tests",
    ]

    # Verify every original CSV column is present in migration SQL
    for col in EXPECTED_COLUMNS:
        assert re.search(rf"\b{re.escape(col)}\b", sql), f"Missing column {col} in migration SQL"

    # Verify key safety and RLS clauses exist
    assert "UNIQUE (scheme_id, rule_version)" in sql
    assert "chk_schemes_decision_gate" in sql
    assert "chk_rde_usable_blocked" in sql
    assert "ENABLE ROW LEVEL SECURITY" in sql
    assert "REVOKE ALL ON SCHEMA test_fixtures" in sql
    assert "DROP SCHEMA IF EXISTS test_fixtures" in rollback_sql


def test_cen_0042_r01_quarantined_and_none_confidence_preserved() -> None:
    dataset = load_and_validate_dataset(data_dir=DEFAULT_DATA_DIR, zip_path=DEFAULT_ZIP_PATH)
    assert dataset.report.ok
    assert len(dataset.report.quarantined_dates) == 1
    assert dataset.report.quarantined_dates[0]["rule_id"] == "CEN-0042-R01"
    assert dataset.report.quarantined_dates[0]["raw_value"] == "2015-16-01"

    cen_0042 = [r for r in dataset.rule_date_estimates if r["rule_id"] == "CEN-0042-R01"][0]
    assert cen_0042["estimated_effective_from"] is None
    assert cen_0042["estimated_effective_from_raw"] == "2015-16-01"
    assert "FINANCIAL_YEAR" in cen_0042["date_parse_warning"]
    assert "2015-16" in cen_0042["date_parse_warning"]
    assert cen_0042["date_class"] == "ESTIMATED_START_DATE"
    assert cen_0042["is_verified"] is False
    assert cen_0042["usable_for_evaluation"] is False

    none_count = sum(1 for r in dataset.rule_date_estimates if r["confidence"] == "NONE")
    assert none_count == 207


def test_validate_iso_date_rejects_malformed_dates() -> None:
    rep = ValidationReport()
    assert validate_iso_date("2026-04-22", entity_label="X", field_name="d", report=rep) is True
    assert validate_iso_date(None, entity_label="X", field_name="d", report=rep) is True
    assert validate_iso_date("2015-16-01", entity_label="X", field_name="d", report=rep) is False
    assert validate_iso_date("2023-02-29", entity_label="X", field_name="d", report=rep) is False
    assert len(rep.errors) == 2

