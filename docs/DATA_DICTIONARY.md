# YOJANASETU — V4.1 Data Dictionary (Authoritative Local Reference)

This document consolidates the verified field definitions of the V4.1 dataset based on independent inspection of all 13 extracted files in `data/YOJANASETU_BACKEND_REMEDIATED_V4_1/`. Where the upstream `data_dictionary.md` differs from actual V4.1 data, the **actual dataset values** are noted explicitly.

---

## 1. Global Semantics

- **JSON `null` vs `[]`:**
  - `null` = unknown, unavailable, or not researched.
  - `[]` = authoritatively confirmed empty collection (not used in V4.1).
- **Scheme-level vs component-level verification:** Never infer a rule, benefit, document, or step is verified from scheme-level `PARTIALLY_VERIFIED`. Always inspect the component's own `verification_status`.
- **Scheme operational status vs data verification:** `scheme_status` (`ACTIVE`/`INACTIVE`/`DISCONTINUED`/`TEMPORARILY_SUSPENDED`/`UNKNOWN`) is independent of `verification_status`.
- **Evaluation gate (actual V4.1 state):**
  - `overall_eligibility_decision_allowed = false` for **34/34** evidence records (and disabled across all **83/83** schemes).
  - `eligibility_evaluation_allowed = false` for **330/330** rules. *(Note: upstream `data_dictionary.md` still contains stale text mentioning 3 PM-KISAN rules as `true` — actual V4.1 data has all 330 as `false`.)*
- **End dates:** Out of scope in V4.1 (`effective_to` is null/empty for all 83 schemes and 330 rules). Never interpret missing `effective_to` as perpetual validity.

---

## 2. Scheme CSV Schema (28 Columns — Identical in All 3 Files)

| # | Column | CSV / DB Type | Allowed / Observed Values | Nullable | Meaning |
|---:|---|---|---|---|---|
| 1 | `scheme_id` | `TEXT` | `CEN-0001..0054`, `MH-0001..0019`, `MP-0001..0010` | No | Stable unique scheme identifier |
| 2 | `scheme_name` | `TEXT` | Free text | No | Catalogued scheme title |
| 3 | `government_level` | `TEXT` (enum) | `CENTRAL` (54), `STATE` (29) | No | Issuing level of government |
| 4 | `owner_state_code` | `TEXT` | `MH` (19), `MP` (10), empty for Central (54) | Yes | State owner code |
| 5 | `applicable_states_json` | `JSONB` | `["ALL"]` (51), `["MH"]` (19), `["MP"]` (10), `null` (3) | Yes | State applicability; `null` = unknown |
| 6 | `scheme_category` | `TEXT` | 10 categories (`agriculture`, `education`, etc.) | No | Catalogue classification |
| 7 | `implementing_ministry_department` | `TEXT` | Free text | No | Responsible ministry/department |
| 8 | `description` | `TEXT` | Free text | No | Summary (unverified unless source-backed) |
| 9 | `beneficiary_groups_json` | `JSONB` | Array of 1–4 strings (62 unique labels) | No | Target beneficiary labels |
| 10 | `scheme_status` | `TEXT` (enum) | `UNKNOWN` (79), `ACTIVE` (4) | No | Government operational status |
| 11 | `rule_version` | `TEXT` | `v1` (76), `v2` (7) | No | Rule-set version key |
| 12 | `effective_from` | `DATE` | ISO date (5 populated, 78 empty) | Yes | Exact start of rule version |
| 13 | `effective_to` | `DATE` | Empty for all 83 | Yes | Rule-version end date (out of scope) |
| 14 | `eligibility_rules_json` | `JSONB` | Array of rule objects (330 total) | No | Structured eligibility conditions |
| 15 | `benefits_json` | `JSONB` | Array of benefit objects (146) or `null` (1) | Yes | Structured scheme benefits |
| 16 | `required_documents_json` | `JSONB` | Array of doc objects (431) or `null` (3) | Yes | Required & conditional documents |
| 17 | `document_dependencies_json` | `JSONB` | `null` for all 83 | Yes | Verified prerequisite edges only |
| 18 | `application_steps_json` | `JSONB` | Array of step objects (183 total) | No | Ordered application steps |
| 19 | `official_information_url` | `TEXT` (URL) | 83/83 (`www.myscheme.gov.in`) | Yes | Candidate portal page (not auto-verified) |
| 20 | `official_guidelines_url` | `TEXT` (URL) | 26 populated, 57 empty | Yes | Official guideline/circular link |
| 21 | `official_application_url` | `TEXT` (URL) | 21 populated (2 `http://`), 62 empty | Yes | Direct application URL |
| 22 | `last_verified_at` | `DATE` | 22 populated, 61 empty | Yes | Last factual component verification date |
| 23 | `data_completeness_status` | `TEXT` (enum) | `CATALOGUE_ONLY` (57), `PARTIALLY_VERIFIED` (17), `NEEDS_REVIEW` (9) | No | Completeness rating |
| 24 | `verification_status` | `TEXT` (enum) | `SOURCE_UNAVAILABLE` (49), `PARTIALLY_VERIFIED` (32), `CONFLICT_FOUND` (2) | No | Scheme-level verification status |
| 25 | `verification_source` | `TEXT` | 34 populated, 49 empty | Yes | Official source actually checked |
| 26 | `verification_source_url` | `TEXT` (URL) | 34 populated, 49 empty | Yes | URL of checked source |
| 27 | `verification_checked_at` | `DATE` | 34 populated, 49 empty | Yes | Date of manual check |
| 28 | `verification_notes` | `TEXT` | Free text (83/83) | No | Verified, conflicting, and unresolved notes |

