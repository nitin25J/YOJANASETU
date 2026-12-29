"""Deterministic three-valued eligibility rule engine (MET / UNMET / UNKNOWN).

Pure Python module — zero FastAPI, database, or LLM dependencies.

Safety invariants:
- AI/LLM never decides eligibility.
- Supports all 7 operators: EQ, GTE, LTE, IN, BETWEEN, LT, GT.
- Strict type safety: booleans are NEVER treated as numbers (True != 1, False != 0).
- Missing or conflicting citizen inputs always return UNKNOWN, never UNMET.
- Optional conditions (mandatory=False) are reported individually but NEVER reject a path.
- For real catalogue schemes, the 9-step fail-closed gate MUST pass before this
  evaluator is ever invoked; blocked schemes return NOT_EVALUATED.
"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import date
from typing import Any, Literal

from app.models.eligibility import (
    SUPPORTED_OPERATORS,
    ConditionEvaluation,
    EligibilityEvaluationResponse,
    GroupEvaluation,
    PathEvaluation,
    RuleStatus,
)
from app.services.eligibility_gate import (
    collect_source_references,
    evaluate_citizen_fact_gate,
    evaluate_rule_gates,
    evaluate_scheme_gates,
)
from app.utils.geography import normalize_state_code


def _is_strict_number(value: Any) -> bool:
    """Return True only for finite int/float (strictly excludes bool)."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _values_equal_strict(actual: Any, expected: Any) -> bool | None:
    """Strict type-safe equality. Returns None on incompatible types."""
    if isinstance(expected, bool):
        if not isinstance(actual, bool):
            return None
        return actual is expected
    if _is_strict_number(expected):
        if not _is_strict_number(actual):
            return None
        return float(actual) == float(expected)
    if isinstance(expected, str):
        if not isinstance(actual, str):
            return None
        return " ".join(actual.strip().split()).lower() == " ".join(expected.strip().split()).lower()
    return None


def evaluate_operator(
    operator: str,
    actual_value: Any,
    expected_value: Any,
) -> tuple[RuleStatus, str]:
    """Evaluate a single deterministic rule condition safely using three-valued logic."""
    if not isinstance(operator, str):
        return "UNKNOWN", "UNSUPPORTED_OPERATOR: operator must be a string."
    op = operator.strip().upper()
    if op not in SUPPORTED_OPERATORS:
        return "UNKNOWN", f"UNSUPPORTED_OPERATOR: '{op}' is not supported."

    if actual_value is None or (
        isinstance(actual_value, str) and actual_value.strip().lower() in ("", "prefer not to say")
    ):
        return "UNKNOWN", "MISSING_CITIZEN_VALUE: required attribute is missing or declined."

    if op == "EQ":
        cmp = _values_equal_strict(actual_value, expected_value)
        if cmp is None:
            return "UNKNOWN", "TYPE_MISMATCH: actual and expected values have incompatible types for EQ."
        return ("MET", "Actual value equals expected value.") if cmp else ("UNMET", "Actual value does not equal expected value.")

    if op in ("GTE", "LTE", "GT", "LT"):
        if not _is_strict_number(expected_value):
            return "UNKNOWN", f"INVALID_EXPECTED_VALUE: expected value for {op} must be numeric."
        if not _is_strict_number(actual_value):
            return "UNKNOWN", f"TYPE_MISMATCH: actual value for {op} must be numeric (not boolean/string)."
        a = float(actual_value)
        e = float(expected_value)
        if op == "GTE":
            ok = a >= e
        elif op == "LTE":
            ok = a <= e
        elif op == "GT":
            ok = a > e
        else:
            ok = a < e
        return (
            ("MET", f"{a:g} satisfies {op} {e:g}.")
            if ok
            else ("UNMET", f"{a:g} does not satisfy {op} {e:g}.")
        )

    if op == "BETWEEN":
        if not isinstance(expected_value, (list, tuple)) or len(expected_value) != 2:
            return "UNKNOWN", "INVALID_EXPECTED_VALUE: BETWEEN requires a 2-element [min, max] array."
        low_raw, high_raw = expected_value[0], expected_value[1]
        if not _is_strict_number(low_raw) or not _is_strict_number(high_raw):
            return "UNKNOWN", "INVALID_EXPECTED_VALUE: BETWEEN bounds must be finite numbers."
        low, high = float(low_raw), float(high_raw)
        if low > high:
            return "UNKNOWN", "INVALID_EXPECTED_VALUE: BETWEEN lower bound exceeds upper bound."
        if not _is_strict_number(actual_value):
            return "UNKNOWN", "TYPE_MISMATCH: actual value for BETWEEN must be numeric."
        a = float(actual_value)
        ok = low <= a <= high
        return (
            ("MET", f"{a:g} is within inclusive range [{low:g}, {high:g}].")
            if ok
            else ("UNMET", f"{a:g} is outside inclusive range [{low:g}, {high:g}].")
        )

    # op == "IN"
    if not isinstance(expected_value, (list, tuple, set)) or len(expected_value) == 0:
        return "UNKNOWN", "INVALID_EXPECTED_VALUE: IN requires a non-empty array."
    # Check type compatibility across all elements — never silently coerce mismatched types
    matched = False
    comparable_seen = False
    for candidate in expected_value:
        cmp = _values_equal_strict(actual_value, candidate)
        if cmp is not None:
            comparable_seen = True
            if cmp:
                matched = True
                break
    if not comparable_seen:
        return "UNKNOWN", "TYPE_MISMATCH: actual value type is incompatible with IN list elements."
    return (
        ("MET", "Actual value is in the accepted set.")
        if matched
        else ("UNMET", "Actual value is not in the accepted set.")
    )


