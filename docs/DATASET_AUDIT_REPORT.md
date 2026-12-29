# YOJANASETU — V4.1 Dataset Audit Report

**Audit Date:** 2026-12-28  
**Archive:** `YOJANASETU_BACKEND_DATASET_REMEDIATED_V4_1 (1).zip`  
**Archive Size:** 119,150 bytes  
**Archive SHA-256:** `6E6A9839647081AA2FCA6A182A6BA583E181E1CA4255FFE3953A79748C2E03FA`  
**Extracted Location:** `data/YOJANASETU_BACKEND_REMEDIATED_V4_1/`  
**Method:** Independently recalculated from extracted CSV and JSON files (no prior validation snapshots assumed accurate).

---

## 1. Archive Integrity & File Inventory

- **ZIP CRC integrity (`zipfile.testzip()`):** PASSED (0 corrupt entries).
- **Zip-slip / path traversal check:** PASSED (all 13 entries resolve inside `data/`).
- **Original archive status:** Unmodified, unrenamed, intact at repository root.

| # | Extracted Path (under `data/YOJANASETU_BACKEND_REMEDIATED_V4_1/`) | Uncompressed (bytes) | Compressed (bytes) | Role |
|---:|---|---:|---:|---|
| 1 | `central_schemes.csv` | 572,328 | 41,859 | 54 Central Government schemes (28 cols) |
| 2 | `maharashtra_schemes.csv` | 351,163 | 18,534 | 19 Maharashtra schemes (28 cols) |
| 3 | `madhya_pradesh_schemes.csv` | 144,916 | 11,625 | 10 Madhya Pradesh schemes (28 cols) |
| 4 | `rule_date_estimates.json` | 224,998 | 9,702 | Rule-level date classifications (330 rules) |
| 5 | `scheme_date_evidence.json` | 77,384 | 10,479 | Scheme-level official date events (62 records) |
| 6 | `scheme_evidence.json` | 64,698 | 10,565 | Scheme-level evidence register (34 records) |
| 7 | `synthetic_personas.json` | 31,385 | 3,259 | 24 synthetic profile-validation personas |
| 8 | `data_dictionary.md` | 10,125 | 3,862 | Upstream V4.1 field documentation |
| 9 | `synthetic_rule_engine_tests.json` | 7,857 | 1,243 | 4 `TEST_ONLY` schemes / 14 rule-engine cases |
| 10 | `REMEDIATION_REPORT.md` | 7,087 | 2,881 | Upstream remediation notes |
| 11 | `README.md` | 3,839 | 1,742 | Upstream handoff overview |
| 12 | `v4_validation.json` | 1,035 | 460 | Upstream V4.1 snapshot |
| 13 | `v3_validation.json` | 1,003 | 467 | Prior V3 validation snapshot |
| **Total** | **13 files** | **1,497,818** | **116,678** | **All sizes verified exact** |

---

## 2. Core Catalogue Statistics (Recalculated)

### 2.1 Schemes & CSV Consistency

| Metric | Value | Notes |
|---|---:|---|
| Total scheme rows | **83** | Central: 54, Maharashtra: 19, Madhya Pradesh: 10 |
| Unique `scheme_id` values | **83** | `CEN-0001..CEN-0054`, `MH-0001..MH-0019`, `MP-0001..MP-0010` |
| Duplicate or empty `scheme_id` | **0** | Clean |
| Unique `(scheme_id, rule_version)` | **83** | Clean |
| Column count in all 3 CSVs | **28** | Identical header order across all 3 files |
| UTF-8 BOM present | **No** | Clean UTF-8 across all 3 CSVs |
| Leading/trailing whitespace in IDs/names/versions | **0** | Clean |
| `government_level` vs `owner_state_code` | **Consistent** | 54 `CENTRAL` (`owner_state_code=""`), 19 `STATE` (`MH`), 10 `STATE` (`MP`) |
| `owner_state_code` vs `applicable_states_json` | **Consistent** | All 29 state rows match `[owner_state_code]` |

### 2.2 Distributions

