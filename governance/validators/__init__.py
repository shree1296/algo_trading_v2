"""Governance validator package.

Phase 0 — Governance & Registries. Validators import ONLY Python stdlib +
``governance/fixtures/`` + ``governance/machine/``. They NEVER import runtime
modules (``backend_v2``, ``backend``). Enforced by ``no_runtime_leak.py``.

This package is additive-only and has zero runtime impact. Nothing in
``backend_v2`` imports this package.
"""

__version__ = "1.0.0"