def aggregate_and(statuses: list[RuleStatus]) -> RuleStatus:
    """Three-valued AND: any UNMET -> UNMET; all MET -> MET; else UNKNOWN."""
    if not statuses:
        return "UNKNOWN"
    if "UNMET" in statuses:
        return "UNMET"
    if all(s == "MET" for s in statuses):
        return "MET"
    return "UNKNOWN"


def aggregate_or(statuses: list[RuleStatus]) -> RuleStatus:
    """Three-valued OR: any MET -> MET; all UNMET -> UNMET; else UNKNOWN."""
    if not statuses:
        return "UNKNOWN"
    if "MET" in statuses:
        return "MET"
    if all(s == "UNMET" for s in statuses):
        return "UNMET"
    return "UNKNOWN"


def _aggregate(statuses: list[RuleStatus], logic: Literal["AND", "OR"]) -> RuleStatus:
    return aggregate_or(statuses) if logic == "OR" else aggregate_and(statuses)


def _extract_conflicts(
    citizen_profile: dict[str, Any],
    explicit_conflicts: set[str] | list[str] | None,
) -> set[str]:
    conflict_set: set[str] = set()
    if explicit_conflicts:
        conflict_set.update(str(c).strip() for c in explicit_conflicts if str(c).strip())
    embedded = citizen_profile.get("conflicts")
    if isinstance(embedded, (list, tuple, set)):
        conflict_set.update(str(c).strip() for c in embedded if str(c).strip())
    return conflict_set


def _normalize_profile_lookup(citizen_profile: dict[str, Any]) -> dict[str, Any]:
    """Build attribute lookup keeping existing keys intact; alias disability_status->disability if needed."""
    facts = dict(citizen_profile)
    # Only map disability_status when caller didn't explicitly supply boolean `disability`
    if "disability" not in facts and "disability_status" in facts:
        ds = facts.get("disability_status")
        if ds == "Yes":
            facts["disability"] = True
        elif ds == "No":
            facts["disability"] = False
        elif ds in (None, "Prefer not to say"):
            facts["disability"] = None
    # Conversely keep disability_status untouched when unknown (never default to False!)
    if "domicile_state" not in facts and isinstance(facts.get("state"), str):
        code = normalize_state_code(facts["state"])
        if code:
            facts["domicile_state"] = code
    return facts


