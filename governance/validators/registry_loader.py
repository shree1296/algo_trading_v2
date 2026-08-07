"""Registry loader — loads machine/ JSON registries.

Phase 0 — stdlib-only. Reads the canonical machine source (JSON).
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from .models import RegistryDoc

_GOVERNANCE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MACHINE_DIR = os.path.join(_GOVERNANCE_ROOT, "machine")
FIXTURES_DIR = os.path.join(_GOVERNANCE_ROOT, "fixtures")


def load_registry(name: str) -> Optional[RegistryDoc]:
    """Load a single machine registry by filename (without .json)."""
    path = os.path.join(MACHINE_DIR, f"{name}.json")
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    entries = data.get("records", []) if isinstance(data, dict) else []
    return RegistryDoc(name=name, path=path, data=data, entries=entries)


def load_all_registries(index_name: str = "registry_index") -> List[RegistryDoc]:
    """Load all registries listed in the registry index."""
    idx = load_registry(index_name)
    if idx is None:
        return []
    out: List[RegistryDoc] = []
    for entry in idx.entries:
        name = entry.get("registry") or entry.get("name")
        if not name:
            continue
        doc = load_registry(name.lower())
        if doc is not None:
            out.append(doc)
    return out


def load_fixture(name: str) -> Optional[Dict[str, Any]]:
    """Load a seed fixture (Phase -1) by filename (without .json)."""
    path = os.path.join(FIXTURES_DIR, f"{name}.json")
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def extract_ids(doc: RegistryDoc) -> List[str]:
    """Extract all namespaced IDs from a registry's entries."""
    ids: List[str] = []
    for entry in doc.entries:
        if isinstance(entry, dict):
            eid = entry.get("id")
            if eid:
                ids.append(str(eid))
    return ids
