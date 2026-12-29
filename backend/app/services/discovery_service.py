"""Deterministic, explainable, catalogue-only scheme discovery & relevance ranking.

STRICT SAFETY GUARANTEES:
- NEVER inspects or executes eligibility_rules_json thresholds.
- NEVER computes or exposes eligibility percentages or probability scores.
- NEVER marks any citizen eligible or ineligible.
- NEVER removes a geographically applicable scheme because metadata is incomplete.
- ALWAYS preserves SQL NULL geographic applicability as `UNKNOWN` (never `ALL`).
- ALWAYS treats missing criteria as UNKNOWN (never satisfied, never mismatched).
"""

from __future__ import annotations

import re
from typing import Any, Literal

from app.models.profile import NormalizedCitizenProfile, ProfileValidationResponse
from app.models.scheme import DiscoveryRecommendation, DiscoveryResponse
from app.utils.geography import INDIAN_STATES_AND_UTS, evaluate_geographic_applicability

MAX_DISCOVERY_RESULTS = 10

RELEVANCE_LABEL_STRONG = "Strong catalogue relevance"
RELEVANCE_LABEL_POTENTIAL = "Potential catalogue relevance"
RELEVANCE_LABEL_LIMITED = "Limited information available"
RELEVANCE_LABELS = frozenset(
    {RELEVANCE_LABEL_STRONG, RELEVANCE_LABEL_POTENTIAL, RELEVANCE_LABEL_LIMITED}
)
EVALUATION_STATUS_LABEL = "Catalogue only — eligibility not evaluated"

# Primary direct beneficiary-group terms per normalized occupation (from V4.1 catalogue)
_OCCUPATION_PRIMARY_GROUPS: dict[str, tuple[str, ...]] = {
    "Farmer": (
        "farmers",
        "small farmers",
        "marginal farmers",
        "tenant farmers",
        "sharecroppers",
        "coconut growers",
        "coconut tree climbers",
        "beekeepers",
        "farmers' children",
        "harvesters",
        "neera technicians",
        "fpos",
    ),
    "Student": ("students", "children", "agriculture graduates", "graduates"),
    "Researcher": ("researchers", "scientists", "agriculture graduates"),
    "Retired": ("retired scientists", "retired teachers", "senior citizens"),
    "Self-employed": ("entrepreneurs", "startups", "artisans", "cobblers", "charmakar", "traders", "processors"),
    "Business": ("entrepreneurs", "startups", "manufacturers", "processors", "traders"),
    "Daily wage worker": ("construction workers", "labourers", "workers' children", "harvesters"),
    "Construction worker": (
        "construction workers",
        "labourers",
        "workers' children",
        "nominees of construction workers",
    ),
    "Artisan": ("artisans", "cobblers", "charmakar"),
    "Unemployed": ("rural youth", "youth", "graduates"),
    "Homemaker": ("women", "shgs"),
}

# Secondary adjacent beneficiary-group terms (supporting relevance, lower weight)
_OCCUPATION_SECONDARY_GROUPS: dict[str, tuple[str, ...]] = {
    "Farmer": ("rural youth", "shgs", "jlgs", "entrepreneurs", "processors"),
    "Student": ("rural youth", "youth", "researchers"),
    "Researcher": ("students", "retired scientists"),
    "Self-employed": ("shgs", "rural youth", "individuals"),
    "Business": ("fpos", "aifs", "individuals"),
    "Unemployed": ("entrepreneurs", "startups", "students"),
    "Salaried": ("individuals", "ayurveda practitioners"),
}

# Supporting scheme_category signals per occupation
_OCCUPATION_CATEGORIES: dict[str, tuple[str, ...]] = {
    "Farmer": ("agriculture",),
    "Student": ("education",),
    "Researcher": ("research", "education", "award"),
    "Self-employed": ("entrepreneurship", "employment"),
    "Business": ("entrepreneurship",),
    "Daily wage worker": ("employment", "social_welfare"),
    "Construction worker": ("employment", "social_welfare"),
    "Artisan": ("entrepreneurship", "social_welfare"),
    "Unemployed": ("employment", "entrepreneurship"),
    "Homemaker": ("women_child", "social_welfare"),
}

