# YOJANASETU — Supabase PostgreSQL Schema Design (MVP Architecture)

**Target Platform:** Supabase PostgreSQL (modular monolith backend via Python + FastAPI)  
**Source Dataset:** V4.1 (`YOJANASETU_BACKEND_REMEDIATED_V4_1`)  
**Status:** Design only (Phase 2 revision — no SQL migrations written, no Supabase connection made yet).

---

## 1. Alignment With Original Architecture

This schema aligns directly with the YOJANASETU modular-monolith MVP architecture and the upstream V4.1 handoff guidance:

> Import the three CSVs into one PostgreSQL `schemes` table using `(scheme_id, rule_version)` as the unique key. Parse all `*_json` columns as `JSONB`. Import the JSON evidence registers and test fixtures separately. Preserve all 28 CSV columns and nested JSON fields.

### Core Design Principles

1. **One primary `schemes` table:** Retains all **28 original CSV columns**, with all **7 `*_json` fields stored as `JSONB`** directly on `public.schemes`.
2. **Avoid unnecessary normalization for the MVP:** Eligibility rules, benefits, required documents, document dependencies, and application steps remain nested `JSONB` arrays inside `public.schemes` rather than being split across 5 extra child tables.
3. **Separate evidence & import-batch tables only where they add clear value:**
   - `public.import_batches` — archive SHA-256 verification, atomic tracking, idempotent re-imports, and audit trail.
   - `public.scheme_evidence` — 34 manually audited scheme-level records with explicit evaluation gates and multi-source citation arrays.
   - `public.scheme_date_evidence` — 62 multi-event official dated records (many-to-one with schemes) kept separate so launch/GR/guideline dates never overwrite `schemes.effective_from`.
   - `public.rule_date_estimates` — 330 records from `rule_date_estimates.json`, kept separate so upstream `date_class`, `is_verified`, and `source_url` are preserved verbatim without mutating `schemes.eligibility_rules_json`.
4. **Hard isolation of test fixtures:** Synthetic personas and `TEST_ONLY` rule-engine tests live exclusively in a separate **`test_fixtures`** schema with zero foreign keys into `public`.
5. **Dual-layer safety (FastAPI + DB):** Because rules live in `JSONB`, **FastAPI's deterministic eligibility service is the primary rule-level verification and date-applicability gate**, reinforced by PostgreSQL table-level `CHECK` constraints and an optional audit view.
6. **Lossless unknown & provenance semantics:** SQL `NULL` preserves JSON `null` (unknown / not researched). Empty JSONB array `'[]'::jsonb` is reserved for authoritatively confirmed empty collections. Original dataset files and nested values are never modified during import.

**Total tables:** **5 in `public` + 2 in `test_fixtures` = 7 tables** (down from an over-normalized 11-table draft).

---

## 2. Schema Layout Overview

| Schema | Table | Source File(s) | V4.1 Rows | Why Separate? |
|---|---|---|---:|---|
| `public` | `import_batches` | Import run metadata | 1 / run | Idempotency, SHA-256 audit, rollback tracking |
| `public` | `schemes` | `central_schemes.csv`, `maharashtra_schemes.csv`, `madhya_pradesh_schemes.csv` | **83** | Primary catalogue table; preserves all 28 CSV cols + 7 `JSONB` fields |
| `public` | `scheme_evidence` | `scheme_evidence.json` | **34** | 0..1 per scheme version; holds audited sources, verified/unresolved lists, and scheme-level gate |
| `public` | `scheme_date_evidence` | `scheme_date_evidence.json` | **62** | Many-to-one official dated events across 51 schemes; prevents mixing launch/GR dates with `effective_from` |
| `public` | `rule_date_estimates` | `rule_date_estimates.json` | **330** | Exact upstream `date_class`, `is_verified` (true on 15 exact rules), and `source_url` differ from CSV estimate fields — kept verbatim without mutating `schemes.eligibility_rules_json` |
| `test_fixtures` | `synthetic_personas` | `synthetic_personas.json` | **24** | Isolated profile-validation fixtures (`is_synthetic = true`) |
| `test_fixtures` | `synthetic_rule_engine_tests` | `synthetic_rule_engine_tests.json` | **14** | Isolated `TEST_ONLY` rule-engine cases (4 synthetic schemes) |

