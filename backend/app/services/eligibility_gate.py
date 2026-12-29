"""Approved 9-step fail-closed eligibility evaluation gate.

Every required gate must pass independently; passing one gate NEVER unlocks
another. When any scheme-level or mandatory rule-level gate fails, the scheme
must return `evaluation_available = False` and `overall_status = "NOT_EVALUATED"`.

Steps:
1. Scheme status and selected rule version.
2. Scheme-level evidence decision permission (absent evidence is NOT approval).
3. Geographical applicability data (SQL NULL is NOT ALL).
4. Rule verification status (must be VERIFIED).
5. Rule eligibility_evaluation_allowed flag (must be True).
6. Direct rule-level evidence URL & evidence role (blocks generic myScheme homepage).
7. Rule date class & applicability against rule_date_estimates (blocks estimates/period-only/malformed).
8. Effective date window & rule-version continuity (never assume perpetual validity).
9. Missing or conflicting citizen information (returns UNKNOWN, never UNMET).
"""

from __future__ import annotations

from datetime import date
from typing import Any
from urllib.parse import urlparse

from app.models.eligibility import GateCheckResult, SourceReference
from app.utils.geography import evaluate_geographic_applicability

GENERIC_FALLBACK_ROLE = "GENERIC_MYSCHEME_PORTAL_FALLBACK"
_ACTIVE_CONTINUITY_STATUSES: frozenset[str] = frozenset(
    {
        "CURRENT_APPLICABILITY_CONFIRMED",
        "ACTIVE_NO_EXPIRY_CONFIRMED",
    }
)


def is_generic_myscheme_homepage(url: str | None) -> bool:
    """Return True if URL is the generic myScheme portal homepage fallback."""
    if not url or not isinstance(url, str):
        return False
    parsed = urlparse(url.strip())
    host = (parsed.netloc or "").lower()
    path = (parsed.path or "").strip("/")
    return host in ("www.myscheme.gov.in", "myscheme.gov.in") and path == ""


def _parse_strict_iso_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None
    text = value.strip()
    try:
        parsed = date.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.isoformat() == text else None


