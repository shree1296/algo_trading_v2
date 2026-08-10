# TODO_STABILIZATION — Master Implementation Backlog

**Purpose:** Single source of truth for all stabilization / migration / hardening work.
**Basis:** `reports/stabilization_consolidation.md` (verified architectural assessment).
**Rule:** No source code is modified until each task is explicitly started. Status column tracks progress.

### Status Legend
- 🔲 **Not Started**
- 🔄 **In Progress**
- ✅ **Complete**

### Priority Legend
- **P0** = Critical (blocks runtime stability / production)
- **P1** = High (architecture consolidation / cleanup)
- **P2** = Medium (migration completion / hardening)
- **P3** = Future (ROMALA AI Enterprise implementation)

---

## Phase A — Critical Runtime Stabilization (P0)

| # | Priority | Task | Affected Files | Dependencies | Effort | Validation Criteria | Rollback | Status |
|---|----------|------|----------------|--------------|--------|---------------------|----------|--------|
| A1 | P0 | **RESOLVED (verified):** Single canonical boot path confirmed — `launch.py` → `backend_v2.launch.main()` → `create_app()` → `uvicorn.Server.run()`. Remaining work is documentation + archive of stale root launchers (`restart_backend.py`, `restart_server.py`, `live_event_loop.py`, `execution_engine.py`) that may imply a second entrypoint | `backend_v2/launch.py`, `backend_v2/core/application.py`, root `launch.py`, `restart_backend.py`, `restart_server.py`, `live_event_loop.py`, `execution_engine.py` | None | S | README documents the single boot path; stale roots archived (delegating or removed) | Restore root scripts from `debug_archive/` | 🔲 |
| A2 | P0 | Verify scheduler is the single canonical instance; confirm zero importers of `backend_v2.engines.scheduler` | `backend_v2/engines/scheduler.py`, `backend_v2/layer2_runtime/scheduler.py` | None | S | grep shows no `from backend_v2.engines.scheduler import`; `test_scheduler_runtime.py` passes | Restore `engines/scheduler.py` | 🔲 |
| A3 | P0 | Verify execution coordinator canonical wiring; confirm `engines/execution_coordinator.py` orphaned except test | `backend_v2/engines/execution_coordinator.py`, `backend_v2/layer2_runtime/execution_coordinator.py`, `backend_v2/core/dependencies.py`, `backend_v2/tests/engines/test_execution_coordinator.py` | A2 | S | `get_execution_coordinator()` resolves from `layer2_runtime`; only test references engines version | Restore engines file / git revert | 🔲 |
| A4 | P0 | Remove duplicate `get_execution_manager` definition in `core/dependencies.py` (keep the AFTER definition) | `backend_v2/core/dependencies.py` | None | S | Only one `def get_execution_manager():` remains; `get_execution_manager` resolves correctly | git revert single hunk | 🔲 |
| A5 | P0 | Run full layer + enterprise test suite to establish a green baseline before any refactor | `backend_v2/tests/test_layer*.py`, `test_eventbus_integrity.py`, `test_deterministic_replay.py`, `test_scheduler_runtime.py`, `test_runtime_object_graph.py`, `test_production_readiness.py` | None | L | All tests pass; record baseline | N/A (baseline) | 🔲 |

---

## Phase B — Architecture Consolidation (P1)

| # | Priority | Task | Affected Files | Dependencies | Effort | Validation Criteria | Rollback | Status |
|---|----------|------|----------------|--------------|--------|---------------------|----------|--------|
| B1 | P1 | Delete `engines/scheduler.py` (canonical is `layer2_runtime/scheduler.py`) | `backend_v2/engines/scheduler.py` | A2 | S | No importers; remove file; `test_scheduler_runtime.py` passes | Restore file from VCS | 🔲 |
| B2 | P1 | Delete `engines/execution_coordinator.py` (canonical is `layer2_runtime/execution_coordinator.py`) | `backend_v2/engines/execution_coordinator.py`; update `tests/engines/test_execution_coordinator.py` to import canonical | A3 | S | Test passes against canonical; no `engines.execution_coordinator` importers | Restore file + revert test | 🔲 |
| B3 | P1 | Migrate monitoring primitives `circuit_breaker.py`, `health.py`, `metrics.py` to their canonical home `layer23_monitoring/` and delete `engines/` copies | `backend_v2/engines/{circuit_breaker,health,metrics}.py` → `backend_v2/layer23_monitoring/{circuit_breaker,engine_health,engine_metrics}.py`; all importers | None | M | `test_layer23_monitoring.py` + `test_monitoring_compat.py` pass; no `engines.circuit_breaker/health/metrics` importers | git revert; keep re-export shim optional | 🔲 |
| B4 | P1 | Migrate `engines/engine_context.py` and `engines/adapters/` to canonical homes (`shared/engine_context.py`, owning-layer adapters) per `CANONICAL_COMPONENT_MAP.md` §7 | `backend_v2/engines/engine_context.py`, `backend_v2/engines/adapters/*` | B3 | M | Importers updated; adapters resolve from owning layers; relevant layer tests pass | git revert | 🔲 |
| B5 | P1 | Remove remaining `engines/` framework files after migration (engine_contract/engine_registry/dependency_graph already moved to `layer15_governance/`) | `backend_v2/engines/*` (post-migration) | B1–B4 | S | `engines/` empty or removed; grep confirms no importers | git revert | 🔲 |

