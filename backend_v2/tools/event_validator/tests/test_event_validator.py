from __future__ import annotations

import sys
from pathlib import Path

import pytest

# When executing this file directly (python path/to/test_event_validator.py),
# sys.path[0] is the test directory, not the repo root. Ensure repo root is importable
# so `import backend_v2...` works consistently.
repo_root = Path(__file__).resolve().parents[4]
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from backend_v2.tools.event_validator.validator import validate_event_architecture



def test_validator_runs_on_repo(tmp_path: Path):
    # Use the real repo root (current project) to ensure no import errors.
    repo_root = Path(__file__).resolve().parents[4]
    res = validate_event_architecture(repo_root=repo_root, fail_on_error=False)
    assert res.graph.number_of_nodes() > 0

