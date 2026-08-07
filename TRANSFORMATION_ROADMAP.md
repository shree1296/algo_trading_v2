# ROMALA AI — Enterprise Platform Transformation Roadmap

**Document:** Executable implementation roadmap
**Authority:** Governed by `ENTERPRISE_ARCHITECTURE.md` (Constitution) + `PLATFORM_CONSTITUTION_COMPANION.md` (Companion).
**Status:** Phase 0 — COMPLETE (Governance & Registries). Phase 1 — COMPLETE (Enterprise Event Bus). Phase 2 — Engine Contract next.
**Constraint:** Analysis-first. No code is written in this document; it defines WHAT and WHY, and the order of implementation.

> Every modification must increase correctness, determinism, scalability,
> maintainability, explainability, observability, auditability, replayability,
> performance, and extensibility — never by sacrificing architecture.

---

## 0. Current-State Grounding (verified against the codebase)

The transformation is grounded in the actual existing system. Verified facts:

| Concern | Current State | Gap vs Constitution |
|---------|---------------|---------------------|
| **Event Bus** (`core/event_bus.py`) | In-memory `EventBus`: `subscribers: dict`, async `publish`, semaphore(100), 5s subscriber timeout, `_processed/_dropped/_handled/_ignored` counters, `health_check()`. | **No durability, no replay, no versioned schemas, no idempotency keys, no dead-letter, no backpressure signal, no subscription-health per event.** |
| **Lifecycle** (`core/lifecycle.py`) | `LifecycleManager.bootstrap()` bootstraps layers 0–23 in order; `_wire_layer5_pipeline` wires Scanner→Probability→Signal→Risk→Execution; deferred runtimes; rollback on failure. | **Layer-first, not engine-first. No per-engine contract/health/metrics/validator/replay interface. No DAG validation.** |
| **Projection Services** (`services/`) | `MarketIntelligenceService`, `LearningService`, `opportunities_service`, `portfolio_service`, `dashboard_header_service` — projection-only, subscribe to events, cache last-known snapshots, `get_runtime()`. | **Good projection pattern exists. Missing: versioned projection contracts, full `DashboardProjectionService`, governance/ADR/memory widgets, and per-snapshot `status: ready/partial/unavailable`.** |
| **Market Intelligence** | `market_intelligence/` runtimes (breadth, regime, composite, sector_rotation, relative_strength, money_flow, industry_ranking, heatmap, market_leaders, market_commentary) + `market_intelligence_service` projection. | **Strong event-driven pattern. Needs engine contract + governance registration + replay support.** |
| **Dashboard** | `DashboardPage` frozen; `DashboardDataProvider` aggregates backend widget hooks; all values from backend. | **Page frozen (bug fixes only). Projection service can evolve to `DashboardProjectionService`.** |
| **AI Learning** | `LearningService` projection (7 event types + session reset, zero-fallback policy). Page renders 9 panels. | **Needs ADR/history, governance status, institutional memory, weight evolution, trade review widgets.** |
| **Contracts** (`core/contracts/`) | Typed dataclasses for market breadth, regime, composite, sector, money flow, etc. | **Patchy coverage; needs event schema + data dictionary + field/version registry integration.** |
| **Engines** | Layers 10–23 have engines (Outcome, Analytics, Pattern, Library, Learning, Governance, Explainability, Strategy, Portfolio, Capital, Memory, Promotion, Monitoring). | **No uniform engine contract interface (health/ready/latency/throughput/error/last-event/version).** |

---

## 1. Architecture-Decision-Led Phasing

The transformation is executed in **6 phases**, each gated by governance checks. No phase may introduce a violation of the Constitution.