- **`scheme_category`:** `agriculture` (24), `education` (24), `social_welfare` (10), `entrepreneurship` (7), `employment` (5), `health` (5), `women_child` (3), `award` (3), `research` (1), `housing` (1).
- **`scheme_status`:** `UNKNOWN` (79), `ACTIVE` (4: `CEN-0024`, `CEN-0036`, `CEN-0038`, `MP-0003`).
- **`rule_version`:** `v1` (76), `v2` (7: `CEN-0001`, `CEN-0005`, `CEN-0007`, `CEN-0011`, `CEN-0029`, `CEN-0030`, `CEN-0031`).
- **`data_completeness_status`:** `CATALOGUE_ONLY` (57), `PARTIALLY_VERIFIED` (17), `NEEDS_REVIEW` (9).
- **`verification_status`:** `SOURCE_UNAVAILABLE` (49), `PARTIALLY_VERIFIED` (32), `CONFLICT_FOUND` (2: `MH-0001`, `MH-0013`).

### 2.3 Missing / Empty Scalar Fields (out of 83 schemes)

| Column | Populated | Empty | Notes |
|---|---:|---:|---|
| `owner_state_code` | 29 | 54 | Expected empty for all 54 Central schemes |
| `effective_from` | 5 | 78 | `CEN-0015`, `CEN-0033`, `CEN-0034`, `CEN-0038`, `CEN-0045` (`CEN-0022` missing — see §6) |
| `effective_to` | 0 | 83 | Out of scope in V4.1; never treat as perpetual validity |
| `official_information_url` | 83 | 0 | All 83 hosted on `www.myscheme.gov.in` |
| `official_guidelines_url` | 26 | 57 | Valid HTTPS URLs |
| `official_application_url` | 21 | 62 | 2 use `http://` instead of `https://` (`CEN-0005`, `CEN-0015`) |
| `last_verified_at` | 22 | 61 | Subset of `verification_checked_at` (14 on `2026-12-27`, 8 on `2026-12-28`) |
| `verification_source` | 34 | 49 | Matches the 34 rows in `scheme_evidence.json` |
| `verification_source_url` | 34 | 49 | Valid HTTPS URLs |
| `verification_checked_at` | 34 | 49 | 7 on `2026-12-27`, 27 on `2026-12-28` |

No literal string placeholders (`"null"`, `"none"`, `"N/A"`, `"na"`) were found in any scalar column.

### 2.4 JSON Columns (7 columns × 83 rows = 581 cells)

- **JSON parse errors:** **0**
- **Empty string JSON cells:** **0**

| Column | Non-empty Array | Empty Array `[]` | JSON `null` | Details |
|---|---:|---:|---:|---|
| `applicable_states_json` | 80 | 0 | 3 | `["ALL"]`: 51, `["MH"]`: 19, `["MP"]`: 10, `null`: 3 (`CEN-0011`, `CEN-0026`, `CEN-0040`) |
| `beneficiary_groups_json` | 83 | 0 | 0 | 1–4 items/scheme; 154 total entries; 62 unique labels |
| `eligibility_rules_json` | 83 | 0 | 0 | 330 rules (1–20/scheme, avg 3.98) |
| `benefits_json` | 82 | 0 | 1 | 146 benefits; `null` on `MH-0001` |
| `required_documents_json` | 80 | 0 | 3 | 431 documents; `null` on `CEN-0004`, `CEN-0032`, `MH-0001` |
| `document_dependencies_json` | 0 | 0 | 83 | Unresearched across all 83 schemes (NOT verified empty) |
| `application_steps_json` | 83 | 0 | 0 | 183 steps; contiguous `step_order` 1..N for every scheme |

---

## 3. Eligibility Rules Analysis (330 Rules)

- **Unique `rule_id`:** 330/330 (0 missing, 0 duplicates). All follow `<scheme_id>-R...` prefix convention.
- **Logical structure:**
  - `group_logic`: `AND` (330/330)
  - `path_logic`: `OR` (330/330)
  - `mandatory`: `true` (330/330)
  - Schemes with multiple `eligibility_path_id` values: **12** (`CEN-0001`, `CEN-0005`, `CEN-0007`, `CEN-0011`, `CEN-0022`, `CEN-0029`, `CEN-0030`, `CEN-0031`, `MH-0007`, `MH-0010`, `MH-0012`, `MP-0008`). Notably `CEN-0029` uses `['A', 'A2', 'B', 'B2']`.