### Why NOT Normalize Rules, Benefits, Documents, Dependencies & Steps in MVP?

- Every scheme has **1–20 rules**, **0–few benefits**, **0–handful of documents**, **0 dependencies**, and **contiguous application steps** — ideal sizes for document-style `JSONB` reads in a single query (`SELECT * FROM public.schemes WHERE scheme_id = $1 AND is_current_version = true`).
- Eliminates 5 extra tables, 5 extra foreign-key joins, and complex multi-table upsert choreography during the hackathon MVP.
- Preserves 100% lossless round-trip fidelity with the V4.1 CSV handoff format.
- **Upgrade path (post-MVP):** If cross-scheme analytics over individual documents, verified `document_dependencies` DAGs, or SQL-level attribute indexing are needed later, relational child tables or materialized views can be derived cleanly from `public.schemes.*_json` without changing the primary table.

---

## 3. Entity-Relationship Diagram

```mermaid
erDiagram
    IMPORT_BATCHES ||--o{ SCHEMES : tracks
    SCHEMES ||--o| SCHEME_EVIDENCE : substantiated_by
    SCHEMES ||--o{ SCHEME_DATE_EVIDENCE : dated_by
    SCHEMES ||--o{ RULE_DATE_ESTIMATES : classifies_rule_dates

    IMPORT_BATCHES {
        uuid id PK
        text dataset_version
        text source_archive_name
        text source_archive_sha256
        text status
        jsonb record_counts
        timestamptz imported_at
    }

    SCHEMES {
        uuid id PK
        uuid import_batch_id FK
        text scheme_id
        text rule_version
        text scheme_name
        text government_level
        text owner_state_code
        jsonb applicable_states_json
        text scheme_category
        text implementing_ministry_department
        text description
        jsonb beneficiary_groups_json
        text scheme_status
        date effective_from
        date effective_to
        jsonb eligibility_rules_json
        jsonb benefits_json
        jsonb required_documents_json
        jsonb document_dependencies_json
        jsonb application_steps_json
        text official_information_url
        text official_guidelines_url
        text official_application_url
        date last_verified_at
        text data_completeness_status
        text verification_status
        text verification_source
        text verification_source_url
        date verification_checked_at
        text verification_notes
        text source_csv_file
        boolean is_current_version
        boolean overall_eligibility_decision_allowed
    }

    SCHEME_EVIDENCE {
        uuid id PK
        uuid scheme_record_id FK
        text scheme_verification_status
        date checked_at
        jsonb sources
        jsonb verified_components
        jsonb unresolved_components
        jsonb date_evidence
        text review_notes
        boolean overall_eligibility_decision_allowed
        text overall_eligibility_block_reason
        boolean rule_component_evaluation_allowed
        text rule_component_evaluation_note
    }

    SCHEME_DATE_EVIDENCE {
        uuid id PK
        uuid scheme_record_id FK
        text rule_id
        text date_type
        text date_value
        text date_precision
        date rule_version_effective_from
        date rule_version_effective_to
        boolean can_populate_csv_effective_from
        date estimated_rule_start_date
        text estimate_precision
        text estimate_confidence
        boolean estimate_usable_for_eligibility
        text source_url
        text source_title
        text source_section
        text source_statement
        text date_note
        date accessed_at
        text record_fingerprint
    }

    RULE_DATE_ESTIMATES {
        uuid id PK
        uuid scheme_record_id FK
        text rule_id
        text date_class
        date effective_from
        date estimated_effective_from
        text effective_from_period
        text precision
        text basis
        text confidence
        text source_url
        boolean is_verified
        boolean usable_for_evaluation
        text notes
    }
```

