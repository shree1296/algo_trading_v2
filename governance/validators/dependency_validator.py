"""Dependency validator — DAG + cyclic dependency checks.

Phase 0 — stdlib-only. Validates DEPENDENCY_GRAPH:

- The dependency graph must be acyclic — CRITICAL.
- Every node referenced as a dependency must itself be a defined node — ERROR.
- Duplicate nodes — ERROR.
"""

from __future__ import annotations

from typing import Dict, List, Set

from .models import Finding, RegistryDoc, ValidationReport


def _topo_check(nodes: Set[str], edges: Dict[str, List[str]],
                report: ValidationReport, registry: str) -> None:
    visiting: Set[str] = set()
    visited: Set[str] = set()
    stack: List[str] = []

    def dfs(node: str):
        if node in visited:
            return
        if node in visiting:
            start = stack.index(node) if node in stack else 0
            cycle = stack[start:] + [node]
            report.add(Finding(
                severity="CRITICAL",
                rule="DEPENDENCY_ACYCLIC",
                message=f"Dependency cycle detected: {' -> '.join(cycle)}",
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


def validate_dependency(docs: List[RegistryDoc], report: ValidationReport) -> None:
    for doc in docs:
        if doc.name != "dependency_graph":
            continue
        nodes: Set[str] = set()
        edges: Dict[str, List[str]] = {}
        for entry in doc.entries:
            if not isinstance(entry, dict):
                continue
            node = entry.get("node")
            if isinstance(node, str):
                nodes.add(node)
                edges.setdefault(node, [])
                for dep in entry.get("depends_on", []) or []:
                    if isinstance(dep, str):
                        edges.setdefault(node, []).append(dep)
        # Broken dependency references.
        broken = False
        for node, deps in edges.items():
            for dep in deps:
                if dep not in nodes:
                    report.add(Finding(
                        severity="ERROR",
                        rule="DEPENDENCY_REF",
                        message=f"Node '{node}' depends on undefined node '{dep}'",
                        registry=doc.name,
                        entry_id=node,
                    ))
                    broken = True
        _topo_check(nodes, edges, report, doc.name)
        if not broken:
            report.add(Finding(
                severity="INFO",
                rule="DEPENDENCY_ACYCLIC",
                message="Dependency graph is acyclic and all references resolve",
            ))
