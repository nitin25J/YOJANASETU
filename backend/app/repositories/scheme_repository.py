"""Parameterized read-only PostgreSQL repository for public.schemes.

Responsibilities:
- Read real current-version scheme rows from public.schemes (never write/delete).
- Join scheme_evidence and scheme_date_evidence strictly for transparency.
- Preserve SQL NULL vs empty JSONB arrays verbatim.
- Never hardcode scheme names or eligibility thresholds and never evaluate rules.
"""

from __future__ import annotations

import math
from typing import Any

from app.core.database import get_connection
from app.models.scheme import CollectionStatus, SchemeDetailResponse, SchemeListResponse, SchemeSummary
from app.utils.geography import (
    INDIAN_STATES_AND_UTS,
    evaluate_geographic_applicability,
    normalize_state_code,
)


def _collection_status(val: list[Any] | None, *, entity_name: str) -> CollectionStatus:
    """Distinguish SQL NULL (unknown) from verified empty [] vs populated arrays."""
    if val is None:
        return CollectionStatus(
            availability="UNKNOWN_NULL",
            item_count=None,
            note=f"{entity_name} is unknown / not researched (SQL NULL). Do NOT assume none exist.",
        )
    if len(val) == 0:
        return CollectionStatus(
            availability="VERIFIED_EMPTY",
            item_count=0,
            note=f"Authoritative source confirmed zero {entity_name.lower()} entries ([]).",
        )
    return CollectionStatus(
        availability="POPULATED",
        item_count=len(val),
        note=f"{len(val)} {entity_name.lower()} entry(s) catalogued (check individual verification_status).",
    )


def _row_to_summary(row: dict[str, Any], *, citizen_state: str | None = None) -> SchemeSummary:
    app_states = row["applicable_states_json"]
    geo_status = (
        evaluate_geographic_applicability(
            app_states,
            row["owner_state_code"],
            row["government_level"],
            citizen_state,
        )
        if citizen_state is not None or app_states is None
        else None
    )
    return SchemeSummary(
        scheme_id=row["scheme_id"],
        scheme_name=row["scheme_name"],
        government_level=row["government_level"],
        owner_state_code=row["owner_state_code"],
        applicable_states=app_states,
        geographic_applicability_status=geo_status,
        scheme_category=row["scheme_category"],
        implementing_ministry_department=row["implementing_ministry_department"],
        beneficiary_groups=row["beneficiary_groups_json"] or [],
        scheme_status=row["scheme_status"],
        rule_version=row["rule_version"],
        verification_status=row["verification_status"],
        data_completeness_status=row["data_completeness_status"],
        last_verified_at=row["last_verified_at"],
        rule_evaluation_available=False,
    )