### Phase 0 — Governance & Registries (foundation)
**Goal:** Stand up the canonical registries as the single source of truth before any engineering.
- Create the companion registry files (from `PLATFORM_CONSTITUTION_COMPANION.md`):
  - `CANONICAL_DATA_DICTIONARY.md`, `ENGINE_CONTRACT_REGISTRY.md`, `EVENT_SCHEMA_REGISTRY.md`, `DECISION_REGISTRY.md`, `FEATURE_REGISTRY.md`, `STRATEGY_REGISTRY.md`, `ARCHITECTURE_DECISION_RECORDS.md`, `DEPENDENCY_GRAPH.md`, `AI_MEMORY_ARCHITECTURE.md`, `AI_GOVERNANCE.md`, `TIME_ARCHITECTURE.md`.
- Seed them from the Existing State (verified above). This is **documentation+testing** only — no runtime change.
- **Gate:** Governance tests parse these registries; a build referencing an unregistered field/event/decision fails.

### Phase 1 — Enterprise Event Bus (core infrastructure)
**Goal:** Replace the in-memory `EventBus` with a production-grade, durable, replayable event system WITHOUT breaking existing subscribers.
- **Do not redesign the public `publish/subscribe` API** — extend it compatibly so all 24 layers + 3 projections keep working.
- Additions:
  - **Versioned event envelope** (`event_type`, `event_version`, `schema_version`, `event_id`, `idempotency_key`, `producer`, `event_time`, `processing_time`, `payload`).
  - **Event schema registry integration** — validate payloads against `EVENT_SCHEMA_REGISTRY.md`.
  - **Idempotency** — consumers receive dedupe keys; duplicate events dropped.
  - **Ordering guarantees** — per-aggregate-root FIFO.
  - **Durability** — append event log (pending storage) so projections can replay.
  - **Dead-letter handling** — failed events routed to a DLQ with reason.
  - **Backpressure** — bounded queue + rejection signal (not infinite semaphore).
  - **Metrics** — per-event latency, throughput, queue depth, event lag, subscription health.
- **Gate:** Replay test (100k+ events without inconsistency), event-ordering test, latency benchmark (<10ms internal propagation).

### Phase 2 — Engine Contract Framework (uniform engine envelope)
**Goal:** Wrap every engine in a uniform contract without moving its business logic.
- Introduce an `EngineContract` interface (no business logic moved) that every engine exposes:
  - `contract()` (from `ENGINE_CONTRACT_REGISTRY.md`)
  - `health()` / `readiness()` / `liveness()`
  - `runtime_metrics()` (latency, throughput, error rate, queue depth, event lag, last processed event, current version)
  - `event_handlers()` (events consumed)
  - `projection_interfaces()` (what it feeds)
  - `validators()`
  - `explainability()`
  - `replay()` (recompute from event log)
- **Preferred organization:** engine-first packaging around the existing layer modules, preserving the canonical ownership map. Layer modules remain as the implementation home; a thin engine adapter exposes the contract.
- **Gate:** Architecture tests verify every engine implements the contract; no engine modifies another; DAG is acyclic.

### Phase 3 — Projection Services as True CQRS Read Models
**Goal:** Make the three projections versioned, replayable, and complete.
- Extend the projection snapshot contract to include `name`, `version`, `schemaVersion`, `eventVersion` (highest applied event offset), `generatedAt`.
- **DashboardProjectionService** — consolidate the existing `dashboard_header_service` + `opportunities_service` + `portfolio_service` + `capital` under one versioned read-model (page stays frozen; projection evolves).
- **MarketIntelligenceProjectionService** — upgrade `market_intelligence_service` to versioned snapshots + replay + per-snapshot `status`.
- **LearningProjectionService** — upgrade `learning_service` to add governance status, ADR history, institutional memory, weight evolution, trade review projections (the page may be enhanced to render them).
- **Gate:** Projection validation test — projection matches the event log; no calculation/ranking/derivation/commentary in any projection.

