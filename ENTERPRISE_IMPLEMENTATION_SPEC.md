# ROMALA AI — Complete Enterprise Implementation Specification

**Document:** Canonical Implementation Contract — Phases 1–8 + Appendices
**Authority:** `ENTERPRISE_ARCHITECTURE.md` (Constitution) > `PLATFORM_CONSTITUTION_COMPANION.md` (Companion) > `TRANSFORMATION_ROADMAP.md` > `PHASE0_IMPLEMENTATION_SPEC.md`.
**Conflict rule:** If any section conflicts with the Constitution, **the Constitution wins**.
**Status:** APPROVED — single source of truth for implementation.

> This document is the implementation contract. It is NOT code, NOT pseudocode, NOT
> discussion. It is deterministic, implementation-ready, and zero-ambiguity.
> It defines every ownership boundary, contract, dependency, validation rule,
> acceptance criterion, migration step, and rollback strategy.

---

## Document Conventions

- **Ownership:** Every concept has exactly one owner. No duplicated ownership.
- **Backward compatibility:** mandatory at every phase.
- **Migration:** every phase is reversible; every step is atomic and independently deployable.
- **Governance:** every phase has a governance strategy and CI gates.
- **IDs:** namespaced per the Phase 0 spec (`ENG.`, `EVENT.`, `FIELD.`, `FORMULA.`, `PROJECTION.`, `API.`, `ADR.`, `STORE.`, `ENTITY.`).
- **Severity:** `INFO`/`WARNING`/`ERROR`/`CRITICAL` (ERROR/CRITICAL fail CI).
- **No runtime leakage** from governance; validators import stdlib + machine + fixtures only.

The 30-section template is applied to every phase. Where a phase has no instance of a
concern, the section states "Not applicable — see phase X" to preserve determinism.

---

## CROSS-CUTTING CONSTRAINT — DASHBOARD UI IMMUTABILITY (Constitution Article)

This article is **non-negotiable** and applies to **every phase (0–8)**. It ranks with
the Constitution and overrides any phase section that conflicts.

### The Freeze
The ROMALA AI Dashboard page is the permanent operator interface and is **immutable**.
The Dashboard must remain **pixel-identical** before and after the enterprise
transformation.

### Strictly Prohibited (Severity CRITICAL, CI FAILED)
- Modifying the Dashboard layout, widget placement, or page structure.
- Adding, removing, or renaming widgets.
- Changing AG Grid layouts.
- Adding or removing Dashboard tabs.
- Changing Dashboard navigation, routing, styling, behavior, workflow, interactions,
  component hierarchy, HTML, CSS/SCSS, or UX.
- Any Dashboard visual change.

### Allowed
Only **backend** changes (engines, Event Bus, CQRS, Projection Services, API Gateway,
Memory, Explainability, Infrastructure, Security, Storage, Governance, Observability,
Performance) — provided the Dashboard renders exactly as it renders today.

### Compatibility / Data Rules
- All architectural evolution occurs **behind** the Dashboard.
- Data flow: Engines → Event Bus → Projection Services → API Layer → Dashboard UI (UNCHANGED).
- The Dashboard consumes **only Projection Services**. It never computes, derives, or
  performs business logic. It only renders.
- **Compatibility Adapter Rule:** if internal models change, Projection Services adapt
  the new models into the existing Dashboard contract. The Dashboard must never know the
  internal architecture changed.

### Monitored Areas (any change = CRITICAL, CI FAILED)
React components, JSX/TSX structure, CSS/SCSS, AG Grid configuration, Dashboard layout,
widget definitions, navigation, routing.

### Governance Gate
`governance/validators/dashboard_immutability_validator.py` (see Section 4.9) fails CI
if any Dashboard UI file changes.

### Threading
This constraint is reaffirmed in Phase 3 (Projection Services adapt to the frozen
contract), Phase 4 (API serves the existing contract), and Phase 5 (governance gate
enforcement). It is independent of all other phases and never relaxes.

---

# PHASE 1 — ENTERPRISE EVENT BUS

## 1. Purpose
Replace the in-memory `core/event_bus.py` (semaphore(100), 5s timeout, counters) with a
durable, versioned, replayable, idempotent, ordered, dead-lettered, backpressured event
bus—without breaking any existing subscriber.

## 2. Scope
- Versioned event envelope; event contracts; schema evolution.
- Ordering (per-aggregate-root FIFO); partitioning.
- Idempotency; exactly-once/at-least-once semantics.
- Replay + snapshots; event store; retry; DLQ.
- Correlation/causation IDs; routing; subscriptions; publisher/consumer contracts.
- Metrics, monitoring, performance, security, migration, rollback.

