# YOJANASETU — Dataset Import Strategy (MVP Architecture)

**Status:** Planning document only (Phase 2 revision — no ingestion scripts or database connections created yet).  
**Target:** Lean 7-table Supabase PostgreSQL schema defined in [`DATABASE_SCHEMA_DESIGN.md`](./DATABASE_SCHEMA_DESIGN.md).  
**Source:** Unmodified `data/YOJANASETU_BACKEND_REMEDIATED_V4_1/`.

---

## 1. Guiding Principles

1. **Read-only source files:** Never edit, normalize in place, or delete any file inside `data/YOJANASETU_BACKEND_REMEDIATED_V4_1/`.
2. **Idempotent & atomic:** Wrap each dataset import batch in a database transaction. Re-running the importer on V4.1 must produce zero duplicate rows and identical counts.
3. **Fail-fast pre-flight validation:** Abort before writing any row if archive hash, headers, JSON syntax, ID uniqueness, cross-file consistency, or safety invariants fail.
4. **Preserve unknowns & raw JSONB verbatim:** Empty CSV scalar strings (`""`) map to SQL `NULL`. JSON `null` maps to SQL `NULL` (never `'null'::jsonb`). Empty array `'[]'::jsonb` is reserved for verified empty collections. Never rewrite `eligibility_rules_json` during import.
5. **Preserve known V4.1 discrepancies as data:** Load `CEN-0022-R03..R05`, `CEN-0034-R03`, `MH-0012-R13/R20`, and `CEN-0038-R01..R03` verbatim; DB `CHECK` constraints plus FastAPI's deterministic runtime gate guarantee safety.
6. **Strict schema separation:** Load `synthetic_personas.json` and `synthetic_rule_engine_tests.json` exclusively into `test_fixtures.*`.

---

## 2. Recommended Import Sequence (MVP — 7 Stages)

```text
Stage 0  Pre-flight Integrity & Safety Checks (no DB writes)
   |
Stage 1  Register public.import_batches row (status = 'STARTED')
   |
Stage 2  Load public.schemes (3 CSVs = 83 rows; all 28 cols + 7 JSONB cols)
   |
Stage 3  Load public.scheme_evidence (scheme_evidence.json = 34 rows)
   |
Stage 4  Load public.scheme_date_evidence (scheme_date_evidence.json = 62 rows)
   |
Stage 5  Load public.rule_date_estimates (rule_date_estimates.json = 330 rows)
   |
Stage 6  [Optional --include-fixtures] Load test_fixtures.synthetic_personas (24 rows)
         & test_fixtures.synthetic_rule_engine_tests (14 cases)
   |
Stage 7  Post-import Verification Counts & Mark batch 'COMPLETED'
```

---

## 3. Stage-by-Stage Rules

### Stage 0 — Pre-flight Validation
- Confirm ZIP SHA-256 equals `6E6A9839647081AA2FCA6A182A6BA583E181E1CA4255FFE3953A79748C2E03FA` (or verify exact byte sizes of all 13 extracted files).
- Confirm all 3 CSVs share the exact 28 expected column headers in order and decode cleanly as UTF-8.
- Parse all 7 `*_json` columns (581 cells) and all standalone JSON files; abort on any syntax error.
- Confirm unique `(scheme_id, rule_version)` (83), unique `rule_id` (330), unique benefit `item_id` (146), unique document `item_id` (431), unique `step_id` (183, matching `item_id` with contiguous `step_order` 1..N).
- Confirm every `GENERIC_MYSCHEME_PORTAL_FALLBACK` rule has `source_reference_url_is_rule_evidence = false`.
- Confirm every `estimated_effective_from_usable_for_evaluation = false` and `estimated_effective_from_is_verified = false` in CSV JSON.
- Confirm `rule_date_estimates.json` has `usable_for_evaluation = false` for all 330 rows and matches CSV `effective_from` / `estimated_effective_from` / `effective_from_period` with **0 mismatches**.
- Confirm `overall_eligibility_decision_allowed = false` for all 34 `scheme_evidence.json` records and `eligibility_evaluation_allowed = false` for all 330 rules.

### Stage 1 — `public.import_batches`
- Insert batch metadata (`dataset_version = 'V4.1'`, `source_archive_name`, `source_archive_sha256`, `status = 'STARTED'`).

### Stage 2 — `public.schemes`
- Read in deterministic order: `central_schemes.csv` (54), `maharashtra_schemes.csv` (19), `madhya_pradesh_schemes.csv` (10).
- Map empty scalar strings (`""`) strictly to SQL `NULL`.
- Parse the 7 `*_json` columns verbatim into `JSONB`; map JSON `null` to SQL `NULL`.
- Set `source_csv_file`, `import_batch_id`, `is_current_version = true` (for initial V4.1 load), and `overall_eligibility_decision_allowed = false`.
- Upsert key: `(scheme_id, rule_version)`. (Reject unexpected payload drift inside an existing `rule_version` unless explicit refresh flag is passed.)