### Phase 4 — UI Projection-Only Conformance (no logic in frontend)
**Goal:** Guarantee the UI computes nothing.
- **Dashboard:** frozen — only bug fixes. Audit that no widget computes/ranks/derives.
- **Market Intelligence:** may be redesigned to render only projection values; remove any duplicated calculations/rankings/commentary.
- **AI Learning:** may be enhanced to render governance, ADR, memory, weight-evolution, trade-review widgets — all from `LearningProjectionService`.
- **Gate:** Architecture test scans the frontend for derivation patterns (sorting/ranking/formulas) and rejects any business logic in UI.

### Phase 5 — Testing, Observability, Governance Automation
**Goal:** Enterprise-grade validation + observability.
- Testing: Architecture, Ownership, Formula-uniqueness, Projection-validation, Event-ordering, Replay (100k+), Performance/latency benchmarks, State-machine, Data-quality, Chaos, Recovery, Memory, Drift, Governance.
- Observability: every engine exposes health/readiness/liveness/latency/throughput/error-rate/queue-depth/event-lag/subscription-health/projection-coverage/last-event/version.
- Governance: automated enforcement that rejects builds violating any of the 10 governance rules (no formula duplication, no UI logic, no projection logic, no cyclic dependency, no missing explanation/field/decision/ADR/contract/schema/feature/strategy/state-machine/health).
- **Gate:** CI gates on governance + all tests.

### Phase 6 — AI Memory, Explainability, Time Architecture
**Goal:** Complete the cross-cutting specs.
- **Memory:** implement the 6-layer AI Memory Architecture (short/medium/long-term, institutional, failure, meta) — all queryable, versioned, replayable.
- **Explainability:** ensure every decision exposes supporting evidence, conflicting evidence, feature weights, history, formula IDs, confidence, rationale, alternative decision, rejection reason.
- **Time:** adopt the canonical 7-time model for replay/audit correctness.

---

## 2. Engine-First Packaging (Preferred Backend Organization)

The Constitution prefers **engine-first** (not layer-first) while preserving ownership. The engine map (canonical → existing layer module → contract adapter):

| Canonical Engine | Existing Home | Contract Adapter (`backend_v2/engines/<name>/`) |
|------------------|---------------|--------------------------------------------------|
| Market Data Engine | `layer1_market` | `market_data_engine.py` |
| Feature Engineering | `layer4_features` | `feature_engineering_engine.py` |
| Scanner Engine | `layer5_scanners` | `scanner_engine.py` |
| Probability Engine | `layer6_probability` | `probability_engine.py` |
| Brain AI | `layer6/brain_score_engine` + `layer7_signals` | `brain_ai_engine.py` |
| Risk Engine | `layer8_risk` | `risk_engine.py` |
| Execution Engine | `layer9_execution` | `execution_engine.py` |
| Outcome Engine | `layer10_outcomes` | `outcome_engine.py` |
| Analytics Engine | `layer11_analytics` | `analytics_engine.py` |
| Pattern Discovery Engine | `layer12_patterns` | `pattern_discovery_engine.py` |
| Library Engine | `layer13_library` | `library_engine.py` |
| Learning Engine | `layer14_learning` | `learning_engine.py` |
| Governance Engine | `layer15_governance` | `governance_engine.py` |
| Explainability Engine | `layer16_explainability` | `explainability_engine.py` |
| Strategy Engine | `layer17_strategy` + `market_intelligence` | `strategy_engine.py` |
| Portfolio Engine | `layer18_portfolio` | `portfolio_engine.py` |
| Capital Allocation Engine | `layer19_capital` | `capital_allocation_engine.py` |
| Market Memory Engine | `layer20_market_memory` | `market_memory_engine.py` |
| Promotion Engine | `layer22_promotion` | `promotion_engine.py` |
| Monitoring Engine | `layer23_monitoring` | `monitoring_engine.py` |
| Meta AI | `layer14/learning` (meta) | `meta_ai_engine.py` |

**Invariant:** The adapter wraps the existing engine to satisfy `EngineContract` WITHOUT moving or duplicating business logic. The layer module remains the single owner.

---

## 3. Gap Analysis Summary