## 3. Goals
Produce a durable event backbone with deterministic replay, per-aggregate ordering,
idempotent consumption, and <10ms internal propagation. Backward compatible with all
24 layers + workbook projections.

## 4. Non-Goals
- No engine rewrite. No business logic moved. No new storage engine (Phase 3 consumes
  the Event Store). No UI change.

## 5. Architecture
A versioned event envelope is published by producers and consumed by subscriptions.
The bus owns routing, ordering, idempotency, durability, retry, and DLQ. Projections
and engines are subscribers. The Event Store (append log) enables replay.

## 6. Directory Structure (new)
```
backend_v2/eventbus/
├── envelope.py                 # versioned envelope record (contract)
├── event_contract_registry.py  # reads EVENT_SCHEMA_REGISTRY (machine)
├── idempotency.py              # dedupe keys per consumer
├── ordering.py                 # per-aggregate-root FIFO
├── partition.py                # partitioning strategy
├── event_store.py              # append-only durable log (Phase 3 storage)
├── dead_letter.py              # DLQ
├── retry.py                    # retry policy
├── replay.py                   # replay from log + snapshots
├── snapshot.py                 # snapshot store policy
├── router.py                   # routing
├── subscriptions.py            # subscription registry + health
├── metrics.py                  # per-event metrics
└── bus.py                      # facade (backward-compatible publish/subscribe)
```

## 7. Ownership
| Concept | Owner |
|---------|-------|
| Event envelope | Event Bus |
| Event schema versioning | Event Schema Registry (architecture) |
| Ordering guarantee | Event Bus |
| Idempotency keys | Event Bus |
| Replay | Event Bus |
| Dead-letter | Event Bus |

## 8. Contracts
- **Publisher contract:** emit a versioned envelope with `event_type`, `event_version`,
  `schema_version`, `event_id`, `idempotency_key`, `producer`, `event_time`,
  `processing_time`, `correlation_id`, `causation_id`, `payload`.
- **Consumer contract:** ack/idempotency-key consumption; may be replayable.
- **Envelope fields** are defined in `EVENT_SCHEMA_REGISTRY` (machine) and enforced by
  `event_schema_validator`.

## 9. State Model
Event Store (append log), DLQ, subscription registry, idempotency store, snapshot
store. Each has a single owner (Event Bus writes them; projections read).

## 10. Lifecycle
Publish → route → persist → order → deliver → ack/idempotent-handle → (retry|DLQ).
Replay: snapshot restore → apply log.

## 11. Dependency Graph
Producer → Bus → (Ordering → Store → Delivery) → Consumer. Consumer → Projection
services. No cyclic dependency.

## 12. Data Flow
A producer emits an event; the bus assigns ordering key, dedupes, persists, routes to
subscribers; each subscriber handles exactly-once (a key) or at-least-once (retry).

## 13. Failure Handling
Producer failure: retry with same idempotency key. Consumer failure: retry → DLQ.
Bus failure: recover from snapshot + log.

## 14. Recovery
Replay from Event Store; projection rebuild; DLQ reprocessing.

## 15. Performance Budget
Internal propagation <10ms; persistence off hot path; latency per event <5ms.

## 16. Scalability
Partitioning by aggregate root; per-partition FIFO; horizontal growth of partitions.

## 17. Security
Event payloads validated; producer/consumer identity; no credentials in events.

## 18. Configuration
Backpressure bounds, retry counts, DLQ retention, partition count — from the
Configuration Store by versioned key.

## 19. Versioning
Event envelope and each event schema versioned; lineage per `EVENT_SCHEMA_REGISTRY`.

## 20. Migration Strategy
Add new bus alongside existing `EventBus`; migrate publishers/subscribers one at a time;
backward-compatible facade.

## 21. Validation Rules
Schema validation, idempotency-key uniqueness, ordering FIFO per aggregate, no
unregistered event (governance gate).

## 22. Testing Strategy
Replay test (100k+), ordering test, idempotency test, latency benchmark, DLQ test,
chaos test.

## 23. Acceptance Criteria
Replay consistent; ordering guaranteed; <10ms propagation; idempotent; no unregistered
events; backward compatible.

## 24. Rollback Strategy
Revert facade to legacy bus; replay log retained; no data loss.

## 25. Future Hooks
Phases 3 (projections), 5 (replay testing), 6 (temporal queries) consume the store.

## 26. Implementation Order
Envelope → contracts → store → ordering → idempotency → routing → retry/DLQ → replay →
snapshot → metrics → migration → gates.

## 27. Risk Analysis
See Section 9 (Risk Register); add: bus/consumer incompatibility (Low/High), ordering
misconfiguration (Med/High).