def evaluate_rules_deterministic(
    rules: list[dict[str, Any]],
    citizen_profile: dict[str, Any],
    *,
    conflicts: set[str] | list[str] | None = None,
) -> tuple[RuleStatus, list[ConditionEvaluation], list[PathEvaluation], list[str]]:
    """Evaluate structured rules purely deterministically using three-valued AND/OR logic.

    Note: Caller is responsible for enforcing the 9-step gate BEFORE calling this
    on real catalogue rules. This function is safe to invoke directly on synthetic
    TEST_ONLY rule sets.
    """
    if not rules:
        return "UNKNOWN", [], [], []

    conflict_keys = _extract_conflicts(citizen_profile, conflicts)
    facts = _normalize_profile_lookup(citizen_profile)

    conditions: list[ConditionEvaluation] = []
    unknown_fields: set[str] = set()

    # Preserve insertion order for deterministic reporting
    grouped: dict[str, dict[str, list[ConditionEvaluation]]] = defaultdict(lambda: defaultdict(list))
    group_logic_map: dict[tuple[str, str], Literal["AND", "OR"]] = {}
    path_logic_map: dict[str, Literal["AND", "OR"]] = {}

    for rule in rules:
        rid = str(rule.get("rule_id") or "<unknown>")
        path_id = str(rule.get("eligibility_path_id") or "A")
        group_id = str(rule.get("rule_group") or "G1")
        g_logic_raw = str(rule.get("group_logic") or "AND").upper()
        p_logic_raw = str(rule.get("path_logic") or "OR").upper()
        g_logic: Literal["AND", "OR"] = "OR" if g_logic_raw == "OR" else "AND"
        p_logic: Literal["AND", "OR"] = "AND" if p_logic_raw == "AND" else "OR"
        group_logic_map[(path_id, group_id)] = g_logic
        path_logic_map[path_id] = p_logic

        attr_key = str(rule.get("attribute_key") or rule.get("attribute") or "")
        operator = str(rule.get("operator") or "")
        expected = rule.get("expected_value") if "expected_value" in rule else rule.get("value")
        mandatory = rule.get("mandatory", True) is not False

        actual = facts.get(attr_key)
        fact_gate = evaluate_citizen_fact_gate(attr_key, actual, conflict_keys)
        if not fact_gate.passed:
            status: RuleStatus = "UNKNOWN"
            reason = fact_gate.detail
            unknown_fields.add(attr_key)
            gate_reason: str | None = fact_gate.reason_code
        else:
            status, reason = evaluate_operator(operator, actual, expected)
            gate_reason = None
            if status == "UNKNOWN" and "MISSING_CITIZEN_VALUE" in reason:
                unknown_fields.add(attr_key)

        cond = ConditionEvaluation(
            rule_id=rid,
            eligibility_path_id=path_id,
            rule_group=group_id,
            attribute_key=attr_key,
            operator=operator,
            expected_value=expected,
            actual_value=None if attr_key in conflict_keys else actual,
            mandatory=mandatory,
            status=status,
            reason=reason,
            gate_blocked_reason=gate_reason,
            verification_status=rule.get("verification_status"),
            source_reference_url=rule.get("source_reference_url"),
            source_reference_url_role=rule.get("source_reference_url_role"),
            source_reference_url_is_rule_evidence=bool(rule.get("source_reference_url_is_rule_evidence", False)),
            date_class=rule.get("date_class"),
        )
        conditions.append(cond)
        grouped[path_id][group_id].append(cond)

    path_evaluations: list[PathEvaluation] = []
    path_statuses: list[RuleStatus] = []

    for path_id, groups_dict in grouped.items():
        group_evals: list[GroupEvaluation] = []
        mandatory_group_statuses: list[RuleStatus] = []

        for group_id, group_conds in groups_dict.items():
            g_logic = group_logic_map[(path_id, group_id)]
            mandatory_cond_statuses = [c.status for c in group_conds if c.mandatory]
            if not mandatory_cond_statuses:
                # Group has only optional conditions -> cannot reject path (stays MET? Wait:
                # an optional-only group is non-blocking and excluded from mandatory rejection).
                g_status: RuleStatus = "MET"
                group_evals.append(
                    GroupEvaluation(
                        path_id=path_id,
                        group_id=group_id,
                        logic=g_logic,
                        status=g_status,
                        conditions=group_conds,
                    )
                )
                continue

            g_status = _aggregate(mandatory_cond_statuses, g_logic)
            group_evals.append(
                GroupEvaluation(
                    path_id=path_id,
                    group_id=group_id,
                    logic=g_logic,
                    status=g_status,
                    conditions=group_conds,
                )
            )
            mandatory_group_statuses.append(g_status)

        if not mandatory_group_statuses:
            # All rules in path were optional -> do not falsely reject or claim MET from empty mandatory set
            p_status: RuleStatus = "UNKNOWN"
        else:
            p_status = aggregate_and(mandatory_group_statuses)

        path_evaluations.append(
            PathEvaluation(
                path_id=path_id,
                logic=path_logic_map[path_id],
                status=p_status,
                groups=group_evals,
            )
        )
        path_statuses.append(p_status)

    # Combine alternative paths (dataset uses OR across eligibility_path_id)
    combine_logic: Literal["AND", "OR"] = "AND" if (len(path_logic_map) > 0 and all(v == "AND" for v in path_logic_map.values())) else "OR"
    overall = _aggregate(path_statuses, combine_logic)

    return overall, conditions, path_evaluations, sorted(unknown_fields)


