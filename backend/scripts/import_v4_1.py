"""YOJANASETU V4.1 idempotent dataset importer (7-stage MVP architecture).

Usage (run ONLY after approved migrations are applied to Supabase):
    python scripts/import_v4_1.py --verify-only
    python scripts/import_v4_1.py --dry-run [--include-fixtures]
    python scripts/import_v4_1.py [--include-fixtures]

Guarantees:
- Never modifies original ZIP or extracted files under data/.
- Verifies original archive SHA-256 before loading.
- Preserves SQL NULL for empty CSV cells and JSON null (never fabricates data).
- Preserves all 28 CSV columns and 7 JSONB columns verbatim.
- Wraps database writes in a single transaction with automatic rollback on failure.
- Reports every validation failure / rejection explicitly.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

# Ensure backend/ is importable when invoked directly as a script
BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

DEFAULT_ZIP_PATH = REPO_ROOT / "YOJANASETU_BACKEND_DATASET_REMEDIATED_V4_1 (1).zip"
DEFAULT_DATA_DIR = REPO_ROOT / "data" / "YOJANASETU_BACKEND_REMEDIATED_V4_1"
EXPECTED_ZIP_SHA256 = "6E6A9839647081AA2FCA6A182A6BA583E181E1CA4255FFE3953A79748C2E03FA"
DATASET_VERSION = "V4.1"

CSV_FILES = (
    "central_schemes.csv",
    "maharashtra_schemes.csv",
    "madhya_pradesh_schemes.csv",
)

EXPECTED_COLUMNS = (
    "scheme_id",
    "scheme_name",
    "government_level",
    "owner_state_code",
    "applicable_states_json",
    "scheme_category",
    "implementing_ministry_department",
    "description",
    "beneficiary_groups_json",
    "scheme_status",
    "rule_version",
    "effective_from",
    "effective_to",
    "eligibility_rules_json",
    "benefits_json",
    "required_documents_json",
    "document_dependencies_json",
    "application_steps_json",
    "official_information_url",
    "official_guidelines_url",
    "official_application_url",
    "last_verified_at",
    "data_completeness_status",
    "verification_status",
    "verification_source",
    "verification_source_url",
    "verification_checked_at",
    "verification_notes",
)

JSON_COLUMNS = (
    "applicable_states_json",
    "beneficiary_groups_json",
    "eligibility_rules_json",
    "benefits_json",
    "required_documents_json",
    "document_dependencies_json",
    "application_steps_json",
)

EXPECTED_FILE_SIZES = {
    "README.md": 3839,
    "REMEDIATION_REPORT.md": 7087,
    "central_schemes.csv": 572328,
    "data_dictionary.md": 10125,
    "madhya_pradesh_schemes.csv": 144916,
    "maharashtra_schemes.csv": 351163,
    "rule_date_estimates.json": 224998,
    "scheme_date_evidence.json": 77384,
    "scheme_evidence.json": 64698,
    "synthetic_personas.json": 31385,
    "synthetic_rule_engine_tests.json": 7857,
    "v3_validation.json": 1003,
    "v4_validation.json": 1035,
}

# Explicitly documented upstream malformed estimated dates (Option A — Zero Fabrication).
# Any malformed date NOT listed here MUST fail Stage 0 validation.
KNOWN_MALFORMED_ESTIMATED_DATES: dict[tuple[str, str], str] = {
    (
        "CEN-0042-R01",
        "2015-16-01",
    ): (
        "Malformed upstream estimated_effective_from '2015-16-01' (month 16 is not a valid calendar date). "
        "Preserved verbatim in estimated_effective_from_raw with estimated_effective_from=NULL; "
        "source scheme_date_evidence.json identifies '2015-16' as a FINANCIAL_YEAR period."
    ),
}


@dataclass
class ValidationReport:
    """Structured pre-flight validation summary with explicit error tracking."""

    errors: list[str] = field(default_factory=list)
    quarantined_dates: list[dict[str, str]] = field(default_factory=list)
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


def validate_iso_date(
    value: Any,
    *,
    entity_label: str,
    field_name: str,
    report: ValidationReport,
) -> bool:
    """Strictly validate an ISO YYYY-MM-DD calendar date; record error if invalid."""
    if value is None:
        return True
    text = str(value).strip()
    try:
        parsed = date.fromisoformat(text)
    except ValueError:
        report.errors.append(
            f"[{entity_label}] Invalid calendar date in '{field_name}': {value!r}"
        )
        return False
    if parsed.isoformat() != text:
        report.errors.append(
            f"[{entity_label}] Non-canonical ISO date format in '{field_name}': {value!r}"
        )
        return False
    return True


@dataclass
class LoadedDataset:
    """Validated in-memory representation of V4.1 ready for transactional load."""

    schemes: list[dict[str, Any]]
    scheme_evidence: list[dict[str, Any]]
    scheme_date_evidence: list[dict[str, Any]]
    rule_date_estimates: list[dict[str, Any]]
    synthetic_personas: list[dict[str, Any]]
    synthetic_rule_engine_tests: list[dict[str, Any]]
    archive_sha256: str
    report: ValidationReport


def sha256_file(path: Path) -> str:
    """Compute uppercase SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def empty_to_none(value: str | None) -> str | None:
    """Convert empty/whitespace-only CSV scalar strings to SQL NULL (None)."""
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped != "" else None