## 28. Enterprise Best Practices
Durable append log; idempotent consumers; bounded backpressure; per-sub health;
correlation/causation tracing.

## 29. Architecture Diagrams
Text DAG: Producer → Bus → Store; Bus → DLQ; Bus → Projections; Replay → Projections.

## 30. Cross References
Phase 0 (`EVENT_SCHEMA_REGISTRY`, `FORMULA_DEPENDENCY_GRAPH`), Phase 3 (storage),
Phase 5 (replay testing).

---

# PHASE 2 — ENGINE PACKAGING

## 1. Purpose
Wrap every engine in a uniform contract without moving business logic.

## 2. Scope
Engine contracts, lifecycle, scheduler, warmup, heartbeat, circuit breakers, health,
configuration, plugin engines, DI, discovery, registry, versioning, recovery,
performance, deployment.

## 3. Goals
Every engine implements `EngineContract`; single owner preserved; plugin engines
supported; acyclic DAG.

## 4. Non-Goals
No logic movement. No formula duplication. No engine rewrite.

## 5. Architecture
Engine adapters wrap existing layer modules. `ENGINE_CONTRACT_REGISTRY` defines the
contract. Engine Scheduler runs cadences. Plugin engines satisfy the same contract.

## 6. Directory Structure (new)
```
backend_v2/engines/
├── engine_contract.py
├── engine_lifecycle.py
├── engine_scheduler.py
├── engine_warmup.py
├── engine_heartbeat.py
├── engine_circuit_breaker.py
├── engine_health.py
├── engine_config.py
├── engine_discovery.py
├── engine_registry.py
├── engine_versioning.py
├── engine_recovery.py
├── engine_di.py
├── <name>/                        # per-engine adapter, e.g. brain_ai/
└── plugins/                       # plugin engines
```

## 7. Ownership
Each engine owns its state and formulas. `ENGINE_CONTRACT_REGISTRY` is authoritative.

## 8. Contracts
`contract()`, `health()`, `readiness()`, `liveness()`, `runtime_metrics()`,
`event_handlers()`, `projection_interfaces()`, `validators()`, `explainability()`,
`replay()`. Plugin fields per Phase 0.

## 9. State Model
Per-engine state owned by the engine; no cross-mutation (`STATE_OWNERSHIP_MATRIX`).

## 10. Lifecycle
Startup → warmup → sync → subscribe → active → recovery/replay → shutdown → restart.

## 11. Dependency Graph
From `DEPENDENCY_GRAPH`; acyclic validated.

## 12. Data Flow
Engine consumes events, produces derived state/events, feeds projections.

## 13. Failure Handling
Circuit breaker; retry; backoff; DLQ consumption.

## 14. Recovery
Replay from log; warmup reconstruction.

## 15. Performance Budget
Per `PERFORMANCE_BUDGET` (e.g., Risk <10ms, Capital <10ms).

## 16. Scalability
Engine discovery scales adapters; plugin engines isolate.

## 17. Security
Plugin engines validated; no cross-engine credential access.

## 18. Configuration
Versioned config keys; no constants in business logic.

## 19. Versioning
Per-engine semver; lineage in `ENGINE_CONTRACT_REGISTRY`.

## 20. Migration Strategy
Add adapter per engine; no logic moved; gradual.

## 21. Validation Rules
Every engine implements contract; no engine modifies another; DAG acyclic; plugin
fields valid.

## 22. Testing Strategy
Contract conformance, ownership, DAG, plugin, warmup, circuit-breaker tests.

## 23. Acceptance Criteria
All engines contract-compliant; single owner; acyclic; plugins supported.

## 24. Rollback Strategy
Remove adapters; layers remain canonical.

## 25. Future Hooks
Phase 3 (projections feed from engines), Phase 5 (observability).

## 26. Implementation Order
Contract → lifecycle → registry → discovery → scheduler → warmup → heartbeat →
circuit-breaker → DI → plugins → recovery → gates.

## 27. Risk Analysis
Adapter-logic drift (Med/High); plugin contract (Low/Med).

## 28. Enterprise Best Practices
Uniform contract; DI; discovery; heartbeats; circuit breakers.

## 29. Architecture Diagrams
Text: EngineContract adapter → layer module; Scheduler → engines; Discovery → Registry.

## 30. Cross References
Phase 0 (`ENGINE_CONTRACT_REGISTRY`, `ENGINE_RUNTIME_SPEC`, `STATE_OWNERSHIP_MATRIX`),
Phase 1 (event bus).

---

# PHASE 3 — CQRS PROJECTION SERVICES