| Capability (per Charter) | Current | Gap | Phase |
|--------------------------|---------|-----|-------|
| Versioned event schemas | No | Event envelope + registry validation | 1 |
| Idempotency | No | Dedupe keys | 1 |
| Ordering guarantees | Per-subscriber only | Per-aggregate-root FIFO | 1 |
| Replay | No | Durable event log + replay | 1 |
| Backpressure | Semaphore(100) | Bounded queue + rejection | 1 |
| Dead-letter handling | No | DLQ + reason | 1 |
| Event metrics/sub-health | Partial | Per-event latency, lag, sub-health | 1 |
| Durability | No | Append log | 1 |
| Engine contract (health/ready/liveness/metrics/handlers/projection/validators/explainability/replay) | Partial | Uniform `EngineContract` | 2 |
| Engine-first packaging | No (layer-first) | Engine adapters | 2 |
| Versioned projection contracts | No | `name/version/schemaVersion/eventVersion/generatedAt` | 3 |
| DashboardProjectionService | Split across services | Consolidated read-model | 3 |
| MI/Learning projection upgrades | Partial | Governance/ADR/memory/weight/trade-review | 3 |
| UI projection-only | Dashboard frozen; MI/Learning to audit | Frontend conformance audit | 4 |
| Governance automation (10 rules) | No | CI governance gates | 0,5 |
| Observability (12 metrics) | Partial | Full engine + projection observability | 5 |
| AI Memory (6 layers) | `market_memory` basic | Full memory architecture | 6 |
| Explainability standard | Partial | Full evidence/alternative/conflict | 6 |
| Time architecture | No | Canonical 7-time model | 6 |

---

## 4. Performance Target Plan

| Target | Where Measured | Enabler |
|--------|----------------|---------|
| Market feed latency ≤ 1s | Market Data Engine | Keep feed streaming; no projection blocking |
| Internal event propagation < 10ms | Event Bus | In-process bus, bounded queue, no disk in hot path |
| Feature < 20ms | Feature Engine | Vectorized compute; no I/O in hot path |
| Scanner < 20ms | Scanner Engine | Evidence fusion only; precomputed derived scores |
| Probability < 20ms | Probability Engine | Precomputed inputs |
| Brain AI < 20ms | Brain AI | Weighted synthesis only |
| Risk < 10ms | Risk Engine | Table lookups |
| Capital Allocation < 10ms | Capital Engine | Precomputed budget |
| Projection update < 20ms | Projection Services | In-memory snapshot cache |
| Dashboard refresh near real-time | Dashboard Projection | Event-driven + light poll |
| Order routing < 50ms | Execution Engine | Broker path only (excludes exchange) |
| Replay 100k+ consistent | Event Bus replay | Durable log + idempotent replay |
| Projection rebuild in seconds | Projection Services | Rebuild from log, not recompute |

---

## 5. Governance Enforcement (build-gating)

Automated CI checks reject builds that violate governance. Each maps to a Companion spec:

| Governance Rule | Enforcement |
|-----------------|-------------|
| No duplicated formulas | Static scan: each `F_*` ID appears in exactly one engine |
| No duplicated ownership | Static scan: each field/entity has exactly one owner |
| No UI logic | Frontend scan for derivation/ranking/formula patterns |
| No projection logic | Backend scan: projection modules contain no calculations |
| No cyclic dependency | DAG cycle detection on import graph |
| No missing explanation | Every decision links an explanation |
| No unregistered fields | Every field referenced is in `CANONICAL_DATA_DICTIONARY.md` |
| No unregistered decisions | `DECISION_REGISTRY.md` coverage |
| No missing ADR | Every architectural change requires an ADR |
| No missing engine contract | Every engine implements `EngineContract` |
| No missing event schema | Every published event is in `EVENT_SCHEMA_REGISTRY.md` |
| No missing feature/strategy registration | `FEATURE_REGISTRY.md` / `STRATEGY_REGISTRY.md` |
| No missing state machine | Every entity state machine is defined |
| No missing health check | Every engine exposes health/readiness/liveness |