def evaluate_scheme_gates(
    scheme: dict[str, Any],
    evidence_record: dict[str, Any] | None,
    citizen_state: str | None,
) -> list[GateCheckResult]:
    """Run Steps 1–3 (scheme-level fail-closed gates). Never short-circuits so all blockers are reported."""
    results: list[GateCheckResult] = []

    # Step 1 — Scheme status & selected rule version
    is_current = scheme.get("is_current_version") is True
    rule_version = (scheme.get("rule_version") or "").strip()
    scheme_status = str(scheme.get("scheme_status") or "UNKNOWN").upper()
    if is_current and rule_version and scheme_status == "ACTIVE":
        results.append(
            GateCheckResult(
                step=1,
                name="scheme_status_and_version",
                passed=True,
                detail=f"Current rule version '{rule_version}' is ACTIVE.",
            )
        )
    else:
        detail_parts = []
        if not is_current:
            detail_parts.append("not the current scheme version")
        if not rule_version:
            detail_parts.append("missing rule_version")
        if scheme_status != "ACTIVE":
            detail_parts.append(f"scheme_status is {scheme_status}")
        results.append(
            GateCheckResult(
                step=1,
                name="scheme_status_and_version",
                passed=False,
                reason_code="SCHEME_NOT_ACTIVE_OR_INVALID_VERSION",
                detail=f"Blocked: {'; '.join(detail_parts)}.",
            )
        )

    # Step 2 — Scheme-level evidence decision permission
    scheme_verif = str(scheme.get("verification_status") or "SOURCE_UNAVAILABLE").upper()
    scheme_allowed = scheme.get("overall_eligibility_decision_allowed") is True
    has_evidence = evidence_record is not None
    ev_verif = str(evidence_record.get("scheme_verification_status") or "").upper() if has_evidence else ""
    ev_allowed = bool(evidence_record.get("overall_eligibility_decision_allowed") is True) if has_evidence else False

    if scheme_allowed and scheme_verif == "VERIFIED" and has_evidence and ev_allowed and ev_verif == "VERIFIED":
        results.append(
            GateCheckResult(
                step=2,
                name="scheme_evidence_permission",
                passed=True,
                detail="Scheme and evidence register are VERIFIED and permit overall evaluation.",
            )
        )
    else:
        reasons = []
        if not scheme_allowed:
            reasons.append("schemes.overall_eligibility_decision_allowed is false")
        if scheme_verif != "VERIFIED":
            reasons.append(f"schemes.verification_status is {scheme_verif}")
        if not has_evidence:
            reasons.append("scheme_evidence record is absent (absence is not approval)")
        else:
            if not ev_allowed:
                reasons.append("scheme_evidence.overall_eligibility_decision_allowed is false")
            if ev_verif != "VERIFIED":
                reasons.append(f"scheme_evidence.scheme_verification_status is {ev_verif}")
        results.append(
            GateCheckResult(
                step=2,
                name="scheme_evidence_permission",
                passed=False,
                reason_code="SCHEME_EVIDENCE_GATE_BLOCKED",
                detail=f"Blocked: {'; '.join(reasons)}.",
            )
        )

    # Step 3 — Geographical applicability data
    app_states = scheme.get("applicable_states_json")
    geo_status = evaluate_geographic_applicability(
        app_states,
        scheme.get("owner_state_code"),
        str(scheme.get("government_level") or ""),
        citizen_state,
    )
    if app_states is None or not isinstance(app_states, list) or len(app_states) == 0:
        results.append(
            GateCheckResult(
                step=3,
                name="geographical_applicability",
                passed=False,
                reason_code="GEO_APPLICABILITY_UNKNOWN",
                detail="Blocked: applicable_states_json is NULL/empty (never silently treated as ALL).",
            )
        )
    elif geo_status == "APPLICABLE":
        results.append(
            GateCheckResult(
                step=3,
                name="geographical_applicability",
                passed=True,
                detail="Geographical applicability is confirmed APPLICABLE.",
            )
        )
    elif geo_status == "NOT_APPLICABLE":
        results.append(
            GateCheckResult(
                step=3,
                name="geographical_applicability",
                passed=False,
                reason_code="GEO_NOT_APPLICABLE",
                detail=f"Blocked: scheme is not geographically applicable to state '{citizen_state}'.",
            )
        )
    else:
        results.append(
            GateCheckResult(
                step=3,
                name="geographical_applicability",
                passed=False,
                reason_code="GEO_APPLICABILITY_UNKNOWN",
                detail="Blocked: citizen state is missing or geographical applicability cannot be confirmed.",
            )
        )

    return results