---

## 3. Nested JSON Structures

### 3.1 `eligibility_rules_json[]` (330 objects)

| Field | Type | Presence | Notes |
|---|---|---|---|
| `rule_id` | string | 330/330 | Unique `<scheme_id>-Rnn` |
| `eligibility_path_id` | string | 330/330 | Alternative path ID (e.g. `A`, `B`, `C`, `A2`, `B2`) |
| `rule_group` | string | 330/330 | Group ID within a path (`G1`, `G2`, etc.) |
| `group_logic` | enum | 330/330 | `AND` (all 330) |
| `path_logic` | enum | 330/330 | `OR` (all 330) |
| `attribute` / `attribute_key` | string | 330/330 | Canonical citizen fact key (110 unique; identical pair) |
| `operator` | enum | 330/330 | `EQ`, `IN`, `GTE`, `LTE`, `BETWEEN`, `LT`, `GT` |
| `expected_value` / `value` | `str\|int\|bool\|list` | 330/330 | Expected threshold/set (identical pair) |
| `mandatory` | bool | 330/330 | `true` for all 330 |
| `input_type` | enum | 330/330 | `boolean`, `number`, `single_select`, `text` |
| `unit` | `string\|null` | 330/330 | `null`, `INR`, `percent`, `years`, `hectare` |
| `options` | `list\|null` | 330/330 | Allowed options for `single_select` |
| `question_text`, `help_text`, `plain_language` | string | 330/330 | Citizen-facing prompts & explanations |
| `always_pass`, `skip_question` | bool | 2/330 | Optional flags (`CEN-0043-R01`, `CEN-0045-R01`; all `false`) |
| `verification_status` | enum | 330/330 | `SOURCE_UNAVAILABLE` (239), `VERIFIED` (57), `NEEDS_REVIEW` (16), `CONFLICT_FOUND` (9), `PARTIALLY_VERIFIED` (9) |
| `eligibility_evaluation_allowed` | bool | 330/330 | Hard gate (`false` for all 330 in V4.1) |
| `source_reference` | string | 330/330 | Human-readable source label |
| `source_section` | string | 48/330 | Section/clause citation when available |
| `source_reference_url` | string (URL) | 330/330 | Direct URL (58) or myScheme homepage fallback (272) |
| `source_reference_urls` | string[] | 330/330 | Array of source/fallback URLs |
| `source_reference_fallback_url` | `string\|null` | 330/330 | Navigation fallback reference |
| `scheme_detail_url` | `string\|null` | 330/330 | Scheme-specific myScheme page when available |
| `source_reference_url_role` | enum | 330/330 | `GENERIC_MYSCHEME_PORTAL_FALLBACK` (272), `EXISTING_RULE_REFERENCE` (43), `RULE_LEVEL_OFFICIAL_SOURCE` (15) |
| `source_reference_url_is_rule_evidence` | bool | 330/330 | `true` (58) / `false` (272 — NEVER display as proof) |
| `source_reference_status` | enum | 330/330 | `UNVERIFIED_REFERENCE` (272), `VERIFIED` (55), `NEEDS_REVIEW` (3) |
| `source_reference_url_entries` | object[] | 330/330 | Per-URL role & `is_rule_evidence` metadata |
| `source_reference_notes` | string | 330/330 | Citation caveats |
| `effective_from` | `date\|null` | 330/330 | Exact source-supported start (15 rules) |
| `effective_from_period` | `string\|null` | 330/330 | Non-day period (`KHARIF_2020`, 3 rules) |
| `effective_to` | `date\|null` | 330/330 | Always `null` in V4.1 |
| `effective_to_period` | string | 1/330 | `FY_2025_26` (`CEN-0045-R01`) |
| `effective_to_status` | string | 330/330 | `UNKNOWN` (329), `GUIDELINE_PERIOD_ENDS_FY_2025_26_EXACT_DATE_NOT_STATED` (1) |
| `temporal_validity_status` | string | 330/330 | Actual values: `UNKNOWN_BLOCKED` (309), `START_DATE_KNOWN_END_DATE_UNKNOWN_CURRENT_CONTINUITY_NOT_ASSUMED` (14), `PERIOD_ONLY_CURRENT_STATE_CROP_SEASON_NOTIFICATION_REQUIRED` (3), `SCHEME_START_KNOWN_RULE_VERSION_START_UNKNOWN` (3), `START_KNOWN_GUIDELINE_PERIOD_2021_22_TO_2025_26_CURRENT_VERSION_NOT_ESTABLISHED` (1) |
| `estimated_effective_from` | `date\|null` | 330/330 | Non-authoritative proxy (105 rules) |
| `estimated_effective_from_precision` | `string\|null` | 330/330 | e.g. `YEAR_START_PROXY`, `FINANCIAL_YEAR_BOUNDARY_PROXY`, `EXACT_OFFICIAL_RULE_VERSION_DATE` (anomaly on 4 rules) |
| `estimated_effective_from_basis` | `string\|null` | 330/330 | Milestone type |
| `estimated_effective_from_confidence` | `string\|null` | 330/330 | `VERY_LOW`, `LOW`, `MEDIUM`, `HIGH` |
| `estimated_effective_from_source_url` | `string\|null` | 330/330 | Source URL for estimate (0 missing on estimated rows) |
| `estimated_effective_from_is_verified` | bool | 330/330 | Always `false` for estimates |
| `estimated_effective_from_usable_for_evaluation` | bool | 330/330 | Always `false` |
| `estimated_effective_from_notes` | `string\|null` | 330/330 | Explanatory note |