def evaluate_scheme_eligibility(
    scheme: dict[str, Any],
    evidence_record: dict[str, Any] | None,
    date_estimates_by_rule: dict[str, dict[str, Any]],
    citizen_profile: dict[str, Any],
    *,
    evaluation_date: date | None = None,
) -> EligibilityEvaluationResponse:
    """Apply the full 9-step fail-closed gate before evaluating any real catalogue scheme.

    For any blocked scheme (including all 83 V4.1 schemes), returns:
      - evaluation_available = False
      - overall_status = "NOT_EVALUATED"
      - conditions = [] (rule evaluator is NEVER invoked on blocked catalogue rules!)
    """
    raw_state = citizen_profile.get("state")
    citizen_state = normalize_state_code(raw_state) if isinstance(raw_state, str) else None

    scheme_gates = evaluate_scheme_gates(scheme, evidence_record, citizen_state)
    rules = scheme.get("eligibility_rules_json") or []

    all_gate_checks = list(scheme_gates)
    blocking_reasons = [g.detail for g in scheme_gates if not g.passed]
    source_refs = collect_source_references(scheme, evidence_record)

    # Check rule-level gates (Steps 4–8) on every rule for complete transparency
    for rule in rules:
        rid = str(rule.get("rule_id") or "")
        r_gates = evaluate_rule_gates(
            rule,
            date_estimates_by_rule.get(rid),
            evaluation_date=evaluation_date,
        )
        all_gate_checks.extend(r_gates)
        blocking_reasons.extend(g.detail for g in r_gates if not g.passed)

    # Fail-closed: if ANY scheme-level or rule-level gate failed, DO NOT invoke evaluator
    if blocking_reasons or not rules:
        if not rules:
            blocking_reasons.append("Blocked: scheme has no eligibility rules to evaluate.")
        return EligibilityEvaluationResponse(
            scheme_id=scheme["scheme_id"],
            rule_version=scheme["rule_version"],
            evaluation_available=False,
            overall_status="NOT_EVALUATED",
            conditions=[],
            path_evaluations=[],
            unknown_fields=[],
            blocking_reasons=blocking_reasons,
            gate_checks=all_gate_checks,
            source_references=source_refs,
            verification_status=scheme["verification_status"],
            data_completeness_status=scheme["data_completeness_status"],
        )

    # Only reachable when ALL 8 scheme/rule gates pass (currently 0 of 83 V4.1 schemes)
    overall, conditions, path_evals, unknown_fields = evaluate_rules_deterministic(
        rules, citizen_profile
    )
    return EligibilityEvaluationResponse(
        scheme_id=scheme["scheme_id"],
        rule_version=scheme["rule_version"],
        evaluation_available=True,
        overall_status=overall,
        conditions=conditions,
        path_evaluations=path_evals,
        unknown_fields=unknown_fields,
        blocking_reasons=[],
        gate_checks=all_gate_checks,
        source_references=source_refs,
        verification_status=scheme["verification_status"],
        data_completeness_status=scheme["data_completeness_status"],
    )
