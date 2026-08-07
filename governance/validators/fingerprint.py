"""Architecture Fingerprint — determinism-stable SHA256.

Phase 0 — stdlib-only. Canonicalizes the machine registries (excluding timestamps
and absolute paths) and hashes them with SHA-256. The fingerprint is written to
``artifact/fingerprint/fingerprint_latest.json``. ``test_phase0_fingerprint.py``
asserts it is stable and deterministic across runs.
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Any, Dict, List

from .models import RegistryDoc, ValidationReport

_GOVERNANCE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FINGERPRINT_DIR = os.path.join(_GOVERNANCE_ROOT, "artifacts", "fingerprint")


def _canonicalize(obj: Any) -> str:
    """Serialize obj canonically (sorted keys, stable separators)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _drop_timestamp_fields(entry: Dict[str, Any]) -> Dict[str, Any]:
    """Remove time/absolute-path fields so the hash is deterministic across runs."""
    copies: Dict[str, Any] = {}
    for k, v in entry.items():
        if k in ("generated_at", "source", "source_paths"):
            continue
        if isinstance(v, dict):
            copies[k] = _drop_timestamp_fields(v)
        elif isinstance(v, list):
            copies[k] = [
                _drop_timestamp_fields(i) if isinstance(i, dict) else i for i in v
            ]
        else:
            copies[k] = v
    return copies


def compute_fingerprint(docs: List[RegistryDoc]) -> str:
    """Compute the architecture fingerprint over all machine registries."""
    payload = []
    ordered = sorted(docs, key=lambda d: d.name)
    for doc in ordered:
        data = doc.data
        if not isinstance(data, dict):
            continue
        payload.append(_canonicalize(_drop_timestamp_fields(data)))
    digest = hashlib.sha256("".join(payload).encode("utf-8")).hexdigest()
    return digest


def write_fingerprint(docs: List[RegistryDoc]) -> str:
    """Compute and persist the fingerprint; returns the hex digest."""
    digest = compute_fingerprint(docs)
    os.makedirs(FINGERPRINT_DIR, exist_ok=True)
    path = os.path.join(FINGERPRINT_DIR, "fingerprint_latest.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({
            "fingerprint": digest,
            "algorithm": "sha256",
            "registries": len(docs),
        }, fh, indent=2, sort_keys=True)
    return digest