# Beneficiary groups that target organizations/institutions rather than individual citizens
_INSTITUTIONAL_ONLY_GROUPS: frozenset[str] = frozenset(
    {
        "institutions",
        "regulators",
        "governments",
        "state governments",
        "testing labs",
        "registered societies",
        "cooperative societies",
        "aifs",
        "manufacturers",
        "organisations",
        "fpos",
    }
)

# Education keywords verified in scheme names/descriptions/beneficiary_groups (metadata only!)
_EDU_PATTERNS: list[tuple[str, re.Pattern[str], frozenset[str]]] = [
    (
        "doctorate",
        re.compile(r"\b(ph\.?\s*d\.?|doctorate|doctoral|senior research fellowship|srf)\b", re.I),
        frozenset({"Doctorate", "Postgraduate"}),
    ),
    (
        "postgraduate",
        re.compile(r"\b(m\.?\s*sc\.?|m\.?\s*v\.?\s*sc\.?|post\s*graduate|postgraduate|pg|junior research fellowship|jrf)\b", re.I),
        frozenset({"Postgraduate"}),
    ),
    (
        "undergraduate",
        re.compile(r"\b(under\s*graduate|undergraduate|\bug\b)\b", re.I),
        frozenset({"Undergraduate", "Higher Secondary"}),
    ),
    (
        "graduate",
        re.compile(r"\b(graduates?)\b", re.I),
        frozenset({"Undergraduate", "Postgraduate", "Doctorate"}),
    ),
    (
        "post_matric",
        re.compile(r"\b(post[\s-]?matric)\b", re.I),
        frozenset({"Secondary", "Higher Secondary", "Diploma / Vocational", "Undergraduate", "Postgraduate"}),
    ),
]

_HIGH_EDU_LEVELS: frozenset[str] = frozenset({"Undergraduate", "Postgraduate", "Doctorate"})
_SCHOOL_OR_NONE_EDU: frozenset[str] = frozenset({"No formal education", "Primary"})

_VERIFICATION_TRUST_ORDER: dict[str, int] = {
    "VERIFIED": 0,
    "PARTIALLY_VERIFIED": 1,
    "NEEDS_REVIEW": 2,
    "SOURCE_UNAVAILABLE": 3,
    "CONFLICT_FOUND": 4,
}


def _short_description(raw: str | None, max_len: int = 180) -> str | None:
    if not raw:
        return None
    cleaned = " ".join(str(raw).split())
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 1].rstrip(" ,;.") + "…"