## 1. Purpose
Make the three projections (Dashboard, Market Intelligence, Learning) true versioned
CQRS read models that never calculate.

## 2. Scope
Projection registry, snapshot store, read models, materialized views, refresh, replay,
storage, cache, consistency, ownership, recovery, performance, migration.

## 3. Goals
Versioned, replayable, projection-only read models; no derivation in projections.

## 4. Non-Goals
No UI change (Dashboard frozen). No formula in projections.

## 5. Architecture
Projections subscribe to events, apply to materialized views, persist snapshots, and
expose read-only state to the API/UI.

## 6. Directory Structure (new under services/)
```
backend_v2/services/projections/
├── projection_contract.py
├── projection_registry.py      # reads PROJECTION_REGISTRY (machine)
├── snapshot_store.py
├── read_model.py
├── materialized_view.py
├── refresh.py
├── replay.py
├── cache.py
├── consistency.py
├── dashboard_projection.py     # consolidates dashboard services
├── market_intelligence_projection.py
└── learning_projection.py
```

## 7. Ownership
Each projection owned by its Projection Service; produces only read state.

## 8. Contracts
Per projection: name, version, schemaVersion, eventVersion, generatedAt, status
(ready/partial/unavailable), consumes (with version range), produces.

## 9. State Model
Materialized views + snapshots; owned by projection services.

## 10. Lifecycle
Subscribe → apply → persist snapshot → expose → replay/rebuild.

## 11. Dependency Graph
Events → Projection → Snapshot Store → Read Model → API.

## 12. Data Flow
Events applied to views; snapshots persisted; reads served from cache.

## 13. Failure Handling
Partial status; rebuild on lag.

## 14. Recovery
Replay from Event Store; snapshot restore.

## 15. Performance Budget
Projection update <20ms; read latency <10ms.

## 16. Scalability
Materialized views shard by aggregate; cache scales read.

## 17. Security
Read-only projections; no mutation API.

## 18. Configuration
Refresh cadence, cache TTL, snapshot interval.

## 19. Versioning
Projection semver + lineage; consumes version ranges.

## 20. Migration Strategy
Add projection registry; migrate each service; consolidate Dashboard.

## 21. Validation Rules
No calculation in projection (governance); version-consistent consume; snapshot valid.

## 22. Testing Strategy
Projection-validation test (matches event log); replay; consistency; cache.

## 23. Acceptance Criteria
Projections match event log; no derivation; versioned; replayable.

## 24. Rollback Strategy
Keep old projection services until new validated.

## 25. Future Hooks
Phase 4 (API reads), Phase 6 (memory queries).

## 26. Implementation Order
Contract → registry → snapshot → views → refresh → replay → cache → consolidate → gates.

## 27. Risk Analysis
Projection drift (Med/High); snapshot inconsistency (Med/High).

## 28. Enterprise Best Practices
True CQRS; materialized views; versioned snapshots; no projection logic.

## 29. Architecture Diagrams
Text: Events → apply → View → Snapshot; Read → Cache → API.

## 30. Cross References
Phase 0 (`PROJECTION_REGISTRY`, `STORAGE_ARCHITECTURE`), Phase 4 (API).

---

# PHASE 4 — API LAYER

## 1. Purpose
Expose projection-only reads via REST/WebSocket with security, contracts, versioning,
and latency budgets.

## 2. Scope
REST, WebSocket, Dashboard/API, projection-only reads, auth, authorization, latency,
API contracts, versioning, rate limiting, caching, monitoring.

## 3. Goals
All reads come from projections; no computation in UI/API; API contracts registered.

## 4. Non-Goals
No write endpoints for projections. No UI logic.

## 5. Architecture
API layer reads projections; WebSocket streams projection updates; auth gates access.

## 6. Directory Structure (new)
```
backend_v2/api_gateway/
├── api_contract.py
├── rest.py
├── websocket.py
├── auth.py
├── authorization.py
├── rate_limit.py
├── cache.py
├── latency.py
├── versioning.py
└── monitor.py
```

## 7. Ownership
API layer owns transport; projections own data. `API_CONTRACT_REGISTRY` authoritative.

## 8. Contracts
Per `API_CONTRACT_REGISTRY`: path, method, owner, consumer, version, request, response,
latency_sla, auth, deprecation.

## 9. State Model
No mutable state; read-only cache.

## 10. Lifecycle
Register → version → serve → deprecate.

## 11. Dependency Graph
UI → API → Projection → Cache→ Snapshot.

## 12. Data Flow
Request → auth → rate-limit → read projection → cache → respond.

## 13. Failure Handling
Projection unavailable → 503 + status; cache fallback.

## 14. Recovery
Cache rebuild; projection replay.