### Isolated Schema: `test_fixtures` (No Foreign Keys to `public`)

```mermaid
erDiagram
    SYNTHETIC_PERSONAS {
        uuid id PK
        text profile_id UK
        boolean is_synthetic
        text scenario_type
        text target_scheme_id
        text expected_eligibility_outcome
        text expected_profile_validation_outcome
        jsonb profile_payload
        jsonb expectations_payload
        timestamptz imported_at
    }

    SYNTHETIC_RULE_ENGINE_TESTS {
        uuid id PK
        text test_case_id UK
        text test_scheme_id
        boolean is_synthetic
        text verification_status
        text rule_logic_description
        jsonb rules_payload
        jsonb profile_payload
        text expected_outcome
        text purpose
        timestamptz imported_at
    }
```

---

## 4. Table Specifications & Constraints

### 4.1 `public.import_batches`
Tracks each dataset import for auditability and duplicate prevention.
- `id` (`UUID PK`), `dataset_version` (`TEXT NOT NULL`), `source_archive_name` (`TEXT NOT NULL`), `source_archive_sha256` (`TEXT NOT NULL`), `status` (`TEXT NOT NULL CHECK (status IN ('STARTED','COMPLETED','FAILED','ROLLED_BACK'))`), `record_counts` (`JSONB NOT NULL DEFAULT '{}'::jsonb`), `error_message` (`TEXT`), `imported_at` (`TIMESTAMPTZ NOT NULL DEFAULT now()`).

### 4.2 `public.schemes` (Primary Catalogue Table)
- **Keys & lineage:** `id UUID PK`, `import_batch_id UUID NOT NULL REFERENCES public.import_batches(id)`.
- **Original 28 CSV columns (exact names preserved):**
  1. `scheme_id TEXT NOT NULL`
  2. `scheme_name TEXT NOT NULL`
  3. `government_level TEXT NOT NULL CHECK (government_level IN ('CENTRAL','STATE'))`
  4. `owner_state_code TEXT` *(CHECK: `NULL` for `CENTRAL`, non-null for `STATE`)*
  5. `applicable_states_json JSONB` *(SQL `NULL` = unknown; 3 Central schemes are `NULL` — never default to `["ALL"]`)*
  6. `scheme_category TEXT NOT NULL`
  7. `implementing_ministry_department TEXT NOT NULL`
  8. `description TEXT NOT NULL`
  9. `beneficiary_groups_json JSONB NOT NULL`
  10. `scheme_status TEXT NOT NULL DEFAULT 'UNKNOWN' CHECK (scheme_status IN ('ACTIVE','INACTIVE','DISCONTINUED','TEMPORARILY_SUSPENDED','UNKNOWN'))`
  11. `rule_version TEXT NOT NULL`
  12. `effective_from DATE` *(5 populated, 78 `NULL` in V4.1)*
  13. `effective_to DATE` *(83 `NULL` in V4.1; never interpret as perpetual validity)*
  14. `eligibility_rules_json JSONB NOT NULL` *(330 rules total across 83 rows)*
  15. `benefits_json JSONB` *(nullable: `MH-0001` is `NULL`)*
  16. `required_documents_json JSONB` *(nullable: `CEN-0004`, `CEN-0032`, `MH-0001` are `NULL`)*
  17. `document_dependencies_json JSONB` *(nullable: all 83 are `NULL` in V4.1 — unresearched, NOT verified empty)*
  18. `application_steps_json JSONB NOT NULL` *(183 steps total)*
  19. `official_information_url TEXT`
  20. `official_guidelines_url TEXT`
  21. `official_application_url TEXT` *(note: 2 legacy `http://` URLs preserved verbatim)*
  22. `last_verified_at DATE`
  23. `data_completeness_status TEXT NOT NULL CHECK (data_completeness_status IN ('CATALOGUE_ONLY','PARTIALLY_VERIFIED','NEEDS_REVIEW'))`
  24. `verification_status TEXT NOT NULL CHECK (verification_status IN ('VERIFIED','PARTIALLY_VERIFIED','SOURCE_UNAVAILABLE','NEEDS_REVIEW','CONFLICT_FOUND'))`
  25. `verification_source TEXT`
  26. `verification_source_url TEXT`
  27. `verification_checked_at DATE`
  28. `verification_notes TEXT`
