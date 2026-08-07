"""DependencyGraph — governance-driven startup order.

Loads the canonical DEPENDENCY_GRAPH machine JSON, validates acyclicity, and
computes a topological startup order (dependencies first) and the reverse order
for shutdown. Governance JSON is the source of truth; nothing is hardcoded.
"""

from __future__ import annotations

import json
import os
from collections import defaultdict, deque
from typing import Any, Dict, List, Optional

_GOVERNANCE_MACHINE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "governance",
    "machine",
)


class DependencyCycleError(ValueError):
    """Raised when the dependency graph contains a cycle."""


class DependencyGraph:
    """Acyclic directed graph of engine nodes with depends_on edges."""

    def __init__(self, filter_kind: Optional[str] = None) -> None:
        #: node -> list of nodes it depends on (edges mean "depends on").
        self._deps: Dict[str, List[str]] = {}
        self._meta: Dict[str, Dict[str, Any]] = {}
        self._load(filter_kind=filter_kind)

    def _load(self, filter_kind: Optional[str]) -> None:
        path = os.path.join(_GOVERNANCE_MACHINE, "dependency_graph.json")
        if not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            return
        for entry in data.get("records", []):
            node = entry.get("node")
            if not isinstance(node, str):
                continue
            kind = entry.get("kind")
            if filter_kind is not None and kind != filter_kind:
                continue
            self._deps[node] = list(entry.get("depends_on") or [])
            self._meta[node] = entry

    def nodes(self) -> list[str]:
        return list(self._deps.keys())

    def dependencies_of(self, node: str) -> list[str]:
        return list(self._deps.get(node, []))

    def metadata(self, node: str) -> Dict[str, Any]:
        return self._meta.get(node, {})

    def has_cycle(self) -> List[str]:
        """Return the nodes involved in a cycle (empty list if acyclic)."""
        # Kahn-based cycle detection.
        indegree: Dict[str, int] = {n: 0 for n in self._deps}
        for node, deps in self._deps.items():
            for dep in deps:
                if dep in indegree:
                    indegree[dep] += 1
                else:
                    # Unknown dependency: treat as a cycle marker.
                    indegree[dep] = 1
        queue = deque([n for n, d in indegree.items() if d == 0])
        processed = 0
        while queue:
            n = queue.popleft()
            processed += 1
            for dep in self._deps.get(n, []):
                indegree[dep] -= 1
                if indegree[dep] == 0:
                    queue.append(dep)
        if processed == len(indegree):
            return []
        return [n for n, d in indegree.items() if d > 0]

    def topological_order(self) -> List[str]:
        """Return nodes in dependency-first order. Raises on cycle."""
        cycle = self.has_cycle()
        if cycle:
            raise DependencyCycleError(f"dependency cycle detected: {cycle}")
        order: List[str] = []
        visited: set[str] = set()
        temp: set[str] = set()

        def visit(n: str) -> None:
            if n in temp:
                return
            if n in visited:
                return
            temp.add(n)
            for dep in self._deps.get(n, []):
                visit(dep)
            temp.discard(n)
            if n in self._deps:  # only include known nodes
                visited.add(n)
                order.append(n)

        for n in self._deps:
            visit(n)
        return order

    def startup_order(self) -> List[str]:
        return self.topological_order()

    def shutdown_order(self) -> List[str]:
        return list(reversed(self.topological_order()))
