"""Document checklist service over public.schemes.required_documents_json."""

from __future__ import annotations

from typing import Any, Literal

from app.models.document import (
    ALLOWED_DECLARATION_STATUSES,
    ChecklistAvailability,
    DocumentChecklistItem,
    DocumentChecklistResponse,
    DocumentDeclarationStatus,
    DocumentSourceReference,
)
from app.services.document_dependency_service import analyze_document_dependencies


def build_document_checklist(
    scheme: dict[str, Any],
    *,
    declared_statuses: dict[str, str] | None = None,
) -> DocumentChecklistResponse:
    """Build transparent document checklist preserving NULL vs [] and verification status."""
    raw_docs = scheme.get("required_documents_json")
    raw_deps = scheme.get("document_dependencies_json")
    declarations = declared_statuses or {}

    if raw_docs is None:
        dep_report = analyze_document_dependencies(raw_deps, set())
        return DocumentChecklistResponse(
            scheme_id=scheme["scheme_id"],
            rule_version=scheme["rule_version"],
            scheme_name=scheme["scheme_name"],
            checklist_status="UNKNOWN_NULL",
            checklist_note=(
                "Required document list is unknown / not researched (SQL NULL). "
                "Do NOT assume zero documents are required."
            ),
            documents_count=None,
            verified_documents_count=0,
            documents=None,
            dependencies=dep_report,
            verification_status=scheme["verification_status"],
            data_completeness_status=scheme["data_completeness_status"],
        )

    if len(raw_docs) == 0:
        dep_report = analyze_document_dependencies(raw_deps, set())
        return DocumentChecklistResponse(
            scheme_id=scheme["scheme_id"],
            rule_version=scheme["rule_version"],
            scheme_name=scheme["scheme_name"],
            checklist_status="VERIFIED_EMPTY",
            checklist_note="Authoritative source confirmed zero required documents ([]).",
            documents_count=0,
            verified_documents_count=0,
            documents=[],
            dependencies=dep_report,
            verification_status=scheme["verification_status"],
            data_completeness_status=scheme["data_completeness_status"],
        )

    items: list[DocumentChecklistItem] = []
    known_doc_ids: set[str] = set()
    verified_count = 0

    for doc in raw_docs:
        doc_id = str(doc.get("item_id") or "")
        known_doc_ids.add(doc_id)

        mand_raw = doc.get("mandatory")
        if mand_raw is True:
            req_label: Literal["MANDATORY", "OPTIONAL_CONDITIONAL", "UNKNOWN"] = "MANDATORY"
            mand_val: bool | None = True
        elif mand_raw is False:
            req_label = "OPTIONAL_CONDITIONAL"
            mand_val = False
        else:
            req_label = "UNKNOWN"
            mand_val = None

        verif = str(doc.get("verification_status") or "SOURCE_UNAVAILABLE")
        if verif == "VERIFIED":
            verified_count += 1

        src_url = doc.get("source_url")
        src_title = doc.get("source_title")
        src_section = doc.get("source_section")
        source_ref = (
            DocumentSourceReference(
                source_url=src_url,
                source_title=src_title,
                source_section=src_section,
            )
            if any((src_url, src_title, src_section))
            else None
        )

        raw_decl = declarations.get(doc_id)
        decl_status: DocumentDeclarationStatus | None = None
        if isinstance(raw_decl, str) and raw_decl.strip().upper() in ALLOWED_DECLARATION_STATUSES:
            decl_status = raw_decl.strip().upper()  # type: ignore[assignment]

        items.append(
            DocumentChecklistItem(
                document_id=doc_id,
                document_name=str(doc.get("document_name") or ""),
                mandatory=mand_val,
                requirement_label=req_label,
                condition=doc.get("condition"),
                notes=doc.get("notes"),
                issuing_authority=doc.get("issuing_authority"),
                verification_status=verif,
                source_reference=source_ref,
                declared_status=decl_status,
                self_reported=decl_status is not None,
            )
        )

    dep_report = analyze_document_dependencies(raw_deps, known_doc_ids)
    checklist_status: ChecklistAvailability = "POPULATED"
    note = (
        f"{len(items)} catalogued document(s) ({verified_count} individually VERIFIED). "
        "Check per-document verification_status before treating requirements as authoritative."
    )

    return DocumentChecklistResponse(
        scheme_id=scheme["scheme_id"],
        rule_version=scheme["rule_version"],
        scheme_name=scheme["scheme_name"],
        checklist_status=checklist_status,
        checklist_note=note,
        documents_count=len(items),
        verified_documents_count=verified_count,
        documents=items,
        dependencies=dep_report,
        verification_status=scheme["verification_status"],
        data_completeness_status=scheme["data_completeness_status"],
    )