## 15. Performance Budget
Dashboard read <100ms; WS push <50ms.

## 16. Scalability
Stateless API; cache; rate limiting.

## 17. Security
Authn/authz/RBAC; secrets isolated; API signing.

## 18. Configuration
Rate limits, cache TTLs, version policy.

## 19. Versioning
API semver; deprecation policy.

## 20. Migration Strategy
Register APIs; add contracts; version; deprecate old shifts.

## 21. Validation Rules
Every API registered; projection-only; auth required; latency within budget.

## 22. Testing Strategy
Contract, auth, rate-limit, latency, cache, WS tests.

## 23. Acceptance Criteria
All reads projection-only; registered; secure; within latency.

## 24. Rollback Strategy
Revert API version; keep projections.

## 25. Future Hooks
Phase 5 (performance/security testing), Phase 6 (reasoning queries).

## 26. Implementation Order
Contracts → auth → REST → WS → rate-limit → cache → latency → gates.

## 27. Risk Analysis
Auth bypass (Low/Critical); rate-limit tuning (Med/Low).

## 28. Enterprise Best Practices
Stateless; versioned; rate-limited; monitored; secure.

## 29. Architecture Diagrams
Text: UI → API → Auth → Projection.

## 30. Cross References
Phase 0 (`API_CONTRACT_REGISTRY`, `PROJECTION_REGISTRY`), Phase 3.

---

# PHASE 5 — TESTING, OBSERVABILITY, GOVERNANCE

## 1. Purpose
Enterprise-grade validation, observability, and automated governance gates.

## 2. Scope
Architecture drift, performance testing, chaos, replay, security, regression,
architecture gates, CI/CD, reporting, dashboards.

## 3. Goals
Governance automation rejects violations; drift detection; full observability;
comprehensive testing.

## 4. Non-Goals
No new business logic. No architecture change.

## 5. Architecture
CI gates run governance runner + test suite; drift validator compares code vs registries;
observability exposes 12 metrics per engine/projection.

## 6. Directory Structure (new)
```
governance/validators/drift_validator.py   # active (Phase 5)
governance/artifacts/ci/
operations/observability/
├── metrics.py
├── health.py
├── dashboards.py
└── alerts.py
```

## 7. Ownership
Governance owns gates; Monitoring owns observability.

## 8. Contracts
Observability contract: health/readiness/liveness/latency/throughput/error/queue/lag/
subscription-health/projection-coverage/last-event/version.

## 9. State Model
Metrics stores; drift reports.

## 10. Lifecycle
Build → test → gate → report.

## 11. Dependency Graph
CI → Governance Runner → Validators → Tests → Reports.

## 12. Data Flow
Code → extract → compare → registry → drift report.

## 13. Failure Handling
Gate failure stops promotion.

## 14. Recovery
Re-validate; fix drift.

## 15. Performance Budget
Governance run <60s; observability overhead <1%.

## 16. Scalability
Parallel test shards.

## 17. Security
Security testing active here.

## 18. Configuration
Gate severities; test scopes.

## 19. Versioning
Test suites versioned.

## 20. Migration Strategy
Enable drift validator; add gates.

## 21. Validation Rules
All 14 governance rules enforced.

## 22. Testing Strategy
Architecture, ownership, formula-uniqueness, projection, replay, performance, chaos,
security, regression, memory, determinism.

## 23. Acceptance Criteria
CI gates enforce governance; drift detected; observability complete.

## 24. Rollback Strategy
Disable strict gates if needed (env-gated).

## 25. Future Hooks
Phase 6 (memory/explainability tests), Phase 7 (security/deploy).

## 26. Implementation Order
Drift → observability → chaos → performance → security → CI gates → dashboards.

## 27. Risk Analysis
Flaky tests (Med/Low); gate strictness (Med/Med).

## 28. Enterprise Best Practices
Automated gates; drift detection; full observability.

## 29. Architecture Diagrams
Text: CI → Runner → Validators → Tests → Dashboard.

## 30. Cross References
Phase 0 (`TESTING_CONSTITUTION`, `PERFORMANCE_BUDGET`, `FAILURE_RECOVERY`).

---

# PHASE 6 — MEMORY, EXPLAINABILITY, TIME

## 1. Purpose
Implement the 6-layer AI Memory, full explainability, and the canonical 7-time model.

## 2. Scope
Knowledge graph, learning, pattern discovery, memory layers, reasoning trace, decision
trace, replay, temporal queries, AI governance.

## 3. Goals
Queryable, versioned, replayable memory; explainable decisions; correct replay time.

## 4. Non-Goals
No new trading logic.