class SchemeRepository:
    """Read-only repository over public.schemes (current versions)."""

    def list_schemes(
        self,
        *,
        government_level: str | None = None,
        state: str | None = None,
        scheme_category: str | None = None,
        keyword: str | None = None,
        verification_status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> SchemeListResponse:
        clauses: list[str] = ["s.is_current_version = true"]
        params: list[Any] = []
        norm_state: str | None = None
        state_filter_name: str | None = None
        state_specific_count: int | None = None
        state_schemes_available: bool | None = None
        state_coverage_message: str | None = None

        if government_level:
            clauses.append("s.government_level = %s")
            params.append(government_level.strip().upper())

        if state:
            norm_state = normalize_state_code(state)
            if norm_state is None:
                # Unknown state code yields zero matches safely without crashing
                return SchemeListResponse(
                    schemes=[],
                    total=0,
                    page=page,
                    page_size=page_size,
                    total_pages=0,
                )
            state_filter_name = INDIAN_STATES_AND_UTS.get(norm_state, norm_state)
            # Match schemes explicitly applicable to ALL or to the requested state
            # (never silently treat SQL NULL applicable_states_json as ALL!)
            # Defense-in-depth: STATE schemes owned by another state must never leak.
            clauses.append(
                "((s.applicable_states_json @> %s::jsonb OR s.applicable_states_json @> %s::jsonb)"
                " AND (s.government_level <> 'STATE' OR s.owner_state_code = %s))"
            )
            params.append('["ALL"]')
            params.append(f'["{norm_state}"]')
            params.append(norm_state)

        if scheme_category:
            clauses.append("lower(s.scheme_category) = lower(%s)")
            params.append(scheme_category.strip())

        if verification_status:
            clauses.append("s.verification_status = %s")
            params.append(verification_status.strip().upper())

        if keyword:
            pattern = f"%{keyword.strip()}%"
            clauses.append(
                "(s.scheme_name ILIKE %s OR s.description ILIKE %s OR s.scheme_id ILIKE %s)"
            )
            params.extend([pattern, pattern, pattern])

        where_sql = " AND ".join(clauses)
        offset = (page - 1) * page_size

        with get_connection(autocommit=True, connect_timeout=10) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"SELECT COUNT(*) AS total FROM public.schemes s WHERE {where_sql};",
                    params,
                )
                total = int(cur.fetchone()["total"])

                cur.execute(
                    f"""
                    SELECT
                        s.scheme_id,
                        s.scheme_name,
                        s.government_level,
                        s.owner_state_code,
                        s.applicable_states_json,
                        s.scheme_category,
                        s.implementing_ministry_department,
                        s.beneficiary_groups_json,
                        s.scheme_status,
                        s.rule_version,
                        s.verification_status,
                        s.data_completeness_status,
                        s.last_verified_at
                    FROM public.schemes s
                    WHERE {where_sql}
                    ORDER BY s.scheme_id ASC
                    LIMIT %s OFFSET %s;
                    """,
                    [*params, page_size, offset],
                )
                rows = cur.fetchall()

                if norm_state is not None:
                    cur.execute(
                        """
                        SELECT COUNT(*) AS cnt
                        FROM public.schemes
                        WHERE is_current_version = true
                          AND government_level = 'STATE'
                          AND owner_state_code = %s;
                        """,
                        (norm_state,),
                    )
                    state_specific_count = int(cur.fetchone()["cnt"])
                    state_schemes_available = state_specific_count > 0
                    if not state_schemes_available:
                        state_coverage_message = (
                            f"State-specific schemes for {state_filter_name} are currently being added "
                            "to YOJANASETU. In the meantime, you can explore Central Government schemes "
                            "available in your region."
                        )

        total_pages = math.ceil(total / page_size) if total > 0 else 0
        summaries = [_row_to_summary(r, citizen_state=norm_state) for r in rows]
        return SchemeListResponse(
            schemes=summaries,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            state_filter=norm_state,
            state_filter_name=state_filter_name,
            state_specific_schemes_count=state_specific_count,
            state_schemes_available=state_schemes_available,
            state_coverage_message=state_coverage_message,
        )

    def get_scheme_by_id(self, scheme_id: str) -> SchemeDetailResponse | None:
        clean_id = scheme_id.strip().upper()
        with get_connection(autocommit=True, connect_timeout=10) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        s.id,
                        s.scheme_id,
                        s.scheme_name,
                        s.description,
                        s.rule_version,
                        s.government_level,
                        s.owner_state_code,
                        s.applicable_states_json,
                        s.scheme_category,
                        s.implementing_ministry_department,
                        s.beneficiary_groups_json,
                        s.scheme_status,
                        s.effective_from,
                        s.effective_to,
                        s.eligibility_rules_json,
                        s.benefits_json,
                        s.required_documents_json,
                        s.document_dependencies_json,
                        s.application_steps_json,
                        s.official_information_url,
                        s.official_guidelines_url,
                        s.official_application_url,
                        s.last_verified_at,
                        s.data_completeness_status,
                        s.verification_status,
                        s.verification_source,
                        s.verification_source_url,
                        s.verification_checked_at,
                        s.verification_notes,
                        s.overall_eligibility_decision_allowed
                    FROM public.schemes s
                    WHERE s.scheme_id = %s AND s.is_current_version = true;
                    """,
                    (clean_id,),
                )
                row = cur.fetchone()
                if not row:
                    return None

                cur.execute(
                    """
                    SELECT
                        scheme_verification_status,
                        checked_at,
                        sources,
                        verified_components,
                        unresolved_components,
                        date_evidence,
                        review_notes,
                        overall_eligibility_decision_allowed,
                        overall_eligibility_block_reason,
                        rule_component_evaluation_allowed,
                        rule_component_evaluation_note
                    FROM public.scheme_evidence
                    WHERE scheme_record_id = %s;
                    """,
                    (row["id"],),
                )
                ev_row = cur.fetchone()

                cur.execute(
                    """
                    SELECT
                        rule_id,
                        date_type,
                        date_value,
                        date_precision,
                        rule_version_effective_from,
                        rule_version_effective_to,
                        can_populate_csv_effective_from,
                        estimated_rule_start_date,
                        estimate_precision,
                        estimate_confidence,
                        estimate_usable_for_eligibility,
                        source_url,
                        source_title,
                        source_section,
                        source_statement,
                        date_note,
                        accessed_at
                    FROM public.scheme_date_evidence
                    WHERE scheme_record_id = %s
                    ORDER BY date_type ASC, date_value ASC;
                    """,
                    (row["id"],),
                )
                date_ev_rows = cur.fetchall()

        app_states = row["applicable_states_json"]
        benefits = row["benefits_json"]
        docs = row["required_documents_json"]
        deps = row["document_dependencies_json"]
        rules = row["eligibility_rules_json"]

        return SchemeDetailResponse(
            scheme_id=row["scheme_id"],
            scheme_name=row["scheme_name"],
            description=row["description"],
            rule_version=row["rule_version"],
            government_level=row["government_level"],
            owner_state_code=row["owner_state_code"],
            applicable_states=app_states,
            applicable_states_status=_collection_status(app_states, entity_name="Applicable states"),
            scheme_category=row["scheme_category"],
            implementing_ministry_department=row["implementing_ministry_department"],
            beneficiary_groups=row["beneficiary_groups_json"] or [],
            scheme_status=row["scheme_status"],
            effective_from=row["effective_from"],
            effective_to=row["effective_to"],
            benefits=benefits,
            benefits_status=_collection_status(benefits, entity_name="Benefits"),
            eligibility_rules=rules,
            eligibility_rules_status=_collection_status(rules, entity_name="Eligibility rules"),
            required_documents=docs,
            required_documents_status=_collection_status(docs, entity_name="Required documents"),
            document_dependencies=deps,
            document_dependencies_status=_collection_status(deps, entity_name="Document dependencies"),
            application_steps=row["application_steps_json"],
            official_information_url=row["official_information_url"],
            official_guidelines_url=row["official_guidelines_url"],
            official_application_url=row["official_application_url"],
            official_url_trust_note=(
                "Official information URLs are candidate portal pages, not automatic rule proof. "
                "Generic https://www.myscheme.gov.in/ fallbacks are navigation-only."
            ),
            verification_status=row["verification_status"],
            data_completeness_status=row["data_completeness_status"],
            verification_source=row["verification_source"],
            verification_source_url=row["verification_source_url"],
            verification_checked_at=row["verification_checked_at"],
            verification_notes=row["verification_notes"],
            last_verified_at=row["last_verified_at"],
            evidence_record=dict(ev_row) if ev_row else None,
            date_evidence=[dict(r) for r in date_ev_rows],
            rule_evaluation_available=False,
            overall_eligibility_decision_allowed=bool(row["overall_eligibility_decision_allowed"]),
        )

    def list_current_schemes_for_discovery(self) -> list[dict[str, Any]]:
        """Fetch current-version catalogue metadata for discovery (never fetches thresholds)."""
        with get_connection(autocommit=True, connect_timeout=10) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        s.scheme_id,
                        s.scheme_name,
                        s.description,
                        s.government_level,
                        s.owner_state_code,
                        s.applicable_states_json,
                        s.scheme_category,
                        s.beneficiary_groups_json,
                        s.scheme_status,
                        s.rule_version,
                        s.benefits_json IS NULL AS benefits_is_null,
                        s.required_documents_json IS NULL AS documents_is_null,
                        s.document_dependencies_json IS NULL AS dependencies_is_null,
                        s.official_application_url IS NULL AS application_url_is_null,
                        s.verification_status,
                        s.data_completeness_status,
                        s.last_verified_at,
                        (se.id IS NOT NULL) AS has_evidence_record
                    FROM public.schemes s
                    LEFT JOIN public.scheme_evidence se ON se.scheme_record_id = s.id
                    WHERE s.is_current_version = true
                    ORDER BY s.scheme_id ASC;
                    """
                )
                return list(cur.fetchall())

    def get_scheme_for_evaluation(
        self, scheme_id: str
    ) -> tuple[dict[str, Any], dict[str, Any] | None, dict[str, dict[str, Any]]] | None:
        """Fetch raw scheme, evidence record, and rule_date_estimates map for the 9-step gate."""
        clean_id = scheme_id.strip().upper()
        with get_connection(autocommit=True, connect_timeout=10) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        s.id,
                        s.scheme_id,
                        s.rule_version,
                        s.scheme_name,
                        s.government_level,
                        s.owner_state_code,
                        s.applicable_states_json,
                        s.scheme_status,
                        s.is_current_version,
                        s.effective_from,
                        s.effective_to,
                        s.eligibility_rules_json,
                        s.benefits_json,
                        s.required_documents_json,
                        s.document_dependencies_json,
                        s.application_steps_json,
                        s.official_information_url,
                        s.official_guidelines_url,
                        s.verification_status,
                        s.verification_source,
                        s.verification_source_url,
                        s.data_completeness_status,
                        s.overall_eligibility_decision_allowed
                    FROM public.schemes s
                    WHERE s.scheme_id = %s AND s.is_current_version = true;
                    """,
                    (clean_id,),
                )
                scheme_row = cur.fetchone()
                if not scheme_row:
                    return None

                cur.execute(
                    """
                    SELECT
                        scheme_verification_status,
                        checked_at,
                        sources,
                        verified_components,
                        unresolved_components,
                        overall_eligibility_decision_allowed,
                        overall_eligibility_block_reason,
                        rule_component_evaluation_allowed
                    FROM public.scheme_evidence
                    WHERE scheme_record_id = %s;
                    """,
                    (scheme_row["id"],),
                )
                ev_row = cur.fetchone()

                cur.execute(
                    """
                    SELECT
                        rule_id,
                        date_class,
                        effective_from,
                        estimated_effective_from,
                        estimated_effective_from_raw,
                        date_parse_warning,
                        effective_from_period,
                        is_verified,
                        usable_for_evaluation
                    FROM public.rule_date_estimates
                    WHERE scheme_record_id = %s;
                    """,
                    (scheme_row["id"],),
                )
                rde_map = {str(r["rule_id"]): dict(r) for r in cur.fetchall()}

        return dict(scheme_row), (dict(ev_row) if ev_row else None), rde_map
