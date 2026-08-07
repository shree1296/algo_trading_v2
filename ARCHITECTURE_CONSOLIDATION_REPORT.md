# ROMALA AI — Architecture Consolidation Report

**Directive:** Single Source of Truth Architecture — every capability has exactly one implementation, owner, import path, lifecycle, registry, and public interface.
**Scope:** Full review of `backend_v2/` across Phase 0 (governance), Phase 1 (eventbus), Phase 2 (engines), and existing Layer 0–23.
**Nature:** Architectural refactor ONLY. No business-logic, trading-behavior, prediction, or AI-calculation changes.
**Status:** Audit — DRAFT (pending approval before any code move/delete).

---

## 1. Inventory Summary

Reviewed every Python file under `backend_v2/`. The inventory is grounded in the actual file listing (see `DUPLICATE_ANALYSIS.md` for the full per-file categorization).

### Top-level structure

| Area | Purpose | Files |
|------|---------|-------|
| `core/` | Platform-wide shared infrastructure (event bus, lifecycle, contracts, registry, trace, logger) | ~27 |
| `config/` | Configuration source of truth | 1 |
| `broker/` | Broker integration | 1 pkg |
| `api/` | HTTP/WS routers + mappers | ~30 |
| `data/` | Instrument service, feature store | 3 |
| `storage/` | Repositories (per-domain persistence) | ~14 |
| `services/` | Projection services / read models | ~14 |
| `eventbus/` | Phase 1 enterprise event transport | ~16 |
| `engines/` | Phase 2 engine framework | ~14 |
| `layer0..layer23` | Business layer ownership | ~200 |
| `market_intelligence/` | MI engines/runtimes | ~30 |
| `validation/`, `utils/`, `tools/`, `qa/`, `tests/`, `scripts/`, `patches/`, `mock_market/` | Support | ~100 |

---

## 2. Primary Duplication Findings (grounded)

### 2.1 Event Bus — **TWO implementations (Rule 1 violation)**
| Aspect | `core/event_bus.py` | `eventbus/bus.py` |
|--------|---------------------|-------------------|
| Class | `EventBus` | `EventBus` (Phase 1) |
| Publish | `publish_sync` / `publish` / `publish_threadsafe` | `publish` (versioned envelope, idempotency, ordering, DLQ, backpressure) |
| Subscribe | `subscribe` / `unsubscribe` | subscriptions |
| Authoritative? | Legacy in-memory | Phase 1 canonical (durable, replayable) |

**Decision:** `eventbus/` is canonical (Phase 1, governs versioned envelope + replay). `core/event_bus.py` becomes a **thin backward-compatible wrapper** (Category C) that forwards to the canonical bus — OR, if the running app still depends on the legacy sync API, a wrapper that preserves `publish_sync`/`subscribe` semantics while delegating delivery. **No duplicate runtime logic.**

### 2.2 Scheduler — **TWO implementations (Rule 3 violation)**
| Aspect | `engines/scheduler.py` | `layer2_runtime/scheduler.py` |
|--------|------------------------|------------------------------|
| Model | Threading (`ScheduledEngine`, cadence FAST/NORMAL/SLOW) | Asyncio (`register_job`/`run_every`, deps, retry, timeout) |
| Owner | Engine framework | Layer 2 Runtime (owns runtime orchestration) |
| Authoritative? | — | **Layer 2** (directive: Layer 2 owns scheduling) |

**Decision:** Keep `layer2_runtime/scheduler.py` as canonical. The engine framework's cadence scheduler must either merge into it or expose cadence categories through Layer 2. **One scheduler.**

### 2.3 Metrics — **multiple (Rule 4 violation)**
- `engines/metrics.py` — technical + trading `Metrics`
- `eventbus/metrics.py` — bus-scoped metrics
- `layer11_analytics/` — `accuracy_engine`, `performance_engine`, `scanner_metrics`, `statistics`
- `core/performance_timer.py`, `core/latency_utils.py`

**Decision:** One canonical metrics implementation. Directive assigns metrics to **Layer 23 Monitoring**. Layer 11 analytics computes trading metrics; Layer 23 owns the platform metrics abstraction. Consolidate engine + eventbus metrics into the canonical metrics module; keep domain-specific computations in their owning layer.

### 2.4 Health — **multiple (Rule 5 violation)**
- `engines/health.py` — `HealthManager`
- `layer23_monitoring/monitoring_engine.py` / `monitoring_manager.py`
- `layer0/health_manager.py`

**Decision:** **Layer 23 Monitoring** owns health. `engines/health.py` HealthManager merges into monitoring; Layer 0 health manager is startup/boot health (may remain as boot-scoped, else merge).

### 2.5 Registry — **multiple (Rule 2 violation)**
- `engines/engine_registry.py` — `EngineRegistry` (ENGINE.* id → adapter)
- `layer15_governance/governance_registry.py`
- `layer2_runtime/` + per-layer `*_registry.py` (outcome, analytics, pattern, learning, strategy, portfolio, capital, promotion, monitoring, probability, signal, risk, execution)

**Decision:** **Layer 15 Governance** owns registries. A single canonical registry module per registry kind. `engines/engine_registry.py` becomes the reference to the governance registry (or a thin wrapper). One registry per registry kind.

### 2.6 Engine contract
- `engines/engine_contract.py` — the canonical `EngineContract` interface (health/readiness/liveness/metrics/handlers/projection/validators/explainability/replay). Governance-backed. **Category A (canonical)** — single definition.

### 2.7 Adapters
- `engines/adapters/` — generic + market + probability + risk + execution adapters. One adapter per engine (Rule 8). These are engine-specific contract adapters that belong with their owning layer (market→layer1, probability→layer6, risk→layer8, execution→layer9); generic adapter → shared/.

---

## 3. Ownership Mapping (directive expected ownership)

| Concern | Canonical Owner |
|---------|-----------------|
| Infrastructure | Layer 0 (`core/`, `config/`, `broker/`) |
| Runtime, Scheduling, Lifecycle, Execution coordination | Layer 2 |
| Governance, Contracts, Registries, Dependency graph | Layer 15 |
| Monitoring, Metrics, Health, Alerts, Circuit breakers | Layer 23 |
| Engine-specific code | Its owning layer |
| Cross-cutting utilities | `backend_v2/shared/` (only if multi-layer) |
| Event transport | `backend_v2/eventbus/` (no layer owns transport) |

---

## 4. Merge Strategy (summary)

For each duplicate: choose canonical owner → migrate missing functionality → update imports → remove duplicate → re-run all tests. No duplicate left behind.

---

## 5. Validation Gate

After every migration run: Governance tests, EventBus tests, Engine tests, Runtime tests, Smoke tests, Regression tests. No phase proceeds unless all remain green.

---

## 6. Backward Compatibility & Rollback

- Legacy compatibility only via thin wrappers (Category C), never duplicated runtime logic.
- Rollback: restore the moved file to its original path; revert import edits; re-run tests. Each migration is atomic and reversible.

---

## 7. Success Criteria

- Every capability has exactly one implementation.
- Every component has exactly one owner.
- No duplicate runtime logic.
- Legacy compat only via thin wrappers.
- All governance, eventbus, engine, runtime, regression tests pass.
- Enterprise docs reflect the final canonical architecture.