## 5. Architecture
Memory layers (short/medium/long-term, institutional, failure, meta) queryable via
projections; explainability attached to every decision; 7-time model for replay/audit.

## 6. Directory Structure (new)
```
backend_v2/memory/
├── short_term.py
├── medium_term.py
├── long_term.py
├── institutional.py
├── failure.py
├── meta.py
├── knowledge_graph.py
├── reasoning_trace.py
└── temporal.py
backend_v2/explainability/
├── decision_trace.py
└── evidence.py
```

## 7. Ownership
Memory Engine owns memory; Explainability Engine owns traces; Time owned by Time model.

## 8. Contracts
Memory record contract; decision trace contract; evidence contract (supporting,
conflicting, weights, formula IDs, confidence, rationale, alternative, rejection).

## 9. State Model
Memory layers; traces; temporal indexes.

## 10. Lifecycle
Write memory → version → query → replay.

## 11. Dependency Graph
Decision → Explainability → Evidence; Memory → Query → Projection.

## 12. Data Flow
Decision emits trace; memory stores; temporal queries read.

## 13. Failure Handling
Memory rebuild from log.

## 14. Recovery
Replay memory layers.

## 15. Performance Budget
Memory query <10ms; trace write <5ms.

## 16. Scalability
Memory layers shard; knowledge graph scales.

## 17. Security
Memory access controlled.

## 18. Configuration
Memory retention; layer budgets.

## 19. Versioning
Memory records versioned; temporal versioning.

## 20. Migration Strategy
Add memory layers; attach traces; adopt time model.

## 21. Validation Rules
Every decision has trace; memory versioned; time valid.

## 22. Testing Strategy
Memory, explainability, replay, temporal query tests.

## 23. Acceptance Criteria
6 memory layers; every decision explainable; 7-time replay correct.

## 24. Rollback Strategy
Disable memory layers; keep traces.

## 25. Future Hooks
Phase 7 (infra for memory stores).

## 26. Implementation Order
Time model → memory layers → knowledge graph → reasoning trace → decision trace →
temporal queries → governance.

## 27. Risk Analysis
Memory inconsistency (Med/High); explainability coverage (Med/Med).

## 28. Enterprise Best Practices
Versioned memory; complete traces; correct time.

## 29. Architecture Diagrams
Text: Decision → Trace → Memory; Query → Temporal → Projection.

## 30. Cross References
Phase 0 (`AI_MEMORY_ARCHITECTURE`, `TIME_ARCHITECTURE`, `STORAGE_ARCHITECTURE`).

---

# PHASE 7 — SECURITY, DEPLOYMENT, INFRASTRUCTURE

## 1. Purpose
Enterprise security, deployment topology, and infrastructure.

## 2. Scope
Secrets, worker topology, scaling, containers, cloud, monitoring, DR, backup, HA, zero
downtime, blue-green, canary, infrastructure contracts.

## 3. Goals
Secure, deployable, highly available, zero-downtime platform.

## 4. Non-Goals
No business logic change.

## 5. Architecture
Worker topology per engine; containers; blue-green/canary deploys; HA; DR.

## 6. Directory Structure (new)
```
infrastructure/
├── secrets.py
├── workers.py
├── scaling.py
├── containers.py
├── cloud.py
├── monitoring.py
├── dr.py
├── backup.py
├── ha.py
└── deployment.py
```

## 7. Ownership
Infrastructure Engine owns topology; Security owns controls.

## 8. Contracts
Infrastructure contract per `INFRASTRUCTURE_ARCHITECTURE`; security per
`SECURITY_ARCHITECTURE`.

## 9. State Model
Deployment state; secret store.

## 10. Lifecycle
Deploy → verify → promote → rollback.

## 11. Dependency Graph
Infra → Workers → Engines → Projections → API.

## 12. Data Flow
Deployment pipelines; canary traffic.

## 13. Failure Handling
HA failover; DR.

## 14. Recovery
Backup restore; DR site.

## 15. Performance Budget
Zero-downtime; failover <30s.

## 16. Scalability
Worker autoscaling; partition scaling.

## 17. Security
Secrets isolated; RBAC; encryption; audit.

## 18. Configuration
Environment configs; secrets.

## 19. Versioning
Infrastructure as code versioned.

## 20. Migration Strategy
Add containers; blue-green; canary.

## 21. Validation Rules
Security controls; HA; DR tested.

## 22. Testing Strategy
Security, HA, DR, canary, chaos tests.

## 23. Acceptance Criteria
Secure; HA; zero-downtime; DR validated.

## 24. Rollback Strategy
Blue-green switch; canary rollback.

## 25. Future Hooks
Phase 8 (operational excellence).

