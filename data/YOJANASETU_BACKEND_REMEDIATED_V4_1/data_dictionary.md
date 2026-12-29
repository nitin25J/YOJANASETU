# YOJANASETU Backend Data Dictionary (28-column schema)

**Remediated:** 2026-12-27. Three regional files retain the same 28 columns.

## JSON null versus empty arrays

- JSON `null` means the information is unknown, unavailable, or not researched.
- JSON `[]` means the relevant collection was reviewed and an authoritative source confirms there are no entries. Do not infer this from a blank cell.
- A populated JSON array contains structured entries. Every rule/benefit/document/application-step object has a `verification_status`; use that component status, not merely the scheme-level status.
- `document_dependencies_json` is `null` for all 83 schemes in this handoff because no prerequisite relationships were verified. No `NOT_RESEARCHED` pseudo-dependency remains.

## Verification status

Scheme-level `verification_status` values used in this handoff: `SOURCE_UNAVAILABLE`, `PARTIALLY_VERIFIED`, `CONFLICT_FOUND`. Component-level JSON values may additionally use `VERIFIED`, `PARTIALLY_VERIFIED`, `SOURCE_UNAVAILABLE`, `NEEDS_REVIEW`, `CONFLICT_FOUND`.

`scheme_status` is separate from verification status. Allowed values: `ACTIVE`, `INACTIVE`, `DISCONTINUED`, `TEMPORARILY_SUSPENDED`, `UNKNOWN`. A scheme page existing online does not prove it is active. The previous ACTIVE/INACTIVE labels were reset to `UNKNOWN` unless a current official operational portal/status was located in this review.

`data_completeness_status` is one of `CATALOGUE_ONLY`, `PARTIALLY_VERIFIED`, `NEEDS_REVIEW`. No scheme is classified as fully `VERIFIED` or rule-ready.

## Eligibility evaluation gate

The backend must evaluate a condition only when that individual rule has `verification_status = VERIFIED`, its current applicability is established, and a valid rule-version date window is available. If any mandatory fact/rule/date is unverified or conflicting, return `UNKNOWN` or catalogue-only; do not turn it into `MET` or `UNMET`. Scheme-level `PARTIALLY_VERIFIED` is not enough to run the complete rule set.

## 28 fields

| # | Field | Type | Meaning |
|---:|---|---|---|
| 1 | `scheme_id` | string | Stable unique ID. |
| 2 | `scheme_name` | string | Scheme title as catalogued. |
| 3 | `government_level` | enum | `CENTRAL` or `STATE`. |
| 4 | `owner_state_code` | string/null | Blank for Central; `MH` or `MP` for state records. |
| 5 | `applicable_states_json` | JSONB | State applicability; `null` means unknown, `[]` means verified none (not used here). |
| 6 | `scheme_category` | string | Scheme category. |
| 7 | `implementing_ministry_department` | string | Ministry/department. |
| 8 | `description` | string | Descriptive summary; treat as unverified unless source-backed. |
| 9 | `beneficiary_groups_json` | JSONB | Beneficiary groups. |
| 10 | `scheme_status` | enum | Current government scheme status, independent of data verification. |
| 11 | `rule_version` | string | Version identifier. |
| 12 | `effective_from` | date/null | Effective start of this rule version, not scheme launch date. |
| 13 | `effective_to` | date/null | Effective end of this rule version. |
| 14 | `eligibility_rules_json` | JSONB | Rule list with `rule_id`, `attribute_key`, operator, expected value, AND/OR grouping, question metadata, `verification_status`, source metadata. |
| 15 | `benefits_json` | JSONB/null | Structured benefits and per-item verification. |
| 16 | `required_documents_json` | JSONB/null | Required/conditional documents and per-item verification. |
| 17 | `document_dependencies_json` | JSONB/null | Verified prerequisite edges only; null in this handoff. |
| 18 | `application_steps_json` | JSONB | Ordered steps and per-step verification status. |
| 19 | `official_information_url` | URL/string | Candidate scheme information page; not automatically a verified source. |
| 20 | `official_guidelines_url` | URL/string | Official guideline/notification link, where established. |
| 21 | `official_application_url` | URL/string | Official application destination only; blank when no direct destination is established. |
| 22 | `last_verified_at` | date/null | Last date factual components were checked against official sources. |
| 23 | `data_completeness_status` | enum | `CATALOGUE_ONLY`, `PARTIALLY_VERIFIED`, `NEEDS_REVIEW`. |
| 24 | `verification_status` | enum | Scheme-level evidence status. |
| 25 | `verification_source` | string/null | Official source actually checked, not merely a candidate source. |
| 26 | `verification_source_url` | URL/null | Official source actually checked. |
| 27 | `verification_checked_at` | date/null | Date of manual source check. |
| 28 | `verification_notes` | string | Verified components, conflicts and unresolved components. |

## Stable nested identifiers

- Eligibility rules: `rule_id` (scheme ID + ordinal).
- Benefits: `item_id` with `B` prefix.
- Documents: `item_id` with `D` prefix.
- Application steps: `item_id` with `S` prefix.

