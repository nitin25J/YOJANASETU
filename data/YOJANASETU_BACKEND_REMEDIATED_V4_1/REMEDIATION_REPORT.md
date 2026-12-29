# YOJANASETU Backend Dataset Remediation — V4.1

**Generated:** 2026-12-28  
**Scope:** 83 schemes, 330 eligibility rules, 183 application steps.  
**Purpose:** Complete rule URL coverage using transparent fallbacks and add source-traceable estimated start dates without presenting estimates as verified dates.

## 1. Rule-level URL coverage

| Measure | Count |
|---|---:|
| Eligibility rules | 330 |
| Rules with `source_reference_url` populated | 330 |
| Rules with direct/previously established rule-reference evidence flag | 58 |
| Rules using generic myScheme homepage fallback | 272 |
| Rules missing a URL | 0 |

For 272 rules without an individual-rule source URL, `https://www.myscheme.gov.in/` is attached in `source_reference_url` as the user-requested generic portal fallback. It is marked:
- `source_reference_url_role = GENERIC_MYSCHEME_PORTAL_FALLBACK`
- `source_reference_url_is_rule_evidence = false`
- `source_reference_status = UNVERIFIED_REFERENCE`

**This homepage is not evidence for the individual eligibility rule.** It is supplied so the UI/backend has a navigation destination. It must not be shown as proof of the rule. The scheme-specific detail URL is retained separately where available. The 58 evidence-flagged references remain subject to their individual component verification status.

## 2. Rule start-date coverage

The 330 rules are classified into mutually exclusive date categories:

| Date category | Rules | Meaning |
|---|---:|---|
| Exact rule/guideline-version `effective_from` | 15 | Exact source-stated rule-version start date |
| Estimated calendar start date | 105 | Proxy derived from official scheme/mission/programme launch, start period, or financial-year evidence; non-authoritative |
| Period-only start | 3 | Source-stated period such as `KHARIF_2020`; no calendar day inferred |
| No defensible date estimate | 207 | No date estimate added due to insufficient basis |
| **Total** | **330** | |

Every estimated calendar date has its source URL, basis, precision, confidence and explanatory note in `eligibility_rules_json` and `rule_date_estimates.json`.

Estimated dates are stored separately in `estimated_effective_from`. They do not overwrite exact `effective_from`. For the 15 exact-date rules, the duplicate estimate field is null. For the three PMFBY period-only rules, the calendar estimate is null and `effective_from_period=KHARIF_2020` remains the period marker. No false calendar day is assigned to that seasonal period.

All estimates have:
- `estimated_effective_from_is_verified = false`
- `estimated_effective_from_usable_for_evaluation = false`

**Do not use estimated dates for eligibility evaluation, version selection, or claims that a rule is currently active.**

## 3. Examples of date evidence and estimate handling

Official-source research supports some scheme/mission/programme start events or guideline periods, but these do not necessarily establish the current eligibility rule version:
- NMAET component implementation began with effect from 1 April 2014; this is used only as a medium-confidence programme implementation proxy for relevant components. Source: [PIB release](https://www.pib.gov.in/newsite/PrintRelease.aspx?lang=2&reg=48&relid=106508).
- PMFBY revamped operational guidelines apply from Kharif 2020; this is retained as a period-only start rather than an invented day. Source: [PMFBY operational guidelines](https://pmfby.gov.in/pdf/Revamped%20OGs_Final.pdf).
- Namo Drone Didi was approved for 2023-24 to 2025-26; the FY boundary is only an estimate and does not confirm validity after that period. Source: [PIB release](https://pib.gov.in/PressReleasePage.aspx?PRID=1985096).
- Student READY is documented as introduced/implemented from 2016-17; the FY boundary is a low-confidence proxy, not an exact rule date. Source: [ICAR Agricultural Education Division](https://icar.org.in/index.php/en/agricultural-education-division/human-resources-development-hrd).
- Sahakar Mitra was announced as launched on 11 June 2020; this is a scheme launch event, not automatically the effective date of every eligibility rule. Source: [PIB release](https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=1631125&lang=2&reg=48).
- SMAM is described as implemented from 2014-15; the FY boundary is an estimate. Source: [PIB release](https://www.pib.gov.in/newsite/PrintRelease.aspx?lang=2&reg=48&relid=124567).

Full per-scheme events and rule-level date metadata are provided in `scheme_date_evidence.json` and `rule_date_estimates.json`.

## 4. Corrections to date metadata

- Removed duplicate `estimated_effective_from` values from the 15 rules that already have exact `effective_from` dates.
- Removed an incorrect calendar proxy from the three PMFBY rules. Their source-supported `KHARIF_2020` period is retained without a fabricated day.
- Kept scheme launch dates, programme start dates, Government Resolution dates, portal-page dates and rule-version effective dates semantically separate.
- End dates are out of scope for this revision, as requested. No `effective_to` date has been added.

## 5. Application-step integrity

- Application steps: 183.
- Missing `step_id`: 0.
- Duplicate `step_id`: 0.
- `step_id` remains canonical; `item_id` is retained as a compatibility alias.

## 6. Data integrity validation

| Check | Result |
|---|---:|
| Schemes | 83 |
| Unique scheme IDs | 83 |
| Duplicate scheme IDs | 0 |
| CSV schema | 28 columns in each of 3 files |
| Eligibility rules | 330 |
| Rules with URL | 330 |
| Rules with direct/evidence flag | 58 |
| Generic homepage fallback URLs | 272 |
| Exact rule-version dates | 15 |
| Estimated calendar dates | 105 |
| Period-only start markers | 3 |
| Rules without date estimates | 207 |
| Application steps | 183 |
| Missing/duplicate step IDs | 0 / 0 |
| Invalid JSON fields | 0 |
| Estimated dates allowed for evaluation | 0 |

## 7. Important backend instructions

1. `source_reference_url_is_rule_evidence=false` means the URL is navigation only.
2. The generic myScheme homepage must never be rendered as proof of an individual rule.
3. The 105 estimated calendar dates are approximate and not usable for rule evaluation.
4. The three period-only starts are not day-level dates.
5. Rules with no defensible date estimate remain null.
6. Do not infer validity from a missing end date.
7. Eligibility decisions must remain gated by individual rule evidence, verification state and current applicability. Scheme-level eligibility decisions remain disabled for all 83 schemes.
8. Preserve all 28 columns, the 83 scheme IDs and the JSONB structures.

## 8. Remaining limitations

- 272 rules have a generic portal fallback rather than direct rule-level evidence.
- 207 rules have no defensible estimated start date.
- The date estimates describe scheme/programme or policy milestones where noted; they do not prove the current rule version.
- Official end dates are not researched in this revision.
- Scheme-wide eligibility evaluation remains disabled until the required rule-level evidence and current applicability are established.
