# Phase 2 — Lean Engine Framework (Implementation Tracker)

Authority: ENTERPRISE_IMPLEMENTATION_SPEC.md (Phase 2) > TRANSFORMATION_ROADMAP.md > ENTERPRISE_ARCHITECTURE.md
Rule: Lean, additive, performance-focused. No business-logic migration. No enterprise orchestration.
Existing engines/runtimes untouched; adapters wrap them. Governance JSON is the source of truth.

## Decision (approved)
- ✅ Keep governance foundation (Phase 0) + Enterprise Event Bus (Phase 1).
- ✅ Lean 8-module framework (not 17).
- ✅ Explicit ENGINE_REGISTRY (no reflection/discovery).
- ✅ GenericAdapter as default (~90% of engines); specialized adapters only for Market Feed, Probability, Risk, Execution.
- ✅ ExecutionCoordinator (pipeline-aware) instead of a generic EngineManager.
- ✅ EngineContext shared across engines.
- ✅ Metrics = technical + trading-performance.
- ✅ Scheduler cadences: EVENT / FAST / NORMAL / SLOW.
- ✅ Circuit breaker: 3 failures → disable → auto-recover after timeout.
- ✅ Health states: OK / WARNING / DEGRADED / FAILED.
- ✅ Keep existing LifecycleManager; engine framework sits underneath it (LifecycleManager → ExecutionCoordinator → EngineContract).

## Phase 2 — Lean Engine Framework
- [ ] Create `backend_v2/engines/__init__.py`
- [ ] Create `engine_contract.py` (EngineContract ABC + simple state enum CREATED/READY/RUNNING/STOPPED/FAILED)
- [ ] Create `engine_context.py` (shared Market Snapshot, Time, Session, Config, Event Bus, Metrics, Logger, State, Cache)
- [ ] Create `engine_registry.py` (explicit ENGINE_REGISTRY mapping ENG.* id → adapter; loads engine_contract_registry.json)
- [ ] Create `dependency_graph.py` (loads dependency_graph.json; acyclic; topological startup order; reverse shutdown)
- [ ] Create `execution_coordinator.py` (pipeline-aware start/stop/process; wraps existing lifecycle)
- [ ] Create `scheduler.py` (cadence EVENT/FAST/NORMAL/SLOW from scheduler_architecture.json)
- [ ] Create `metrics.py` (technical + trading metrics)
- [ ] Create `health.py` (OK/WARNING/DEGRADED/FAILED aggregation)
- [ ] Create `circuit_breaker.py` (3 failures → disable → auto-recover after timeout)
- [ ] Create `adapters/__init__.py`
- [ ] Create `adapters/generic_adapter.py` (default wrapper)
- [ ] Create `adapters/market_adapter.py` (ENG.MARKET.DATA)
- [ ] Create `adapters/probability_adapter.py` (ENG.PROBABILITY)
- [ ] Create `adapters/risk_adapter.py` (ENG.RISK)
- [ ] Create `adapters/execution_adapter.py` (ENG.EXECUTION)
- [ ] Add tests `backend_v2/tests/engines/` (contract, context, registry, dependency_graph, execution_coordinator, scheduler, metrics, health, circuit_breaker)
- [ ] Wire `get_execution_coordinator` DI provider in `backend_v2/core/dependencies.py`
- [ ] Register coordinator in `backend_v2/core/application.py` lifespan (additive, try/except, disabled until validated)
- [ ] Add `backend_v2/tests/engines` to `pytest.ini`
- [ ] Run governance runner (must exit 0) + full engine/governance/eventbus suites
- [ ] Verify zero business-logic migration + backward compatibility
- [ ] Update `TRANSFORMATION_ROADMAP.md` status
- [ ] Produce `reports/PHASE2_ENGINE_CONTRACT_VALIDATION_REPORT.md`
