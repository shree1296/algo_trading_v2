# ROMALA AI — Canonical Component Map

**Purpose:** Define the single authoritative implementation, owner, import path, registry, and lifecycle for every capability. This is the target state of the Single Source of Truth Architecture.

**Rule:** Every capability has exactly one implementation. Enhance existing layers first. Create new folders only when no layer owns the capability.

---

## 1. Cross-Cutting Infrastructure

| Component | Canonical Location | Owner | Registry | Lifecycle |
|-----------|--------------------|-------|----------|-----------|
| Event bus (transport) | `backend_v2/eventbus/` | Event Bus (Phase 1) | `EVENT_SCHEMA_REGISTRY` | Event Bus |
| Event envelope | `backend_v2/eventbus/envelope.py` | Event Bus | `EVENT_SCHEMA_REGISTRY` | Event Bus |
| Event store / replay | `backend_v2/eventbus/event_store.py`, `replay.py` | Event Bus | `EVENT_SCHEMA_REGISTRY` | Event Bus |
| Config loading | `backend_v2/config/` | Layer 0 | `CONFIGURATION_ARCHITECTURE` | Boot |
| Shared utilities | `backend_v2/shared/` (only if multi-layer) | — | — | — |

## 2. Runtime & Orchestration (Layer 2)

| Component | Canonical Location | Owner | Registry | Lifecycle |
|-----------|--------------------|-------|----------|-----------|
| Scheduler | `backend_v2/layer2_runtime/scheduler.py` | Layer 2 Runtime | `SCHEDULER_ARCHITECTURE` | Runtime |
| Runtime lifecycle | `backend_v2/layer2_runtime/` | Layer 2 Runtime | `ENGINE_RUNTIME_SPEC` | Runtime |
| Execution coordination | `backend_v2/layer2_runtime/execution_coordinator.py` | Layer 2 Runtime | `ENGINE_CONTRACT_REGISTRY` | Runtime |
| Heartbeat / service monitor | `backend_v2/layer2_runtime/heartbeat.py`, `service_monitor.py` | Layer 2 Runtime | `ENGINE_RUNTIME_SPEC` | Runtime |

## 3. Governance & Contracts (Layer 15)

| Component | Canonical Location | Owner | Registry | Lifecycle |
|-----------|--------------------|-------|----------|-----------|
| Engine contract (interface) | `backend_v2/layer15_governance/engine_contract.py` | Governance | `ENGINE_CONTRACT_REGISTRY` | Contract |
| Engine registry | `backend_v2/layer15_governance/engine_registry.py` | Governance | `ENGINE_CONTRACT_REGISTRY` | Registry |
| Dependency graph | `backend_v2/layer15_governance/dependency_graph.py` | Governance | `DEPENDENCY_GRAPH` | Registry |
| Governance registry | `backend_v2/layer15_governance/governance_registry.py` | Governance | `AI_GOVERNANCE` | Registry |

## 4. Monitoring, Metrics, Health (Layer 23)

| Component | Canonical Location | Owner | Registry | Lifecycle |
|-----------|--------------------|-------|----------|-----------|
| Metrics (platform) | `backend_v2/layer23_monitoring/engine_metrics.py` | Monitoring | `PERFORMANCE_BUDGET` | Runtime |
| Health aggregation | `backend_v2/layer23_monitoring/engine_health.py` | Monitoring | `ENGINE_RUNTIME_SPEC` | Runtime |
| Circuit breaker | `backend_v2/layer23_monitoring/circuit_breaker.py` | Monitoring | `FAILURE_RECOVERY` | Runtime |
| Monitoring engine | `backend_v2/layer23_monitoring/monitoring_engine.py` | Monitoring | `ENGINE_CONTRACT_REGISTRY` | Runtime |

## 5. Engine-Specific (owning layer)

| Capability | Canonical Location | Owner |
|-----------|--------------------|-------|
| Market data adapter | `backend_v2/layer1_market/market_adapter.py` | Market Data |
| Probability adapter | `backend_v2/layer6_probability/probability_adapter.py` | Probability |
| Risk adapter | `backend_v2/layer8_risk/risk_adapter.py` | Risk |
| Execution adapter | `backend_v2/layer9_execution/execution_adapter.py` | Execution |
| Feature adapter | `backend_v2/layer4_features/feature_adapter.py` | Feature Eng |
| Scanner adapter | `backend_v2/layer5_scanners/scanner_adapter.py` | Scanner |
| Outcome adapter | `backend_v2/layer10_outcomes/outcome_adapter.py` | Outcome |
| Analytics adapter | `backend_v2/layer11_analytics/analytics_adapter.py` | Analytics |
| Generic adapter (cross-cutting) | `backend_v2/shared/generic_adapter.py` | Shared |

## 6. Registries (exactly one per kind)

| Registry | Canonical Location |
|----------|--------------------|
| Engine Contract Registry | `layer15_governance/engine_registry.py` (reads governance `ENGINE_CONTRACT_REGISTRY`) |
| Dependency Registry | `layer15_governance/dependency_graph.py` (reads governance `DEPENDENCY_GRAPH`) |
| Event Registry | `eventbus/event_contract_registry.py` (reads governance `EVENT_SCHEMA_REGISTRY`) |
| Feature / Decision / Strategy / etc. | Per-layer `*_registry.py` bound to governance registries |

---

## 7. What This Means for the Current `engines/` Framework

The Phase 2 `backend_v2/engines/` framework is the **seed** of the contract-first architecture but was placed in a parallel folder. Under the Single Source of Truth directive, the framework components redistribute to their owning layers:

| `engines/` file | Canonical home |
|-----------------|----------------|
| `engine_contract.py` | `layer15_governance/engine_contract.py` |
| `engine_registry.py` | `layer15_governance/engine_registry.py` |
| `dependency_graph.py` | `layer15_governance/dependency_graph.py` |
| `engine_context.py` | `shared/engine_context.py` |
| `metrics.py` | `layer23_monitoring/engine_metrics.py` |
| `health.py` | `layer23_monitoring/engine_health.py` |
| `circuit_breaker.py` | `layer23_monitoring/circuit_breaker.py` |
| `scheduler.py` | `layer2_runtime/scheduler.py` (merge) |
| `execution_coordinator.py` | `layer2_runtime/execution_coordinator.py` |
| `adapters/generic_adapter.py` | `shared/generic_adapter.py` |
| `adapters/{market,probability,risk,execution}_adapter.py` | owning layer dirs |

---

## 8. Event Bus Canonical Decision

- **Canonical:** `backend_v2/eventbus/` (Phase 1 enterprise bus — versioned, replayable, idempotent, ordered, DLQ, backpressure).
- **Legacy:** `backend_v2/core/event_bus.py` becomes a **thin backward-compatible wrapper** (Category C) that forwards to the canonical bus. No duplicated publish/deliver logic.
- Verify no runtime module depends on the legacy bus's internal publish semantics beyond the public API; if so, wrap without duplicating.

---

## 9. Success Criteria Cheat-Sheet

- One import path per capability.
- One registry per registry kind.
- One scheduler, one metrics, one health, one coordinator, one lifecycle.
- One adapter per engine, in its owning layer.
- One contract definition.
- One config loader.
- Legacy only via thin wrappers.
