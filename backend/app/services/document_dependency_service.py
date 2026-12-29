"""Document prerequisite dependency engine (conservative, cycle-safe).

All 83 V4.1 schemes have document_dependencies_json = NULL, so this engine:
- Returns dependencies_status = 'UNKNOWN_UNRESEARCHED' for NULL (never fabricates edges).
- Distinguishes verified empty [] ('VERIFIED_EMPTY') from NULL.
- Validates references and detects self-loops & cycles using Kahn's algorithm.
- Only produces topological ordering from verified prerequisite edges.
"""

from __future__ import annotations

import heapq
from collections import defaultdict
from typing import Any

from app.models.document import DocumentDependencyEdge, DocumentDependencyReport


def analyze_document_dependencies(
    raw_dependencies: list[dict[str, Any]] | None,
    known_document_ids: set[str],
) -> DocumentDependencyReport:
    """Validate and topologically sort verified prerequisite document edges."""
    if raw_dependencies is None:
        return DocumentDependencyReport(
            dependencies_status="UNKNOWN_UNRESEARCHED",
            edges=[],
            recommended_order=[],
            note=(
                "Document prerequisite dependencies are SQL NULL (unknown / not researched). "
                "Do NOT assume there are no prerequisite documents."
            ),
        )

    if not isinstance(raw_dependencies, list):
        return DocumentDependencyReport(
            dependencies_status="INVALID_GRAPH",
            edges=[],
            recommended_order=[],
            note="Document dependency payload is not a valid list.",
        )

    if len(raw_dependencies) == 0:
        return DocumentDependencyReport(
            dependencies_status="VERIFIED_EMPTY",
            edges=[],
            recommended_order=[],
            note="Authoritative source confirmed zero prerequisite document dependencies ([]).",
        )

    verified_edges: list[DocumentDependencyEdge] = []
    unverified_excluded = 0
    missing_refs: list[str] = []
    self_deps: list[str] = []

    for entry in raw_dependencies:
        if not isinstance(entry, dict):
            unverified_excluded += 1
            continue
        verif = str(entry.get("verification_status") or "").upper()
        if verif != "VERIFIED":
            unverified_excluded += 1
            continue

        dep_id = str(entry.get("dependent_document_id") or "").strip()
        prereq_id = str(entry.get("prerequisite_document_id") or "").strip()
        if not dep_id or not prereq_id:
            missing_refs.append(f"Incomplete edge ({dep_id or '?'} -> {prereq_id or '?'})")
            continue
        if dep_id == prereq_id:
            self_deps.append(dep_id)
            continue
        if dep_id not in known_document_ids:
            missing_refs.append(dep_id)
        if prereq_id not in known_document_ids:
            missing_refs.append(prereq_id)

        verified_edges.append(
            DocumentDependencyEdge(
                dependent_document_id=dep_id,
                prerequisite_document_id=prereq_id,
                dependency_type=str(entry.get("dependency_type") or "PREREQUISITE"),
                notes=entry.get("notes"),
                verification_status=verif,
                source_url=entry.get("source_url"),
            )
        )

    if missing_refs or self_deps:
        return DocumentDependencyReport(
            dependencies_status="INVALID_GRAPH",
            edges=verified_edges,
            recommended_order=[],
            missing_references=sorted(set(missing_refs)),
            self_dependencies=sorted(set(self_deps)),
            unverified_edges_excluded=unverified_excluded,
            note="Dependency graph failed validation due to missing document references or self-dependency.",
        )

    if not verified_edges:
        return DocumentDependencyReport(
            dependencies_status="UNKNOWN_UNRESEARCHED",
            edges=[],
            recommended_order=[],
            unverified_edges_excluded=unverified_excluded,
            note=(
                f"No verified dependency edges available ({unverified_excluded} unverified edge(s) excluded). "
                "Cannot construct a prerequisite sequence."
            ),
        )

    # Kahn's topological sort (prerequisite -> dependent), deterministic tie-break via min-heap
    nodes: set[str] = set()
    adj: dict[str, set[str]] = defaultdict(set)
    indegree: dict[str, int] = defaultdict(int)

    for edge in verified_edges:
        u = edge.prerequisite_document_id
        v = edge.dependent_document_id
        nodes.add(u)
        nodes.add(v)
        if v not in adj[u]:
            adj[u].add(v)
            indegree[v] += 1
        indegree.setdefault(u, 0)

    heap = [n for n in nodes if indegree[n] == 0]
    heapq.heapify(heap)
    order: list[str] = []

    while heap:
        curr = heapq.heappop(heap)
        order.append(curr)
        for nxt in sorted(adj[curr]):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                heapq.heappush(heap, nxt)

    if len(order) != len(nodes):
        return DocumentDependencyReport(
            dependencies_status="INVALID_GRAPH",
            edges=verified_edges,
            recommended_order=[],
            cycle_detected=True,
            unverified_edges_excluded=unverified_excluded,
            note="Cycle detected in verified document dependency graph; no valid sequence exists.",
        )

    return DocumentDependencyReport(
        dependencies_status="VERIFIED_GRAPH",
        edges=verified_edges,
        recommended_order=order,
        unverified_edges_excluded=unverified_excluded,
        note=(
            f"Valid prerequisite sequence computed from {len(verified_edges)} verified edge(s)."
            + (
                f" ({unverified_excluded} unverified edge(s) excluded.)"
                if unverified_excluded
                else ""
            )
        ),
    )
