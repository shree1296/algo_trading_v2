from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any, Dict, Iterable, Iterator, List, Optional, Set, Tuple


class SimpleDiGraph:
    """Lightweight directed graph to avoid external deps (e.g., networkx).

    Supports the subset of features used by EAVF.
    """

    def __init__(self) -> None:
        self._succ: Dict[str, Dict[str, Dict[str, Any]]] = defaultdict(dict)
        self._pred: Dict[str, Dict[str, Dict[str, Any]]] = defaultdict(dict)
        self._nodes: Dict[str, Dict[str, Any]] = {}

    def add_node(self, node: str, **attrs: Any) -> None:
        if node not in self._nodes:
            self._nodes[node] = {}
        self._nodes[node].update(attrs)

    def add_edge(self, u: str, v: str, **attrs: Any) -> None:
        self.add_node(u)
        self.add_node(v)
        self._succ[u][v] = attrs
        self._pred[v][u] = attrs

    def nodes(self, data: bool = False):
        if data:
            return list(self._nodes.items())
        return list(self._nodes.keys())

    def number_of_nodes(self) -> int:
        return len(self._nodes)

    def number_of_edges(self) -> int:
        return sum(len(v) for v in self._succ.values())

    def get_edge_data(self, u: str, v: str, default: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if u in self._succ and v in self._succ[u]:
            return self._succ[u][v]
        return default if default is not None else {}

    def successors(self, n: str) -> Iterable[str]:
        return list(self._succ.get(n, {}).keys())

    def in_edges(self, n: str) -> Iterable[Tuple[str, str]]:
        return [(u, n) for u in self._pred.get(n, {}).keys()]

    def has_path(self, source: str, target: str) -> bool:
        return self.shortest_path(source, target) is not None

    def shortest_path(self, source: str, target: str) -> Optional[List[str]]:
        if source == target:
            return [source]
        if source not in self._nodes or target not in self._nodes:
            return None

        q: deque[str] = deque([source])
        prev: Dict[str, Optional[str]] = {source: None}

        while q:
            u = q.popleft()
            for v in self.successors(u):
                if v not in prev:
                    prev[v] = u
                    if v == target:
                        # reconstruct
                        path: List[str] = [target]
                        cur: Optional[str] = target
                        while cur is not None:
                            cur = prev[cur]
                            if cur is not None:
                                path.append(cur)
                        path.reverse()
                        return path
                    q.append(v)
        return None

    def simple_cycles(self) -> List[List[str]]:
        """Best-effort cycle detection.

        Finds cycles via DFS back-edges. Returns each cycle as a list of nodes.
        Note: Not guaranteed minimal/complete enumeration.
        """

        cycles: List[List[str]] = []
        visited: Set[str] = set()
        stack: List[str] = []
        on_stack: Set[str] = set()

        def dfs(u: str) -> None:
            visited.add(u)
            stack.append(u)
            on_stack.add(u)

            for v in self.successors(u):
                if v not in visited:
                    dfs(v)
                elif v in on_stack:
                    # back edge -> cycle
                    try:
                        i = stack.index(v)
                        cyc = stack[i:] + [v]
                        # normalize: rotate so start is smallest string for stability
                        if len(cyc) >= 2:
                            body = cyc[:-1]
                            body_sorted = sorted(body)
                            # use first occurrence of smallest element as rotation point
                            smallest = body_sorted[0]
                            k = body.index(smallest)
                            norm = body[k:] + body[:k]
                            # dedupe by frozenset + length
                            key = (len(norm), tuple(norm))
                            if key not in {(len(c), tuple(c)) for c in cycles}:
                                cycles.append(norm)
                    except ValueError:
                        pass

            stack.pop()
            on_stack.remove(u)

        for n in list(self._nodes.keys()):
            if n not in visited:
                dfs(n)

        return cycles

    # convenience access patterns used by EAVF
    @property
    def _succ_public(self):
        return self._succ

    def __getitem__(self, node: str) -> Dict[str, Any]:
        return self._nodes[node]

    @property
    def nodes_data(self) -> Dict[str, Dict[str, Any]]:
        return self._nodes

    @property
    def nodes_attr(self) -> Dict[str, Dict[str, Any]]:
        return self._nodes