def _score_and_explain(
    profile: NormalizedCitizenProfile,
    scheme: dict[str, Any],
) -> tuple[int, bool, list[str], list[str], list[str], str]:
    """Deterministically score catalogue relevance (internal sort key only — never a %).

    Returns:
        (score, has_incompatibility, matched_signals, matched_attributes, unknown_details, reason_prefix)
    """
    raw_groups = [str(g).strip() for g in (scheme.get("beneficiary_groups_json") or []) if str(g).strip()]
    groups_lower = {g.lower() for g in raw_groups}
    category_lower = str(scheme.get("scheme_category") or "").strip().lower()
    text_blob = " ".join(
        [
            str(scheme.get("scheme_name") or ""),
            str(scheme.get("description") or ""),
            " ".join(raw_groups),
        ]
    )

    score = 0
    has_incompatibility = False
    signals: list[str] = []
    matched_attrs: list[str] = []
    unknown_details: list[str] = []

    def _add_attr(name: str) -> None:
        if name not in matched_attrs:
            matched_attrs.append(name)

    # 1. Occupation -> direct beneficiary groups & category
    occ = profile.occupation
    if occ and occ != "Other / Not listed":
        primary_terms = _OCCUPATION_PRIMARY_GROUPS.get(occ, ())
        matched_primary = sorted(g for g in groups_lower if g in primary_terms)
        if matched_primary:
            score += 40
            _add_attr("occupation")
            _add_attr("beneficiary_group")
            signals.append(
                f"Relevant to your occupation ('{occ}'): matches listed beneficiary group(s) {', '.join(matched_primary)}."
            )
        else:
            secondary_terms = _OCCUPATION_SECONDARY_GROUPS.get(occ, ())
            matched_secondary = sorted(g for g in groups_lower if g in secondary_terms)
            if matched_secondary:
                score += 22
                _add_attr("occupation")
                _add_attr("beneficiary_group")
                signals.append(
                    f"May be relevant to your occupation ('{occ}'): adjacent beneficiary group(s) {', '.join(matched_secondary)}."
                )

        if category_lower in _OCCUPATION_CATEGORIES.get(occ, ()):
            score += 18
            _add_attr("scheme_category")
            signals.append(f"Matches scheme category '{category_lower}' for your occupation.")

    # 2. Gender / target-audience match (or documented incompatibility)
    is_women_focused = (
        category_lower == "women_child"
        or (bool(groups_lower) and ("women" in groups_lower or "widows" in groups_lower) and "individuals" not in groups_lower)
    )
    if profile.gender == "Female":
        if "women" in groups_lower or "widows" in groups_lower:
            matched_g = sorted(g for g in groups_lower if g in ("women", "widows"))
            score += 40
            _add_attr("gender")
            _add_attr("beneficiary_group")
            signals.append(
                f"Your profile matches the listed target audience: {', '.join(matched_g)}."
            )
        elif category_lower == "women_child":
            score += 30
            _add_attr("gender")
            _add_attr("scheme_category")
            signals.append("Relevant to women & child-focused scheme category.")
    elif profile.gender == "Male" and is_women_focused:
        score -= 25
        has_incompatibility = True
        signals.append(
            "Catalogue metadata indicates a women-focused target audience; kept listed for transparency only."
        )

    # 3. Marital status
    if profile.marital_status == "Widowed" and "widows" in groups_lower:
        score += 35
        _add_attr("marital_status")
        _add_attr("beneficiary_group")
        signals.append("Your marital status matches the listed beneficiary group 'widows'.")

    # 4. Disability status
    if profile.disability_status == "Yes" and "persons with disability" in groups_lower:
        score += 35
        _add_attr("disability_status")
        _add_attr("beneficiary_group")
        signals.append("Your disability status matches the listed beneficiary group.")

    # 5. Education level (ONLY when explicitly supported by catalogue text)
    edu = profile.education_level
    edu_matched_metadata = False
    if edu and edu != "Other / Not listed":
        for stage_label, pattern, compatible_levels in _EDU_PATTERNS:
            if pattern.search(text_blob):
                edu_matched_metadata = True
                if edu in compatible_levels:
                    score += 22
                    _add_attr("education_level")
                    signals.append(
                        f"This scheme references {stage_label.replace('_', ' ')} study; your education information may be relevant."
                    )
                elif edu in _SCHOOL_OR_NONE_EDU and stage_label in ("doctorate", "postgraduate", "undergraduate"):
                    score -= 15
                    has_incompatibility = True
                    signals.append(
                        f"Catalogue title/description references {stage_label.replace('_', ' ')} study; confirm education criteria on the official portal."
                    )
                break
        if not edu_matched_metadata and "students" in groups_lower:
            score += 5
            _add_attr("education_level")
            signals.append("This scheme targets students; your education information may be relevant.")

    # 6. Supporting general signal for individual-facing social welfare / award schemes
    if score == 0 and category_lower in ("social_welfare", "health") and "individuals" in groups_lower:
        score += 6
        signals.append("Open to individuals per catalogue beneficiary metadata.")

    # 7. Institutional-only adjustment (never removes scheme; ranks below citizen-facing schemes)
    if groups_lower and groups_lower.issubset(_INSTITUTIONAL_ONLY_GROUPS):
        score -= 20
        signals.append(
            f"Catalogue lists organizational/institutional target groups ({', '.join(raw_groups)})."
        )

    # 8. Honest unknown-criteria explanations (never fabricate age/income/disability criteria!)
    if profile.age is not None:
        unknown_details.append("Age criteria are not sufficiently documented in our catalogue.")
    if profile.annual_family_income is not None:
        unknown_details.append("Income criteria are not sufficiently documented in our catalogue.")
    if profile.household_size is not None:
        unknown_details.append("Household size criteria are not documented in our catalogue.")
    if profile.disability_status == "Yes" and "persons with disability" not in groups_lower:
        unknown_details.append("Disability-specific provisions are not documented in our catalogue.")
    if profile.education_level and not edu_matched_metadata and "students" not in groups_lower:
        unknown_details.append("Education requirements are not documented in our catalogue.")
    if not raw_groups:
        unknown_details.append("Beneficiary group metadata is unavailable in our catalogue.")

    # 9. Human-readable reason summary
    if matched_attrs:
        reason_prefix = "matched"
    elif has_incompatibility:
        reason_prefix = "caution"
    else:
        reason_prefix = "limited"

    return score, has_incompatibility, signals, matched_attrs, unknown_details, reason_prefix