- **MVP operational/safety columns:**
  - `source_csv_file TEXT NOT NULL`
  - `is_current_version BOOLEAN NOT NULL DEFAULT true`
  - `overall_eligibility_decision_allowed BOOLEAN NOT NULL DEFAULT false`
  - `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`
  - `updated_at TIMESTAMPTZ NOT NULL DEFAULT now()`
- **Key constraints & indexes:**
  - `UNIQUE (scheme_id, rule_version)` (versioning + duplicate prevention).
  - Partial unique index on `(scheme_id) WHERE is_current_version = true`.
  - `CHECK (overall_eligibility_decision_allowed = false OR verification_status = 'VERIFIED')`.
  - `CHECK (effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from)`.
  - `CHECK (jsonb_typeof(eligibility_rules_json) = 'array')`, `CHECK (jsonb_typeof(application_steps_json) = 'array')`, `CHECK (applicable_states_json IS NULL OR jsonb_typeof(applicable_states_json) = 'array')`, `CHECK (benefits_json IS NULL OR jsonb_typeof(benefits_json) = 'array')`, `CHECK (required_documents_json IS NULL OR jsonb_typeof(required_documents_json) = 'array')`, `CHECK (document_dependencies_json IS NULL OR jsonb_typeof(document_dependencies_json) = 'array')`.
  - B-tree indexes: `(government_level, owner_state_code)`, `(scheme_category)`, `(verification_status)`, `(scheme_status)`.
  - GIN indexes: `applicable_states_json`, `beneficiary_groups_json`, `eligibility_rules_json` (`jsonb_path_ops`).

### 4.3 `public.scheme_evidence`
- `id UUID PK`, `scheme_record_id UUID NOT NULL UNIQUE REFERENCES public.schemes(id) ON DELETE CASCADE`.
- `scheme_verification_status TEXT NOT NULL CHECK (scheme_verification_status IN ('VERIFIED','PARTIALLY_VERIFIED','SOURCE_UNAVAILABLE','NEEDS_REVIEW','CONFLICT_FOUND'))`.
- `checked_at DATE`, `sources JSONB NOT NULL DEFAULT '[]'::jsonb`, `verified_components JSONB NOT NULL DEFAULT '[]'::jsonb`, `unresolved_components JSONB NOT NULL DEFAULT '[]'::jsonb`, `date_evidence JSONB` *(nullable; 7/34 populated in V4.1)*, `review_notes TEXT`.
- `overall_eligibility_decision_allowed BOOLEAN NOT NULL DEFAULT false`, `overall_eligibility_block_reason TEXT`, `rule_component_evaluation_allowed BOOLEAN NOT NULL DEFAULT false`, `rule_component_evaluation_note TEXT`.
- `CHECK (overall_eligibility_decision_allowed = false OR scheme_verification_status = 'VERIFIED')`.

