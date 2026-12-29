"""Pydantic models for document checklists and prerequisite dependencies."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

DocumentDeclarationStatus = Literal["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"]
ALLOWED_DECLARATION_STATUSES: frozenset[str] = frozenset(
    {"HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"}
)

ChecklistAvailability = Literal["POPULATED", "VERIFIED_EMPTY", "UNKNOWN_NULL"]
DependencyStatus = Literal[
    "UNKNOWN_UNRESEARCHED",
    "VERIFIED_EMPTY",
    "VERIFIED_GRAPH",
    "INVALID_GRAPH",
]


class DocumentSourceReference(BaseModel):
    """Optional provenance citation from a document record."""

    source_url: str | None = None
    source_title: str | None = None
    source_section: str | None = None


class DocumentChecklistItem(BaseModel):
    """Single catalogued required/conditional document item."""

    document_id: str
    document_name: str
    mandatory: bool | None = None
    requirement_label: Literal["MANDATORY", "OPTIONAL_CONDITIONAL", "UNKNOWN"]
    condition: str | None = None
    notes: str | None = None
    issuing_authority: str | None = None
    verification_status: str
    source_reference: DocumentSourceReference | None = None
    declared_status: DocumentDeclarationStatus | None = None
    self_reported: bool = False


class DocumentDependencyEdge(BaseModel):
    """Verified prerequisite relationship between two documents."""

    dependent_document_id: str
    prerequisite_document_id: str
    dependency_type: str = "PREREQUISITE"
    notes: str | None = None
    verification_status: str
    source_url: str | None = None


class DocumentDependencyReport(BaseModel):
    """Result of dependency graph validation and topological sequencing."""

    dependencies_status: DependencyStatus
    edges: list[DocumentDependencyEdge] = Field(default_factory=list)
    recommended_order: list[str] = Field(default_factory=list)
    cycle_detected: bool = False
    missing_references: list[str] = Field(default_factory=list)
    self_dependencies: list[str] = Field(default_factory=list)
    unverified_edges_excluded: int = 0
    note: str


class DocumentChecklistResponse(BaseModel):
    """Response contract for GET /api/v1/schemes/{scheme_id}/documents."""

    scheme_id: str
    rule_version: str
    scheme_name: str
    checklist_status: ChecklistAvailability
    checklist_note: str
    documents_count: int | None = None
    verified_documents_count: int = 0
    documents: list[DocumentChecklistItem] | None = None
    dependencies: DocumentDependencyReport
    verification_status: str
    data_completeness_status: str
    disclaimer: str = (
        "Document lists reflect catalogued source status only and do not authenticate physical documents. "
        "SQL NULL means unknown/not researched — never assume zero documents or zero prerequisites."
    )
