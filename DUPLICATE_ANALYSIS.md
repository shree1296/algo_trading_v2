# ROMALA AI — Duplicate Analysis

**Purpose:** Enumerate every known duplicate implementation across `backend_v2/`, identify the canonical owner, and record the recommended action. This is the evidence base for `MIGRATION_PLAN.md`.

**Category key:**
- **A** = Canonical (keep, single implementation)
- **B** = Merge Into Existing (logic moves, file removed)
- **C** = Thin Wrapper (backward-compat only, zero logic)
- **D** = Obsolete (delete)
- **E** = Infrastructure (platform-wide, allowed)
- **F** = Governance (no runtime imports)

---

## 1. Event Bus (Rule 1)

| File | Category | Status | Action |
|------|----------|--------|--------|
| `backend_v2/eventbus/bus.py` | **A** (canonical) | Phase 1 enterprise, adopted | Keep as the one authoritative bus |
| `backend_v2/core/event_bus.py` | **C** (wrapper) | Legacy in-memory | Rewrite as thin wrapper forwarding to `eventbus/`; remove duplicate publish/deliver logic |

**Justification:** No layer owns transport; `eventbus/` is the correct home. The legacy `core/event_bus.py` public API (`publish_sync`, `subscribe`, `health_check`) must remain for backward compatibility but must not duplicate runtime behavior.

---

## 2. Scheduler (Rule 3)

| File | Category | Status | Action |
|------|----------|--------|--------|
| `backend_v2/layer2_runtime/scheduler.py` | **A** (canonical) | Layer 2 owner | Keep |
| `backend_v2/engines/scheduler.py` | **B** (merge) | Engine framework cadence | Merge cadence categories into Layer 2 scheduler; remove |

**Justification:** Directive: Layer 2 owns scheduling. Two schedulers violate Rule 3.

---

## 3. Metrics (Rule 4)

| File | Category | Status | Action |
|------|----------|--------|--------|
| `backend_v2/engines/metrics.py` | **B** (merge → L23) | Framework metrics | Migrate to `layer23_monitoring/engine_metrics.py` |
| `backend_v2/eventbus/metrics.py` | **B** (merge → L23) | Bus-scoped metrics | Fold into canonical metrics abstraction |
| `backend_v2/layer11_analytics/accuracy_engine.py` | **A** (trading metrics calc) | Analytics owner | Keep (domain-specific trading metrics) |
| `backend_v2/layer11_analytics/performance_engine.py` | **A** | Analytics owner | Keep |
| `backend_v2/layer11_analytics/scanner_metrics.py` | **A** | Analytics owner | Keep |
| `backend_v2/layer11_analytics/statistics.py` | **A** | Analytics owner | Keep |
| `backend_v2/core/performance_timer.py` | **E** (infra) | Core | Keep as low-level timer if used; else fold |
| `backend_v2/core/latency_utils.py` | **E** (infra) | Core | Keep if shared |

**Justification:** Directive assigns platform metrics to Layer 23 Monitoring. Layer 11 retains domain trading-metric computation.

---

## 4. Health (Rule 5)

| File | Category | Status | Action |
|------|----------|--------|--------|
| `backend_v2/engines/health.py` | **B** (merge → L23) | Framework health | Migrate to `layer23_monitoring/engine_health.py` |
| `backend_v2/layer23_monitoring/monitoring_engine.py` | **A** (canonical) | Monitoring owner | Keep |
| `backend_v2/layer23_monitoring/monitoring_manager.py` | **A** | Monitoring owner | Keep |
| `backend_v2/layer0/health_manager.py` | **A** (boot health) | Layer 0 | Keep (startup/boot validation scope) |

**Justification:** Directive assigns health to Layer 23. Layer 0 health manager is boot-scoped validation, distinct from runtime engine health.

---

## 5. Registry (Rule 2)

