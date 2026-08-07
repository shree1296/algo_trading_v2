# ROMALA AI — Migration Plan

**Purpose:** Sequenced, atomic, reversible migration steps to reach the Single Source of Truth Architecture. Each step is gated and reversible. No business-logic changes.

**Ordering principle:** Do all documentation first, then the lowest-risk moves, then the highest-risk (event bus) last, verifying tests after each migration.

---

## Phase M0 — Documentation (written, no code change)

- [x] `ARCHITECTURE_CONSOLIDATION_REPORT.md`
- [x] `CANONICAL_COMPONENT_MAP.md`
- [x] `DUPLICATE_ANALYSIS.md`
- [x] `MIGRATION_PLAN.md` (this file)
- [x] `SINGLE_SOURCE_OF_TRUTH.md`
- [ ] Add "Single Source of Truth Architecture" section to enterprise docs (ENTERPRISE_IMPLEMENTATION_SPEC.md, CONSTITUTION.md, COMPANION.md, TRANSFORMATION_ROADMAP.md, ARCHITECTURE.md).

**Gate:** All docs present.

---

## Phase M1 — Engine framework redistribution (additive, low risk)

Move/merge the Phase 2 `engines/` framework into owning layers. **Additive first** (create canonical target, rewire, then delete duplicate).

### M1.1 Contract & Governance (Layer 15)
- [x] Create `layer15_governance/engine_contract.py` = copy of `engines/engine_contract.py`. (Category A canonical)
- [x] Create `layer15_governance/engine_registry.py` = copy of `engines/engine_registry.py`.
- [x] Create `layer15_governance/dependency_graph.py` = copy of `engines/dependency_graph.py`.
- [x] Update internal imports (relative → `layer15_governance`): adapters (generic/market/probability/risk/execution), `tools/smoke_engines.py`, `backend_v2/core/dependencies.py`, tests (`test_engine_contract`, `test_engine_registry`, `test_dependency_graph`, `test_execution_coordinator`, `test_generic_adapter`).
- [x] Delete `engines/engine_contract.py`, `engines/engine_registry.py`, `engines/dependency_graph.py` (duplicates moved).
- [x] **Gate PASSED:** engine 88 passed, governance 23 passed, smoke ALL PASSED.

### M1.2 Runtime (Layer 2)
**Decision (revised after repo scan):** `layer2_runtime/scheduler.py` is the CANONICAL scheduler (asyncio, `register_job`/`run_job`/`pause`/`resume`/`cancel_all`), used by `SchedulerRuntime`, `RuntimeManager`, `heartbeat`, `startup_pipeline`, `shutdown_pipeline`. Must NOT be replaced or duplicated.

- [ ] Move `engines/execution_coordinator.py` → `layer2_runtime/execution_coordinator.py` (no existing equivalent; single canonical coordinator).
- [ ] Merge cadence capabilities from `engines/scheduler.py` (`CADENCE_INTERVALS`, `ScheduledEngine`, engine-tick handling) into canonical `layer2_runtime/scheduler.py`. NO second scheduler file.
- [ ] Update imports: `core/dependencies.py`, `tools/smoke_engines.py`, `tests/engines/test_execution_coordinator.py`, `tests/engines/test_scheduler.py`.
- [ ] Delete `engines/scheduler.py`. No wrapper/compat scheduler (unless an import cannot yet migrate — none such).
- [ ] **Gate:** engine + governance + eventbus + runtime + smoke all green; no import from `backend_v2.engines.scheduler`/`execution_coordinator` remains.

### M1.3 Monitoring (Layer 23)
1. Create `layer23_monitoring/engine_metrics.py` = copy of `engines/metrics.py`.
2. Create `layer23_monitoring/engine_health.py` = copy of `engines/health.py`.
3. Create `layer23_monitoring/circuit_breaker.py` = copy of `engines/circuit_breaker.py`.
4. **Gate:** metrics + health + circuit-breaker tests pass.

### M1.4 Shared (cross-cutting)
1. Create `backend_v2/shared/engine_context.py` = copy of `engines/engine_context.py`.
2. Create `backend_v2/shared/generic_adapter.py` = copy of `engines/adapters/generic_adapter.py`.
3. **Gate:** engine-context + generic-adapter tests pass.

### M1.5 Engine-specific adapters → owning layers
1. `layer1_market/market_adapter.py` (from `engines/adapters/market_adapter.py`)
2. `layer6_probability/probability_adapter.py`
3. `layer8_risk/risk_adapter.py`
4. `layer9_execution/execution_adapter.py`
5. **Gate:** specialized-adapter tests pass.

### M1.6 Rewire DI + tests
1. Update `backend_v2/core/dependencies.py` engine imports to new canonical paths.
2. Update all `backend_v2/tests/engines/*` import paths (or relocate tests to match module homes).
3. Update `tools/smoke_engines.py` imports.
4. Update `pytest.ini` testpaths.
5. **Gate:** full engine + governance + eventbus + runtime + regression suites green.

### M1.7 Remove `engines/` duplicates
1. Delete `engines/` duplicate files (now relocated).
2. **Gate:** all suites green; no `from backend_v2.engines import` remains.

---

## Phase M2 — Event Bus consolidation (highest risk, last)

1. Confirm `eventbus/` is authoritative (already adopted in Phase 1).
2. Rewrite `core/event_bus.py` as a **thin backward-compatible wrapper** (Category C) that forwards `publish`/`publish_sync`/`subscribe`/`unsubscribe`/`health_check` to the canonical `eventbus/` bus. **Zero duplicate runtime logic.**
3. Verify every runtime module that imports `core.event_bus` still works via the wrapper.
4. **Gate:** eventbus tests + runtime tests + regression tests green.

---

## Phase M3 — Configuration single-origin

1. Confirm `config/` is the single config loader. Remove any duplicate config loading in layer modules.
2. **Gate:** config tests + runtime green.

---

## Phase M4 — Per-layer registry binding

1. Bind each per-layer `*_registry.py` to the single governance registry (Layer 15). No duplicate registry kind.
2. **Gate:** governance tests green.

---

## Phase M5 — Dead-code removal (Category D)

1. Run dead-code scan (existing `tools/` + `debug_reports/dead_code_report.md`) to identify obsolete modules.
2. Remove confirmed obsolete files (e.g., `.bak` files, unused patches).
3. **Gate:** all suites green.

---

## Phase M6 — Final validation

1. Run FULL suite: governance + eventbus + engine + runtime + smoke + regression.
2. Confirm zero duplicate runtime logic remains.
3. Update `TODO_PHASE2.md` and `TRANSFORMATION_ROADMAP.md` to reflect consolidation completion.
4. Record `PHASE2_CONSOLIDATION_COMPLETE`.

---

## Rollback Procedure

Each migration is a single atomic move + import rewire. Rollback = move file back to original path + revert imports + re-run tests. Because migrations are additive-first (create target → rewire → delete source), rollback is always safe (delete target, restore source).

---

## Risk Register

| Step | Risk | Mitigation |
|------|------|------------|
| M1.6 DI rewire | Broken runtime imports | Run full suite after each rewire; additive-first |
| M2 event bus wrapper | Runtime behavior change | Keep legacy public API; wrapper forwards; run eventbus+runtime tests |
| M5 dead-code removal | Accidental deletion of used module | Gate on dead-code scan before delete; version control |
| Per-layer registry rebind | Registry drift | Governance tests catch |