---

---

## 6. Missing Specifications — Canonical Platform Model (Addenda to the Companion)

The Transformation Charter is strengthened by 15 missing specifications that close the gaps not covered by the Companion. Each is a **living specification** owned by a canonical registry and enforced by the governance gates. They are:

### Spec 1 — DOMAIN_MODEL.md (Canonical Domain Model)
The Constitution defines engines but not every business entity as a first-class aggregate. Define every domain entity:

**Entities:** Opportunity, Prediction, Trade, Position, Portfolio, ScannerHit, MarketSnapshot, FeatureVector, BrainDecision, RiskDecision, CapitalAllocation, ExecutionOrder, ExecutionFill, Outcome, LearningJob, Pattern, Strategy, Feature, Model, Projection, MemoryRecord, GovernanceViolation, ADR.

**Per entity, specify:**
- **owner** (canonical engine — single writer)
- **lifecycle** (from creation to archival)
- **immutable fields** (never change after creation)
- **mutable fields** (only mutated by owner)
- **events emitted** (with schema refs)
- **relationships** (to other aggregates)
- **aggregate root** (which aggregate owns the invariant)
- **state machine** (valid transitions + guards)
- **invariants** (always-true rules)

**Why:** prevents entity evolution from becoming inconsistent after years of change.

### Spec 2 — STATE_OWNERSHIP_MATRIX.md (State Ownership Matrix)
Distinguish **read ownership** from **mutation ownership**. Sample:

| Field | Read (many) | Write (single) |
|-------|-------------|----------------|
| `brainScore` | many | BrainAI only |
| `positionSize` | many | Risk only |
| `capitalAllocated` | many | Capital only |
| `fillPrice` | many | Execution only |
| `overallAccuracy` | many | Analytics only |
| `weightDelta` | many | AdaptiveWeight only |

**Invariant:** No engine may mutate another engine's state. The matrix is enforced by governance tests.

### Spec 3 — STORAGE_ARCHITECTURE.md (Storage Architecture)
Replay exists; storage does not. Define the store topology so databases never mix:

**Stores:** Event Store, Projection Store, Snapshot Store, Time-Series Store, Feature Store, Pattern Store, Model Store, Registry Store, Configuration Store, Audit Store, Memory Store, Analytics Store, Cold Archive.

**Per store, specify:** purpose, owner, retention, format/versioning, access pattern, replay/cold-archive path, and the single engine that writes it.

### Spec 4 — CONFIGURATION_ARCHITECTURE.md (Configuration Architecture)
Separate configuration from code. Define:
- Runtime configs, feature flags, strategy configs, thresholds
- Formula versions, model versions
- Risk limits, capital limits
- Broker configs, environment configs

**Invariant:** No constants inside business logic. All tunable values resolve from the Configuration Store by versioned key.

### Spec 5 — SECURITY_ARCHITECTURE.md (Security Architecture)
Define: Authentication, Authorization, RBAC, Secrets, Encryption, Audit trail, API signing, Broker credential isolation, Market data permissions, Data retention, Compliance logging.

### Spec 6 — DEPLOYMENT_ARCHITECTURE.md (Deployment Architecture)
Define environments: Dev, Test, UAT, Paper, Shadow, Simulation, Production, Disaster Recovery, Blue/Green, Rolling, Canary. Each environment maps to a runtime mode and a promotion gate.

### Spec 7 — INFRASTRUCTURE_ARCHITECTURE.md (Infrastructure Architecture)
Define worker topology and infrastructure:
- CPU workers, GPU workers, Event workers, Learning workers, Projection workers, Memory workers, Monitoring workers, Broker gateways
- Redis, Kafka (future), Storage, Networking

### Spec 8 — API_CONTRACT_REGISTRY.md (API Contract Registry)
Mirror the Event Registry for HTTP/WebSocket APIs. Every API specifies: owner, consumer, version, request, response, latency SLA, auth, deprecation.

