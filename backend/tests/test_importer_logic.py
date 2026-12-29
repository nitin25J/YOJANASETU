"""Unit tests for importer transformation, idempotency, and rollback behavior."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from scripts.import_v4_1 import (
    DEFAULT_DATA_DIR,
    DEFAULT_ZIP_PATH,
    empty_to_none,
    load_and_validate_dataset,
    make_date_evidence_fingerprint,
    run_import,
)


def test_empty_to_none_preserves_meaningful_values() -> None:
    assert empty_to_none("") is None
    assert empty_to_none("   ") is None
    assert empty_to_none(None) is None
    assert empty_to_none("MH") == "MH"
    assert empty_to_none(" 2026-04-22 ") == "2026-04-22"


def test_date_evidence_fingerprint_is_deterministic() -> None:
    rec = {
        "scheme_id": "CEN-0003",
        "rule_id": None,
        "date_type": "SCHEME_LAUNCH_PERIOD",
        "date_value": "2007-08",
        "source_url": "https://example.gov.in/report.pdf",
    }
    assert make_date_evidence_fingerprint(rec) == make_date_evidence_fingerprint(dict(rec))
    changed = dict(rec, date_value="2008-09")
    assert make_date_evidence_fingerprint(rec) != make_date_evidence_fingerprint(changed)


def test_run_import_dry_run_rolls_back_and_is_idempotent_shape() -> None:
    dataset = load_and_validate_dataset(data_dir=DEFAULT_DATA_DIR, zip_path=DEFAULT_ZIP_PATH)

    mock_cur = MagicMock()
    # Return batch id, 83 scheme ids, then 4 count rows
    mock_cur.fetchone.side_effect = (
        [{"id": "batch-uuid"}]
        + [{"id": f"sid-{i}"} for i in range(83)]
        + [{"c": 83}, {"c": 34}, {"c": 62}, {"c": 330}]
    )
    mock_conn = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur

    counts = run_import(dataset, mock_conn, include_fixtures=True, dry_run=True)

    assert counts["schemes_processed"] == 83
    assert counts["scheme_evidence_processed"] == 34
    assert counts["scheme_date_evidence_processed"] == 62
    assert counts["rule_date_estimates_processed"] == 330
    assert counts["synthetic_personas_processed"] == 24
    assert counts["synthetic_rule_engine_tests_processed"] == 14
    mock_conn.rollback.assert_called_once()
    mock_conn.commit.assert_not_called()


def test_run_import_raises_on_db_error_without_committing() -> None:
    dataset = load_and_validate_dataset(data_dir=DEFAULT_DATA_DIR, zip_path=DEFAULT_ZIP_PATH)

    mock_cur = MagicMock()
    mock_cur.execute.side_effect = RuntimeError("simulated DB failure")
    mock_conn = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur

    with pytest.raises(RuntimeError, match="simulated DB failure"):
        run_import(dataset, mock_conn, include_fixtures=False, dry_run=False)
    mock_conn.commit.assert_not_called()


def test_importer_rejects_corrupted_fixture_isolation() -> None:
    dataset = load_and_validate_dataset(data_dir=DEFAULT_DATA_DIR, zip_path=DEFAULT_ZIP_PATH)
    # Every SQL insert referencing synthetic data must target test_fixtures.*
    executed_sql: list[str] = []

    class RecordingCursor:
        def __init__(self) -> None:
            self._queue: list[dict[str, Any]] = (
                [{"id": "batch-uuid"}]
                + [{"id": f"sid-{i}"} for i in range(83)]
                + [{"c": 83}, {"c": 34}, {"c": 62}, {"c": 330}]
            )

        def __enter__(self) -> "RecordingCursor":
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def execute(self, sql: str, params: Any = None) -> None:
            executed_sql.append(sql)

        def fetchone(self) -> dict[str, Any]:
            return self._queue.pop(0)

    class RecordingConn:
        def cursor(self) -> RecordingCursor:
            return RecordingCursor()

        def rollback(self) -> None:
            return None

        def commit(self) -> None:
            return None

    run_import(dataset, RecordingConn(), include_fixtures=True, dry_run=True)
    fixture_inserts = [s for s in executed_sql if "synthetic_" in s]
    assert len(fixture_inserts) == 24 + 14
    assert all("INSERT INTO test_fixtures.synthetic_" in s for s in fixture_inserts)
    assert all("INSERT INTO public.synthetic_" not in s for s in fixture_inserts)
