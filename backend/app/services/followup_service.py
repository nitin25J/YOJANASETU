"""Scheme-specific follow-up question resolver (stateless & fail-closed).

- Never invents scheme-specific questions or conditions.
- Reuses previously supplied profile answers without repeating questions.
- Preserves 'Prefer not to say' and conflicting attributes without silent overwrite.
- For all blocked real catalogue schemes (including all 83 V4.1 schemes), returns
  follow_ups_available = False without surfacing questions from unverified rules.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from app.models.followup import FollowUpQuestion, FollowUpResponse
from app.services.eligibility_gate import evaluate_rule_gates, evaluate_scheme_gates
from app.utils.geography import normalize_state_code

BLOCKED_FOLLOWUP_REASON = "Eligibility rules are not verified for automated evaluation."


def _is_declined(val: Any) -> bool:
    return isinstance(val, str) and val.strip().lower() == "prefer not to say"


def _is_missing(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str) and val.strip() == "":
        return True
    return False


def _merge_answers_safely(
    base_profile: dict[str, Any],
    additional_answers: dict[str, Any] | None,
    initial_conflicts: set[str] | None = None,
) -> tuple[dict[str, Any], set[str], list[str]]:
    """Merge stateless profile + additional_answers while preserving conflicts & privacy choices."""
    merged = dict(base_profile)
    conflicts = set(initial_conflicts or ())
    embedded = base_profile.get("conflicts")
    if isinstance(embedded, (list, tuple, set)):
        conflicts.update(str(c).strip() for c in embedded if str(c).strip())

    reused_fields: list[str] = []
    for k, v in base_profile.items():
        if k == "conflicts":
            continue
        if not _is_missing(v) and not _is_declined(v) and k not in conflicts:
            reused_fields.append(k)

    if additional_answers:
        for k, new_val in additional_answers.items():
            if k == "conflicts":
                continue
            existing = merged.get(k)
            if _is_missing(new_val):
                continue
            if _is_declined(existing):
                # Respect prior privacy opt-out unless user explicitly replaces? Preserve opt-out cleanly.
                continue
            if not _is_missing(existing) and existing != new_val:
                # Contradictory follow-up answer -> mark conflict instead of silently overwriting
                conflicts.add(k)
                if k in reused_fields:
                    reused_fields.remove(k)
                continue
            merged[k] = new_val
            if k not in reused_fields and not _is_declined(new_val) and k not in conflicts:
                reused_fields.append(k)

    return merged, conflicts, sorted(reused_fields)


def resolve_follow_up_questions_from_rules(
    rules: list[dict[str, Any]],
    citizen_profile: dict[str, Any],
    *,
    additional_answers: dict[str, Any] | None = None,
    conflicts: set[str] | None = None,
) -> tuple[list[FollowUpQuestion], list[str], list[str], list[str]]:
    """Pure follow-up resolver for unit tests and gate-cleared schemes.

    Returns: (questions, reused_fields, unknown_fields, conflicting_fields).
    """
    merged, conflict_set, reused_fields = _merge_answers_safely(
        citizen_profile, additional_answers, conflicts
    )

    questions: list[FollowUpQuestion] = []
    seen_attrs: set[str] = set()
    unknown_fields: set[str] = set()

    for rule in rules:
        attr_key = str(rule.get("attribute_key") or rule.get("attribute") or "").strip()
        if not attr_key:
            continue

        val = merged.get(attr_key)
        if attr_key in conflict_set:
            unknown_fields.add(attr_key)
            # Do not silently overwrite or invent conflict-resolution questions
            continue
        if _is_declined(val):
            unknown_fields.add(attr_key)
            # Privacy safeguard: do not re-prompt declined attributes
            continue
        if not _is_missing(val):
            # Already answered -> do NOT repeat question
            continue

        unknown_fields.add(attr_key)
        if attr_key in seen_attrs:
            continue

        # Only generate questions from EXISTING structured question metadata
        q_text = rule.get("question_text")
        if not isinstance(q_text, str) or not q_text.strip():
            continue

        seen_attrs.add(attr_key)
        questions.append(
            FollowUpQuestion(
                rule_id=str(rule.get("rule_id") or "<unknown>"),
                attribute_key=attr_key,
                question_text=q_text.strip(),
                input_type=rule.get("input_type"),
                options=rule.get("options") if isinstance(rule.get("options"), list) else None,
                unit=rule.get("unit"),
                help_text=rule.get("help_text"),
                mandatory=rule.get("mandatory", True) is not False,
                reason=f"Required to evaluate condition on '{attr_key}'.",
                verification_status=rule.get("verification_status"),
            )
        )

    return questions, reused_fields, sorted(unknown_fields), sorted(conflict_set)


def resolve_scheme_follow_ups(
    scheme: dict[str, Any],
    evidence_record: dict[str, Any] | None,
    date_estimates_by_rule: dict[str, dict[str, Any]],
    citizen_profile: dict[str, Any],
    *,
    additional_answers: dict[str, Any] | None = None,
    conflicts: set[str] | None = None,
    evaluation_date: date | None = None,
) -> FollowUpResponse:
    """Resolve scheme follow-ups strictly behind the approved 9-step fail-closed gate."""
    raw_state = citizen_profile.get("state")
    citizen_state = normalize_state_code(raw_state) if isinstance(raw_state, str) else None

    scheme_gates = evaluate_scheme_gates(scheme, evidence_record, citizen_state)
    rules = scheme.get("eligibility_rules_json") or []
    blocking_reasons = [g.detail for g in scheme_gates if not g.passed]

    for rule in rules:
        rid = str(rule.get("rule_id") or "")
        r_gates = evaluate_rule_gates(
            rule,
            date_estimates_by_rule.get(rid),
            evaluation_date=evaluation_date,
        )
        blocking_reasons.extend(g.detail for g in r_gates if not g.passed)

    _, conflict_set, reused_fields = _merge_answers_safely(
        citizen_profile, additional_answers, conflicts
    )

    if blocking_reasons or not rules:
        if not rules:
            blocking_reasons.append("Scheme has no eligibility rules.")
        return FollowUpResponse(
            scheme_id=scheme["scheme_id"],
            rule_version=scheme["rule_version"],
            follow_ups_available=False,
            reason=BLOCKED_FOLLOWUP_REASON,
            questions=[],
            reused_fields=reused_fields,
            unknown_fields=[],
            conflicting_fields=sorted(conflict_set),
            blocking_reasons=blocking_reasons,
            verification_status=scheme["verification_status"],
            data_completeness_status=scheme["data_completeness_status"],
        )

    questions, reused_fields, unknown_fields, conflicting_fields = resolve_follow_up_questions_from_rules(
        rules,
        citizen_profile,
        additional_answers=additional_answers,
        conflicts=conflicts,
    )
    return FollowUpResponse(
        scheme_id=scheme["scheme_id"],
        rule_version=scheme["rule_version"],
        follow_ups_available=True,
        reason=(
            f"{len(questions)} unanswered scheme-specific question(s) remaining."
            if questions
            else "All structured scheme-specific questions have been answered or declined."
        ),
        questions=questions,
        reused_fields=reused_fields,
        unknown_fields=unknown_fields,
        conflicting_fields=conflicting_fields,
        blocking_reasons=[],
        verification_status=scheme["verification_status"],
        data_completeness_status=scheme["data_completeness_status"],
    )