### Spec 9 — PROJECTION_REGISTRY.md (Projection Registry)
Register every projection: Owner, Consumes, Produces, Version, Refresh mode, Snapshot schema, Cache policy, Replay support.

### Spec 10 — ENGINE_RUNTIME_SPEC.md (Engine Runtime Specification)
Define the runtime lifecycle beyond the interface-level `EngineContract`. Every engine defines: Startup, Warmup, Synchronization, Subscription, Recovery, Replay, Heartbeat, Shutdown, Restart, Circuit breaker, Backoff.

### Spec 11 — FORMULA_DEPENDENCY_GRAPH.md (Formula Dependency Graph)
Visualize the formula dependency graph so cycles become impossible. Example:

```
Brain Score
  ↓
Probability
  ↓
Confidence
  ↓
Feature Score
  ↓
Momentum
  ↓
EMA
  ↓
Market Data
```

**Enforcement:** governance rejects any formula that introduces a cycle.

### Spec 12 — SCHEDULER_ARCHITECTURE.md (Scheduler Architecture)
Define who runs what and when: every second, every tick, every minute, Daily, Weekly, Monthly, Learning, Cleanup, Archiving, Promotion, Governance scans.

### Spec 13 — PERFORMANCE_BUDGET.md (Performance Budget)
Allocate the end-to-end latency budget so teams never exceed it. Example:

| Stage | Budget |
|-------|--------|
| Market Feed | 1 ms |
| Parser | 2 ms |
| Normalization | 2 ms |
| Feature | 8 ms |
| Scanner | 10 ms |
| Probability | 8 ms |
| Brain | 8 ms |
| Risk | 6 ms |
| Capital | 4 ms |
| Execution | 10 ms |
| **Total** | **49 ms** |

### Spec 14 — FAILURE_RECOVERY.md (Failure Recovery Matrix)
Define every failure path. Example:

```
Engine crash
  ↓
Restart
  ↓
Replay
  ↓
Projection rebuild
  ↓
Ready
  ↓
Running
```

### Spec 15 — TESTING_CONSTITUTION.md (Testing Constitution)
Elevate testing into a governing document covering: Architecture, Integration, Replay, Latency, Stress, Chaos, Regression, Governance, Performance, Memory, Determinism, AI Explainability.

---

## 7. Architecture Recommendation — Evolve in Place (no `backend_v2`)

**Decision:** Do NOT create a parallel `backend_v2` codebase. Instead, **evolve the existing backend in place** with clear module boundaries and migration phases.

**Reasons:**
- Avoids maintaining two architectures simultaneously.
- Prevents duplicated implementations and drift.
- Preserves import paths and existing tooling where possible.
- Makes incremental rollout and rollback simpler.

**Approach:** Use an engine-oriented structure under the existing `backend/` directory rather than introducing a parallel codebase. Existing `backend_v2/` layer modules remain the implementation home; thin engine adapters in `backend/engines/<name>/` expose the `EngineContract` while preserving canonical ownership. Migration is phased, gated, and reversible per phase.

---

## 8. Updated Phase Map (incorporating the 15 specs)

