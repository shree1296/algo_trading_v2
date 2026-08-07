"""CI entrypoint for the Phase 0 governance gate.

Phase 0 — stdlib-only. Invokes the governance_runner as a module (relative
imports require ``-m``) and propagates its exit code. This is the portable
CI hook referenced by the governance spec.

Usage:
    python scripts/run_governance_gate.py
"""

from __future__ import annotations

import os
import subprocess
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    cmd = [sys.executable, "-m", "governance.validators.governance_runner"]
    result = subprocess.run(cmd, cwd=_PROJECT_ROOT)
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