def evaluate_rule_gates(
    rule: dict[str, Any],
    date_estimate: dict[str, Any] | None,
    *,
    evaluation_date: date | None = None,
) -> list[GateCheckResult]:
    """Run Steps 4–8 (rule-level fail-closed gates). Step 9 is checked inside evaluation."""
    eval_date = evaluation_date or date.today()
    rid = str(rule.get("rule_id") or "<unknown>")
    results: list[GateCheckResult] = []

    # Step 4 — Rule verification status
    r_verif = str(rule.get("verification_status") or "SOURCE_UNAVAILABLE").upper()
    if r_verif == "VERIFIED":
        results.append(
            GateCheckResult(step=4, name=f"{rid}:rule_verification_status", passed=True, detail="Rule is VERIFIED.")
        )
    else:
        results.append(
            GateCheckResult(
                step=4,
                name=f"{rid}:rule_verification_status",
                passed=False,
                reason_code="RULE_UNVERIFIED",
                detail=f"Rule {rid} blocked: verification_status is {r_verif}.",
            )
        )

    # Step 5 — eligibility_evaluation_allowed
    if rule.get("eligibility_evaluation_allowed") is True:
        results.append(
            GateCheckResult(
                step=5,
                name=f"{rid}:rule_evaluation_flag",
                passed=True,
                detail="eligibility_evaluation_allowed is true.",
            )
        )
    else:
        results.append(
            GateCheckResult(
                step=5,
                name=f"{rid}:rule_evaluation_flag",
                passed=False,
                reason_code="RULE_EVALUATION_DISABLED",
                detail=f"Rule {rid} blocked: eligibility_evaluation_allowed is false.",
            )
        )

    # Step 6 — Direct rule-level evidence URL and evidence role
    src_url = rule.get("source_reference_url")
    src_role = str(rule.get("source_reference_url_role") or "")
    src_is_ev = rule.get("source_reference_url_is_rule_evidence") is True
    src_status = str(rule.get("source_reference_status") or "").upper()
    is_homepage = is_generic_myscheme_homepage(src_url)

    if src_url and src_is_ev and src_role != GENERIC_FALLBACK_ROLE and src_status == "VERIFIED" and not is_homepage:
        results.append(
            GateCheckResult(
                step=6,
                name=f"{rid}:direct_rule_evidence",
                passed=True,
                detail="Direct verified rule-level evidence URL present.",
            )
        )
    else:
        reasons = []
        if not src_url:
            reasons.append("missing source_reference_url")
        if is_homepage or src_role == GENERIC_FALLBACK_ROLE:
            reasons.append("generic myScheme homepage fallback is NOT rule evidence")
        if not src_is_ev:
            reasons.append("source_reference_url_is_rule_evidence is false")
        if src_status != "VERIFIED":
            reasons.append(f"source_reference_status is {src_status or 'MISSING'}")
        results.append(
            GateCheckResult(
                step=6,
                name=f"{rid}:direct_rule_evidence",
                passed=False,
                reason_code="NO_DIRECT_RULE_EVIDENCE",
                detail=f"Rule {rid} blocked: {'; '.join(reasons)}.",
            )
        )

    # Step 7 — Rule date class and applicability against rule_date_estimates
    if date_estimate is None:
        results.append(
            GateCheckResult(
                step=7,
                name=f"{rid}:rule_date_estimate_check",
                passed=False,
                reason_code="DATE_ESTIMATE_MISSING",
                detail=f"Rule {rid} blocked: missing rule_date_estimates record.",
            )
        )
    else:
        d_class = str(date_estimate.get("date_class") or "")
        d_verified = date_estimate.get("is_verified") is True
        d_usable = date_estimate.get("usable_for_evaluation") is True
        has_raw_malformed = bool(date_estimate.get("estimated_effective_from_raw"))
        has_period_only = bool(rule.get("effective_from_period") or date_estimate.get("effective_from_period"))

        if d_class == "EXACT_RULE_VERSION_DATE" and d_verified and d_usable and not has_raw_malformed and not has_period_only:
            results.append(
                GateCheckResult(
                    step=7,
                    name=f"{rid}:rule_date_estimate_check",
                    passed=True,
                    detail="Exact verified rule-version date confirmed usable.",
                )
            )
        else:
            reasons = []
            if d_class != "EXACT_RULE_VERSION_DATE":
                reasons.append(f"date_class is {d_class or 'MISSING'} (estimated/period-only/none blocked)")
            if not d_verified:
                reasons.append("rule_date_estimates.is_verified is false")
            if not d_usable:
                reasons.append("rule_date_estimates.usable_for_evaluation is false")
            if has_raw_malformed:
                reasons.append("malformed raw estimated date quarantined")
            if has_period_only:
                reasons.append("period-only start date cannot be treated as exact calendar date")
            results.append(
                GateCheckResult(
                    step=7,
                    name=f"{rid}:rule_date_estimate_check",
                    passed=False,
                    reason_code="DATE_CLASS_NOT_USABLE",
                    detail=f"Rule {rid} blocked: {'; '.join(reasons)}.",
                )
            )

    # Step 8 — Effective date window and rule-version continuity
    eff_from_raw = rule.get("effective_from")
    eff_to_raw = rule.get("effective_to")
    eff_from = _parse_strict_iso_date(eff_from_raw)
    eff_to = _parse_strict_iso_date(eff_to_raw)
    temporal_status = str(rule.get("temporal_validity_status") or "").upper()

    window_reasons = []
    if eff_from is None:
        window_reasons.append(
            "effective_from is malformed" if eff_from_raw is not None else "effective_from is NULL"
        )
    else:
        if eff_from > eval_date:
            window_reasons.append(f"effective_from ({eff_from}) is in the future relative to {eval_date}")
        if date_estimate is not None:
            est_eff_from = _parse_strict_iso_date(date_estimate.get("effective_from"))
            if est_eff_from is not None and est_eff_from != eff_from:
                window_reasons.append("effective_from mismatches rule_date_estimates.effective_from")

    if eff_to_raw is not None and eff_to is None:
        window_reasons.append("effective_to is malformed")
    elif eff_to is not None:
        if eff_from is not None and eff_to < eff_from:
            window_reasons.append("effective_to precedes effective_from")
        elif eff_to < eval_date:
            window_reasons.append(f"rule expired on effective_to ({eff_to})")
    else:
        # Missing end date MUST NOT be assumed perpetual validity
        if temporal_status not in _ACTIVE_CONTINUITY_STATUSES:
            window_reasons.append(
                f"effective_to is NULL and temporal_validity_status ({temporal_status or 'MISSING'}) does not confirm current continuity"
            )

    if not window_reasons:
        results.append(
            GateCheckResult(
                step=8,
                name=f"{rid}:date_window_and_continuity",
                passed=True,
                detail="Effective date window and rule-version continuity confirmed.",
            )
        )
    else:
        results.append(
            GateCheckResult(
                step=8,
                name=f"{rid}:date_window_and_continuity",
                passed=False,
                reason_code="DATE_WINDOW_OR_CONTINUITY_BLOCKED",
                detail=f"Rule {rid} blocked: {'; '.join(window_reasons)}.",
            )
        )

    return results