## 26. Implementation Order
Security → workers → containers → HA → DR → deploys → monitoring.

## 27. Risk Analysis
Secret leak (Low/Critical); DR untested (Med/High).

## 28. Enterprise Best Practices
Secrets vaults; HA; zero-downtime; DR drills.

## 29. Architecture Diagrams
Text: Workers → Engines → Projections → API; Blue/Green → Active.

## 30. Cross References
Phase 0 (`SECURITY_ARCHITECTURE`, `DEPLOYMENT_ARCHITECTURE`,
`INFRASTRUCTURE_ARCHITECTURE`).

---

# PHASE 8 — OPERATIONAL EXCELLENCE (Post-Deployment Governance)

## 1. Purpose
Long-term operational governance after deployment.

## 2. Scope
Production runbooks/SOPs, incident response, SLOs/SLIs/error budgets, capacity planning,
upgrade/deprecation policies, operational audits, DR drills, data retention, governance
review cadence.

## 3. Goals
Sustain reliability, compliance, and architecture integrity over time.

## 4. Non-Goals
No architecture change.

## 5. Architecture
Operational layer layered over the platform; runbooks; SLO dashboards; governance.
cadence.

## 6. Directory Structure (new)
```
operations/
├── runbooks/
├── incident/
├── slo/
├── capacity/
├── upgrade.py
├── audit/
├── drills/
├── retention.py
├── reviews/
└── governance/
```

## 7. Ownership
Operations owns runbooks/SLOs; Governance owns review cadence.

## 8. Contracts
SLO/SLI contract; retention policy; upgrade policy.

## 9. State Model
SLO state; incident log; capacity state.

## 10. Lifecycle
Operate → monitor → incident → recover → review.

## 11. Dependency Graph
Operations → Monitoring → Engines → Infra.

## 12. Data Flow
Metrics → SLO → alerts → incident → runbook.

## 13. Failure Handling
Incident response; on-call.

## 14. Recovery
DR drills; runbooks.

## 15. Performance Budget
SLO error budgets; alert latency.

## 16. Scalability
Capacity planning.

## 17. Security
Operational audits; compliance.

## 18. Configuration
Error budgets; retention windows.

## 19. Versioning
Runbooks/versioned policies.

## 20. Migration Strategy
Adopt SLOs; on-call; audits.

## 21. Validation Rules
SLO met; compliance; audit findings closed.

## 22. Testing Strategy
DR drills; incident simulations; audit.

## 23. Acceptance Criteria
SLOs met; runbooks current; audits pass; governance cadence active.

## 24. Rollback Strategy
Policy rollback; runbook revision.

## 25. Future Hooks
Long-term evolution; new phases.

## 26. Implementation Order
Runbooks → incident → SLO → capacity → audits → drills → retention → governance.

## 27. Risk Analysis
SLO drift (Med/High); on-call burnout (Med/Med).

## 28. Enterprise Best Practices
SLOs; runbooks; on-call; audits; DR drills; governance cadence.

## 29. Architecture Diagrams
Text: Metrics → SLO → Alert → Incident → Runbook → Recovery.

## 30. Cross References
Phases 5 (observability), 7 (infra), 0 (governance).

---

# APPENDICES

## A. Complete Event Catalog
Events owned by Event Bus; each registered in `EVENT_SCHEMA_REGISTRY`. Representative
catalog (seeded from `seed_events.json`): market data events, scanner candidate,
prediction, brain decision, risk decision, capital allocation, execution order/fill,
outcome, learning, memory, governance. Envelope: `EVENT.<DOMAIN>.<NAME>`.

## B. Complete Registry Catalog
All 30 registries from `machine/` (Phase 0): canonical data dictionary, domain model,
state ownership matrix, engine contract, engine runtime, event schema, decision,
feature, strategy, formula dependency, projection, API contract, ADR, dependency graph,
scheduler, performance budget, failure recovery, storage, configuration, AI memory,
AI governance, time, security, deployment, infrastructure, testing constitution,
registry index. Each with owner, status, version, lineage.

## C. Complete Formula Catalog
Every formula owns a `FORMULA.<DOMAIN>.<NNN>` ID; acyclic `FORMULA_DEPENDENCY_GRAPH`.
Formulas: feature scores (momentum, OI, greeks, volatility, PCR, market structure),
probability, confidence, brain score, EV, risk sizing (Kelly), capital allocation.
No duplication (CRITICAL if duplicated).

## D. Complete Projection Catalog
`PROJECTION.DASHBOARD`, `PROJECTION.MARKET_INTELLIGENCE`, `PROJECTION.LEARNING`.
Each owned by a projection service; consumes versioned events; produces read state only.

