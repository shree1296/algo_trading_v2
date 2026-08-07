"""Test: fingerprint is stable and deterministic across runs."""

from __future__ import annotations

import os
import tempfile

from governance.validators import fingerprint


def test_fingerprint_deterministic(machine_registries):
    """The same input registries produce the same SHA256 digest."""
    f1 = fingerprint.compute_fingerprint(machine_registries)
    f2 = fingerprint.compute_fingerprint(machine_registries)
    assert f1 == f2, "Fingerprint is not deterministic across identical inputs"
    assert len(f1) == 64, "Fingerprint must be a SHA256 hex digest (64 chars)"


def test_fingerprint_stable_after_write(machine_registries):
    """Writing the fingerprint snapshot is reproducible and readable."""
    with tempfile.TemporaryDirectory() as tmp:
        old_dir = fingerprint.FINGERPRINT_DIR
        try:
            fingerprint.FINGERPRINT_DIR = tmp
            digest = fingerprint.write_fingerprint(machine_registries)
            path = os.path.join(tmp, "fingerprint_latest.json")
            assert os.path.exists(path)
            import json
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            assert data["fingerprint"] == digest
        finally:
            fingerprint.FINGERPRINT_DIR = old_dir


def test_fingerprint_changes_with_content(machine_registries):
    """A registry content change must change the fingerprint."""
    f1 = fingerprint.compute_fingerprint(machine_registries)
    from governance.validators.models import RegistryDoc

    mutated = []
    for doc in machine_registries:
        data = dict(doc.data or {})
        data["version"] = "99.0.0"
        mutated.append(RegistryDoc(name=doc.name, path=doc.path, data=data,
                                   entries=doc.entries))
    f2 = fingerprint.compute_fingerprint(mutated)
    assert f1 != f2, "Fingerprint did not change when registry version changed"