def parse_json_cell(raw: str | None, *, scheme_id: str, column: str, report: ValidationReport) -> Any:
    """Parse a CSV JSON cell preserving JSON null as None (never fabricating values)."""
    if raw is None or raw.strip() == "":
        report.errors.append(f"[{scheme_id}] Empty string in JSON column '{column}' (expected valid JSON or null).")
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        report.errors.append(f"[{scheme_id}] Invalid JSON in '{column}': {exc}")
        return None


def make_date_evidence_fingerprint(record: dict[str, Any]) -> str:
    """Deterministic SHA-256 fingerprint for idempotent scheme_date_evidence upserts."""
    parts = [
        str(record.get("scheme_id") or ""),
        str(record.get("rule_id") or ""),
        str(record.get("date_type") or ""),
        str(record.get("date_value") or ""),
        str(record.get("source_url") or ""),
    ]
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest().upper()


def expand_rule_engine_tests(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten synthetic_rule_engine_tests.json into per-case rows for test_fixtures."""
    schemes_by_id = {s["test_scheme_id"]: s for s in payload.get("test_schemes", [])}
    rows: list[dict[str, Any]] = []
    for case in payload.get("cases", []):
        tsid = case["test_scheme_id"]
        scheme_def = schemes_by_id.get(tsid)
        if not scheme_def:
            raise ValueError(f"Test case {case.get('test_case_id')} references unknown test_scheme_id {tsid}")
        rows.append(
            {
                "test_case_id": case["test_case_id"],
                "test_scheme_id": tsid,
                "is_synthetic": True,
                "verification_status": "TEST_ONLY",
                "rule_logic_description": scheme_def["rule_logic"],
                "rules_payload": scheme_def["rules"],
                "profile_payload": case["profile"],
                "expected_outcome": case["expected_outcome"],
                "purpose": case["purpose"],
            }
        )
    return rows


def load_and_validate_dataset(
    *,
    data_dir: Path = DEFAULT_DATA_DIR,
    zip_path: Path = DEFAULT_ZIP_PATH,
    verify_zip_hash: bool = True,
) -> LoadedDataset:
    """Stage 0: Verify archive hash, CSV/JSON syntax, IDs, and V4.1 safety invariants."""
    report = ValidationReport()
    archive_sha256 = ""

    if verify_zip_hash:
        if not zip_path.exists():
            report.errors.append(f"Original ZIP archive not found: {zip_path}")
        else:
            archive_sha256 = sha256_file(zip_path)
            if archive_sha256 != EXPECTED_ZIP_SHA256:
                report.errors.append(
                    f"ZIP SHA-256 mismatch: expected {EXPECTED_ZIP_SHA256}, got {archive_sha256}"
                )

    for filename, expected_size in EXPECTED_FILE_SIZES.items():
        fpath = data_dir / filename
        if not fpath.exists():
            report.errors.append(f"Missing extracted file: {filename}")
        elif fpath.stat().st_size != expected_size:
            report.errors.append(
                f"File size mismatch for {filename}: expected {expected_size}, got {fpath.stat().st_size}"
            )

    schemes: list[dict[str, Any]] = []
    seen_scheme_versions: set[tuple[str, str]] = set()
    seen_rule_ids: set[str] = set()
    seen_benefit_ids: set[str] = set()
    seen_doc_ids: set[str] = set()
    seen_step_ids: set[str] = set()
    csv_rules_by_id: dict[str, dict[str, Any]] = {}
    csv_verif_by_sid: dict[str, str] = {}

    nested_benefit_count = 0
    nested_doc_count = 0
    nested_step_count = 0

    for csv_name in CSV_FILES:
        csv_path = data_dir / csv_name
        if not csv_path.exists():
            continue
        with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            if tuple(reader.fieldnames or ()) != EXPECTED_COLUMNS:
                report.errors.append(f"CSV header mismatch in {csv_name}")
                continue
            for row_num, raw in enumerate(reader, start=2):
                sid = (raw.get("scheme_id") or "").strip()
                rv = (raw.get("rule_version") or "").strip()
                if not sid or not rv:
                    report.errors.append(f"{csv_name}:{row_num} missing scheme_id or rule_version")
                    continue
                if (sid, rv) in seen_scheme_versions:
                    report.errors.append(f"Duplicate (scheme_id, rule_version): ({sid}, {rv})")
                    continue
                seen_scheme_versions.add((sid, rv))
                csv_verif_by_sid[sid] = raw["verification_status"].strip()

                parsed_json_fields = {
                    col: parse_json_cell(raw.get(col), scheme_id=sid, column=col, report=report)
                    for col in JSON_COLUMNS
                }

                rules = parsed_json_fields["eligibility_rules_json"]
                if isinstance(rules, list):
                    for rule in rules:
                        rid = rule.get("rule_id")
                        if not rid:
                            report.errors.append(f"[{sid}] Rule missing rule_id")
                            continue
                        if rid in seen_rule_ids:
                            report.errors.append(f"Duplicate rule_id: {rid}")
                        seen_rule_ids.add(rid)
                        csv_rules_by_id[rid] = rule

                        # V4.1 safety invariants
                        if (
                            rule.get("source_reference_url_role") == "GENERIC_MYSCHEME_PORTAL_FALLBACK"
                            and rule.get("source_reference_url_is_rule_evidence") is True
                        ):
                            report.errors.append(f"[{rid}] Generic homepage marked as rule evidence!")
                        if rule.get("estimated_effective_from_usable_for_evaluation") is True:
                            report.errors.append(f"[{rid}] Estimated date marked usable for evaluation!")
                        if rule.get("estimated_effective_from_is_verified") is True:
                            report.errors.append(f"[{rid}] Estimated date marked verified!")
                        if rule.get("eligibility_evaluation_allowed") is True:
                            report.errors.append(f"[{rid}] Rule evaluation unexpectedly enabled in V4.1!")
                else:
                    report.errors.append(f"[{sid}] eligibility_rules_json must be a JSON array")

                benefits = parsed_json_fields["benefits_json"]
                if isinstance(benefits, list):
                    for ben in benefits:
                        bid = ben.get("item_id")
                        if not bid or bid in seen_benefit_ids:
                            report.errors.append(f"[{sid}] Invalid/duplicate benefit item_id: {bid}")
                        else:
                            seen_benefit_ids.add(bid)
                            nested_benefit_count += 1

                docs = parsed_json_fields["required_documents_json"]
                if isinstance(docs, list):
                    for doc in docs:
                        did = doc.get("item_id")
                        if not did or did in seen_doc_ids:
                            report.errors.append(f"[{sid}] Invalid/duplicate document item_id: {did}")
                        else:
                            seen_doc_ids.add(did)
                            nested_doc_count += 1

                steps = parsed_json_fields["application_steps_json"]
                if isinstance(steps, list):
                    orders: list[int] = []
                    for stp in steps:
                        stid = stp.get("step_id")
                        if not stid or stid in seen_step_ids:
                            report.errors.append(f"[{sid}] Invalid/duplicate step_id: {stid}")
                        else:
                            seen_step_ids.add(stid)
                            nested_step_count += 1
                        if stp.get("step_id") != stp.get("item_id"):
                            report.errors.append(f"[{sid}] step_id != item_id for {stid}")
                        if isinstance(stp.get("step_order"), int):
                            orders.append(stp["step_order"])
                    if orders != list(range(1, len(orders) + 1)):
                        report.errors.append(f"[{sid}] Non-contiguous step_order: {orders}")

                gov_level = raw["government_level"].strip()
                owner_state = empty_to_none(raw["owner_state_code"])
                if gov_level == "CENTRAL" and owner_state is not None:
                    report.errors.append(f"[{sid}] CENTRAL scheme must have null owner_state_code")
                if gov_level == "STATE" and owner_state is None:
                    report.errors.append(f"[{sid}] STATE scheme missing owner_state_code")

                for date_col in ("effective_from", "effective_to", "last_verified_at", "verification_checked_at"):
                    validate_iso_date(
                        empty_to_none(raw[date_col]),
                        entity_label=sid,
                        field_name=f"schemes.{date_col}",
                        report=report,
                    )

                schemes.append(
                    {
                        "scheme_id": sid,
                        "scheme_name": raw["scheme_name"].strip(),
                        "government_level": gov_level,
                        "owner_state_code": owner_state,
                        "applicable_states_json": parsed_json_fields["applicable_states_json"],
                        "scheme_category": raw["scheme_category"].strip(),
                        "implementing_ministry_department": raw["implementing_ministry_department"].strip(),
                        "description": raw["description"].strip(),
                        "beneficiary_groups_json": parsed_json_fields["beneficiary_groups_json"],
                        "scheme_status": raw["scheme_status"].strip(),
                        "rule_version": rv,
                        "effective_from": empty_to_none(raw["effective_from"]),
                        "effective_to": empty_to_none(raw["effective_to"]),
                        "eligibility_rules_json": parsed_json_fields["eligibility_rules_json"],
                        "benefits_json": parsed_json_fields["benefits_json"],
                        "required_documents_json": parsed_json_fields["required_documents_json"],
                        "document_dependencies_json": parsed_json_fields["document_dependencies_json"],
                        "application_steps_json": parsed_json_fields["application_steps_json"],
                        "official_information_url": empty_to_none(raw["official_information_url"]),
                        "official_guidelines_url": empty_to_none(raw["official_guidelines_url"]),
                        "official_application_url": empty_to_none(raw["official_application_url"]),
                        "last_verified_at": empty_to_none(raw["last_verified_at"]),
                        "data_completeness_status": raw["data_completeness_status"].strip(),
                        "verification_status": raw["verification_status"].strip(),
                        "verification_source": empty_to_none(raw["verification_source"]),
                        "verification_source_url": empty_to_none(raw["verification_source_url"]),
                        "verification_checked_at": empty_to_none(raw["verification_checked_at"]),
                        "verification_notes": raw["verification_notes"].strip(),
                        "source_csv_file": csv_name,
                        "is_current_version": True,
                        "overall_eligibility_decision_allowed": False,
                    }
                )

    def _read_json(name: str) -> Any:
        p = data_dir / name
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            report.errors.append(f"Invalid JSON in {name}: {exc}")
            return None

    # scheme_evidence.json
    se_raw = _read_json("scheme_evidence.json")
    scheme_evidence: list[dict[str, Any]] = []
    if isinstance(se_raw, list):
        for item in se_raw:
            sid = item.get("scheme_id")
            if sid not in csv_verif_by_sid:
                report.errors.append(f"scheme_evidence references unknown scheme_id: {sid}")
                continue
            if item.get("scheme_verification_status") != csv_verif_by_sid[sid]:
                report.errors.append(f"[{sid}] scheme_evidence status mismatch vs CSV")
            if item.get("overall_eligibility_decision_allowed") is True:
                report.errors.append(f"[{sid}] overall_eligibility_decision_allowed unexpectedly True in V4.1")
            validate_iso_date(
                item.get("checked_at"),
                entity_label=sid,
                field_name="scheme_evidence.checked_at",
                report=report,
            )
            scheme_evidence.append(item)

    # scheme_date_evidence.json (ignore stale embedded coverage_summary)
    sde_raw = _read_json("scheme_date_evidence.json")
    scheme_date_evidence: list[dict[str, Any]] = []
    if isinstance(sde_raw, dict):
        for item in sde_raw.get("records", []):
            sid = item.get("scheme_id")
            if sid not in csv_verif_by_sid:
                report.errors.append(f"scheme_date_evidence references unknown scheme_id: {sid}")
                continue
            if item.get("estimate_usable_for_eligibility") is True:
                report.errors.append(f"[{sid}] scheme_date_evidence estimate unexpectedly usable")
            for date_col in (
                "rule_version_effective_from",
                "rule_version_effective_to",
                "estimated_rule_start_date",
                "accessed_at",
            ):
                validate_iso_date(
                    item.get(date_col),
                    entity_label=sid,
                    field_name=f"scheme_date_evidence.{date_col}",
                    report=report,
                )
            rec = dict(item)
            rec["record_fingerprint"] = make_date_evidence_fingerprint(rec)
            scheme_date_evidence.append(rec)

    # rule_date_estimates.json
    rde_raw = _read_json("rule_date_estimates.json")
    rule_date_estimates: list[dict[str, Any]] = []
    if isinstance(rde_raw, dict):
        seen_rde_ids: set[str] = set()
        for item in rde_raw.get("rules", []):
            rid = item.get("rule_id")
            if rid not in csv_rules_by_id:
                report.errors.append(f"rule_date_estimates references unknown rule_id: {rid}")
                continue
            if rid in seen_rde_ids:
                report.errors.append(f"Duplicate rule_id in rule_date_estimates: {rid}")
            seen_rde_ids.add(rid)
            csv_rule = csv_rules_by_id[rid]
            for fld in ("effective_from", "estimated_effective_from", "effective_from_period"):
                if item.get(fld) != csv_rule.get(fld):
                    report.errors.append(
                        f"[{rid}] rule_date_estimates.{fld}={item.get(fld)!r} != CSV {csv_rule.get(fld)!r}"
                    )
            if item.get("usable_for_evaluation") is True:
                report.errors.append(f"[{rid}] rule_date_estimates usable_for_evaluation unexpectedly True")
            if item.get("date_class") != "EXACT_RULE_VERSION_DATE" and item.get("is_verified") is True:
                report.errors.append(f"[{rid}] Non-exact rule date marked is_verified=True")
            if item.get("confidence") is not None and item.get("confidence") not in (
                "NONE",
                "VERY_LOW",
                "LOW",
                "MEDIUM",
                "HIGH",
            ):
                report.errors.append(
                    f"[{rid}] Invalid confidence value in rule_date_estimates: {item.get('confidence')!r}"
                )

            # Strict calendar-date check with explicit quarantine rule (Option A — Zero Fabrication)
            validate_iso_date(
                item.get("effective_from"),
                entity_label=rid,
                field_name="rule_date_estimates.effective_from",
                report=report,
            )

            rec = dict(item)
            rec["estimated_effective_from_raw"] = None
            rec["date_parse_warning"] = None
            raw_est = rec.get("estimated_effective_from")
            if raw_est is not None:
                raw_est_str = str(raw_est).strip()
                is_valid_iso = False
                try:
                    is_valid_iso = date.fromisoformat(raw_est_str).isoformat() == raw_est_str
                except ValueError:
                    is_valid_iso = False

                if not is_valid_iso:
                    quarantine_key = (rid, raw_est_str)
                    if quarantine_key in KNOWN_MALFORMED_ESTIMATED_DATES:
                        warning_msg = KNOWN_MALFORMED_ESTIMATED_DATES[quarantine_key]
                        rec["estimated_effective_from_raw"] = raw_est_str
                        rec["estimated_effective_from"] = None
                        rec["date_parse_warning"] = warning_msg
                        report.quarantined_dates.append(
                            {
                                "scheme_id": rec.get("scheme_id", ""),
                                "rule_id": rid,
                                "field": "estimated_effective_from",
                                "raw_value": raw_est_str,
                                "warning": warning_msg,
                            }
                        )
                    else:
                        report.errors.append(
                            f"[{rid}] Undocumented malformed calendar date in "
                            f"'rule_date_estimates.estimated_effective_from': {raw_est!r}"
                        )

            rule_date_estimates.append(rec)
        if set(csv_rules_by_id.keys()) != seen_rde_ids:
            report.errors.append("rule_date_estimates does not match CSV rule_ids 1:1")

    # synthetic_personas.json
    sp_raw = _read_json("synthetic_personas.json")
    synthetic_personas: list[dict[str, Any]] = []
    if isinstance(sp_raw, list):
        seen_pids: set[str] = set()
        for item in sp_raw:
            pid = item.get("profile_id")
            if not pid or pid in seen_pids:
                report.errors.append(f"Invalid/duplicate synthetic persona profile_id: {pid}")
                continue
            if item.get("is_synthetic") is not True:
                report.errors.append(f"[{pid}] Persona must have is_synthetic=True")
                continue
            seen_pids.add(pid)
            synthetic_personas.append(item)

    # synthetic_rule_engine_tests.json
    srt_raw = _read_json("synthetic_rule_engine_tests.json")
    synthetic_rule_engine_tests: list[dict[str, Any]] = []
    if isinstance(srt_raw, dict):
        try:
            synthetic_rule_engine_tests = expand_rule_engine_tests(srt_raw)
        except ValueError as exc:
            report.errors.append(str(exc))

    report.counts = {
        "schemes": len(schemes),
        "nested_rules": len(seen_rule_ids),
        "nested_benefits": nested_benefit_count,
        "nested_documents": nested_doc_count,
        "nested_steps": nested_step_count,
        "scheme_evidence": len(scheme_evidence),
        "scheme_date_evidence": len(scheme_date_evidence),
        "rule_date_estimates": len(rule_date_estimates),
        "synthetic_personas": len(synthetic_personas),
        "synthetic_rule_engine_tests": len(synthetic_rule_engine_tests),
    }

    return LoadedDataset(
        schemes=schemes,
        scheme_evidence=scheme_evidence,
        scheme_date_evidence=scheme_date_evidence,
        rule_date_estimates=rule_date_estimates,
        synthetic_personas=synthetic_personas,
        synthetic_rule_engine_tests=synthetic_rule_engine_tests,
        archive_sha256=archive_sha256 or EXPECTED_ZIP_SHA256,
        report=report,
    )


def _split_persona(persona: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Split synthetic persona JSON into profile_payload and expectations_payload."""
    expectation_keys = {
        "expected_eligibility_outcome",
        "expected_note",
        "expected_missing_fields",
        "expected_follow_up_questions",
        "expected_document_checklist",
        "eligibility_test_scope",
        "expected_scheme_follow_up_questions",
        "follow_up_status",
        "expected_document_checklist_status",
        "document_test_scope",
        "expected_profile_validation_questions",
        "expected_profile_validation_outcome",
        "no_reprompt_fields",
        "candidate_scheme_fields_not_asked",
    }
    meta_keys = {"profile_id", "is_synthetic", "scenario_type", "target_scheme_id"}
    profile = {k: v for k, v in persona.items() if k not in expectation_keys and k not in meta_keys}
    expectations = {k: v for k, v in persona.items() if k in expectation_keys}
    return profile, expectations


def run_import(
    dataset: LoadedDataset,
    conn: Any,
    *,
    include_fixtures: bool = False,
    dry_run: bool = False,
) -> dict[str, int]:
    """Execute Stages 1–7 idempotently inside a caller-managed DB connection.

    When dry_run=True, executes all SQL writes and then rolls back explicitly.
    """
    from psycopg.types.json import Jsonb

    def j(val: Any) -> Any:
        return None if val is None else Jsonb(val)

    counts: dict[str, int] = {}
    with conn.cursor() as cur:
        # Stage 1: register batch
        cur.execute(
            """
            INSERT INTO public.import_batches
                (dataset_version, source_archive_name, source_archive_sha256, status)
            VALUES (%s, %s, %s, 'STARTED')
            RETURNING id;
            """,
            (DATASET_VERSION, DEFAULT_ZIP_PATH.name, dataset.archive_sha256),
        )
        batch_id = cur.fetchone()["id"]

        # Stage 2: public.schemes (83 rows)
        scheme_record_ids: dict[str, Any] = {}
        for s in dataset.schemes:
            cur.execute(
                """
                INSERT INTO public.schemes (
                    import_batch_id, scheme_id, scheme_name, government_level, owner_state_code,
                    applicable_states_json, scheme_category, implementing_ministry_department,
                    description, beneficiary_groups_json, scheme_status, rule_version,
                    effective_from, effective_to, eligibility_rules_json, benefits_json,
                    required_documents_json, document_dependencies_json, application_steps_json,
                    official_information_url, official_guidelines_url, official_application_url,
                    last_verified_at, data_completeness_status, verification_status,
                    verification_source, verification_source_url, verification_checked_at,
                    verification_notes, source_csv_file, is_current_version,
                    overall_eligibility_decision_allowed
                )
                VALUES (
                    %(import_batch_id)s, %(scheme_id)s, %(scheme_name)s, %(government_level)s, %(owner_state_code)s,
                    %(applicable_states_json)s, %(scheme_category)s, %(implementing_ministry_department)s,
                    %(description)s, %(beneficiary_groups_json)s, %(scheme_status)s, %(rule_version)s,
                    %(effective_from)s, %(effective_to)s, %(eligibility_rules_json)s, %(benefits_json)s,
                    %(required_documents_json)s, %(document_dependencies_json)s, %(application_steps_json)s,
                    %(official_information_url)s, %(official_guidelines_url)s, %(official_application_url)s,
                    %(last_verified_at)s, %(data_completeness_status)s, %(verification_status)s,
                    %(verification_source)s, %(verification_source_url)s, %(verification_checked_at)s,
                    %(verification_notes)s, %(source_csv_file)s, %(is_current_version)s,
                    %(overall_eligibility_decision_allowed)s
                )
                ON CONFLICT (scheme_id, rule_version) DO NOTHING
                RETURNING id;
                """,
                {
                    **s,
                    "import_batch_id": batch_id,
                    "applicable_states_json": j(s["applicable_states_json"]),
                    "beneficiary_groups_json": j(s["beneficiary_groups_json"]),
                    "eligibility_rules_json": j(s["eligibility_rules_json"]),
                    "benefits_json": j(s["benefits_json"]),
                    "required_documents_json": j(s["required_documents_json"]),
                    "document_dependencies_json": j(s["document_dependencies_json"]),
                    "application_steps_json": j(s["application_steps_json"]),
                },
            )
            inserted = cur.fetchone()
            if inserted:
                scheme_record_ids[s["scheme_id"]] = inserted["id"]
            else:
                cur.execute(
                    "SELECT id FROM public.schemes WHERE scheme_id = %s AND rule_version = %s;",
                    (s["scheme_id"], s["rule_version"]),
                )
                scheme_record_ids[s["scheme_id"]] = cur.fetchone()["id"]
        counts["schemes_processed"] = len(dataset.schemes)

        # Stage 3: public.scheme_evidence (34 rows)
        for ev in dataset.scheme_evidence:
            cur.execute(
                """
                INSERT INTO public.scheme_evidence (
                    scheme_record_id, scheme_verification_status, checked_at,
                    sources, verified_components, unresolved_components, date_evidence,
                    review_notes, overall_eligibility_decision_allowed,
                    overall_eligibility_block_reason, rule_component_evaluation_allowed,
                    rule_component_evaluation_note
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (scheme_record_id) DO NOTHING;
                """,
                (
                    scheme_record_ids[ev["scheme_id"]],
                    ev["scheme_verification_status"],
                    ev.get("checked_at"),
                    j(ev.get("sources") or []),
                    j(ev.get("verified_components") or []),
                    j(ev.get("unresolved_components") or []),
                    j(ev.get("date_evidence")),
                    ev.get("review_notes"),
                    bool(ev.get("overall_eligibility_decision_allowed", False)),
                    ev.get("overall_eligibility_block_reason"),
                    bool(ev.get("rule_component_evaluation_allowed", False)),
                    ev.get("rule_component_evaluation_note"),
                ),
            )
        counts["scheme_evidence_processed"] = len(dataset.scheme_evidence)

        # Stage 4: public.scheme_date_evidence (62 rows)
        for de in dataset.scheme_date_evidence:
            cur.execute(
                """
                INSERT INTO public.scheme_date_evidence (
                    scheme_record_id, rule_id, date_type, date_value, date_precision,
                    rule_version_effective_from, rule_version_effective_to,
                    can_populate_csv_effective_from, estimated_rule_start_date,
                    estimate_precision, estimate_confidence, estimate_usable_for_eligibility,
                    source_url, source_title, source_section, source_statement,
                    date_note, accessed_at, record_fingerprint
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (record_fingerprint) DO NOTHING;
                """,
                (
                    scheme_record_ids[de["scheme_id"]],
                    de.get("rule_id"),
                    de["date_type"],
                    str(de["date_value"]),
                    de["date_precision"],
                    de.get("rule_version_effective_from"),
                    de.get("rule_version_effective_to"),
                    bool(de.get("can_populate_csv_effective_from", False)),
                    de.get("estimated_rule_start_date"),
                    de.get("estimate_precision"),
                    de.get("estimate_confidence"),
                    bool(de.get("estimate_usable_for_eligibility", False)),
                    de.get("source_url"),
                    de.get("source_title"),
                    de.get("source_section"),
                    de.get("source_statement"),
                    de.get("date_note"),
                    de.get("accessed_at"),
                    de["record_fingerprint"],
                ),
            )
        counts["scheme_date_evidence_processed"] = len(dataset.scheme_date_evidence)

        # Stage 5: public.rule_date_estimates (330 rows)
        for re_row in dataset.rule_date_estimates:
            cur.execute(
                """
                INSERT INTO public.rule_date_estimates (
                    scheme_record_id, rule_id, date_class, effective_from,
                    estimated_effective_from, estimated_effective_from_raw,
                    date_parse_warning, effective_from_period, precision,
                    basis, confidence, source_url, is_verified,
                    usable_for_evaluation, notes
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (scheme_record_id, rule_id) DO NOTHING;
                """,
                (
                    scheme_record_ids[re_row["scheme_id"]],
                    re_row["rule_id"],
                    re_row["date_class"],
                    re_row.get("effective_from"),
                    re_row.get("estimated_effective_from"),
                    re_row.get("estimated_effective_from_raw"),
                    re_row.get("date_parse_warning"),
                    re_row.get("effective_from_period"),
                    re_row.get("precision"),
                    re_row.get("basis"),
                    re_row.get("confidence"),
                    re_row.get("source_url"),
                    bool(re_row.get("is_verified", False)),
                    bool(re_row.get("usable_for_evaluation", False)),
                    re_row.get("notes"),
                ),
            )
        counts["rule_date_estimates_processed"] = len(dataset.rule_date_estimates)

        # Stage 6: isolated test_fixtures.*
        if include_fixtures:
            for p in dataset.synthetic_personas:
                profile, expectations = _split_persona(p)
                cur.execute(
                    """
                    INSERT INTO test_fixtures.synthetic_personas (
                        profile_id, is_synthetic, scenario_type, target_scheme_id,
                        expected_eligibility_outcome, expected_profile_validation_outcome,
                        profile_payload, expectations_payload
                    )
                    VALUES (%s, true, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (profile_id) DO NOTHING;
                    """,
                    (
                        p["profile_id"],
                        p["scenario_type"],
                        p.get("target_scheme_id"),
                        p["expected_eligibility_outcome"],
                        p["expected_profile_validation_outcome"],
                        j(profile),
                        j(expectations),
                    ),
                )
            for tc in dataset.synthetic_rule_engine_tests:
                cur.execute(
                    """
                    INSERT INTO test_fixtures.synthetic_rule_engine_tests (
                        test_case_id, test_scheme_id, is_synthetic, verification_status,
                        rule_logic_description, rules_payload, profile_payload,
                        expected_outcome, purpose
                    )
                    VALUES (%s, %s, true, 'TEST_ONLY', %s, %s, %s, %s, %s)
                    ON CONFLICT (test_case_id) DO NOTHING;
                    """,
                    (
                        tc["test_case_id"],
                        tc["test_scheme_id"],
                        tc["rule_logic_description"],
                        j(tc["rules_payload"]),
                        j(tc["profile_payload"]),
                        tc["expected_outcome"],
                        tc["purpose"],
                    ),
                )
            counts["synthetic_personas_processed"] = len(dataset.synthetic_personas)
            counts["synthetic_rule_engine_tests_processed"] = len(dataset.synthetic_rule_engine_tests)

        # Stage 7: verify live DB counts and mark batch COMPLETED
        cur.execute("SELECT COUNT(*) AS c FROM public.schemes;")
        counts["db_schemes_total"] = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM public.scheme_evidence;")
        counts["db_scheme_evidence_total"] = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM public.scheme_date_evidence;")
        counts["db_scheme_date_evidence_total"] = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM public.rule_date_estimates;")
        counts["db_rule_date_estimates_total"] = cur.fetchone()["c"]

        cur.execute(
            """
            UPDATE public.import_batches
            SET status = 'COMPLETED', record_counts = %s
            WHERE id = %s;
            """,
            (j(counts), batch_id),
        )

    if dry_run:
        conn.rollback()
    else:
        conn.commit()
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="YOJANASETU V4.1 idempotent dataset importer")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--zip-path", type=Path, default=DEFAULT_ZIP_PATH)
    parser.add_argument("--verify-only", action="store_true", help="Run Stage 0 validation only (no DB writes).")
    parser.add_argument("--dry-run", action="store_true", help="Run import inside a transaction then roll back.")
    parser.add_argument("--include-fixtures", action="store_true", help="Also load test_fixtures.* tables.")
    args = parser.parse_args()

    dataset = load_and_validate_dataset(data_dir=args.data_dir, zip_path=args.zip_path)
    print("Stage 0 validation counts:", json.dumps(dataset.report.counts, indent=2))
    if not dataset.report.ok:
        print(f"VALIDATION FAILED ({len(dataset.report.errors)} errors):", file=sys.stderr)
        for err in dataset.report.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    if dataset.report.quarantined_dates:
        print("Stage 0 quarantined malformed dates (Option A — Zero Fabrication):")
        print(json.dumps(dataset.report.quarantined_dates, indent=2))
    print("Stage 0 validation PASSED (0 errors).")
    if args.verify_only:
        return 0

    from app.core.config import get_settings
    from app.core.database import get_connection

    settings = get_settings()
    if args.include_fixtures and settings.app_env.lower() == "production" and not settings.allow_test_fixtures_import:
        print("Refusing to import test fixtures in production without ALLOW_TEST_FIXTURES_IMPORT=true.", file=sys.stderr)
        return 2

    try:
        with get_connection(settings=settings, autocommit=False, connect_timeout=10) as conn:
            counts = run_import(
                dataset,
                conn,
                include_fixtures=args.include_fixtures,
                dry_run=args.dry_run,
            )
    except Exception as exc:
        sqlstate = getattr(exc, "sqlstate", None)
        print(
            f"Import FAILED and rolled back: {type(exc).__name__}"
            + (f" (sqlstate={sqlstate})" if sqlstate else ""),
            file=sys.stderr,
        )
        return 1
    mode = "DRY-RUN (rolled back)" if args.dry_run else "COMMITTED"
    print(f"Import {mode}:", json.dumps(counts, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