## E. Complete Decision Catalog
`DECISION.<DOMAIN>.<NNN>` for every decision (scan promote, probability accept, brain
approve, risk approve, capital allocate, execute). Each links an explanation trace.

## F. Complete Dependency Graph
Acyclic DAG from `DEPENDENCY_GRAPH`: Market Data → Features → Scanner → Probability →
Brain → Risk → Capital → Execution; projections depend on events; API depends on
projections.

## G. Complete Ownership Matrix
Single writer per field: `FIELD.BRAIN.SCORE` (ENG.BRAIN.AI), `FIELD.POSITION.SIZE`
(Risk), `FIELD.CAPITAL.ALLOCATED` (Capital), `FIELD.FILL.PRICE` (Execution),
`FIELD.OVERALL.ACCURACY` (Analytics). Read ownership many; mutation single.

## H. Complete Engine Catalog
`ENG.` for every engine (Market Data, Feature, Scanner, Probability, Brain AI, Risk,
Execution, Outcome, Analytics, Pattern, Library, Learning, Governance, Explainability,
Strategy, Portfolio, Capital, Memory, Promotion, Monitoring, Meta). Each maps to a layer
module + adapter; plugin support.

## I. Complete API Catalog
`API.<DOMAIN>.<METHOD>` for every REST/WS endpoint; projection-only reads; registered in
`API_CONTRACT_REGISTRY` with owner, consumer, version, latency, auth, deprecation.

## J. Complete Scheduler Catalog
Cadences per `SCHEDULER_ARCHITECTURE`: every tick/second, minute, daily, weekly,
monthly, learning, cleanup, archival, promotion, governance scans.

## K. Complete Storage Catalog
`STORE.` for Event, Projection, Snapshot, Time-Series, Feature, Pattern, Model, Registry,
Configuration, Audit, Memory, Analytics, Cold Archive. Each has single writer + retention.

## L. Complete ADR Catalog
`ADR.` sequential records; every breaking change requires an ADR; status lifecycle
(PROPOSED→…→RETIRED).

## M. Complete Security Controls
Authn, authz, RBAC, secrets vault, encryption, audit trail, API signing, broker
credential isolation, market data permissions, data retention, compliance logging.

## M2. Governance Validator Catalog (adds Dashboard Immutability)
Beyond the Phase 0 validators, the full validator catalog includes:
`dashboard_immutability_validator.py` — computed from the frozen Dashboard contract
baseline; fails CI (CRITICAL) if any monitored Dashboard UI file changes (React
components, JSX/TSX, CSS/SCSS, AG Grid config, layout, widget definitions, navigation,
routing). It is registered in the governance runner and is active from Phase 0 onward.

## N. Complete Performance Budgets
Per `PERFORMANCE_BUDGET`: feed 1ms, parser 2ms, normalization 2ms, feature 8ms, scanner
10ms, probability 8ms, brain 8ms, risk 6ms, capital 4ms, execution 10ms (Total 49ms);
internal propagation <10ms; projection update <20ms; read <10ms.

## O. Complete Testing Matrix
Per phase: architecture, ownership, formula-uniqueness, projection, replay, latency,
stress, chaos, security, regression, memory, determinism, drift, governance.

## P. Complete Migration Matrix
Per phase: additive change, backward compatible, reversible, gate.

## Q. Complete Rollback Matrix
Per phase: revert mechanism, data safety, reversibility.

## R. Complete Risk Register
Probability × Impact × Mitigation × Rollback for every risk across all phases.

## S. Glossary
Terminology: engine, event, projection, read model, materialized view, replay, snapshot,
DLQ, idempotency, correlation/causation ID, aggregate root, CQRS, SLO/SLI, error budget,
ADR, registry, contract, governance gate, drift, fingerprint.

## T. Terminology
Namespaced ID conventions; severity levels; phase lifecycle; status lifecycle.

## U. Naming Conventions
`ENG.`, `EVENT.`, `FIELD.`, `FORMULA.`, `PROJECTION.`, `API.`, `ADR.`, `STORE.`,
`ENTITY.`, `FEATURE.`, `STRATEGY.`, `DECISION.` prefixes; hierarchical dot-delimited
namespaces; uppercase domain; sequential instance.

---

## Final Note

This document is the complete, deterministic, implementation-ready contract for the
entire ROMALA AI enterprise transformation. It is internally consistent across Phases
1–8, governed by the Constitution, zero-ambiguity, and defines every ownership
boundary, contract, dependency, validation rule, acceptance criterion, migration step,
and rollback strategy. Every phase is independently deployable, backward compatible,
reversible, and gated by governance and testing.
