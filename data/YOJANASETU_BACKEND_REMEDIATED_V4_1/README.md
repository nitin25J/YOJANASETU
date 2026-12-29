# YOJANASETU Backend Data Handoff — Remediated V4.1

## Contents
- `central_schemes.csv` — 54 Central Government schemes, 28 columns.
- `maharashtra_schemes.csv` — 19 Maharashtra schemes, 28 columns.
- `madhya_pradesh_schemes.csv` — 10 Madhya Pradesh schemes, 28 columns.
- `synthetic_personas.json` — 24 synthetic profile-validation personas.
- `synthetic_rule_engine_tests.json` — 14 independent `TEST_ONLY` rule-engine cases.
- `scheme_evidence.json` — scheme-level evidence register.
- `scheme_date_evidence.json` — scheme-level date events with source and date semantics.
- `rule_date_estimates.json` — date classification and estimate metadata for all 330 rules.
- `data_dictionary.md` — backend field definitions.
- `REMEDIATION_REPORT.md` — V4.1 corrections and outstanding limitations.
- `v3_validation.json` — preserved prior validation snapshot.
- `v4_validation.json` — V4.1 validation results.

## Rule URL behaviour
Every eligibility rule has `source_reference_url` populated (330/330). For rules without a direct individual-rule source, the requested URL `https://www.myscheme.gov.in/` is attached as a generic portal fallback (272/330). The remaining 58 rules retain a direct or previously established rule-reference URL.

**Important:** The generic myScheme homepage is a navigation fallback, not evidence for an individual eligibility condition. It is marked `source_reference_url_is_rule_evidence=false`. The 58 evidence-marked links are not automatically a guarantee that all elements of those rules have been independently reviewed; the per-rule status must still be checked. A UI must never display the homepage as proof of a rule.

Use:
- `source_reference_url_role`
- `source_reference_url_is_rule_evidence`
- `source_reference_status`
- `source_reference_url_entries`

to distinguish evidence from navigation.

## Date semantics
The package separates:
- `effective_from`: exact, source-supported start of a specific rule/guideline version (15 rules).
- `estimated_effective_from`: a non-authoritative calendar-date proxy (105 rules). Every estimate has its basis, precision, confidence and source URL.
- `effective_from_period`: source-stated season/financial-year period only (3 rules; e.g. `KHARIF_2020`), without manufacturing an exact calendar day.
- No defensible date estimate recorded (207 rules).

There are 15 exact rule-version dates, 105 estimated calendar start dates, 3 period-only starts and 207 rules without a date estimate. These categories are mutually exclusive and total 330 rules.

Estimated dates are not exact rule effective dates. They never overwrite `effective_from`, are not verified rule-version start dates, and must never be used by the backend to decide current rule applicability or unlock eligibility evaluation.

End dates are out of scope for this revision, as requested. Do not treat missing `effective_to` as perpetual validity.

## Backend safety
1. JSON `null` means unknown/not researched.
2. JSON `[]` means an authoritative source confirms the collection is empty.
3. `document_dependencies_json=null` does not mean there are no dependencies.
4. A generic myScheme homepage fallback is not rule evidence.
5. An estimated date is not an exact rule-version date and is never usable for eligibility evaluation.
6. Only individually verified rules with established current applicability may be evaluated.
7. Scheme-level eligibility decisions remain disabled for all 83 schemes in this handoff.
8. Conflicting, incomplete or date-uncertain conditions remain gated.

## Database import
Import the three CSVs into one PostgreSQL `schemes` table using `(scheme_id, rule_version)` as the unique key. Parse all `*_json` columns as JSONB. Import the JSON evidence registers and test fixtures separately. Preserve all 28 CSV columns and nested JSON fields.
