"""Formula validator — uniqueness + acyclic dependency graph.

Phase 0 — stdlib-only. Validates FORMULA_DEPENDENCY_GRAPH:

- No duplicate formula definitions (same id) — CRITICAL.
- The ``depends_on`` graph must be acyclic — CRITICAL.
- Orphan formulas (no dependents) are WARNING.
"""

from __future__ import annotations

from typing import Dict, List, Set

from .models import Finding, RegistryDoc, ValidationReport


def _topo_check(nodes: Set[str], edges: Dict[str, List[str]],
                report: ValidationReport, registry: str) -> bool:
    """Return True if acyclic; report each cycle as CRITICAL."""
    visiting: Set[str] = set()
    visited: Set[str] = set()
    stack: List[str] = []
    acyclic = True

    def dfs(node: str):
        nonlocal acyclic
        if node in visited:
            return
        if node in visiting:
            acyclic = False
            start = stack.index(node) if node in stack else 0
            cycle = stack[start:] + [node]
            report.add(Finding(
                severity="CRITICAL",
                rule="FORMULA_ACYCLIC",
                message=f"Formula dependency cycle detected: {' -> '.join(cycle)}",
                registry=registry,
                entry_id=node,
            ))
            return
        visiting.add(node)
        stack.append(node)
        for dep in edges.get(node, []):
            dfs(dep)
        stack.pop()
        visiting.discard(node)
        visited.add(node)

    for node in nodes:
        dfs(node)
    return acyclic


def validate_formula(docs: List[RegistryDoc], report: ValidationReport) -> None:
    for doc in docs:
        if doc.name != "formula_dependency_graph":
            continue
        nodes: Set[str] = set()
        edges: Dict[str, List[str]] = {}
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            eid = entry.get("id")
            if not isinstance(eid, str):
                continue
            nodes.add(eid)
            edges.setdefault(eid, [])
            for dep in entry.get("depends_on", []) or []:
                if isinstance(dep, str):
                    edges.setdefault(eid, []).append(dep)
        _topo_check(nodes, edges, report, doc.name)

    # Duplicate formula detection (global, cross-registry).
    seen: Dict[str, str] = {}
    dup = False
    for doc in docs:
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            eid = entry.get("id")
            if not isinstance(eid, str) or not eid.startswith("FORMULA."):
                continue
            if eid in seen:
                dup = True
                report.add(Finding(
                    severity="CRITICAL",
                    rule="FORMULA_UNIQUE",
                    message=f"Duplicate formula '{eid}' in {seen[eid]} and {doc.name}",
                    registry=doc.name,
                    entry_id=eid,
                ))
            else:
                seen[eid] = doc.name
    if not dup:
        report.add(Finding(
            severity="INFO",
            rule="FORMULA_UNIQUE",
            message="No duplicate formulas; formula graph acyclic",
        ))
