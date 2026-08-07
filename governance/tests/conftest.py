"""Pytest fixtures for governance architecture tests.

Phase 0 — stdlib-only. Loads machine registries via the governance validators'
registry_loader so tests share one canonical access path.
"""

from __future__ import annotations

import os
import sys

import pytest

# Ensure ``governance`` package is importable regardless of pytest rootdir.
_GOVERNANCE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PROJECT_ROOT = os.path.dirname(_GOVERNANCE_ROOT)
for _p in (_GOVERNANCE_ROOT, _PROJECT_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from governance.validators import registry_loader  # noqa: E402


@pytest.fixture(scope="session")
def machine_registries():
    """Return all machine registries listed in registry_index."""
    docs = registry_loader.load_all_registries("registry_index")
    assert docs, "No machine registries loaded from registry_index.json"
    return docs


@pytest.fixture(scope="session")
def governance_fixtures():
    """Return all 9 seed fixture names and their parsed JSON."""
    names = [
        "seed_fields", "seed_engines", "seed_events", "seed_decisions",
        "seed_formulas", "seed_features", "seed_projections", "seed_apis",
        "seed_dependencies",
    ]
    out = {}
    for name in names:
        data = registry_loader.load_fixture(name)
        assert data is not None, f"Missing fixture {name}.json"
        out[name] = data
    return out

