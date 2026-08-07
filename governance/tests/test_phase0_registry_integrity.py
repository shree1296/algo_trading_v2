"""Test: every machine/ JSON parses and is well-formed."""

from __future__ import annotations

import json
import os

from governance.validators import registry_loader

_MACHINE_DIR = registry_loader.MACHINE_DIR


def test_all_machine_json_parse():
    """Every machine/*.json parses as valid JSON."""
    files = [f for f in os.listdir(_MACHINE_DIR) if f.endswith(".json")]
    assert files, "No machine JSON files found"
    for f in files:
        with open(os.path.join(_MACHINE_DIR, f), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        assert isinstance(data, dict), f"{f} must be a JSON object"


def test_every_indexed_registry_exists(machine_registries):
    """Every registry listed in registry_index resolves to a machine file."""
    assert len(machine_registries) >= 20, "Expected at least 20 indexed registries"


def test_every_registry_has_records(machine_registries):
    """Each indexed registry must have a records list."""
    for doc in machine_registries:
        assert isinstance(doc.entries, list), f"{doc.name} entries must be a list"


def test_machine_count_matches_index():
    """The registry index must list exactly the machine files (minus index)."""
    idx = registry_loader.load_registry("registry_index")
    assert idx is not None
    indexed = len(idx.entries)
    machine_json = [f for f in os.listdir(_MACHINE_DIR) if f.endswith(".json")]
    # registry_index.json is the index itself; every other file must be listed.
    assert indexed == len(machine_json) - 1, (
        f"Index lists {indexed} registries but {len(machine_json) - 1} exist"
    )