---

## Phase C — Repository Cleanup (P1)

| # | Priority | Task | Affected Files | Dependencies | Effort | Validation Criteria | Rollback | Status |
|---|----------|------|----------------|--------------|--------|---------------------|----------|--------|
| C1 | P1 | Quarantine ~70 root debug/tmp/fix scripts into `debug_archive/` (move, not delete) | root `debug_full_pipeline*.py`, `diag_*.py`, `fix*.py`, `tmp_*.py`, `cert_probe*.py`, `patch_*.py`, `apply_ui_refinement*.py`, `verify_*_wiring.py`, `debug_wire_check.py`, `inspect_*.py`, `test_stage*_*.py`, `validate_adaptive_ai.py`, `refine_dashboard_ui.py`, `fix2_sector_rotation.py`, etc. | None | M | `duplicates.json` re-run shows debug-script classes gone; no CI/test references root scripts | Move back from `debug_archive/` | 🔲 |
| C2 | P1 | Remove `.bak` / `.diag.bak` files from production tree | `backend_v2/layer1_market/market_state.py.bak`, `market_feed.py.diag.bak`, `backend_v2/layer2_runtime/scheduler_runtime.py.bak` | None | S | Files removed; no imports reference them | git restore | 🔲 |
| C3 | P1 | Remove duplicate `get_execution_manager` (also listed as A4 — ensure single execution) | `backend_v2/core/dependencies.py` | A4 | S | Covered by A4 | git revert | 🔲 |
| C4 | P1 | Re-run `scripts/repo_stabilization_analysis.py` **excluding `venv/`** to produce true project split-candidate list | `scripts/repo_stabilization_analysis.py`, `reports/stabilization_analysis_output.txt` | C1 | S | Report shows only project files ≥800 lines | N/A (analysis) | 🔲 |
| C5 | P1 | Clean the audit duplicate report (`reports/phase1_repository_audit/duplicates.json`) to reflect post-cleanup state | `reports/phase1_repository_audit/duplicates.json` | C1 | S | Duplicate classes/functions limited to production gaps | Re-run analysis | 🔲 |

---

## Phase D — Migration Completion (P2)

| # | Priority | Task | Affected Files | Dependencies | Effort | Validation Criteria | Rollback | Status |
|---|----------|------|----------------|--------------|--------|---------------------|----------|--------|
| D1 | P2 | Optionally split large cohesive services for readability (defer if not needed) | `backend_v2/layer5_scanners/scanner_manager.py`, `backend_v2/layer4_features/feature_service.py`, `backend_v2/services/portfolio_service.py` | C4 | L | Behavior unchanged; tests pass; line-count reduced | git revert | 🔲 |
| D2 | P2 | Extend contract validation to event schemas via `event_contract_registry.py` (align with governance `EVENT_SCHEMA_REGISTRY`) | `backend_v2/eventbus/event_contract_registry.py`, governance event fixtures | None | M | Enterprise bus rejects/records invalid envelopes per mode; `test_eventbus_integrity.py` + `test_deterministic_replay.py` pass | git revert | 🔲 |
| D3 | P2 | Consolidate dashboard services to avoid duplicate header/aggregation across `dashboard_router.py`, `dashboard_header_service.py`, `dashboard_status_builder.py` (verify single source) | `backend_v2/api/dashboard_router.py`, `backend_v2/services/dashboard_header_service.py`, `backend_v2/services/dashboard_status_builder.py` | None | M | `/dashboard/header` and `/dashboard/analytics` stay consistent; `test_dashboard_analytics_route.py` passes | git revert | 🔲 |
| D4 | P2 | Verify legacy `core/event_bus.py` remains a thin wrapper and no project runtime duplicates enterprise publish/deliver logic | `backend_v2/core/event_bus.py`, `backend_v2/eventbus/*` | None | M | Legacy bus forwards to canonical; no duplicated publish logic | git revert | 🔲 |

