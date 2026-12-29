"""Application preparation readiness service (conservative & transparent).

Separates official eligibility status from self-reported document preparation.
NEVER claims an application is READY when eligibility is NOT_EVALUATED, when
the profile has conflicts/errors, or when required documents are unknown/unverified.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from app.models.document import ALLOWED_DECLARATION_STATUSES
from app.models.profile import CORE_PROFILE_FIELDS
from app.models.readiness import (
    DocumentProgress,
    ProfileCompletenessSummary,
    ReadinessCheckResponse,
    ReadinessStatus,
)
from app.services.document_service import build_document_checklist
from app.services.eligibility_engine import evaluate_scheme_eligibility
from app.services.followup_service import resolve_scheme_follow_ups
from app.services.profile_service import validate_profile


def assess_application_readiness(
    scheme: dict[str, Any],
    evidence_record: dict[str, Any] | None,
    date_estimates_by_rule: dict[str, dict[str, Any]],
    citizen_profile: dict[str, Any],
    *,
    document_statuses: dict[str, str] | None = None,
    followup_answers: dict[str, Any] | None = None,
    evaluation_date: date | None = None,
) -> ReadinessCheckResponse:
    """Compute separated readiness signals without inventing progress or eligibility."""
    doc_statuses_in = document_statuses or {}
    unresolved: list[str] = []
    actions: list[str] = []

    # 1. Profile validation
    pv = validate_profile(citizen_profile)
    answered_count = len(CORE_PROFILE_FIELDS) - len(pv.missing_fields)
    conflict_strs = [c.message for c in pv.conflicts]
    error_strs = [f"{e.field}: {e.message}" for e in pv.validation_errors]
    profile_summary = ProfileCompletenessSummary(
        valid=pv.valid,
        answered_count=answered_count,
        total_core_fields=len(CORE_PROFILE_FIELDS),
        missing_fields=pv.missing_fields,
        unknown_fields=pv.unknown_fields,
        conflicts=conflict_strs,
        validation_errors=error_strs,
    )

    if error_strs:
        unresolved.append("Citizen profile contains invalid fields.")
        actions.append("Correct the invalid profile fields.")
    if conflict_strs:
        unresolved.append("Citizen profile contains conflicting information.")
        actions.extend(conflict_strs)
    if pv.missing_fields:
        unresolved.append(f"{len(pv.missing_fields)} core profile field(s) missing.")

    # Build merged profile dict for downstream eligibility/follow-up checks
    eval_profile = pv.normalized_profile.model_dump()
    if followup_answers:
        for k, v in followup_answers.items():
            if k not in eval_profile or eval_profile[k] is None:
                eval_profile[k] = v
    conflict_fields = [f for c in pv.conflicts for f in c.fields]
    if conflict_fields:
        eval_profile["conflicts"] = conflict_fields

    # 2. Eligibility evaluation (always fails closed on blocked V4.1 schemes)
    elig = evaluate_scheme_eligibility(
        scheme,
        evidence_record,
        date_estimates_by_rule,
        eval_profile,
        evaluation_date=evaluation_date,
    )
    if elig.overall_status == "NOT_EVALUATED":
        unresolved.append("Official eligibility evaluation is currently unavailable (NOT_EVALUATED).")
        actions.append("Verify official eligibility criteria on the scheme portal before applying.")
    elif elig.overall_status == "UNKNOWN":
        unresolved.append("Eligibility remains UNKNOWN due to missing or conflicting facts.")

    # 3. Follow-ups (gated)
    fu = resolve_scheme_follow_ups(
        scheme,
        evidence_record,
        date_estimates_by_rule,
        eval_profile,
        additional_answers=followup_answers,
        evaluation_date=evaluation_date,
    )
    if fu.follow_ups_available and fu.questions:
        actions.append(f"Answer {len(fu.questions)} scheme-specific follow-up question(s).")

    # 4. Document checklist & dependencies (check invalid declaration values safely)
    invalid_decl_keys = [
        doc_id
        for doc_id, val in doc_statuses_in.items()
        if not isinstance(val, str) or val.strip().upper() not in ALLOWED_DECLARATION_STATUSES
    ]
    if invalid_decl_keys:
        unresolved.append(
            f"Unrecognized document declaration status for: {', '.join(sorted(invalid_decl_keys))}."
        )

    checklist = build_document_checklist(scheme, declared_statuses=doc_statuses_in)
    if checklist.checklist_status == "UNKNOWN_NULL":
        unresolved.append("Required document checklist is unknown / not researched (SQL NULL).")
        actions.append("Confirm required documents directly from official scheme guidelines.")
    elif checklist.checklist_status == "VERIFIED_EMPTY":
        pass

    deps_status = checklist.dependencies.dependencies_status
    if deps_status == "UNKNOWN_UNRESEARCHED":
        unresolved.append("Document prerequisite dependencies are not researched (SQL NULL).")
    elif deps_status == "INVALID_GRAPH":
        unresolved.append("Document prerequisite dependency graph contains errors/cycles.")

    # 5. Conservative self-reported document progress (NEVER 100% from unknown or unverified list!)
    if checklist.checklist_status == "UNKNOWN_NULL":
        progress = DocumentProgress(
            available=False,
            progress_percent=None,
            mandatory_total=None,
            optional_total=None,
            explanation=(
                "Document progress cannot be calculated because required_documents_json is SQL NULL."
            ),
        )
    elif checklist.checklist_status == "VERIFIED_EMPTY":
        progress = DocumentProgress(
            available=True,
            progress_percent=None,
            mandatory_total=0,
            optional_total=0,
            explanation="Authoritative source confirmed zero required documents ([]).",
        )
    else:
        docs = checklist.documents or []
        mandatory_docs = [d for d in docs if d.mandatory is True]
        optional_docs = [d for d in docs if d.mandatory is False]
        unknown_mand_docs = [d for d in docs if d.mandatory is None]
        all_mand_verified = bool(mandatory_docs) and all(
            d.verification_status == "VERIFIED" for d in mandatory_docs
        ) and not unknown_mand_docs

        m_have = sum(1 for d in mandatory_docs if d.declared_status == "HAVE_IT")
        m_need = sum(1 for d in mandatory_docs if d.declared_status == "NEED_TO_OBTAIN")
        m_unsure = sum(1 for d in mandatory_docs if d.declared_status == "NOT_SURE")
        m_undecl = sum(1 for d in mandatory_docs if d.declared_status is None)

        if m_need > 0:
            actions.append(f"Obtain {m_need} mandatory document(s) marked NEED_TO_OBTAIN.")
        if m_unsure > 0:
            actions.append(f"Confirm availability of {m_unsure} mandatory document(s) marked NOT_SURE.")
        if m_undecl > 0:
            actions.append(f"Declare status for {m_undecl} remaining mandatory document(s).")

        if all_mand_verified:
            pct = round((m_have / len(mandatory_docs)) * 100.0, 1)
            progress = DocumentProgress(
                available=True,
                progress_percent=pct,
                mandatory_total=len(mandatory_docs),
                mandatory_have_it=m_have,
                mandatory_need_to_obtain=m_need,
                mandatory_not_sure=m_unsure,
                mandatory_undeclared=m_undecl,
                optional_total=len(optional_docs),
                self_reported_only=True,
                explanation=(
                    f"Self-reported progress: {m_have}/{len(mandatory_docs)} verified mandatory "
                    "document(s) marked HAVE_IT. NOT_SURE is not counted as HAVE_IT."
                ),
            )
        else:
            unresolved.append(
                "Document checklist contains unverified items — progress percentage withheld to avoid misleading readiness."
            )
            progress = DocumentProgress(
                available=False,
                progress_percent=None,
                mandatory_total=len(mandatory_docs),
                mandatory_have_it=m_have,
                mandatory_need_to_obtain=m_need,
                mandatory_not_sure=m_unsure,
                mandatory_undeclared=m_undecl,
                optional_total=len(optional_docs),
                self_reported_only=True,
                explanation=(
                    "Progress percentage unavailable because not all mandatory document requirements "
                    "are individually VERIFIED."
                ),
            )

    # 6. Overall readiness status (NEVER READY unless eligibility MET + verified complete docs + clean deps)
    all_docs_ready = (
        checklist.checklist_status == "VERIFIED_EMPTY"
        or (
            checklist.checklist_status == "POPULATED"
            and progress.available
            and progress.mandatory_total is not None
            and progress.mandatory_have_it == progress.mandatory_total
        )
    )
    deps_clean = deps_status in ("VERIFIED_EMPTY", "VERIFIED_GRAPH")

    if (
        pv.valid
        and elig.overall_status == "MET"
        and all_docs_ready
        and deps_clean
        and not invalid_decl_keys
    ):
        overall: ReadinessStatus = "READY"
        next_step = (
            "Self-reported preparation looks complete and eligibility rules passed. "
            "Proceed to the official government portal to submit your application and verify originals."
        )
    elif checklist.checklist_status == "UNKNOWN_NULL" and elig.overall_status == "NOT_EVALUATED":
        overall = "UNAVAILABLE"
        next_step = (
            "Automated readiness assessment is unavailable because both eligibility rules and "
            "required documents are unverified/unknown. Check official guidelines directly."
        )
    elif not pv.valid:
        overall = "UNAVAILABLE" if elig.overall_status == "NOT_EVALUATED" else "PARTIAL"
        next_step = "Resolve invalid or conflicting citizen profile information first."
    else:
        overall = "PARTIAL"
        next_step = actions[0] if actions else "Review unresolved verification warnings on the official portal."

    return ReadinessCheckResponse(
        scheme_id=scheme["scheme_id"],
        rule_version=scheme["rule_version"],
        overall_readiness_status=overall,
        profile_completeness=profile_summary,
        eligibility_evaluation_status=elig.overall_status,
        eligibility_evaluation_available=elig.evaluation_available,
        document_checklist_status=checklist.checklist_status,
        dependencies_status=deps_status,
        document_progress=progress,
        unresolved_information=unresolved,
        outstanding_actions=actions,
        next_recommended_step=next_step,
        verification_status=scheme["verification_status"],
        data_completeness_status=scheme["data_completeness_status"],
    )
