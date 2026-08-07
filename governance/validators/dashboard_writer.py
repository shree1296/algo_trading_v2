"""Dashboard writer — generates artifact/dashboard/*.json.

Phase 0 — stdlib-only. Aggregates governance validation state into the dashboard
artifact JSON files consumed by the (eventual) live governance dashboard:
governance_summary, ownership_graph, dependency_graph, missing_refs,
duplicate_ids, drift_report.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List

from .models import Finding, RegistryDoc, ValidationReport

_GOVERNANCE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DASHBOARD_DIR = os.path.join(_GOVERNANCE_ROOT, "artifacts", "dashboard")


def _findings_by(report: ValidationReport, rule_prefix: str) -> List[Dict[str, Any]]:
    return [f.to_dict() for f in report.findings if str(f.rule).startswith(rule_prefix)]


def write_dashboard(docs: List[RegistryDoc],
                    report: ValidationReport) -> Dict[str, str]:
    """Write all dashboard artifact files. Returns map of name -> path."""
    os.makedirs(DASHBOARD_DIR, exist_ok=True)

    # Summary.
    summary = {
        "registries": len(docs),
        "error_count": report.error_count(),
        "warning_count": report.warning_count(),
        "info_count": report.info_count(),
        "has_error": report.has_error(),
    }

    # Ownership graph nodes (from engine contract + projections).
    ownership_nodes: List[str] = []
    for doc in docs:
        if doc.name == "engine_contract_registry":
            for e in doc.entries:
                if isinstance(e, dict) and e.get("id"):
                    ownership_nodes.append(str(e["id"]))
        if doc.name == "projection_registry":
            for e in doc.entries:
                if isinstance(e, dict) and e.get("id"):
                    ownership_nodes.append(str(e["id"]))

    # Dependency graph edges.
    dep_edges: List[Dict[str, str]] = []
    for doc in docs:
        if doc.name == "dependency_graph":
            for e in doc.entries:
                if not isinstance(e, dict):
                    continue
                node = e.get("node")
                for dep in e.get("depends_on", []) or []:
                    if isinstance(node, str) and isinstance(dep, str):
                        dep_edges.append({"from": node, "to": dep})

    files = {
        "governance_summary.json": summary,
        "ownership_graph.json": {"nodes": ownership_nodes},
        "dependency_graph.json": {"edges": dep_edges},
        "missing_refs.json": _findings_by(report, "REFERENCE_RESOLUTION"),
        "duplicate_ids.json": _findings_by(report, "ID_UNIQUENESS"),
        "drift_report.json": _findings_by(report, "DRIFT"),
    }

    written: Dict[str, str] = {}
    for name, payload in files.items():
        path = os.path.join(DASHBOARD_DIR, name)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, sort_keys=True)
        written[name] = path
    return written