- **Operators:** `EQ` (191), `GTE` (48), `IN` (39), `LTE` (24), `BETWEEN` (21), `LT` (6), `GT` (1).
- **`expected_value` JSON types:** `bool` (96), `str` (95), `int` (79), `list` (60).
- **Alias parity:** `attribute != attribute_key`: **0**; `value != expected_value`: **0**.
- **Unique `attribute_key` values:** **110** (top: `age` 41, `domicile_state` 28, `nationality` 16, `marks_percent` 16, `education` 13, `applicant_type` 12, `social_category` 10).
- **`input_type` values:** `boolean`, `number`, `single_select`, `text`.
- **`unit` values:** `null`, `INR`, `percent`, `years`, `hectare`.
- **Key-set variation:** 4 distinct key sets (`source_section`: 48/330, `always_pass`/`skip_question`: 2/330 both `false` on `CEN-0043-R01` & `CEN-0045-R01`, `effective_to_period`: 1/330 `FY_2025_26` on `CEN-0045-R01`).
- **Per-rule `verification_status`:** `SOURCE_UNAVAILABLE` (239), `VERIFIED` (57), `NEEDS_REVIEW` (16), `CONFLICT_FOUND` (9), `PARTIALLY_VERIFIED` (9).
- **Hard evaluation gate (`eligibility_evaluation_allowed`):** **`false` for 330/330 rules.**

### 3.1 Rule URL & Provenance Safeguards

| Field / Value | Count |
|---|---:|
| Rules with valid HTTP(S) `source_reference_url` | 330 / 330 |
| `GENERIC_MYSCHEME_PORTAL_FALLBACK` (`https://www.myscheme.gov.in/`) | 272 |
| `EXISTING_RULE_REFERENCE` | 43 |
| `RULE_LEVEL_OFFICIAL_SOURCE` | 15 |
| `source_reference_url_is_rule_evidence = true` | 58 |
| `source_reference_url_is_rule_evidence = false` | 272 |
| Generic homepage erroneously marked as evidence | **0** |
| Empty or malformed `source_reference_url_entries` | **0** |
| `source_reference_status`: `UNVERIFIED_REFERENCE` / `VERIFIED` / `NEEDS_REVIEW` | 272 / 55 / 3 |

Non-fallback rule URL domains (58 rules): `lidcom.in` (12), `web.umang.gov.in` (8), `depwd.maharashtra.gov.in` (8), `www.merayuva.mp.gov.in` (6), `www.icar.gov.in` (5), `sjsa.maharashtra.gov.in` (5), `icar.gov.in` (4), `pmfby.gov.in` (3), `pmkisan.gov.in` (3), `cmhelpline.mp.gov.in` (2), `www.myscheme.gov.in` (2).

### 3.2 Rule Date Classifications (Mutually Exclusive)

| Category (`rule_date_estimates.json` `date_class`) | Count | Evaluation Safe? | Notes |
|---|---:|---|---|
| `EXACT_RULE_VERSION_DATE` (`effective_from` populated) | 15 | Subject to status/end-date check | Across 6 schemes (`CEN-0015`, `CEN-0022`, `CEN-0033`, `CEN-0034`, `CEN-0038`, `CEN-0045`) |
| `ESTIMATED_START_DATE` (`estimated_effective_from` populated) | 105 | **NO** (`is_verified=false`, `usable=false`) | 0 missing `source_url`; 0 marked usable |
| `PERIOD_ONLY` (`effective_from_period = KHARIF_2020`) | 3 | **NO** (no calendar day) | `CEN-0036-R01..R03` (PMFBY) |
| `NO_DATE_ESTIMATE` | 207 | **NO** | Insufficient basis |
| **Total** | **330** | | **Cross-consistency mismatches vs CSV: 0** |

- `effective_from` AND `estimated_effective_from` both populated: **0**.
- `effective_from_period` AND `estimated_effective_from` both populated: **0**.
- `effective_to` populated on any rule: **0** (`UNKNOWN`: 329, `GUIDELINE_PERIOD_ENDS_FY_2025_26_EXACT_DATE_NOT_STATED`: 1).
- `estimated_effective_from_confidence`: `LOW` (77), `VERY_LOW` (16), `MEDIUM` (8), `HIGH` (4 — see discrepancy §6.2).
- `temporal_validity_status`: `UNKNOWN_BLOCKED` (309), `START_DATE_KNOWN_END_DATE_UNKNOWN_CURRENT_CONTINUITY_NOT_ASSUMED` (14), `PERIOD_ONLY_CURRENT_STATE_CROP_SEASON_NOTIFICATION_REQUIRED` (3), `SCHEME_START_KNOWN_RULE_VERSION_START_UNKNOWN` (3), `START_KNOWN_GUIDELINE_PERIOD_2021_22_TO_2025_26_CURRENT_VERSION_NOT_ESTABLISHED` (1).

---

## 4. Benefits, Documents, Dependencies & Application Steps

