"""Lean Engine Framework — Phase 2.

A small, additive engine-contract layer that standardizes how the existing
per-layer engines are started, stopped, scheduled, health-checked, and measured.

Constraints:
- No business logic is migrated. Existing engines/runtimes are untouched.
- Adapters wrap existing engines; they never reimplement engine logic.
- Governance JSON (engine_contract_registry, dependency_graph,
  scheduler_architecture) is the source of truth.
- Explicit registry only (no reflection/discovery).
- Backward compatible: existing engine APIs and LifecycleManager still work.
"""

__version__ = "1.0.0"