---

## Phase E — Production Hardening (P2)

| # | Priority | Task | Affected Files | Dependencies | Effort | Validation Criteria | Rollback | Status |
|---|----------|------|----------------|--------------|--------|---------------------|----------|--------|
| E1 | P2 | Wire circuit breaker + health + metrics from canonical `layer23_monitoring/` into the runtime lifecycle | `backend_v2/layer23_monitoring/{circuit_breaker,engine_health,engine_metrics}.py`, `backend_v2/core/lifecycle.py`, `backend_v2/core/application.py` | B3 | M | Boilerplate wiring present; `test_layer23_monitoring.py` + `test_monitoring_compat.py` pass | git revert | 🔲 |
| E2 | P2 | Add startup/shutdown idempotency + health-check guards to boot entrypoint | `backend_v2/core/application.py`, `backend_v2/core/lifecycle.py`, `backend_v2/core/application_lifecycle.py` | A1 | M | Restart-backend flow idempotent; `test_application_lifecycle.py` + `test_shutdown_lifecycle.py` pass | git revert | 🔲 |
| E3 | P2 | Add alerting/observability hooks for event bus DLQ, contract-rule failures, and scheduler errors | `backend_v2/eventbus/bus.py`, `backend_v2/layer2_runtime/scheduler.py`, `backend_v2/layer23_monitoring/*` | D2, E1 | M | Metrics exposed; DLQ/retry observable; enterprise bus health_check complete | git revert | 🔲 |

---

## Phase F — ROMALA AI Enterprise Implementation (P3)

| # | Priority | Task | Affected Files | Dependencies | Effort | Validation Criteria | Rollback | Status |
|---|----------|------|----------------|--------------|--------|---------------------|----------|--------|
| F1 | P3 | Make enterprise event bus the default delivery path (opt-in consumers migrate from legacy bus) | `backend_v2/eventbus/*`, `backend_v2/core/dependencies.py`, consumers | D2, D4 | L | All production subscriptions use enterprise facade; legacy bus remains thin wrapper | git revert | 🔲 |
| F2 | P3 | Federate governance registries (events, engines, features, decisions, formulas, projections, apis, dependencies) into a single read path | `governance/*`, `backend_v2/layer15_governance/*`, `backend_v2/core/*` | D2 | L | One registry loader; `governance/validators/*` against all seed fixtures | git revert | 🔲 |
| F3 | P3 | Consolidate AI learning/explainability/decision provenance into enterprise event store for replay/audit | `backend_v2/eventbus/event_store.py`, `backend_v2/layer14_learning/*`, `backend_v2/layer16_explainability/*` | F1 | L | Replay of learning/explainability events works; audit trail complete | git revert | 🔲 |

---

## Summary Counts

| Phase | Tasks | P0 | P1 | P2 | P3 |
|-------|-------|----|----|----|----|
| A — Critical Runtime Stabilization | 5 | 5 | — | — | — |
| B — Architecture Consolidation | 5 | — | 5 | — | — |
| C — Repository Cleanup | 5 | — | 5 | — | — |
| D — Migration Completion | 4 | — | — | 4 | — |
| E — Production Hardening | 3 | — | — | 3 | — |
| F — ROMALA AI Enterprise | 3 | — | — | — | 3 |
| **Total** | **25** | **5** | **10** | **7** | **3** |

---

## Recommended Execution Order

1. **Phase A** (green baseline + boot entrypoint + scheduler/coordinator/deps fixes) — P0.
2. **Phase B** (architecture consolidation: remove `engines/` duplicates, migrate monitoring primitives).
3. **Phase C** (repository cleanup: quarantine root scripts, remove `.bak`, re-run analysis excluding `venv/`).
4. **Phase D** (migration completion: optional splits, event contract validation, dashboard/eventbus consolidation).
5. **Phase E** (production hardening: circuit-breaker/health/metrics wiring, idempotent boot, observability).
6. **Phase F** (ROMALA AI Enterprise implementation: enterprise-bus default, governance federation, AI provenance).

*This document is the authoritative backlog. Update the Status column as each task is started/completed.*
