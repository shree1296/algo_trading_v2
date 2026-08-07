"""Markdown renderer — Registry Grammar v1.

Phase 0 — stdlib-only. Renders a machine JSON registry to a Markdown doc under
``governance/registries/`` using the closed Registry Grammar v1 (headers,
pipe tables, structured sections). Deterministic and order-preserving.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List

from .models import RegistryDoc
from .registry_loader import _GOVERNANCE_ROOT

REGISTRIES_DIR = os.path.join(_GOVERNANCE_ROOT, "registries")


def _render_metadata_headers(data: Dict[str, Any]) -> List[str]:
    lines: List[str] = []
    for key in ("registry", "version", "owner", "status", "schema_version"):
        if key in data:
            lines.append(f"- **{key.capitalize()}:** {data[key]}")
    return lines


def _render_table(rows: List[Dict[str, Any]]) -> List[str]:
    if not rows:
        return []
    # Use the union of keys, preserving order of first appearance.
    columns: List[str] = []
    for row in rows:
        for k in row.keys():
            if k not in columns:
                columns.append(k)
    out: List[str] = []
    header = "| " + " | ".join(columns) + " |"
    sep = "| " + " | ".join(["---"] * len(columns)) + " |"
    out.append(header)
    out.append(sep)
    for row in rows:
        cells = []
        for c in columns:
            v = row.get(c, "")
            if isinstance(v, (list, dict)):
                v = json.dumps(v, sort_keys=True)
            cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return out


def render_registry(doc: RegistryDoc) -> str:
    """Render a single machine registry to Markdown (Grammar v1)."""
    lines: List[str] = []
    lines.append(f"# {doc.name}")
    lines.append("")
    if isinstance(doc.data, dict):
        lines.extend(_render_metadata_headers(doc.data))
        lines.append("")
    if doc.entries:
        lines.append("## Records")
        lines.append("")
        lines.extend(_render_table(doc.entries))
        lines.append("")
    return "\n".join(lines)


def render_all(registry_docs: List[RegistryDoc]) -> List[str]:
    """Render all registries to the registries/ directory. Returns written paths."""
    os.makedirs(REGISTRIES_DIR, exist_ok=True)
    written: List[str] = []
    for doc in registry_docs:
        if doc.name == "registry_index":
            continue
        text = render_registry(doc)
        path = os.path.join(REGISTRIES_DIR, f"{doc.name}.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        written.append(path)
    return written