### 3.2 `benefits_json[]` (146 objects)
- `item_id` (`<sid>-Bnn`), `benefit_type`, `title`, `description`, `amount`, `unit` (`INR`/`null`), `frequency`, `verification_status`.
- Optional provenance: `source_url` (25), `source_title` (20), `source_section` (20), `checked_on` (6).

### 3.3 `required_documents_json[]` (431 objects)
- `item_id` (`<sid>-Dnn`), `document_name`, `mandatory` (`bool`), `condition` (populated for all 34 conditional docs), `notes`, `verification_status`.
- Optional provenance: `source_url` (32), `source_title` (22), `source_section` (22).

### 3.4 `application_steps_json[]` (183 objects)
- `step_id` (canonical, `<sid>-Snn`), `item_id` (identical compatibility alias), `step_order` (1..N contiguous), `step`, `title`, `instructions`, `portal_name`, `url`, `offline_option`, `verification_status`.
- Optional provenance: `source_url` (28), `source_title` (28), `source_section` (28).

---

## 4. Standalone JSON Files

### 4.1 `scheme_evidence.json` (JSON array, 34 records)
Keys: `scheme_id`, `scheme_verification_status` *(note: NOT `verification_status`)*, `checked_at`, `sources` (array of `{source_url, source_title, source_section, accessed_at, source_type}`), `verified_components` (array), `unresolved_components` (array), `review_notes`, `overall_eligibility_decision_allowed` (all `false`), `overall_eligibility_block_reason`, `rule_component_evaluation_allowed` (all `false`), `rule_component_evaluation_note`, and optional `date_evidence` (7/34 records).