def _collect_missing_info(scheme: dict[str, Any], geo_status: str) -> list[str]:
    """List transparent catalogue gaps without assuming missing values mean none."""
    missing: list[str] = []
    if geo_status == "UNKNOWN":
        missing.append("Applicable states unknown (SQL NULL) — confirm state applicability on official portal")
    if scheme.get("benefits_is_null"):
        missing.append("Benefits unavailable (SQL NULL)")
    if scheme.get("documents_is_null"):
        missing.append("Required documents unavailable (SQL NULL)")
    if scheme.get("dependencies_is_null"):
        missing.append("Document dependencies not researched (SQL NULL)")
    if scheme.get("application_url_is_null"):
        missing.append("Official application URL unavailable")
    if not scheme.get("has_evidence_record"):
        missing.append("No scheme-level evidence record in V4.1")
    if scheme.get("verification_status") == "CONFLICT_FOUND":
        missing.append("Source conflict flagged — verify against latest official notification")
    if scheme.get("scheme_status") == "UNKNOWN":
        missing.append("Current operational status UNKNOWN")
    return missing


def _relevance_tier_and_label(score: int, has_incompatibility: bool) -> tuple[Literal["STRONG", "POTENTIAL", "LIMITED"], str]:
    if score >= 40 and not has_incompatibility:
        return "STRONG", RELEVANCE_LABEL_STRONG
    if score >= 10:
        return "POTENTIAL", RELEVANCE_LABEL_POTENTIAL
    return "LIMITED", RELEVANCE_LABEL_LIMITED