| File | Category | Status | Action |
|------|----------|--------|--------|
| `backend_v2/engines/engine_registry.py` | **B** (merge → L15) | Framework registry | Migrate to `layer15_governance/engine_registry.py` |
| `backend_v2/layer15_governance/governance_registry.py` | **A** (canonical registry) | Governance owner | Keep |
| `backend_v2/layer2_runtime/` (any registry) | **B/E** | Runtime | Consolidate into governance |
| Per-layer `*_registry.py` (outcome, analytics, pattern, learning, strategy, portfolio, capital, promotion, monitoring, probability, signal, risk, execution) | **B** | Per-layer | Each binds to the single governance registry; no duplicate registry kind |

**Justification:** Directive: Layer 15 Governance owns registries; one registry per kind.

---

## 6. Engine Contract

| File | Category | Status | Action |
|------|----------|--------|--------|
| `backend_v2/engines/engine_contract.py` | **A** (canonical) | Governance-backed contract | Relocate to `layer15_governance/engine_contract.py` (single definition) |

**Justification:** One contract definition (Rule 9).

---

## 7. Execution Coordination (Rule 7)

| File | Category | Status | Action |
|------|----------|--------|--------|
| `backend_v2/engines/execution_coordinator.py` | **B** (move → L2) | Framework coordinator | Relocate to `layer2_runtime/execution_coordinator.py` |
| `backend_v2/layer2_runtime/` (lifecycle orchestrators) | **A** | Layer 2 owner | Keep |

**Justification:** Directive: Layer 2 owns execution coordination.

---

## 8. Adapters (Rule 8)

| File | Category | Status | Action |
|------|----------|--------|--------|
| `backend_v2/engines/adapters/generic_adapter.py` | **B** (move → shared) | Cross-cutting | Relocate to `backend_v2/shared/generic_adapter.py` |
| `backend_v2/engines/adapters/market_adapter.py` | **B** (move → L1) | Market Data | Relocate to `layer1_market/market_adapter.py` |
| `backend_v2/engines/adapters/probability_adapter.py` | **B** (move → L6) | Probability | Relocate to `layer6_probability/probability_adapter.py` |
| `backend_v2/engines/adapters/risk_adapter.py` | **B** (move → L8) | Risk | Relocate to `layer8_risk/risk_adapter.py` |
| `backend_v2/engines/adapters/execution_adapter.py` | **B** (move → L9) | Execution | Relocate to `layer9_execution/execution_adapter.py` |

**Justification:** One adapter per engine, in its owning layer (Rule 8). Generic adapter serves many layers → shared/.

---

## 9. Engine Context

| File | Category | Status | Action |
|------|----------|--------|--------|
| `backend_v2/engines/engine_context.py` | **B** (move → shared) | Cross-cutting (all layers use) | Relocate to `backend_v2/shared/engine_context.py` |

**Justification:** Cross-cutting context used by every layer → shared infrastructure.

---

## 10. Circuit Breaker

| File | Category | Status | Action |
|------|----------|--------|--------|
| `backend_v2/engines/circuit_breaker.py` | **B** (move → L23) | Reliability | Relocate to `layer23_monitoring/circuit_breaker.py` |

**Justification:** Directive assigns circuit breakers to Layer 23 Monitoring.

---

## 11. Dependency Graph

| File | Category | Status | Action |
|------|----------|--------|--------|
| `backend_v2/engines/dependency_graph.py` | **B** (move → L15) | Governance | Relocate to `layer15_governance/dependency_graph.py` |

**Justification:** Directive: governance owns dependency graph / validation.

---

## Summary of Actions

| Category | Count | Notes |
|----------|-------|-------|
| A (canonical keep) | ~12 | eventbus, layer2 scheduler, L23 monitoring, L11 analytics, L0 health, engine_contract |
| B (merge/move) | ~20 | framework files → owning layers |
| C (thin wrapper) | 1 | `core/event_bus.py` |
| D (obsolete) | TBD | per dead-code scan |
| E (infrastructure) | ~4 | core timers/utils, shared |
| F (governance) | existing | `governance/` (no runtime) |

Duplicate runtime implementations eliminated: **Event Bus (2→1), Scheduler (2→1), Metrics (multi→1 abstraction), Health (multi→1), Registry (multi→1 per kind), Adapters (multi→1 per engine).**
