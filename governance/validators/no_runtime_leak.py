"""No-runtime-leakage static scan.

Phase -1/0 — stdlib-only. Statically scans all ``governance/`` modules and rejects
any import that resolves into ``backend_v2``, ``backend``, or any runtime module.

Enforced allowed dependency chain:
    governance -> stdlib -> json -> markdown (rendered docs)
Forbidden dependency chain:
    governance -> backend -> runtime -> database -> event bus -> services -> engines
"""

from __future__ import annotations

import os
import re

from .models import Finding, ValidationReport

_GOVERNANCE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Runtime module roots that governance must never import.
_RUNTIME_ROOTS = ("backend_v2", "backend", "backend_v2.")


def _iter_py_files(root: str):
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            if name.endswith(".py"):
                yield os.path.join(dirpath, name)


def scan_no_runtime_leak(report: ValidationReport) -> None:
    """Scan all governance .py files for runtime imports."""
    import_re = re.compile(r"^\s*(?:import|from)\s+([A-Za-z0-9_.]+)")
    leaked = False
    for path in _iter_py_files(_GOVERNANCE_ROOT):
        with open(path, "r", encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                m = import_re.match(line)
                if not m:
                    continue
                module = m.group(1)
                if module.startswith(_RUNTIME_ROOTS):
                    report.add(Finding(
                        severity="CRITICAL",
                        rule="NO_RUNTIME_LEAK",
                        message=f"governance module imports runtime module '{module}'",
                        registry="governance",
                    ))
                    leaked = True
    if not leaked:
        report.add(Finding(
            severity="INFO",
            rule="NO_RUNTIME_LEAK",
            message="No governance module imports a runtime module",
        ))