### 4.4 `public.scheme_date_evidence`
*(Matches upstream `scheme_date_evidence.json` — 62 records across 51 schemes.)*
- `id UUID PK`, `scheme_record_id UUID NOT NULL REFERENCES public.schemes(id) ON DELETE CASCADE`.
- `rule_id TEXT` *(nullable — `NULL` for scheme-level events; ready if rule-specific events are added later)*.
- `date_type TEXT NOT NULL`, `date_value TEXT NOT NULL` *(kept `TEXT` to preserve `2007-08`, `KHARIF_2020`, `2024`, and `YYYY-MM-DD` without inventing days)*.
- `date_precision TEXT NOT NULL CHECK (date_precision IN ('DAY','MONTH','YEAR','FINANCIAL_YEAR','AGRICULTURAL_SEASON'))`.
- `rule_version_effective_from DATE`, `rule_version_effective_to DATE`, `can_populate_csv_effective_from BOOLEAN NOT NULL DEFAULT false`.
- Optional estimate fields: `estimated_rule_start_date DATE`, `estimate_precision TEXT`, `estimate_confidence TEXT`, `estimate_usable_for_eligibility BOOLEAN NOT NULL DEFAULT false CHECK (estimate_usable_for_eligibility = false)`.
- Provenance: `source_url TEXT`, `source_title TEXT`, `source_section TEXT`, `source_statement TEXT`, `date_note TEXT`, `accessed_at DATE`.
- Idempotency key: `record_fingerprint TEXT NOT NULL UNIQUE` (SHA-256 of `scheme_id|rule_id|date_type|date_value|source_url`).

### 4.5 `public.rule_date_estimates`
*(Matches upstream `rule_date_estimates.json` — 330 records, preserving upstream `is_verified` and fallback `source_url` verbatim without editing `schemes.eligibility_rules_json`.)*
- `id UUID PK`, `scheme_record_id UUID NOT NULL REFERENCES public.schemes(id) ON DELETE CASCADE`.
- `rule_id TEXT NOT NULL`, `date_class TEXT NOT NULL CHECK (date_class IN ('EXACT_RULE_VERSION_DATE','ESTIMATED_START_DATE','PERIOD_ONLY','NO_DATE_ESTIMATE'))`.
- `effective_from DATE`, `estimated_effective_from DATE`, `effective_from_period TEXT`.
- `precision TEXT`, `basis TEXT`, `confidence TEXT CHECK (confidence IS NULL OR confidence IN ('VERY_LOW','LOW','MEDIUM','HIGH'))`, `source_url TEXT`.
- `is_verified BOOLEAN NOT NULL DEFAULT false`, `usable_for_evaluation BOOLEAN NOT NULL DEFAULT false`, `notes TEXT`.
- **Constraints:**
  - `UNIQUE (scheme_record_id, rule_id)`.
  - `CHECK (usable_for_evaluation = false)` *(for V4.1, and specifically whenever `date_class <> 'EXACT_RULE_VERSION_DATE'`)*.
  - `CHECK (date_class = 'EXACT_RULE_VERSION_DATE' OR is_verified = false)` *(ensures only exact rule-version dates can ever carry `is_verified = true` — 15 rows in V4.1)*.
  - `CHECK (NOT (effective_from IS NOT NULL AND estimated_effective_from IS NOT NULL))`.
  - `CHECK (NOT (effective_from_period IS NOT NULL AND estimated_effective_from IS NOT NULL))`.

### 4.6 `test_fixtures.synthetic_personas`
- `id UUID PK`, `profile_id TEXT NOT NULL UNIQUE`, `is_synthetic BOOLEAN NOT NULL DEFAULT true CHECK (is_synthetic = true)`, `scenario_type TEXT NOT NULL`, `target_scheme_id TEXT` *(deliberately NO FK to `public.schemes`)*, `expected_eligibility_outcome TEXT NOT NULL`, `expected_profile_validation_outcome TEXT NOT NULL`, `profile_payload JSONB NOT NULL`, `expectations_payload JSONB NOT NULL`, `imported_at TIMESTAMPTZ NOT NULL DEFAULT now()`.

### 4.7 `test_fixtures.synthetic_rule_engine_tests`
- `id UUID PK`, `test_case_id TEXT NOT NULL UNIQUE`, `test_scheme_id TEXT NOT NULL`, `is_synthetic BOOLEAN NOT NULL DEFAULT true CHECK (is_synthetic = true)`, `verification_status TEXT NOT NULL DEFAULT 'TEST_ONLY' CHECK (verification_status = 'TEST_ONLY')`, `rule_logic_description TEXT NOT NULL`, `rules_payload JSONB NOT NULL`, `profile_payload JSONB NOT NULL`, `expected_outcome TEXT NOT NULL CHECK (expected_outcome IN ('MET','UNMET','UNKNOWN'))`, `purpose TEXT NOT NULL`, `imported_at TIMESTAMPTZ NOT NULL DEFAULT now()`.