def discover_schemes(
    profile_validation: ProfileValidationResponse,
    catalogue_schemes: list[dict[str, Any]],
) -> DiscoveryResponse:
    """Filter by geography, rank ALL applicable schemes deterministically by relevance."""
    profile = profile_validation.normalized_profile
    citizen_state = profile.state
    selected_state_name = (
        INDIAN_STATES_AND_UTS.get(citizen_state, citizen_state) if citizen_state else None
    )
    state_specific_count: int | None = None
    state_schemes_available: bool | None = None
    state_coverage_message: str | None = None

    if citizen_state is not None:
        state_specific_count = sum(
            1
            for s in catalogue_schemes
            if s.get("government_level") == "STATE"
            and s.get("owner_state_code") == citizen_state
        )
        state_schemes_available = state_specific_count > 0
        if not state_schemes_available:
            state_coverage_message = (
                f"State-specific schemes for {selected_state_name} are currently being added "
                "to YOJANASETU. In the meantime, you can explore Central Government schemes "
                "available in your region."
            )
    else:
        state_coverage_message = (
            "Select your State or Union Territory to check state-specific scheme availability "
            "and see more relevant results."
        )

    geographically_eligible = 0
    confirmed_applicable_count = 0
    unknown_applicability_count = 0
    all_ranked: list[tuple[tuple[Any, ...], int, DiscoveryRecommendation]] = []

    # Do not generate misleading recommendations when profile has hard errors/conflicts
    if profile_validation.valid:
        for scheme in catalogue_schemes:
            # Case C: when no State / UT is selected, never surface state-specific schemes
            if citizen_state is None and scheme.get("government_level") == "STATE":
                continue

            geo_status = evaluate_geographic_applicability(
                scheme.get("applicable_states_json"),
                scheme.get("owner_state_code"),
                scheme.get("government_level", ""),
                citizen_state,
            )
            if geo_status == "NOT_APPLICABLE":
                continue

            geographically_eligible += 1
            if geo_status == "APPLICABLE":
                confirmed_applicable_count += 1
            elif geo_status == "UNKNOWN":
                unknown_applicability_count += 1
            score, has_incompat, signals, matched_attrs, unknown_details, reason_mode = (
                _score_and_explain(profile, scheme)
            )
            tier, rel_label = _relevance_tier_and_label(score, has_incompat)

            is_exact_state_scheme = (
                citizen_state is not None
                and scheme.get("government_level") == "STATE"
                and scheme.get("owner_state_code") == citizen_state
            )
            geo_known = geo_status == "APPLICABLE"
            trust_rank = _VERIFICATION_TRUST_ORDER.get(
                scheme.get("verification_status", "SOURCE_UNAVAILABLE"), 5
            )

            # Deterministic sort: relevance score first (descending), then exact state match
            # on ties, confirmed geography, verification trust tier, ascending scheme_id.
            sort_key = (
                -score,
                0 if is_exact_state_scheme else 1,
                0 if geo_known else 1,
                trust_rank,
                scheme["scheme_id"],
            )

            geo_phrase = (
                f"state applicability matches {selected_state_name}"
                if (geo_status == "APPLICABLE" and is_exact_state_scheme)
                else (
                    "applicable across India"
                    if (geo_status == "APPLICABLE" and scheme.get("applicable_states_json") == ["ALL"])
                    else "geographical applicability not verified"
                )
            )

            if reason_mode == "matched":
                prefix = (
                    f"Surfaced because {geo_phrase}. "
                    if geo_status == "APPLICABLE"
                    else "Geographical applicability not verified. "
                )
                reason = prefix + " ".join(signals)
            elif reason_mode == "caution":
                prefix = (
                    f"Geographically {geo_phrase}. "
                    if geo_status == "APPLICABLE"
                    else "Geographical applicability not verified. "
                )
                reason = prefix + " ".join(signals)
            else:
                base_note = " ".join(signals) + " " if signals else ""
                geo_sentence = (
                    f"Geographically {geo_phrase}. "
                    if geo_status == "APPLICABLE"
                    else "Geographical applicability not verified. "
                )
                reason = (
                    f"{base_note}{geo_sentence}"
                    "More information is needed to assess how closely this scheme matches your profile."
                )

            rec = DiscoveryRecommendation(
                scheme_id=scheme["scheme_id"],
                scheme_name=scheme["scheme_name"],
                description=_short_description(scheme.get("description")),
                government_level=scheme["government_level"],
                owner_state_code=scheme.get("owner_state_code"),
                applicable_states=scheme.get("applicable_states_json"),
                geographic_applicability_status=geo_status,
                scheme_category=scheme["scheme_category"],
                beneficiary_groups=scheme.get("beneficiary_groups_json") or [],
                discovery_reason=reason,
                matched_signals=signals,
                matched_attributes=matched_attrs,
                unknown_details=unknown_details,
                missing_catalogue_info=_collect_missing_info(scheme, geo_status),
                relevance_tier=tier,
                relevance_label=rel_label,
                evaluation_status_label=EVALUATION_STATUS_LABEL,
                verification_status=scheme["verification_status"],
                data_completeness_status=scheme["data_completeness_status"],
                rule_version=scheme["rule_version"],
                last_verified_at=scheme.get("last_verified_at"),
                rule_evaluation_available=False,
            )
            all_ranked.append((sort_key, score, rec))

    all_ranked.sort(key=lambda item: item[0])

    # Zero-padding guarantee for `recommendations`: only positively matched schemes (score > 0), max 10.
    # ALL remaining geographically applicable schemes remain accessible in `other_schemes`
    # sorted in the exact same deterministic relevance order!
    matched_items = [rec for _, score, rec in all_ranked if score > 0]
    top_recs = matched_items[:MAX_DISCOVERY_RESULTS]
    top_ids = {r.scheme_id for r in top_recs}
    other_schemes = [rec for _, _, rec in all_ranked if rec.scheme_id not in top_ids]

    return DiscoveryResponse(
        profile_validation=profile_validation,
        recommendations=top_recs,
        other_schemes=other_schemes,
        total_geographically_eligible=geographically_eligible,
        confirmed_applicable_count=confirmed_applicable_count,
        unknown_applicability_count=unknown_applicability_count,
        total_matched_before_limit=len(matched_items),
        max_results=MAX_DISCOVERY_RESULTS,
        selected_state=citizen_state,
        selected_state_name=selected_state_name,
        state_specific_schemes_count=state_specific_count,
        state_schemes_available=state_schemes_available,
        state_coverage_message=state_coverage_message,
        ranking_methodology=(
            "Deterministic weighted catalogue-only ordering: (1) direct beneficiary-group, "
            "occupation, gender, marital status, and disability matches, (2) scheme category and "
            "explicitly documented education-stage compatibility, (3) documented incompatibilities "
            "or institutional-only audiences gently lowered without excluding schemes, (4) exact "
            "matching state scheme on ties, confirmed geography over UNKNOWN applicability, "
            "verification trust tier, and ascending scheme_id. Zero eligibility rules, thresholds, "
            "or percentages used."
        ),
    )