## Evidence register

`scheme_evidence.json` is an import fixture for a PostgreSQL evidence table. It records scheme-level sources and explicitly separated verified/unresolved components. Nested items also carry item-level source metadata where checked.


## Nested eligibility rule fields added for backend safety
- `source_reference_url`: One rule-specific official URL, or JSON null when no single supporting source is established.
- `source_reference_urls`: Array of rule-specific official source URLs; may contain multiple URLs for a documented conflict.
- `source_reference_status`: `VERIFIED`, `CONFLICT_FOUND`, `NEEDS_REVIEW`, `NOT_STATED_IN_SOURCE`, or `SOURCE_UNAVAILABLE`.
- `effective_from` / `effective_to`: ISO dates for this rule-version only; null if unknown.
- `effective_from_period`: For non-day precision windows such as `KHARIF_2020`; do not parse this as a date.
- `effective_to_status`: `NOT_STATED_IN_SOURCE` or `UNKNOWN`; null end date must not be treated as perpetual validity.
- `temporal_validity_status`: `START_DATE_CONFIRMED_END_DATE_NOT_STATED`, `SEASONAL_PERIOD_ONLY_CURRENT_CROP_STATE_NOTIFICATION_REQUIRED`, or `UNKNOWN_BLOCKED`.
- `eligibility_evaluation_allowed`: Boolean hard gate. It is true only for the PM-KISAN rules individually verified and date-aligned in this package; all other rules remain false pending verification/current applicability.

## Application-step identifiers
- `step_id` is the canonical application-step identifier.
- `item_id` is retained as a compatibility alias. Both fields must be stable and unique within the scheme.

## Scheme-level eligibility gate
`scheme_evidence.json` includes `overall_eligibility_decision_allowed`. It is false for all 83 schemes in this package. Individual rule checks must never be converted into an overall eligible/ineligible decision while this flag is false. The current package only enables three individual PM-KISAN conditions for component-level checking.


## Rule-level source URL and date metadata (nested in `eligibility_rules_json`)

Every one of the 330 eligibility rules has a populated URL field. The URL role must be checked before it is displayed as evidence.

- `source_reference_url`: Direct rule-level source when established; otherwise the requested generic myScheme homepage fallback.
- `source_reference_urls`: Array of available rule-level or fallback URLs.
- `scheme_detail_url`: Scheme-specific myScheme page for navigation where available.
- `source_reference_url_role`: `RULE_LEVEL_OFFICIAL_SOURCE`, `EXISTING_RULE_REFERENCE`, or `GENERIC_MYSCHEME_PORTAL_FALLBACK`.
- `source_reference_url_is_rule_evidence`: Boolean. True only for the 58 rule references tagged as individual-rule evidence; false for all 272 generic homepage fallbacks.
- `source_reference_status`: Component-level evidence status.
- `source_reference_url_entries`: URL-level role/evidence array for safe frontend citation behaviour.

**Critical:** `https://www.myscheme.gov.in/` is a generic directory/homepage fallback. It is not source evidence for an individual eligibility rule. It may be rendered as a portal navigation link but must never be cited as proof of a rule.

## Rule start-date fields

- `effective_from`: Exact source-supported effective start of the specific rule/guideline version. There are 15 rules with exact values.
- `estimated_effective_from`: Non-authoritative calendar-date proxy. There are 105 rules with estimates. This field must never be used to determine current rule applicability or unlock eligibility evaluation.
- `effective_from_period`: Source-stated season/financial-year period without a calendar day. There are 3 PMFBY rules with `KHARIF_2020`.
- `estimated_effective_from_precision`: Describes precision such as `YEAR_START_PROXY`, `FINANCIAL_YEAR_BOUNDARY_PROXY`, `GOVERNMENT_DECISION_DATE_PROXY`, or `SOURCE_STATED_DAY_OR_SCHEME_DATE_PROXY`.
- `estimated_effective_from_basis`: Explains what the estimate represents (scheme launch, programme start, mission implementation, or similar event).
- `estimated_effective_from_source_url`: Official source used for the estimate.
- `estimated_effective_from_confidence`: Confidence label for the estimate, not an evaluation confidence score.
- `estimated_effective_from_is_verified`: False for estimates.
- `estimated_effective_from_usable_for_evaluation`: Always false.

Date coverage is mutually exclusive: 15 exact rule-version dates, 105 estimated calendar dates, 3 period-only dates, and 207 rules with no defensible date estimate. The 15 exact dates are stored only in `effective_from`, not duplicated as estimates. The PMFBY period-only entries do not receive invented calendar dates.

`effective_to` is out of scope for this revision and remains null. A missing end date must not be interpreted as perpetual validity.

## Backend evaluation gate

A rule is eligible for actual eligibility evaluation only if its individual source evidence, verification status and current applicability are established. A generic myScheme homepage fallback or estimated date never satisfies these conditions. All estimated dates are blocked from evaluation. Overall scheme-level eligibility decisions remain disabled for all 83 schemes in this handoff.