| Entity | Count | Unique IDs | Prefix Check | Missing/Dup IDs | Verification Breakdown |
|---|---:|---:|---|---|---|
| Benefits | 146 | 146 | `<sid>-B*` (100%) | 0 / 0 | `SOURCE_UNAVAILABLE` 121, `VERIFIED` 19, `NEEDS_REVIEW` 3, `CONFLICT_FOUND` 2, `PARTIALLY_VERIFIED` 1 |
| Required Documents | 431 | 431 | `<sid>-D*` (100%) | 0 / 0 | `SOURCE_UNAVAILABLE` 405, `VERIFIED` 13, `PARTIALLY_VERIFIED` 9, `NEEDS_REVIEW` 4 |
| Document Dependencies | 0 | — | — | — | All 83 schemes have `document_dependencies_json = null` |
| Application Steps | 183 | 183 | `<sid>-S*` (100%) | 0 / 0 | `SOURCE_UNAVAILABLE` 150, `VERIFIED` 14, `PARTIALLY_VERIFIED` 14, `NEEDS_REVIEW` 3, `CONFLICT_FOUND` 2 |

- **Benefits:** `benefit_type` = `financial` (98), `subsidy` (16), `service` (14), `insurance` (9), `in_kind` (5), `loan` (3), `non_financial` (1). `frequency` = `null` (63), `monthly` (40), `one_time` (25), `annual` (17), `as approved` (1). `unit` = `INR` or `null`.
- **Required documents:** `mandatory = true` (397), `mandatory = false` (34 — all 34 have a `condition` string).
- **Application steps:** `step_id != item_id` mismatches = **0**. `step_order` missing = **0**. Non-contiguous `step_order` = **0**.

---

## 5. Standalone Evidence & Synthetic Fixture Files

### 5.1 `scheme_evidence.json`
- **Records:** **34** (exact match to the 34 CSV rows with non-empty `verification_source`).
- **Status parity:** `scheme_verification_status` matches CSV `verification_status` for 34/34 records (`PARTIALLY_VERIFIED`: 32, `CONFLICT_FOUND`: 2).
- **Nested `sources` entries:** 49 total.
- **Records with embedded `date_evidence` key:** 7.
- **`overall_eligibility_decision_allowed`:** `false` for 34/34.
- **`rule_component_evaluation_allowed`:** `false` for 34/34.

### 5.2 `scheme_date_evidence.json`
- **Records:** **62** official date events across **51** unique schemes (all valid `scheme_id` values; 32 schemes have 0 events).
- **`date_precision`:** `DAY` (38), `FINANCIAL_YEAR` (15), `AGRICULTURAL_SEASON` (4), `YEAR` (3), `MONTH` (2).
- **`can_populate_csv_effective_from`:** `true` (6: `CEN-0015`, `CEN-0022`, `CEN-0033`, `CEN-0034`, `CEN-0038`, `CEN-0045`), `false` (56).

### 5.3 `rule_date_estimates.json`
- **Records:** **330** (exact 1:1 `rule_id` match to CSV rules; 0 cross-consistency mismatches on `effective_from`, `estimated_effective_from`, `effective_from_period`).

### 5.4 `synthetic_personas.json`
- **Records:** **24** unique `profile_id` values (`is_synthetic = true` for 24/24).
- **States:** `MH` (13), `MP` (8), `KA` (1), `UP` (1), `null` (1).
- **`target_scheme_id`:** 100% valid references into CSV, covering 11 unique schemes (0 null).
- **`expected_eligibility_outcome`:** `UNKNOWN` for **24/24**.
- **`expected_profile_validation_outcome`:** `VALID` (18), `INCOMPLETE` (3), `CONFLICT` (2), `VALID_WITH_DECLINED_FIELD` (1).
- All 24 carry `follow_up_status = BLOCKED_UNVERIFIED_SCHEME_RULES`, `expected_document_checklist_status = NOT_ASSERTABLE_UNVERIFIED_DOCUMENT_REQUIREMENTS`.

### 5.5 `synthetic_rule_engine_tests.json`
- **Test schemes:** 4 (`TEST-AND-001`, `TEST-OR-001`, `TEST-BETWEEN-001`, `TEST-IN-001`) — all `TEST_ONLY`.
- **Test cases:** 14 (`MET`: 6, `UNMET`: 4, `UNKNOWN`: 4 — includes conflict handling case `TST-014`).
- **Operators tested:** `EQ`, `IN`, `GTE`, `LTE`, `BETWEEN` (5 of 7 real operators).

---

## 6. Discrepancies, Anomalies & Known Limitations (Recalculated Findings)

