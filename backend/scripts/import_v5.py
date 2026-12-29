"""Idempotent, header-driven importer for YOJANASETU V5 Excel workbooks.

Reads the three workbooks under `data/source_v5/`:
  - scheme_master_benefits.xlsx   -> public.scheme_master_v5
  - scheme_eligibility.xlsx       -> public.scheme_eligibility_v5
  - scheme_documents.xlsx         -> public.scheme_documents_v5

Key guarantees:
- Pure Python stdlib XLSX reader (no extra third-party package required).
- Reads strictly by header name (never assumes column positions).
- Ignores empty / unnamed spreadsheet columns and completely blank trailing rows.
- Never fabricates missing government information.
- Strips placeholder tokens (NULL, null, "", Not Required, N/A, Not Applicable, None)
  from normalized eligibility criteria JSON while preserving original fields in `raw_fields`.
- Detects repeated spreadsheet fill-down boilerplate across eligibility rows and marks
  `is_suspected_boilerplate = true` (never hides it, never treats it as verified).
- Splits numbered / bulleted document descriptions into clean individual checklist items
  preserving section headings, sub-items, and notes.
- Preserves unmatched Eligibility/Documents rows with `master_scheme_id = NULL`.
- Leaves all V4.1 tables completely untouched.
- Defaults to safe `--dry-run` unless `--apply` is explicitly passed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

DEFAULT_SOURCE_DIR = REPO_ROOT / "data" / "source_v5"
MASTER_FILENAME = "scheme_master_benefits.xlsx"
ELIGIBILITY_FILENAME = "scheme_eligibility.xlsx"
DOCUMENTS_FILENAME = "scheme_documents.xlsx"

_XLSX_NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}

PLACEHOLDER_VALUES: frozenset[str] = frozenset(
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
    }
)

ELIGIBILITY_CORE_LABELS: list[tuple[str, str]] = [
    ("domicile", "Domicile / Residency"),
    ("minimum_academic_marks", "Minimum Academic Marks"),
    ("merit_and_tie_breaking", "Merit & Tie-Breaking"),
    ("eligible_course", "Eligible Course / Qualification"),
    ("annual_family_income", "Annual Family Income"),
    ("age_limit", "Age Limit"),
    ("institution_requirement", "Institution Requirement"),
    ("gender_requirement", "Gender Requirement"),
    ("category_requirement", "Category / Beneficiary Requirement"),
]

# Explicit verified crosswalk from Documents YS-SCH-xxx -> canonical Master scheme_id.
# Rows NOT listed here have NO corresponding scheme in scheme_master_benefits.xlsx
# (preserved transparently with master_scheme_id = NULL, match_status = UNMATCHED_SOURCE_ONLY).
DOCS_ID_TO_MASTER: dict[str, str] = {
    "YS-SCH-001": "CEN-0001",
    "YS-SCH-002": "CEN-0002",
    "YS-SCH-003": "CEN-0003",
    "YS-SCH-004": "CEN-0004",
    "YS-SCH-005": "CEN-0005",
    "YS-SCH-006": "CEN-0006",
    "YS-SCH-007": "CEN-0007",
    "YS-SCH-008": "CEN-0008",
    "YS-SCH-009": "CEN-0009",
    "YS-SCH-010": "CEN-0010",
    "YS-SCH-011": "CEN-0011",
    "YS-SCH-012": "CEN-0012",
    "YS-SCH-013": "CEN-0013",
    "YS-SCH-014": "CEN-0014",
    "YS-SCH-015": "CEN-0015",
    "YS-SCH-016": "CEN-0016",
    "YS-SCH-017": "CEN-0017",
    "YS-SCH-018": "CEN-0018",
    "YS-SCH-019": "CEN-0020",
    "YS-SCH-020": "CEN-0021",
    "YS-SCH-021": "CEN-0022",
    "YS-SCH-022": "CEN-0023",
    "YS-SCH-023": "CEN-0024",
    "YS-SCH-024": "CEN-0025",
    "YS-SCH-025": "CEN-0026",
    "YS-SCH-026": "CEN-0027",
    "YS-SCH-027": "CEN-0028",
    "YS-SCH-028": "CEN-0029",
    "YS-SCH-029": "CEN-0030",
    "YS-SCH-030": "CEN-0032",
    "YS-SCH-031": "CEN-0033",
    "YS-SCH-032": "CEN-0034",
    "YS-SCH-033": "CEN-0035",
    "YS-SCH-034": "CEN-0036",
    "YS-SCH-035": "CEN-0031",
    "YS-SCH-036": "CEN-0037",
    "YS-SCH-037": "CEN-0038",
    "YS-SCH-038": "CEN-0039",
    "YS-SCH-039": "CEN-0040",
    "YS-SCH-040": "CEN-0041",
    # YS-SCH-041: Agricultural Marketing Infrastructure (NOT in Master)
    "YS-SCH-042": "CEN-0042",
    "YS-SCH-043": "CEN-0043",
    "YS-SCH-044": "CEN-0044",
    "YS-SCH-045": "CEN-0045",
    "YS-SCH-046": "CEN-0046",
    "YS-SCH-047": "CEN-0047",
    "YS-SCH-048": "CEN-0048",
    "YS-SCH-049": "CEN-0049",
    "YS-SCH-050": "CEN-0050",
    "YS-SCH-051": "CEN-0051",
    "YS-SCH-052": "CEN-0053",
    "YS-SCH-053": "CEN-0054",
    "YS-SCH-054": "CEN-0052",
    # YS-SCH-055..059: 5 MP schemes NOT in Master
    "YS-SCH-060": "MP-0002",
    "YS-SCH-061": "MP-0003",
    "YS-SCH-062": "MP-0008",
    "YS-SCH-063": "MP-0009",
    "YS-SCH-064": "MP-0010",
    "YS-SCH-065": "MH-0008",
    "YS-SCH-066": "MH-0001",
    "YS-SCH-067": "MH-0002",
    "YS-SCH-068": "MH-0003",
    "YS-SCH-069": "MH-0004",
    "YS-SCH-070": "MH-0005",
    "YS-SCH-071": "MH-0006",
    "YS-SCH-072": "MH-0007",
    "YS-SCH-073": "MH-0009",
    "YS-SCH-074": "MH-0010",
    "YS-SCH-075": "MH-0011",
    "YS-SCH-076": "MH-0012",
    "YS-SCH-077": "MH-0013",
    # YS-SCH-078: Maintenance Allowance VJNT/SBC Hostel (NOT in Master)
    "YS-SCH-079": "MH-0014",
    "YS-SCH-080": "MH-0015",
    "YS-SCH-081": "MH-0016",
    "YS-SCH-082": "MH-0019",
    "YS-SCH-083": "CEN-0019",
}

# Known duplicate-variant ID in Eligibility (points to canonical CEN-0009, flagged DUPLICATE_VARIANT)
ELIGIBILITY_DUPLICATE_VARIANTS: dict[str, str] = {
    "CEN-0098": "CEN-0009",
}

# If a core eligibility field repeats identically in >= this many rows across the 83-row sheet,
# flag it as suspected spreadsheet fill-down boilerplate (never silently drop or mark verified!).
BOILERPLATE_REPEAT_THRESHOLD = 10


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def _col_letters_to_idx(ref: str) -> int:
    m = re.match(r"([A-Z]+)", ref)
    if not m:
        return 0
    idx = 0
    for ch in m.group(1):
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def read_xlsx_records(path: Path) -> tuple[str, list[str], list[tuple[int, dict[str, str | None]]]]:
    """Read the first worksheet of an XLSX file as (sheet_name, headers, [(excel_row, dict)]).

    Reads strictly by header name, ignoring completely empty/unnamed columns
    and completely blank trailing rows.
    """
    with zipfile.ZipFile(path, "r") as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sst = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sst.findall("m:si", _XLSX_NS):
                shared.append("".join(t.text or "" for t in si.findall(".//m:t", _XLSX_NS)))

        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rid_to_target = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels}

        sheet = wb.findall(".//m:sheets/m:sheet", _XLSX_NS)[0]
        sheet_name = sheet.attrib["name"]
        rid = sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
        target = rid_to_target[rid].lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target

        root = ET.fromstring(zf.read(target))
        rows_map: dict[int, dict[int, str | None]] = {}
        for row_el in root.findall(".//m:sheetData/m:row", _XLSX_NS):
            rnum = int(row_el.attrib["r"])
            rmap: dict[int, str | None] = {}
            for c_el in row_el.findall("m:c", _XLSX_NS):
                cidx = _col_letters_to_idx(c_el.attrib.get("r", ""))
                ctype = c_el.attrib.get("t")
                v_el = c_el.find("m:v", _XLSX_NS)
                is_el = c_el.find("m:is", _XLSX_NS)
                val: str | None = None
                if ctype == "s" and v_el is not None and v_el.text is not None:
                    val = shared[int(v_el.text)]
                elif ctype == "b" and v_el is not None and v_el.text is not None:
                    val = "TRUE" if v_el.text == "1" else "FALSE"
                elif ctype == "inlineStr" and is_el is not None:
                    val = "".join(t.text or "" for t in is_el.findall(".//m:t", _XLSX_NS))
                elif v_el is not None:
                    val = v_el.text
                rmap[cidx] = val
            rows_map[rnum] = rmap

    if 1 not in rows_map:
        raise ValueError(f"Workbook {path.name} has no header row (row 1).")

    # Keep only non-empty named headers (ignore blank/unnamed columns)
    col_headers: dict[int, str] = {}
    for cidx, raw_hdr in sorted(rows_map[1].items()):
        if raw_hdr is not None and str(raw_hdr).strip() != "":
            col_headers[cidx] = str(raw_hdr).strip()

    headers = list(col_headers.values())
    records: list[tuple[int, dict[str, str | None]]] = []
    for rnum in sorted(rows_map.keys()):
        if rnum == 1:
            continue
        rmap = rows_map[rnum]
        rec = {hdr: rmap.get(cidx) for cidx, hdr in col_headers.items()}
        # Skip completely blank rows
        if all(v is None or str(v).strip() == "" for v in rec.values()):
            continue
        records.append((rnum, rec))

    return sheet_name, headers, records


def parse_excel_date(raw: str | None) -> date | None:
    """Convert ISO YYYY-MM-DD or Excel 1900-epoch serial number into a Python date."""
    if raw is None:
        return None
    text = str(raw).strip()
    if text.lower() in PLACEHOLDER_VALUES:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return date.fromisoformat(text)
    if re.fullmatch(r"\d+(?:\.\d+)?", text):
        days = int(float(text))
        # Excel 1900 leap-year bug epoch is 1899-12-30
        return date(1899, 12, 30) + timedelta(days=days)
    raise ValueError(f"Unrecognized date value: {raw!r}")


def _is_placeholder(raw: str | None) -> bool:
    if raw is None:
        return True
    cleaned = str(raw).strip().lower()
    return cleaned in PLACEHOLDER_VALUES


def _is_generic_myscheme_home(url: str | None) -> bool:
    if not url:
        return False
    try:
        parsed = urlparse(url.strip())
        return parsed.hostname in ("www.myscheme.gov.in", "myscheme.gov.in") and parsed.path in ("", "/")
    except ValueError:
        return False


def _parse_bool(raw: str | None, field: str, sid: str) -> bool:
    if raw is None:
        raise ValueError(f"{sid}: missing boolean field {field!r}")
    norm = str(raw).strip().upper()
    if norm in ("TRUE", "1", "YES"):
        return True
    if norm in ("FALSE", "0", "NO"):
        return False
    raise ValueError(f"{sid}: invalid boolean for {field!r}: {raw!r}")


def _parse_json(raw: str | None, expected_type: type, field: str, sid: str) -> Any:
    if raw is None or str(raw).strip() == "":
        raise ValueError(f"{sid}: empty JSON column {field!r}")
    parsed = json.loads(raw)
    if not isinstance(parsed, expected_type):
        raise ValueError(f"{sid}: column {field!r} expected {expected_type.__name__}, got {type(parsed).__name__}")
    return parsed


def _normalize_scheme_status(raw: str | None) -> str:
    if raw is None or str(raw).strip() == "":
        return "UNKNOWN"
    norm = str(raw).strip().upper().replace(" ", "_")
    allowed = {"ACTIVE", "INACTIVE", "DISCONTINUED", "TEMPORARILY_SUSPENDED", "UNKNOWN"}
    return norm if norm in allowed else "UNKNOWN"


def _humanize_additional_req(text: str, index: int) -> tuple[str, str]:
    """Split 'LABEL: detail' additional requirement into (human label, body)."""
    m = re.match(r"^([A-Z0-9][A-Z0-9 /&,()–-]{2,70}):\s*(.+)$", text, flags=re.S)
    if m:
        raw_label = m.group(1).strip()
        body = m.group(2).strip()
        # Title-case ALL-CAPS labels gently while keeping short acronyms uppercase
        words = []
        for w in raw_label.split():
            if len(w) <= 5 and w.isupper() and w.isalpha() and w not in ("AND", "FOR", "THE", "OF", "TO", "IN", "ON", "OR", "BY", "AS", "AT"):
                words.append(w)
            else:
                words.append(w.capitalize())
        return " ".join(words), body
    return f"Additional Requirement {index}", text


def _normalize_master_rows(path: Path) -> list[dict[str, Any]]:
    sheet_name, headers, raw_rows = read_xlsx_records(path)
    required = {
        "scheme_id",
        "scheme_name",
        "level",
        "applicable_states",
        "category",
        "description",
        "application_steps",
        "official_sources",
        "verified",
        "scheme_status",
        "last_verified_date",
        "benefits",
    }
    missing = sorted(required - set(headers))
    if missing:
        raise ValueError(f"Master workbook missing required columns: {missing}")

    file_sha = _sha256_file(path)
    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for rnum, rec in raw_rows:
        sid = str(rec.get("scheme_id") or "").strip()
        if not sid:
            raise ValueError(f"Master row {rnum} missing scheme_id")
        if sid in seen_ids:
            raise ValueError(f"Duplicate Master scheme_id: {sid}")
        seen_ids.add(sid)

        level = str(rec.get("level") or "").strip().upper()
        if level not in ("CENTRAL", "STATE"):
            raise ValueError(f"{sid}: invalid level {level!r}")

        raw_status = str(rec.get("scheme_status") or "").strip()
        out.append(
            {
                "scheme_id": sid,
                "scheme_name": str(rec.get("scheme_name") or "").strip(),
                "level": level,
                "applicable_states": _parse_json(rec.get("applicable_states"), list, "applicable_states", sid),
                "category": str(rec.get("category") or "").strip(),
                "description": str(rec.get("description") or "").strip(),
                "application_steps": _parse_json(rec.get("application_steps"), list, "application_steps", sid),
                "official_sources": _parse_json(rec.get("official_sources"), dict, "official_sources", sid),
                "verified": _parse_bool(rec.get("verified"), "verified", sid),
                "scheme_status": _normalize_scheme_status(raw_status),
                "scheme_status_raw": raw_status,
                "last_verified_date": parse_excel_date(rec.get("last_verified_date")),
                "benefits": _parse_json(rec.get("benefits"), list, "benefits", sid),
                "eligibility_evaluation_allowed": False,
                "source_file": path.name,
                "source_sheet": sheet_name,
                "source_sha256": file_sha,
            }
        )
    return out


def _normalize_eligibility_rows(
    path: Path, master_ids: set[str]
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    sheet_name, headers, raw_rows = read_xlsx_records(path)
    add_cols = sorted(
        (h for h in headers if re.fullmatch(r"additional_requirement_\d+", h)),
        key=lambda h: int(h.rsplit("_", 1)[1]),
    )
    required = {"scheme_id", "state", "yojana_name", "scheme_url"} | {k for k, _ in ELIGIBILITY_CORE_LABELS}
    missing = sorted(required - set(headers))
    if missing:
        raise ValueError(f"Eligibility workbook missing required columns: {missing}")

    # Detect suspected fill-down boilerplate across core fields
    boilerplate_values: dict[str, set[str]] = {}
    boilerplate_counts: dict[str, int] = {}
    for col, _ in ELIGIBILITY_CORE_LABELS:
        cnt = Counter(
            " ".join(str(rec.get(col) or "").split())
            for _, rec in raw_rows
            if not _is_placeholder(rec.get(col))
        )
        flagged = {val for val, c in cnt.items() if c >= BOILERPLATE_REPEAT_THRESHOLD}
        if flagged:
            boilerplate_values[col] = flagged
            boilerplate_counts[col] = sum(c for val, c in cnt.items() if val in flagged)

    file_sha = _sha256_file(path)
    out: list[dict[str, Any]] = []

    for rnum, rec in raw_rows:
        source_sid = str(rec.get("scheme_id") or "").strip()
        if not source_sid:
            source_sid = f"ROW-{rnum}"

        if source_sid in master_ids:
            master_id: str | None = source_sid
            match_status = "MATCHED_EXACT"
            match_method = "exact_scheme_id"
        elif source_sid in ELIGIBILITY_DUPLICATE_VARIANTS and ELIGIBILITY_DUPLICATE_VARIANTS[source_sid] in master_ids:
            master_id = ELIGIBILITY_DUPLICATE_VARIANTS[source_sid]
            match_status = "DUPLICATE_VARIANT"
            match_method = "documented_duplicate_variant"
        else:
            master_id = None
            match_status = "UNMATCHED_SOURCE_ONLY"
            match_method = "no_matching_master_scheme_id"

        criteria: list[dict[str, Any]] = []
        suspected_bp_count = 0

        for col, label in ELIGIBILITY_CORE_LABELS:
            raw_val = rec.get(col)
            if _is_placeholder(raw_val):
                continue
            text = str(raw_val).strip()
            norm_text = " ".join(text.split())
            # Also exclude prose-only "Not applicable; ..." from checkbox generation? Keep as informational!
            is_bp = norm_text in boilerplate_values.get(col, set())
            if is_bp:
                suspected_bp_count += 1
            criteria.append(
                {
                    "field_key": col,
                    "label": label,
                    "text": text,
                    "is_additional": False,
                    "is_suspected_boilerplate": is_bp,
                    "verification_status": "NEEDS_REVIEW",
                }
            )

        for idx_num, col in enumerate(add_cols, start=1):
            raw_val = rec.get(col)
            if _is_placeholder(raw_val):
                continue
            text = str(raw_val).strip()
            label, body = _humanize_additional_req(text, idx_num)
            criteria.append(
                {
                    "field_key": col,
                    "label": label,
                    "text": body,
                    "is_additional": True,
                    "is_suspected_boilerplate": False,
                    "verification_status": "NEEDS_REVIEW",
                }
            )

        scheme_url = str(rec.get("scheme_url") or "").strip() or None
        is_generic = _is_generic_myscheme_home(scheme_url)

        # Preserve every original header column verbatim (including placeholders)
        raw_fields = {h: rec.get(h) for h in headers}

        out.append(
            {
                "source_row_number": rnum,
                "source_scheme_id": source_sid,
                "master_scheme_id": master_id,
                "match_status": match_status,
                "match_method": match_method,
                "state": str(rec.get("state") or "").strip() or None,
                "yojana_name": str(rec.get("yojana_name") or "").strip(),
                "raw_fields": raw_fields,
                "criteria_json": criteria,
                "criteria_count": len(criteria),
                "suspected_boilerplate_count": suspected_bp_count,
                "scheme_url": scheme_url,
                "scheme_url_is_generic_fallback": is_generic,
                "verification_status": "NEEDS_REVIEW",
                "eligibility_evaluation_allowed": False,
                "source_file": path.name,
                "source_sheet": sheet_name,
                "source_sha256": file_sha,
            }
        )

    return out, boilerplate_counts


def split_document_checklist(description: str | None) -> list[dict[str, Any]]:
    """Split a numbered / bulleted document description into normalized checklist items.

    Preserves section headers (e.g., 'For Farmers:', 'A. ...'), sub-items (a., -),
    and trailing explanatory notes without fabricating missing items.
    """
    if description is None:
        return []
    raw_lines = [line.rstrip() for line in str(description).replace("\r\n", "\n").split("\n")]
    lines = [ln for ln in raw_lines if ln.strip() != ""]
    if not lines:
        return []

    items: list[dict[str, Any]] = []
    current_section: str | None = None
    in_notes_mode = False
    item_order = 0

    section_re = re.compile(r"^(?:[A-Z]\.\s+.+|For\s+[A-Za-z][A-Za-z0-9 /&()-]+:|Important Instructions:|Submission Instructions:|Note:?)$", re.I)
    numbered_re = re.compile(r"^(\d+)[.)]\s+(.+)$")
    sub_bullet_re = re.compile(r"^(?:[-•*]|[a-z][.)])\s+(.+)$")

    for raw_line in lines:
        stripped = raw_line.strip()

        # Section headers
        if re.match(r"^(Note|Important Instructions|Submission Instructions)\s*:", stripped, re.I):
            current_section = stripped.rstrip(":")
            in_notes_mode = True
            # Check if text follows "Note: ..." on the same line
            after = stripped.split(":", 1)[1].strip()
            if after:
                if items:
                    items[-1]["notes"] = (items[-1].get("notes") + " " + after).strip() if items[-1].get("notes") else after
                else:
                    item_order += 1
                    items.append({"item_order": item_order, "section": current_section, "name": after, "item_type": "note", "alternatives": []})
            continue

        if section_re.match(stripped) and not numbered_re.match(stripped):
            current_section = stripped.rstrip(":")
            in_notes_mode = False
            continue

        # Numbered primary item
        num_m = numbered_re.match(stripped)
        if num_m:
            item_order += 1
            text = num_m.group(2).strip()
            items.append(
                {
                    "item_order": item_order,
                    "section": current_section,
                    "name": text,
                    "item_type": "instruction" if in_notes_mode else "document",
                    "alternatives": [],
                }
            )
            continue

        # Sub-bullet / lettered alternative attached to previous document item
        sub_m = sub_bullet_re.match(stripped)
        if sub_m:
            sub_text = sub_m.group(1).strip()
            if in_notes_mode and items:
                items[-1]["notes"] = (items[-1].get("notes") + " | " + sub_text).strip(" |") if items[-1].get("notes") else sub_text
            elif items and items[-1]["item_type"] == "document":
                items[-1]["alternatives"].append(sub_text)
            else:
                item_order += 1
                items.append(
                    {
                        "item_order": item_order,
                        "section": current_section,
                        "name": sub_text,
                        "item_type": "document",
                        "alternatives": [],
                    }
                )
            continue

        # Trailing narrative / disclaimer line
        if items:
            existing_note = items[-1].get("notes") or ""
            items[-1]["notes"] = f"{existing_note} {stripped}".strip()
        else:
            item_order += 1
            items.append(
                {
                    "item_order": item_order,
                    "section": current_section,
                    "name": stripped,
                    "item_type": "narrative",
                    "alternatives": [],
                }
            )

    return items


def _normalize_document_rows(path: Path, master_ids: set[str]) -> list[dict[str, Any]]:
    sheet_name, headers, raw_rows = read_xlsx_records(path)
    required = {
        "scheme_id",
        "scheme_name",
        "state",
        "document_name",
        "description",
        "requirement_type",
        "applicable_condition",
        "issuing_authority",
        "verification_status",
        "source_section",
    }
    missing = sorted(required - set(headers))
    if missing:
        raise ValueError(f"Documents workbook missing required columns: {missing}")

    file_sha = _sha256_file(path)
    out: list[dict[str, Any]] = []
    seen_sids: set[str] = set()

    for rnum, rec in raw_rows:
        source_sid = str(rec.get("scheme_id") or "").strip()
        if not source_sid:
            raise ValueError(f"Documents row {rnum} missing scheme_id")
        if source_sid in seen_sids:
            raise ValueError(f"Duplicate Documents source scheme_id: {source_sid}")
        seen_sids.add(source_sid)

        if source_sid in master_ids:
            master_id: str | None = source_sid
            match_status = "MATCHED_EXACT"
            match_method = "exact_scheme_id"
        elif source_sid in DOCS_ID_TO_MASTER and DOCS_ID_TO_MASTER[source_sid] in master_ids:
            master_id = DOCS_ID_TO_MASTER[source_sid]
            match_status = "MATCHED_CROSSWALK"
            match_method = "verified_ys_sch_crosswalk"
        else:
            master_id = None
            match_status = "UNMATCHED_SOURCE_ONLY"
            match_method = "no_matching_master_scheme_id"

        desc = str(rec.get("description") or "").strip() or None
        checklist = split_document_checklist(desc)

        out.append(
            {
                "source_row_number": rnum,
                "source_scheme_id": source_sid,
                "master_scheme_id": master_id,
                "match_status": match_status,
                "match_method": match_method,
                "scheme_name": str(rec.get("scheme_name") or "").strip(),
                "state": str(rec.get("state") or "").strip() or None,
                "document_name": str(rec.get("document_name") or "").strip(),
                "description": desc,
                "checklist_items": checklist,
                "checklist_item_count": len(checklist),
                "requirement_type": str(rec.get("requirement_type") or "").strip().upper() or None,
                "applicable_condition": str(rec.get("applicable_condition") or "").strip() or None,
                "issuing_authority": str(rec.get("issuing_authority") or "").strip() or None,
                "verification_status": str(rec.get("verification_status") or "").strip() or None,
                "source_section": str(rec.get("source_section") or "").strip() or None,
                "source_file": path.name,
                "source_sheet": sheet_name,
                "source_sha256": file_sha,
            }
        )
    return out


def load_and_validate_v5(source_dir: Path = DEFAULT_SOURCE_DIR) -> dict[str, Any]:
    master_path = source_dir / MASTER_FILENAME
    elig_path = source_dir / ELIGIBILITY_FILENAME
    docs_path = source_dir / DOCUMENTS_FILENAME
    for p in (master_path, elig_path, docs_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing required V5 workbook: {p}")

    master_rows = _normalize_master_rows(master_path)
    master_ids = {r["scheme_id"] for r in master_rows}
    elig_rows, boilerplate_counts = _normalize_eligibility_rows(elig_path, master_ids)
    doc_rows = _normalize_document_rows(docs_path, master_ids)

    return {
        "master": master_rows,
        "eligibility": elig_rows,
        "documents": doc_rows,
        "boilerplate_counts": boilerplate_counts,
    }


def apply_to_database(payload: dict[str, Any]) -> None:
    """Idempotently upsert V5 datasets into the 3 new tables (never touches V4.1!)."""
    from psycopg.types.json import Jsonb
    from app.core.database import get_connection

    with get_connection(autocommit=False, connect_timeout=15) as conn:
        with conn.cursor() as cur:
            for r in payload["master"]:
                cur.execute(
                    """
                    INSERT INTO public.scheme_master_v5 (
                        scheme_id, scheme_name, level, applicable_states, category,
                        description, application_steps, official_sources, verified,
                        scheme_status, scheme_status_raw, last_verified_date, benefits,
                        eligibility_evaluation_allowed, source_file, source_sheet, source_sha256
                    ) VALUES (
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s, %s
                    )
                    ON CONFLICT (scheme_id) DO UPDATE SET
                        scheme_name = EXCLUDED.scheme_name,
                        level = EXCLUDED.level,
                        applicable_states = EXCLUDED.applicable_states,
                        category = EXCLUDED.category,
                        description = EXCLUDED.description,
                        application_steps = EXCLUDED.application_steps,
                        official_sources = EXCLUDED.official_sources,
                        verified = EXCLUDED.verified,
                        scheme_status = EXCLUDED.scheme_status,
                        scheme_status_raw = EXCLUDED.scheme_status_raw,
                        last_verified_date = EXCLUDED.last_verified_date,
                        benefits = EXCLUDED.benefits,
                        eligibility_evaluation_allowed = false,
                        source_file = EXCLUDED.source_file,
                        source_sheet = EXCLUDED.source_sheet,
                        source_sha256 = EXCLUDED.source_sha256;
                    """,
                    (
                        r["scheme_id"],
                        r["scheme_name"],
                        r["level"],
                        Jsonb(r["applicable_states"]),
                        r["category"],
                        r["description"],
                        Jsonb(r["application_steps"]),
                        Jsonb(r["official_sources"]),
                        r["verified"],
                        r["scheme_status"],
                        r["scheme_status_raw"],
                        r["last_verified_date"],
                        Jsonb(r["benefits"]),
                        False,
                        r["source_file"],
                        r["source_sheet"],
                        r["source_sha256"],
                    ),
                )

            for r in payload["eligibility"]:
                cur.execute(
                    """
                    INSERT INTO public.scheme_eligibility_v5 (
                        source_row_number, source_scheme_id, master_scheme_id,
                        match_status, match_method, state, yojana_name,
                        raw_fields, criteria_json, criteria_count,
                        suspected_boilerplate_count, scheme_url, scheme_url_is_generic_fallback,
                        verification_status, eligibility_evaluation_allowed,
                        source_file, source_sheet, source_sha256
                    ) VALUES (
                        %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s,
                        %s, %s, %s,
                        %s, %s,
                        %s, %s, %s
                    )
                    ON CONFLICT (source_row_number) DO UPDATE SET
                        source_scheme_id = EXCLUDED.source_scheme_id,
                        master_scheme_id = EXCLUDED.master_scheme_id,
                        match_status = EXCLUDED.match_status,
                        match_method = EXCLUDED.match_method,
                        state = EXCLUDED.state,
                        yojana_name = EXCLUDED.yojana_name,
                        raw_fields = EXCLUDED.raw_fields,
                        criteria_json = EXCLUDED.criteria_json,
                        criteria_count = EXCLUDED.criteria_count,
                        suspected_boilerplate_count = EXCLUDED.suspected_boilerplate_count,
                        scheme_url = EXCLUDED.scheme_url,
                        scheme_url_is_generic_fallback = EXCLUDED.scheme_url_is_generic_fallback,
                        verification_status = EXCLUDED.verification_status,
                        eligibility_evaluation_allowed = false,
                        source_file = EXCLUDED.source_file,
                        source_sheet = EXCLUDED.source_sheet,
                        source_sha256 = EXCLUDED.source_sha256;
                    """,
                    (
                        r["source_row_number"],
                        r["source_scheme_id"],
                        r["master_scheme_id"],
                        r["match_status"],
                        r["match_method"],
                        r["state"],
                        r["yojana_name"],
                        Jsonb(r["raw_fields"]),
                        Jsonb(r["criteria_json"]),
                        r["criteria_count"],
                        r["suspected_boilerplate_count"],
                        r["scheme_url"],
                        r["scheme_url_is_generic_fallback"],
                        r["verification_status"],
                        False,
                        r["source_file"],
                        r["source_sheet"],
                        r["source_sha256"],
                    ),
                )

            for r in payload["documents"]:
                cur.execute(
                    """
                    INSERT INTO public.scheme_documents_v5 (
                        source_row_number, source_scheme_id, master_scheme_id,
                        match_status, match_method, scheme_name, state,
                        document_name, description, checklist_items, checklist_item_count,
                        requirement_type, applicable_condition, issuing_authority,
                        verification_status, source_section,
                        source_file, source_sheet, source_sha256
                    ) VALUES (
                        %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s,
                        %s, %s,
                        %s, %s, %s
                    )
                    ON CONFLICT (source_scheme_id) DO UPDATE SET
                        source_row_number = EXCLUDED.source_row_number,
                        master_scheme_id = EXCLUDED.master_scheme_id,
                        match_status = EXCLUDED.match_status,
                        match_method = EXCLUDED.match_method,
                        scheme_name = EXCLUDED.scheme_name,
                        state = EXCLUDED.state,
                        document_name = EXCLUDED.document_name,
                        description = EXCLUDED.description,
                        checklist_items = EXCLUDED.checklist_items,
                        checklist_item_count = EXCLUDED.checklist_item_count,
                        requirement_type = EXCLUDED.requirement_type,
                        applicable_condition = EXCLUDED.applicable_condition,
                        issuing_authority = EXCLUDED.issuing_authority,
                        verification_status = EXCLUDED.verification_status,
                        source_section = EXCLUDED.source_section,
                        source_file = EXCLUDED.source_file,
                        source_sheet = EXCLUDED.source_sheet,
                        source_sha256 = EXCLUDED.source_sha256;
                    """,
                    (
                        r["source_row_number"],
                        r["source_scheme_id"],
                        r["master_scheme_id"],
                        r["match_status"],
                        r["match_method"],
                        r["scheme_name"],
                        r["state"],
                        r["document_name"],
                        r["description"],
                        Jsonb(r["checklist_items"]),
                        r["checklist_item_count"],
                        r["requirement_type"],
                        r["applicable_condition"],
                        r["issuing_authority"],
                        r["verification_status"],
                        r["source_section"],
                        r["source_file"],
                        r["source_sheet"],
                        r["source_sha256"],
                    ),
                )


def _print_report(payload: dict[str, Any], *, applied: bool) -> None:
    master = payload["master"]
    elig = payload["eligibility"]
    docs = payload["documents"]

    print(f"MODE: {'APPLY (COMMITTED)' if applied else 'DRY-RUN (ZERO DB WRITES)'}")
    print(f"Master rows validated: {len(master)} | levels={dict(Counter(r['level'] for r in master))}")
    print(f"  verified={dict(Counter(r['verified'] for r in master))} | statuses={dict(Counter(r['scheme_status'] for r in master))}")
    print(f"  last_verified_dates={dict(Counter(str(r['last_verified_date']) for r in master))}")
    print(f"  total benefits items={sum(len(r['benefits']) for r in master)} | total steps={sum(len(r['application_steps']) for r in master)}")

    print(f"Eligibility rows validated: {len(elig)} | match_status={dict(Counter(r['match_status'] for r in elig))}")
    print(f"  generic myScheme fallback URLs={sum(1 for r in elig if r['scheme_url_is_generic_fallback'])}")
    print(f"  total normalized criteria={sum(r['criteria_count'] for r in elig)} | flagged boilerplate cells={sum(r['suspected_boilerplate_count'] for r in elig)}")
    print(f"  suspected boilerplate by column={payload['boilerplate_counts']}")
    unmatched_elig = [(r["source_row_number"], r["source_scheme_id"], r["yojana_name"]) for r in elig if r["match_status"] != "MATCHED_EXACT"]
    print(f"  non-exact Eligibility rows ({len(unmatched_elig)}):")
    for row_num, sid, name in unmatched_elig:
        print(f"    row={row_num} id={sid!r} name={name}")

    print(f"Documents rows validated: {len(docs)} | match_status={dict(Counter(r['match_status'] for r in docs))}")
    print(f"  total split checklist items={sum(r['checklist_item_count'] for r in docs)}")
    unmatched_docs = [(r["source_row_number"], r["source_scheme_id"], r["scheme_name"]) for r in docs if r["master_scheme_id"] is None]
    print(f"  unmatched Documents rows ({len(unmatched_docs)}):")
    for row_num, sid, name in unmatched_docs:
        print(f"    row={row_num} id={sid!r} name={name}")


def main() -> None:
    parser = argparse.ArgumentParser(description="YOJANASETU V5 workbook validator & importer.")
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIR)
    parser.add_argument("--apply", action="store_true", help="Write records to Supabase V5 tables (requires prior Migration 004).")
    parser.add_argument("--dry-run", action="store_true", help="Validate only without writing to the database (default).")
    args = parser.parse_args()

    payload = load_and_validate_v5(args.source_dir)
    if args.apply and not args.dry_run:
        apply_to_database(payload)
        _print_report(payload, applied=True)
    else:
        _print_report(payload, applied=False)


if __name__ == "__main__":
    main()