def evaluate_citizen_fact_gate(
    attribute_key: str,
    actual_value: Any,
    conflicts: set[str],
) -> GateCheckResult:
    """Step 9 — Missing or conflicting citizen attribute returns UNKNOWN, never UNMET."""
    if attribute_key in conflicts:
        return GateCheckResult(
            step=9,
            name=f"{attribute_key}:citizen_fact",
            passed=False,
            reason_code="CONFLICTING_CITIZEN_INPUT",
            detail=f"Attribute '{attribute_key}' has conflicting citizen information.",
        )
    if actual_value is None or (isinstance(actual_value, str) and actual_value.strip().lower() in ("", "prefer not to say")):
        return GateCheckResult(
            step=9,
            name=f"{attribute_key}:citizen_fact",
            passed=False,
            reason_code="MISSING_CITIZEN_FACT",
            detail=f"Attribute '{attribute_key}' is missing or declined (UNKNOWN).",
        )
    return GateCheckResult(
        step=9,
        name=f"{attribute_key}:citizen_fact",
        passed=True,
        detail=f"Attribute '{attribute_key}' supplied without conflict.",
    )


def collect_source_references(
    scheme: dict[str, Any],
    evidence_record: dict[str, Any] | None,
) -> list[SourceReference]:
    """Collect scheme and evidence citations with explicit evidence-vs-navigation flags."""
    refs: list[SourceReference] = []
    if scheme.get("official_information_url"):
        url = scheme["official_information_url"]
        refs.append(
            SourceReference(
                url=url,
                role=GENERIC_FALLBACK_ROLE if is_generic_myscheme_homepage(url) else "SCHEME_INFORMATION_PAGE",
                is_rule_evidence=False,
                status="NAVIGATION_ONLY",
                title="Official information portal page",
            )
        )
    if scheme.get("official_guidelines_url"):
        refs.append(
            SourceReference(
                url=scheme["official_guidelines_url"],
                role="SCHEME_GUIDELINES_URL",
                is_rule_evidence=False,
                status=scheme.get("verification_status"),
                title="Official guidelines URL",
            )
        )
    if scheme.get("verification_source_url"):
        refs.append(
            SourceReference(
                url=scheme["verification_source_url"],
                role="SCHEME_VERIFICATION_SOURCE",
                is_rule_evidence=False,
                status=scheme.get("verification_status"),
                title=scheme.get("verification_source"),
            )
        )
    if evidence_record and isinstance(evidence_record.get("sources"), list):
        for src in evidence_record["sources"]:
            if isinstance(src, dict) and src.get("source_url"):
                refs.append(
                    SourceReference(
                        url=src["source_url"],
                        role=str(src.get("source_type") or "EVIDENCE_REGISTER_SOURCE"),
                        is_rule_evidence=False,
                        status=evidence_record.get("scheme_verification_status"),
                        title=src.get("source_title"),
                    )
                )
    return refs