### 4.2 `scheme_date_evidence.json` (JSON object; `records[]` has 62 records)
Top keys: `generated_at`, `date_semantics`, `records`, `coverage_summary` *(stale V3 summary — ignore and recompute from `records`)*.  
Record keys: `scheme_id`, `date_type`, `date_value`, `date_precision` (`DAY`, `MONTH`, `YEAR`, `FINANCIAL_YEAR`, `AGRICULTURAL_SEASON`), `rule_version_effective_from`, `rule_version_effective_to`, `can_populate_csv_effective_from`, `source_url`, `source_title`, `source_section`, `source_statement`, `date_note`; optional: `accessed_at`, `estimated_rule_start_date`, `estimate_precision`, `estimate_confidence`, `estimate_usable_for_eligibility`.

### 4.3 `rule_date_estimates.json` (JSON object; `rules[]` has 330 records)
Top keys: `generated_at`, `semantics`, `counts`, `rules`.  
Record keys: `scheme_id`, `scheme_name`, `rule_id`, `date_class` (`EXACT_RULE_VERSION_DATE`, `ESTIMATED_START_DATE`, `PERIOD_ONLY`, `NO_DATE_ESTIMATE`), `effective_from`, `estimated_effective_from`, `effective_from_period`, `precision`, `basis`, `confidence`, `source_url`, `is_verified`, `usable_for_evaluation`, `notes`.

### 4.4 `synthetic_personas.json` (JSON array, 24 records)
Identifier key: **`profile_id`** (`SYN-001..SYN-024`, NOT `persona_id`).  
Core profile fields: `is_synthetic`, `scenario_type`, `state`, `district`, `age`, `gender`, `marital_status`, `occupation`, `annual_family_income`, `education_level`, `household_size`, `disability`, `social_category`, optional `owns_agricultural_land`, `disability_percentage`, `date_of_birth`.  
Expectation fields: `target_scheme_id`, `expected_eligibility_outcome` (all `UNKNOWN`), `expected_profile_validation_outcome` (`VALID`/`INCOMPLETE`/`CONFLICT`/`VALID_WITH_DECLINED_FIELD`), `expected_missing_fields`, `expected_follow_up_questions`, `expected_scheme_follow_up_questions`, `expected_profile_validation_questions`, `expected_document_checklist`, `expected_document_checklist_status`, `follow_up_status`, `eligibility_test_scope`, `document_test_scope`, `no_reprompt_fields`, `candidate_scheme_fields_not_asked`, `expected_note`.

### 4.5 `synthetic_rule_engine_tests.json` (JSON object)
Top keys: `fixture_name`, `is_synthetic`, `warning`, `test_schemes` (4 `TEST_ONLY` schemes), `cases` (14 test cases with `test_case_id`, `test_scheme_id`, `profile`, `expected_outcome` in `{MET, UNMET, UNKNOWN}`, `purpose`).
