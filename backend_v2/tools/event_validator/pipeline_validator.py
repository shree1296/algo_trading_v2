from __future__ import annotations

from dataclasses import dataclass
from typing import List, Set, Tuple

from .graph import SimpleDiGraph


@dataclass

class PipelineIssue:
    kind: str
    message: str
    path: List[str]


def validate_pipelines(g: SimpleDiGraph) -> List[PipelineIssue]:

    """Validate missing/terminal/looping pipelines.

    This is a conservative validator based on graph topology only.
    """

    issues: list[PipelineIssue] = []

    # Root events: event nodes with at least one incoming edge from publisher (i.e., graph has publishers)
    event_nodes = [n for n, d in g.nodes(data=True) if d.get("kind") == "event"]

    # Find event nodes that are reachable from some publisher; treat them as roots.
    roots: set[str] = set()
    for ev in event_nodes:
        # Root if there is at least one incoming publisher->event edge.
        if any(g.get_edge_data(pn, ev, default={}).get("rel") == "publishes" for pn, _ in g.in_edges(ev)):
            roots.add(ev)


    # If none, use all events as potential roots
    if not roots:
        roots = set(event_nodes)

    def is_terminal_event(ev: str) -> bool:
        # Terminal if event has no outgoing subscriber edges (EV -> SUB)
        return not any(g.get_edge_data(ev, succ, {}).get("rel") == "subscribes" for succ in g.successors(ev))

    # Loop detection among events only (EV->SUB edges do not connect back, but publishers might be absent).
    # We'll detect cycles in subgraph containing events and edges that preserve direction via intermediate nodes.
    cycles = g.simple_cycles()

    for cyc in cycles:
        issues.append(
            PipelineIssue(
                kind="cycle",
                message="Recursive/loop cycle detected in event pipeline graph.",
                path=cyc,
            )
        )

    # Dead ends / stopped pipelines: any root->event path that ends at an event with no outgoing subscribers.
    for r in roots:
        for ev in event_nodes:
            # consider events reachable from root
            if g.has_path(r, ev):

                if is_terminal_event(ev):
                    # record once per root+terminal event
                    path = g.shortest_path(r, ev) or [r, ev]

                    issues.append(
                        PipelineIssue(
                            kind="dead_end",
                            message=f"Pipeline terminates at dead-end event node: {g.nodes_attr.get(ev, {}).get('event_name')}",
                            path=path,
                        )
                    )

    return issues