| Phase | Scope | New Specs Delivered |
|-------|-------|---------------------|
| **0** | Governance & registries | Directly produces `DOMAIN_MODEL.md`, `STATE_OWNERSHIP_MATRIX.md`, `API_CONTRACT_REGISTRY.md`, `PROJECTION_REGISTRY.md`, `FORMULA_DEPENDENCY_GRAPH.md`, `CONFIGURATION_ARCHITECTURE.md`, `PERFORMANCE_BUDGET.md`, `TESTING_CONSTITUTION.md` |
| **1** | Enterprise Event Bus | Consumes `EVENT_SCHEMA_REGISTRY.md`, `FORMULA_DEPENDENCY_GRAPH.md` |
| **2** | Engine Contract + engine-first packaging | Consumes `DOMAIN_MODEL.md`, `STATE_OWNERSHIP_MATRIX.md`, `ENGINE_RUNTIME_SPEC.md`, `ENGINE_CONTRACT_REGISTRY.md` |
| **3** | Projection Services (CQRS) | Consumes `PROJECTION_REGISTRY.md`, `STORAGE_ARCHITECTURE.md` |
| **4** | UI projection-only conformance | Consumes `API_CONTRACT_REGISTRY.md`, `PROJECTION_REGISTRY.md` |
| **5** | Testing, observability, governance automation | Consumes `TESTING_CONSTITUTION.md`, `PERFORMANCE_BUDGET.md`, `FAILURE_RECOVERY.md`, `SCHEDULER_ARCHITECTURE.md` |
| **6** | Memory, explainability, time | Consumes `STORAGE_ARCHITECTURE.md` (Memory Store), `AI_MEMORY_ARCHITECTURE.md` |
| **7** | Security & Deployment & Infrastructure | New — `SECURITY_ARCHITECTURE.md`, `DEPLOYMENT_ARCHITECTURE.md`, `INFRASTRUCTURE_ARCHITECTURE.md` |

---

## 9. Immediate Next Actions (execution sequence, updated)

1. **Create the 11 companion registry files** (Phase 0) — seed from Existing State.
2. **Create the 15 missing-specification files** (Phase 0 + as noted) — `DOMAIN_MODEL.md`, `STATE_OWNERSHIP_MATRIX.md`, `STORAGE_ARCHITECTURE.md`, `CONFIGURATION_ARCHITECTURE.md`, `SECURITY_ARCHITECTURE.md`, `DEPLOYMENT_ARCHITECTURE.md`, `INFRASTRUCTURE_ARCHITECTURE.md`, `API_CONTRACT_REGISTRY.md`, `PROJECTION_REGISTRY.md`, `ENGINE_RUNTIME_SPEC.md`, `FORMULA_DEPENDENCY_GRAPH.md`, `SCHEDULER_ARCHITECTURE.md`, `PERFORMANCE_BUDGET.md`, `FAILURE_RECOVERY.md`, `TESTING_CONSTITUTION.md`.
3. **Harden `EventBus`** (Phase 1): add versioned envelope, idempotency, ordering, durability log, DLQ, backpressure, metrics — backward-compatible.
4. **Add `EngineContract` base** (Phase 2) and adapt layer 10–23 engines.
5. **Consolidate projections** (Phase 3): versioned `DashboardProjectionService`, upgrade MI + Learning.
6. **Audit frontend** (Phase 4): remove any computation; keep Dashboard frozen.
7. **Stand up governance CI + full test suite** (Phase 5).
8. **Implement memory/explainability/time** (Phase 6).
9. **Implement security, deployment, infrastructure** (Phase 7).

---

## 10. Final Definition

This roadmap transforms ROMALA AI from a layer-first, in-memory-event, partially-projected system

- **Engine-first** with every engine satisfying a uniform `EngineContract` (health, metrics, handlers, projection interfaces, validators, explainability, replay).
- **Event-driven** with a durable, versioned, idempotent, ordering-guaranteed, replayable, dead-lettered, backpressured event bus.
- **Projection-based** with three versioned CQRS read models that never calculate.
- **Governance-enforced** by automated CI gates mapped to the Companion specifications.
- **Observable** with 12 metrics per engine and projection coverage.
- **Explainable** with every decision exposing evidence, weights, history, formula IDs, confidence, rationale, alternative, and rejection reason.
- **Replayable** for 100k+ events without inconsistency, with projection rebuild in seconds.
- **Capable of long-term evolution** via the Platform Constitution + Companion living specifications.

The Dashboard page remains frozen (bug fixes only); Market Intelligence and AI Learning may evolve to render projection-only values from their respective projection services; the backend is reorganized engine-first while preserving canonical ownership. Every phase is gated by governance and testing before the next begins.