1. **Stale documentation in `data_dictionary.md`:** Claims `eligibility_evaluation_allowed` is `true` for 3 PM-KISAN (`CEN-0038`) rules and lists legacy `temporal_validity_status` names. **Actual V4.1 data:** `eligibility_evaluation_allowed = false` for all **330/330** rules, and `CEN-0038-R01..R03` are `NEEDS_REVIEW`.
2. **Misplaced exact rule-version dates in `estimated_effective_from` (4 rules):**
   - `CEN-0022-R03`, `CEN-0022-R04`, `CEN-0022-R05` (`2026-04-22`) and `CEN-0034-R03` (`2021-06-29`) store an exact guideline effective date inside `estimated_effective_from` with `precision = EXACT_OFFICIAL_RULE_VERSION_DATE` and `confidence = HIGH`, while `effective_from` is `null` and `is_verified = false` / `usable_for_evaluation = false`.
   - Similarly, `CEN-0022`'s CSV-level `effective_from` is blank even though `scheme_date_evidence.json` marks `can_populate_csv_effective_from = true` for `2026-04-22` (5 schemes have CSV `effective_from` vs 6 schemes with rule `effective_from`).
   - **Action:** Do not silently rewrite during import; preserve raw values and flag for upstream remediation.
3. **Stale `coverage_summary` in `scheme_date_evidence.json`:** Embedded summary claims 26 schemes with date events / 57 without (carried over from V3, matching `v3_validation.json`). The actual `records` array inside the same file has **62 records across 51 unique schemes** (32 without events).
4. **`VERIFIED` rules backed only by generic fallback URL (2 rules):** `MH-0012-R13` and `MH-0012-R20` (`annual_family_income LT 300000`) have `verification_status = VERIFIED`, yet `source_reference_url_role = GENERIC_MYSCHEME_PORTAL_FALLBACK`, `source_reference_url_is_rule_evidence = false`, `source_reference_status = UNVERIFIED_REFERENCE`. Backend must block these from authoritative evaluation until direct rule evidence is attached.
5. **Evidence-flagged rules still marked `NEEDS_REVIEW` (3 rules):** `CEN-0038-R01..R03` carry `source_reference_url_is_rule_evidence = true` (`RULE_LEVEL_OFFICIAL_SOURCE`, PM-KISAN `RevisedFAQ.pdf?v=1`) but `verification_status = NEEDS_REVIEW` and `source_reference_status = NEEDS_REVIEW`.
6. **Exact-date rules missing individual source URL (3 rules):** `CEN-0015-R03`, `CEN-0033-R01`, `CEN-0045-R01` have exact `effective_from` dates inherited at scheme level, yet `rule_date_estimates.json` `source_url = null`, rule `verification_status = NEEDS_REVIEW`, and `source_reference_url_role = GENERIC_MYSCHEME_PORTAL_FALLBACK`.
7. **Missing unit-test coverage for 2 operators:** `synthetic_rule_engine_tests.json` omits `LT` (used by 6 real rules) and `GT` (used by 1 real rule: `CEN-0027-R02`). Add synthetic tests in Phase 3+.
8. **Two non-HTTPS application URLs:** `CEN-0005` (`http://pgs.iasri.res.in`) and `CEN-0015` (`http://rlbs.icar.gov.in`).
9. **Dataset-wide coverage gaps (expected, must not be fabricated):**
   - 272/330 rules use the generic myScheme homepage navigation fallback (not evidence).
   - 207/330 rules have no defensible start date or estimate.
   - 0/83 schemes have `effective_to` dates; 0/83 have `document_dependencies`.
   - 3/83 Central schemes have `applicable_states_json = null` (unknown applicability, must NOT default to `["ALL"]`).
   - 1/83 scheme has `benefits_json = null` (`MH-0001`); 3/83 have `required_documents_json = null` (`CEN-0004`, `CEN-0032`, `MH-0001`).
   - 49/83 schemes have no record in `scheme_evidence.json` (`SOURCE_UNAVAILABLE`).
   - 2/83 schemes have active source conflicts (`MH-0001`, `MH-0013`).
   - 0/83 schemes are eligible for authoritative overall eligibility decisions.
10. **Validation JSON snapshot note:** `v4_validation.json` matches all recalculated V4.1 counts (`83`, `330`, `58`, `272`, `15`, `105`, `3`, `207`, `183`, `0` errors), though its own `zip_integrity` field still reads `"PENDING_FINAL_ARCHIVE"` (we independently verified CRC PASS).