---

## 5. FastAPI Application-Layer Enforcement (Primary Authoritative Gate)

Because eligibility rules live inside `public.schemes.eligibility_rules_json` rather than a normalized table, **PostgreSQL alone cannot validate every nested rule attribute before evaluation.** A database view (`v_scheme_audit_summary`) is useful only for inspection and defense in depth — **FastAPI's deterministic eligibility engine (`backend/app/services/`) is the authoritative runtime enforcer.**

> **Core invariant:** AI/LLM services receive only the final deterministic output to phrase plain-language explanations. The LLM never reads raw rules to decide `MET` / `UNMET` / `UNKNOWN`, and never overrides a blocked gate.

### 5.1 Ordered Runtime Evaluation Gate (FastAPI)

Before evaluating any rule condition against a citizen profile, FastAPI must execute these checks in order and fail closed to `UNKNOWN` (or `CATALOGUE_ONLY`) on the first failure:

| Step | Layer | Check Performed | Action if Failed |
|---:|---|---|---|
| 1 | **Scheme version & source** | `is_current_version == true`, `scheme_status` checked (`DISCONTINUED`/`INACTIVE`/`TEMPORARILY_SUSPENDED`/`UNKNOWN` flagged). | Do not assert active eligibility; return `UNKNOWN` with `status_reason`. |
| 2 | **Scheme evidence gate** | `schemes.overall_eligibility_decision_allowed == true` AND `schemes.verification_status == 'VERIFIED'` AND matching `scheme_evidence` record (if present) has `overall_eligibility_decision_allowed == true`. | **Overall scheme decision blocked** (all 83 V4.1 schemes stop here as `UNKNOWN` / `CATALOGUE_ONLY`). Component-level preview is still gated by Steps 3–9. |
| 3 | **Jurisdiction applicability** | If `applicable_states_json IS NULL`, do NOT assume `["ALL"]`. | Return `UNKNOWN` (`APPLICABILITY_UNKNOWN`) for state matching. |
| 4 | **Rule-level verification** | `rule.verification_status == 'VERIFIED'` (rejects `SOURCE_UNAVAILABLE`, `NEEDS_REVIEW`, `PARTIALLY_VERIFIED`, `CONFLICT_FOUND`). | Rule result = `UNKNOWN` (`RULE_UNVERIFIED`). |
| 5 | **Rule-level hard flag** | `rule.eligibility_evaluation_allowed is True`. | Rule result = `UNKNOWN` (`RULE_EVALUATION_DISABLED`). |
| 6 | **Source URL & evidence flag** | `rule.source_reference_url_is_rule_evidence is True` AND `rule.source_reference_url_role != 'GENERIC_MYSCHEME_PORTAL_FALLBACK'` AND `rule.source_reference_status == 'VERIFIED'`. | Rule result = `UNKNOWN` (`NO_DIRECT_RULE_EVIDENCE`). Never display `https://www.myscheme.gov.in/` as proof. |
| 7 | **Date applicability (cross-checked with `rule_date_estimates`)** | Reject if `date_class != 'EXACT_RULE_VERSION_DATE'`, if `usable_for_evaluation` is not explicitly cleared by a verified policy, if `effective_from IS NULL`, if `effective_from > evaluation_date`, or if only `estimated_effective_from` / `effective_from_period` is present. | Rule result = `UNKNOWN` (`DATE_UNVERIFIED_OR_NOT_APPLICABLE`). Never coerce `KHARIF_2020` or FY boundaries into calendar days. |
| 8 | **End-date & continuity check** | If `effective_to` is present and `< evaluation_date`, rule is expired. If `effective_to IS NULL`, **do not assume perpetual validity** unless `temporal_validity_status` explicitly confirms current applicability. | Rule result = `UNKNOWN` (`END_DATE_UNKNOWN_CONTINUITY_NOT_ESTABLISHED`). |
| 9 | **Citizen fact & conflict check** | Attribute missing, `null`, declined (`prefer_not_to_say`), or listed in profile `conflicts` → cannot evaluate. | Rule result = `UNKNOWN` (`MISSING_FACT` or `CONFLICTING_INPUT`), never `UNMET`. |