### Stage 3 — `public.scheme_evidence`
- Read `scheme_evidence.json` (34 records).
- Validate `scheme_verification_status` matches `public.schemes.verification_status` for every row.
- Resolve `scheme_record_id` via `scheme_id` (current version).
- Store `sources`, `verified_components`, `unresolved_components`, and optional `date_evidence` (7/34) as `JSONB`.
- Upsert key: `(scheme_record_id)`.

### Stage 4 — `public.scheme_date_evidence`
- Read `scheme_date_evidence.json["records"]` (ignore the stale embedded `coverage_summary`).
- Resolve `scheme_record_id` via `scheme_id`; leave `rule_id = NULL` for scheme-level events.
- Keep `date_value` as `TEXT` (never fabricate calendar days for `2007-08` or `KHARIF_2020`).
- Compute `record_fingerprint = SHA-256(scheme_id | rule_id | date_type | date_value | source_url)`.
- Upsert key: `(record_fingerprint)`.

### Stage 5 — `public.rule_date_estimates`
- Read `rule_date_estimates.json["rules"]` (330 records).
- Resolve `scheme_record_id` via `scheme_id` (current version).
- Store `date_class`, `effective_from`, `estimated_effective_from`, `effective_from_period`, `precision`, `basis`, `confidence`, `source_url`, `is_verified`, `usable_for_evaluation`, and `notes` verbatim.
- Note expected distinction vs CSV JSON: `is_verified = true` for the 15 `EXACT_RULE_VERSION_DATE` rows (and `false` for all other 315), while `source_url` preserves the fallback URL on the 207 `NO_DATE_ESTIMATE` rows and `null` on 3 exact-date rows (`CEN-0015-R03`, `CEN-0033-R01`, `CEN-0045-R01`).
- Upsert key: `(scheme_record_id, rule_id)`.

### Stage 6 — `test_fixtures.*` (Gated by `--include-fixtures`)
- Only run in dev/staging/test environments (or explicitly gated runs) so production API databases can omit fixtures entirely if preferred.
- Load `synthetic_personas.json` (24 rows) into `test_fixtures.synthetic_personas`, upserted on `profile_id` (no FK into `public.schemes`).
- Load `synthetic_rule_engine_tests.json` (4 `TEST_ONLY` schemes expanded across 14 cases) into `test_fixtures.synthetic_rule_engine_tests`, upserted on `test_case_id`.

---

## 4. Post-Import Verification Checklist

Run these assertions inside Stage 7 before marking `import_batches.status = 'COMPLETED'`:

| Check | Expected (V4.1) |
|---|---:|
| `public.schemes` total | 83 (54 `CENTRAL`, 19 `MH`, 10 `MP`) |
| `public.schemes` with `overall_eligibility_decision_allowed = true` | **0** |
| `public.schemes` with `applicable_states_json IS NULL` | 3 |
| `public.schemes` with `benefits_json IS NULL` | 1 |
| `public.schemes` with `required_documents_json IS NULL` | 3 |
| `public.schemes` with `document_dependencies_json IS NULL` | 83 |
| Total nested rules in `eligibility_rules_json` | 330 (0 with `eligibility_evaluation_allowed = true`) |
| Total nested benefits / docs / steps | 146 / 431 / 183 |
| `public.scheme_evidence` | 34 (0 with `overall_eligibility_decision_allowed = true`) |
| `public.scheme_date_evidence` | 62 (51 distinct schemes) |
| `public.rule_date_estimates` | 330 (15 exact / `is_verified = true`, 105 estimated, 3 period-only, 207 none; **0** with `usable_for_evaluation = true`) |
| Rules passing FastAPI's Steps 1–8 evaluation gate | **0** |
| `test_fixtures.synthetic_personas` (with `--include-fixtures`) | 24 |
| `test_fixtures.synthetic_rule_engine_tests` (with `--include-fixtures`) | 14 |

Re-run the importer a second time in staging and assert **all counts remain identical** (idempotency check).

---

## 5. Versioning, Dry-Run & Rollback

- **New rule version (e.g., `v3` for an existing `scheme_id`):**
  1. Insert a new `public.schemes` row with the new `rule_version` and `is_current_version = false`.
  2. Insert corresponding `scheme_evidence`, `scheme_date_evidence`, and `rule_date_estimates` rows linked to the new `scheme_record_id`.
  3. Inside one transaction, flip the old row's `is_current_version = false` and the new row's `is_current_version = true`.
- **Dry-run mode:** Phase 3's importer should support `--dry-run`, executing all pre-flight checks and inserts inside a transaction that always rolls back.
- **Failed batch:** Transaction rolls back cleanly; `import_batches.status` is updated to `'FAILED'` with `error_message` recorded separately.
