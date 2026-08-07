"""Unit tests for the governance-driven dependency graph."""

import pytest

from backend_v2.layer15_governance.dependency_graph import DependencyGraph, DependencyCycleError


def test_loads_governance_nodes():
    g = DependencyGraph()
    assert len(g.nodes()) > 0


def test_dependencies_of_known_node():
    g = DependencyGraph()
    # From the seed: ENG.FEATURE depends on ENG.MARKET.DATA.
    deps = g.dependencies_of("ENG.FEATURE")
    assert "ENG.MARKET.DATA" in deps


def test_governance_graph_is_acyclic():
    g = DependencyGraph()
    cycle = g.has_cycle()
    assert cycle == [], f"governance dependency graph has a cycle: {cycle}"


def test_topological_order_dependencies_first():
    g = DependencyGraph()
    order = g.topological_order()
    assert order, "expected a non-empty startup order"
    pos = {node: i for i, node in enumerate(order)}
    for node in order:
        for dep in g.dependencies_of(node):
            if dep in pos:
                assert pos[dep] < pos[node], f"{node} starts before its dep {dep}"


def test_shutdown_order_is_reverse():
    g = DependencyGraph()
    startup = g.topological_order()
    shutdown = g.shutdown_order()
    assert shutdown == list(reversed(startup))


def test_cycle_detection_raises():
    # Build a graph with an injected cycle.
    g = DependencyGraph.__new__(DependencyGraph)
    g._deps = {"A": ["B"], "B": ["A"]}
    with pytest.raises(DependencyCycleError):
        g.topological_order()