### 5.2 How FastAPI Catches Known V4.1 Anomalies Automatically

| V4.1 Case | Anomaly | Blocked By |
|---|---|---|
| All 83 schemes | `overall_eligibility_decision_allowed = false`, `eligibility_evaluation_allowed = false` | Steps 2 & 5 |
| `MH-0012-R13`, `MH-0012-R20` | Marked `VERIFIED` but backed only by generic myScheme homepage fallback | Step 6 (`NO_DIRECT_RULE_EVIDENCE`) |
| `CEN-0022-R03..R05`, `CEN-0034-R03` | Exact guideline dates placed in `estimated_effective_from` (`effective_from = null`, `is_verified = false`) | Step 7 (`DATE_UNVERIFIED_OR_NOT_APPLICABLE`) |
| `CEN-0038-R01..R03` | Direct PDF URL present (`is_rule_evidence = true`) but status is `NEEDS_REVIEW` | Steps 4 & 6 |
| `CEN-0036-R01..R03` (PMFBY) | Seasonal period only (`KHARIF_2020`), no exact calendar day | Step 7 (`PERIOD_ONLY`) |
| `CEN-0015-R03`, `CEN-0033-R01`, `CEN-0045-R01` | Exact `effective_from` inherited at scheme level, but `NEEDS_REVIEW` + fallback URL | Steps 4 & 6 |
| `MH-0001`, `MH-0013` | `CONFLICT_FOUND` at scheme level | Steps 2 & 4 |
| `CEN-0011`, `CEN-0026`, `CEN-0040` | `applicable_states_json = null` | Step 3 (`APPLICABILITY_UNKNOWN`) |

### 5.3 Safe Three-Valued Aggregation Rules (When Rules Become Evaluable)

- **Within an `AND` group / path:** any `UNMET` → `UNMET`; else any `UNKNOWN` → `UNKNOWN`; else all `MET` → `MET`.
- **Across `OR` paths (`eligibility_path_id`):** any `MET` → `MET`; else any `UNKNOWN` → `UNKNOWN`; else all `UNMET` → `UNMET`.
- **UI & API response contract:** every rule evaluation returns `{rule_id, status, gate_blocked_reason, verification_status, source_reference_url, source_reference_url_role, source_reference_url_is_rule_evidence, date_class, plain_language}` so the frontend can distinguish a navigation link from verified proof and distinguish "not yet verified" from "ineligible".
- **Fixture isolation:** FastAPI production routers connect only to `public.*` schemas (enforced via role privileges / search path); `test_fixtures.*` is exposed solely to automated pytest runs or explicitly gated dev-only test endpoints.

### 5.4 Defense-in-Depth DB Controls (Secondary Layer)

- Table-level `CHECK` constraints on `public.schemes`, `public.scheme_evidence`, `public.scheme_date_evidence`, `public.rule_date_estimates`, and `test_fixtures.*` enforce structural invariants even if a script bypasses FastAPI.
- An optional read-only view `public.v_scheme_audit_summary` (joining `schemes` with `scheme_evidence` and counts from `rule_date_estimates`) supports admin dashboards and verification checks without claiming to be the sole evaluation gate.
- FastAPI startup validation (and Phase 3 ingestion tests) should verify that **0** rows in V4.1 satisfy Steps 1–8.
