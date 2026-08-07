# ROMALA AI — Enterprise Architecture

**Document:** Phase 1 — Domain Driven Design & Enterprise Architecture
**Version:** 1.0
**Status:** Authoritative architecture baseline. All implementation must conform.
**Scope:** Engineering blueprint only. No code, no API wire schemas, no DB DDL.

> This is NOT a demo. This is an **enterprise-grade institutional AI trading operating
> system**. Every decision below prioritizes correctness, modularity, maintainability,
> single ownership, explainability, auditability, performance, and extensibility over
> shortcuts.

---

## 0. Architectural Doctrine

The platform is built on **five non-negotiable invariants**:

1. **Projection-Based UI.** The UI *never* computes, *never* ranks, *never* derives,
   and *never* generates commentary. It renders backend projections only.
2. **Single Source of Truth.** Every widget, metric, score, and decision has exactly
   ONE owner. No duplicated business logic, no duplicated formulas.
3. **Event-Driven, CQRS.** Writes flow through a canonical event bus. Reads are
   materialized as projections. No engine reads another engine's internals.
4. **Explainability.** Every score exposes contributing features, weights, supporting
   + conflicting evidence, confidence, and history. No black-box decisions.
5. **Domain-Driven Ownership.** All business rules live inside their owner engine.
   Logic is never moved to the frontend, never duplicated between engines. If
   ownership is unclear, STOP and resolve ownership first.

The platform continuously **observes → understands → reasons → evaluates → allocates →
executes → learns → improves** without duplicating responsibilities.

---

## 1. The Three Primary Read Models

| Read Model | Core Question | Purpose | Projection Service |
|------------|---------------|---------|--------------------|
| **AI Dashboard** | "What should be traded **now**?" | Operational command center: opportunity pipeline, capital allocation, execution, portfolio, health, runtime | `DashboardProjectionService` |
| **Market Intelligence** | "How does the AI understand **today's market**?" | Market cognition: breadth, regime, money flow, sector rotation, options intelligence, institutional positioning, narrative, evidence | `MarketIntelligenceProjectionService` |
| **AI Learning** | "What has the AI **learned**?" | Pattern discovery, model/weight/strategy evolution, trade review, knowledge base, continuous improvement | `LearningProjectionService` |

### Global Read-Model Invariants
- Each projection service is a **pure read-model** that subscribes to the event bus and
  caches the last-known authoritative snapshot per engine. It NEVER calculates.
- Each page consumes exactly one projection service. Cross-page navigation is free.
- Session lifecycle events (`MARKET_OPEN`, `MARKET_CLOSE`) reset page projections so
  stale state never leaks between sessions.

---

## 2. Canonical Engine Registry

The backend is a set of **canonical engines**. Each engine owns a defined slice of
business logic, emits typed events, and is consumed downstream. Mapping to the
existing layered backend:

| # | Canonical Engine | Backend Layer(s) | Responsibility |
|---|------------------|------------------|----------------|
| 1 | Market Data Engine | `layer1_market` | Own market state, LTP, VIX, option chain, indices, market hours, feed lifecycle |
| 2 | Feature Engineering | `layer4_features` | Own all engineered features and derived scores (momentum, OI, greeks, vol, structure, PCR, regime features) |
| 3 | Scanner Engine | `layer5_scanners` | Own evidence fusion → candidate detection. Consumes Layer-4 sub-scores ONLY; never re-derives |
| 4 | Probability Engine | `layer6_probability` | Own probability, confidence, brain-score, EV, scoring |
| 5 | Brain AI | `layer6/brain_score_engine` + `layer7_signals` | Own the Brain Score and decision synthesis |
| 6 | Risk Engine | `layer8_risk` | Own risk decisions, position sizing, stop-loss, liquidity filter |
| 7 | Execution Engine | `layer9_execution` | Own order lifecycle, execution, broker routing, positions |
| 8 | Outcome Engine | `layer10_outcomes` | Own outcome resolution (win/loss, R-multiple) |
| 9 | Analytics Engine | `layer11_analytics` | Own accuracy, precision/recall/F1, calibration (ECE), EV analytics |
| 10 | Pattern Discovery Engine | `layer12_patterns` | Own pattern discovery and feature importance |
| 11 | Library Engine | `layer13_library` | Own the pattern library, versioning, repository |
| 12 | Learning Engine | `layer14_learning` | Own learning manager, adaptive learning, model versioning |
| 13 | Adaptive Weight Engine | `layer14_learning/weight_optimizer` | Own weight updates and drift |
| 14 | Governance Engine | `layer15_governance` | Own policy, audit, compliance gates |
| 15 | Explainability Engine | `layer16_explainability` | Own explanations, supporting/conflicting evidence |
| 16 | Strategy Engine | `layer17_strategy` + `market_intelligence` | Own strategies, regime, breadth, sector/industry ranking, money flow, heatmap, commentary |
| 17 | Portfolio Engine | `layer18_portfolio` | Own portfolio, exposure, correlation, sector risk |
| 18 | Capital Allocation Engine | `layer19_capital` | Own capital allocation, Kelly optimization, risk budget |
| 19 | Market Memory Engine | `layer20_market_memory` | Own historical regimes, institutional behaviour memory |
| 20 | Promotion Engine | `layer22_promotion` | Own production promotion of patterns/strategies |
| 21 | Monitoring Engine | `layer23_monitoring` | Own runtime health, latency, channels |
| 22 | Meta AI | `layer14/learning` (meta) | Own the meta-learning loop: what to learn next, self-review |
| 23 | Dashboard Projection Service | `services/dashboard_*` | Project Dashboard read-model |
| 24 | Market Intelligence Projection Service | `services/market_intelligence_service` | Project Market Intelligence read-model |
| 25 | Learning Projection Service | `services/learning_service` | Project Learning read-model |

> **Ownership rule:** An engine may *consume* another engine's events, but it must
> never *recompute* another engine's authoritative value. E.g., the Scanner Engine
> consumes `momentum_score` from Feature Engineering as evidence; it does not recompute
> it.

---

## 3. Canonical Domain Model (CDM)

The CDM defines every core entity **once and reused everywhere**. Entities are grouped
by bounded context. Each entity carries a single owner.

### 3.1 Bounded Contexts

| Bounded Context | Owned Entities | Owner Engine |
|-----------------|----------------|--------------|
| **Market** | MarketSnapshot, Instrument, IndexSnapshot, OptionChain, OptionStrike, Tick, MarketState | Market Data Engine |
| **Features** | FeatureVector, DerivedScore, FeatureDefinition | Feature Engineering |
| **Discovery** | Candidate, ScannerHit, DiscoveredPattern | Scanner / Pattern Discovery |
| **Evaluation** | Opportunity, Probability, Confidence, BrainScore, ExpectedValue, ScoreFactor | Probability / Brain AI |
| **Risk** | RiskDecision, PositionSize, StopLoss, RiskBudget | Risk Engine |
| **Capital** | Allocation, CapitalReserve, RiskBudgetUsage | Capital Allocation Engine |
| **Execution** | Order, Fill, Position, Trade | Execution Engine |
| **Outcome** | Outcome, TradeResult | Outcome Engine |
| **Portfolio** | Portfolio, Exposure, CorrelationMatrix | Portfolio Engine |
| **Learning** | LearningJob, Model, ModelVersion, Weight, Pattern, FeatureImportance | Learning / Adaptive Weight / Pattern Discovery |
| **Knowledge** | PatternLibraryEntry, MarketMemory, RegimeHistory, SuccessLibrary, FailureLibrary | Library / Market Memory |
| **Governance** | PromotionRequest, Approval, AuditEntry | Promotion / Governance |
| **Explainability** | Explanation, Evidence, ScoreBreakdown | Explainability Engine |
| **Projection** | DashboardSnapshot, MarketIntelligenceSnapshot, LearningSnapshot | Projection Services |

### 3.2 Core Entity Definitions (single owner each)

**Opportunity** — Owner: Probability Engine (with Brain AI synthesis)
```
id, symbol, exchange, assetType, direction, strategy, strategyKind,
brainScore, probability, confidence, expectedValue, capitalRequired, qty,
status (state machine §5), rank (owner: Brain AI), rankDelta, regime,
createdAt, updatedAt, version
```

**BrainScore** — Owner: Brain AI
```
opportunityId, overall (0-100), factors: [{name, score, weight}],
supportingEvidence: [], conflictingEvidence: [], confidence, history[]
```

**Confidence** — Owner: Probability Engine
```
opportunityId, score (0-100), label (VeryHigh|High|Med|Low), calibrationRef
```

**ExpectedValue (EV)** — Owner: Probability Engine
```
opportunityId, evInR, probability, reward, risk, assumptions[]
```

**MarketSnapshot** — Owner: Market Data Engine (composite assembled by Strategy Engine)
```
nifty, banknifty, vix, advanceDecline, regime, moneyFlow, overallStrength,
sentiment, timestamp, dataSource, feedStatus
```

**RiskDecision** — Owner: Risk Engine
```
opportunityId, approved, reason, positionSize, stopLoss, target1, target2,
riskPerTrade, liquidityPass, maxLoss
```

**Allocation** — Owner: Capital Allocation Engine
```
opportunityId, capitalAllocated, reserved, riskBudgetUsed, kellyFraction,
approvedAt
```

**Order / Trade** — Owner: Execution Engine
```
order: id, opportunityId, side, qty, price, type, status (state machine §5)
trade: id, orderId, symbol, entry, exit, pnl, rMultiple, duration
```

**Outcome** — Owner: Outcome Engine
```
tradeId, predictionId, resolved, winLoss, pnl, rMultiple, timestamp
```

**Pattern** — Owner: Pattern Discovery Engine
```
patternName, category, marketRegime, occurrences, accuracy, confidence,
profitFactor, version, status (state machine §5), winningConditions[],
failureConditions[], createdAt, updatedAt
```

**ModelVersion** — Owner: Learning Engine
```
version, active, parent, accuracy, calibrationEce, weightsRef, promotedAt
```

**Weight** — Owner: Adaptive Weight Engine
```
weightName, domain (feature|strategy|brain), from, to, delta, trigger, version
```

**Explanation** — Owner: Explainability Engine
```
decisionId, decisionType, contributingFeatures[], weights[], supportingEvidence[],
conflictingEvidence[], confidence, history[]
```

> **Invariant:** When a new entity is needed, it is defined here first (with a single
> owner) and then reused by every projection. No view-local entity shapes are invented
> in the UI.

---

## 4. Event Catalog

Every state change is an event on the canonical event bus. Each event has a producer,
one-or-more consumers, a typed payload, and ordering guarantees.

### 4.1 Market & Features
| Event | Producer | Consumers | Payload (key fields) |
|-------|----------|-----------|----------------------|
| `MARKET_OPEN` | Market Data Engine | All projections, Learning | session start |
| `MARKET_CLOSE` | Market Data Engine | All projections, Learning | session end |
| `TICK_UPDATE_EVENT` | Market Data Engine | Feature Eng, MarketState, projections | symbol, ltp, volume, timestamp |
| `MARKET_STATE_UPDATED_EVENT` | Market Data Engine | Strategy, projections | nifty, banknifty, vix, state |
| `FEATURES_UPDATED_EVENT` | Feature Engineering | Scanner, Strategy | feature_vector, derived_scores |

### 4.2 Discovery & Evaluation
| Event | Producer | Consumers | Payload |
|-------|----------|-----------|---------|
| `SCANNER_HIT_EVENT` | Scanner Engine | Probability, Brain AI | symbol, scanner_name, score, evidence |
| `CANDIDATES_UPDATED_EVENT` | Scanner Engine | Probability, projections | candidate list |
| `OPPORTUNITY_EVALUATED_EVENT` | Probability/Brain AI | Risk, projections | opportunity, brain_score, confidence, ev |
| `OPPORTUNITY_APPROVED_EVENT` | Risk Engine | Capital Allocation, projections | risk_decision |

### 4.3 Allocation & Execution
| Event | Producer | Consumers | Payload |
|-------|----------|-----------|---------|
| `CAPITAL_ALLOCATED_EVENT` | Capital Allocation Engine | Execution, projections | allocation |
| `ORDER_CREATED_EVENT` / `ORDER_FILLED_EVENT` / `ORDER_REJECTED_EVENT` | Execution Engine | Outcome, Portfolio, projections | order, status |
| `POSITION_OPENED_EVENT` / `POSITION_CLOSED_EVENT` | Execution Engine | Outcome, Portfolio, projections | trade |

### 4.4 Outcome & Learning
| Event | Producer | Consumers | Payload |
|-------|----------|-----------|---------|
| `OUTCOME_RESOLVED_EVENT` | Outcome Engine | Analytics, Learning, projections | tradeId, outcome, pnl, rMultiple |
| `ANALYTICS_UPDATED_EVENT` | Analytics Engine | Learning, projections | accuracy, calibration, performance |
| `PATTERN_DISCOVERED_EVENT` | Pattern Discovery | Learning, projections | discovered_patterns, feature_importance |
| `PATTERN_LIBRARY_UPDATED_EVENT` | Library Engine | Learning, projections | patterns |
| `LEARNING_PROGRESS_EVENT` | Learning Engine | projections | learning queue |
| `LEARNING_QUALITY_EVENT` | Learning Engine | projections | quality, factors, recommendation |
| `MODEL_UPDATED_EVENT` | Learning Engine | projections | version, active_model |
| `WEIGHTS_UPDATED_EVENT` | Adaptive Weight Engine | Learning, projections | weights |
| `PROMOTION_REQUESTED_EVENT` / `PROMOTION_APPROVED_EVENT` | Promotion Engine | Library, projections | pattern, approval |

### 4.5 Strategy (Market Intelligence)
| Event | Producer | Consumers | Payload |
|-------|----------|-----------|---------|
| `BREADTH_UPDATED_EVENT` | Strategy Engine (BreadthEngine) | Composite, projections | advancers, decliners, ratio, breadth_score |
| `REGIME_UPDATED_EVENT` | Strategy Engine (RegimeEngine) | Composite, projections | regime, confidence, evidence |
| `MARKET_COMPOSITE_UPDATED_EVENT` | Strategy Engine (CompositeEngine) | projections | composite_strength, sentiment |
| `SECTOR_ROTATION_UPDATED_EVENT` | Strategy Engine (SectorRotationEngine) | projections | sectors |
| `MONEY_FLOW_UPDATED_EVENT` | Strategy Engine (MoneyFlowEngine) | projections | flows |
| `RELATIVE_STRENGTH_UPDATED_EVENT` | Strategy Engine | projections | items |
| `INDUSTRY_RANKING_UPDATED_EVENT` | Strategy Engine | projections | items |
| `HEATMAP_UPDATED_EVENT` | Strategy Engine | projections | cells |
| `MARKET_LEADERS_UPDATED_EVENT` | Strategy Engine | projections | leaders |
| `MARKET_COMMENTARY_UPDATED_EVENT` | Strategy Engine | projections | narrative |

### 4.6 Ordering & Delivery Guarantees
- **Ordering:** Events emitted by a single engine are ordered per aggregate root
  (opportunity, order, pattern). Cross-engine ordering is by producer—downstream
  engines must be idempotent and tolerate out-of-order delivery.
- **Delivery:** At-least-once. Consumers are idempotent (event carries a `version` /
  `timestamp`; stale events are dropped).
- **Durability:** The event bus is durable/log-backed. Projections rebuild from the
  event log on restart (replay), never from fabricated state.

---

## 5. State Machines

Formal lifecycle definitions prevent invalid transitions and make behaviour
predictable. Every transition is an event; every transition is auditable.

### 5.1 Opportunity State Machine
Owner: Probability/Brain AI (state advances via Risk, Capital, Execution events)
```
SCANNED ─► EVALUATED ─► RISK_APPROVED ─► ALLOCATED ─► ORDERED ─► FILLED ─► CLOSED
   │            │            │              │
   │            └──► REJECTED (low probability / EV)
   │            └──► WATCHLIST (deferred)
   │
   └──► DISCARDED (scanner false positive)
```
Valid transitions only. `REJECTED`/`WATCHLIST` may return to `EVALUATED` on new
evidence. `ALLOCATED` may return to `WAITING_CAPITAL` if capital is reclaimed.

### 5.2 Order State Machine
Owner: Execution Engine
```
CREATED ─► SENT ─► PARTIALLY_FILLED ─► FILLED
   │         │            │
   │         └──► REJECTED ─► CANCELLED
   │         └──► EXPIRED
   └──► CANCELLED (pre-send)
```

### 5.3 Trade State Machine
Owner: Execution Engine (→ Outcome on close)
```
OPEN ─► CLOSED ─► OUTCOME_RESOLVED
   │
   └──► TIMEOUT / ABANDONED
```

### 5.4 LearningJob State Machine
Owner: Learning Engine
```
DISCOVERED ─► COLLECTING_SAMPLES ─► VALIDATING ─► READY
                                      │
                                      └──► INSUFFICIENT (sample shortfall)
```

### 5.5 Pattern / Promotion State Machine
Owner: Pattern Discovery → Promotion Engine
```
NEW ─► CANDIDATE ─► SHADOW ─► PAPER ─► VALIDATED ─► PROMOTED
 │        │          │         │          │
 │        └──► REJECTED         └──► FAILED_VALIDATION
 └──► RETIRED ─► ARCHIVED
```
- `PROMOTED` entries become `Active` in the Pattern Library.
- `RETIRED` is for degraded active patterns; `ARCHIVED` is the final terminal state.

### 5.6 Model Promotion State Machine
Owner: Learning Engine → Promotion Engine
```
TRAINED ─► VALIDATED ─► CANDIDATE ─► APPROVED ─► ACTIVE
            │            │
            └──► REJECTED  └──► ROLLED_BACK
```
`ACTIVE` may be `ROLLED_BACK` to the previous version on regression.

---

## 6. Formula Registry

A **single authoritative catalog** of every business formula, its owner, version,
inputs, and assumptions. Formulas are NEVER reimplemented differently across engines
or UI. The UI reads formula *results* from projections; it never computes them.

> Naming convention: `FORMULA_<DOMAIN>_<NAME>`.

| ID | Formula | Owner | Version | Inputs | Output | Assumptions / Notes |
|----|---------|-------|---------|--------|--------|---------------------|
| `F_BRAIN_BRAIN_SCORE` | Brain Score (0-100) composite | Brain AI | 1.0 | `factor_scores[]`, `weights[]` | `brain_score` | Weighted composite of probability, liquidity, trend, risk-reward, etc. Weights are owner-versioned |
| `F_PROB_CONFIDENCE` | Confidence (0-100) | Probability | 1.0 | calibrated probability | `confidence` | Must be calibration-adjusted (see F_CALIB_ECE) |
| `F_PROB_EV` | Expected Value (R) | Probability | 1.0 | `probability`, `rewardR`, `riskR` | `ev = p*reward − (1−p)*risk` | Reward/risk in R-multiples |
| `F_STRATEGY_COMPOSITE` | Market Composite Strength | Strategy | 1.0 | `trendStrength, breadthStrength, momentum, volatilityStrength, sentimentScore` | `0.30*trend + 0.25*breadth + 0.20*momentum + 0.15*vol + 0.10*sentiment` | Weights are engine-versioned |
| `F_STRATEGY_BREADTH` | Breadth Score | Strategy | 1.0 | `advancers, decliners` | A-D ratio + breadth composite | Thresholds owner-versioned |
| `F_STRATEGY_RATING` | Industry Rating (A-E) | Strategy | 1.0 | `rs, momentum, breadth, flow, trend` | `rating` | Bucket thresholds owner-versioned |
| `F_CAPITAL_KELLY` | Kelly Fraction | Capital Allocation | 1.0 | `p, b` | `kelly = p − (1−p)/b` | Risk-capped; never full Kelly |
| `F_CAPITAL_RISKBUDGET` | Risk Budget Used % | Capital Allocation | 1.0 | `usedMargin, totalCapital` | `used/total*100` | |
| `F_RISK_POSITIONSIZE` | Position Size | Risk | 1.0 | `capitalReq, riskPerTrade, stopLossDist` | `size` | Risk Engine owns |
| `F_ANALYTICS_ACCURACY` | Accuracy | Analytics | 1.0 | `correct, total` | `correct/total*100` | |
| `F_ANALYTICS_PRECISION` | Precision | Analytics | 1.0 | `tp, fp` | `tp/(tp+fp)` | |
| `F_ANALYTICS_RECALL` | Recall | Analytics | 1.0 | `tp, fn` | `tp/(tp+fn)` | |
| `F_ANALYTICS_F1` | F1 | Analytics | 1.0 | `precision, recall` | `2*P*R/(P+R)` | |
| `F_CALIB_ECE` | Expected Calibration Error | Analytics | 1.0 | `buckets` | `Σ |accuracy−confidence|/N` | |
| `F_CALIB_OVERCONF` | Overconfidence Bias | Analytics | 1.0 | `where predicted>actual` | mean error | **FLAG:** not yet projected |
| `F_CALIB_UNDERCONF` | Underconfidence Bias | Analytics | 1.0 | `where predicted<actual` | mean error | **FLAG:** not yet projected |
| `F_LEARN_IMPORTANCE` | Feature Importance | Pattern Discovery | 1.0 | `feature, outcomes` | `importance` | Owner-defined attribution |
| `F_LEARN_STABILITY` | Feature/Pattern Stability | Learning | 1.0 | `metric history` | `stability` | **FLAG:** formula not exposed |
| `F_LEARN_DRIFT` | Feature Drift (PSI/KL) | Learning | 1.0 | `distributions` | `driftScore` | **FLAG:** formula not exposed |
| `F_LEARN_WEIGHTDELTA` | Weight Delta | Adaptive Weight | 1.0 | `from, to` | `to − from` | |
| `F_EXEC_SLIPPAGE` | Slippage | Execution | 1.0 | `fillPrice, expectedPrice` | `%(fill−expected)` | |

### Formula Registry Rules
- **One owner per formula.** Only the owning engine may compute it.
- **Versioned.** Changing a formula increments its version; consumers must pin the
  version to preserve auditability.
- **Assumptions explicit.** Every approximation is declared (e.g., Kelly cap, EV in R).
- **UI prohibition.** The UI never imports or runs any formula — it renders the
  projection's precomputed result.
- **Missing formulas flagged.** Any formula not yet owned is logged in the registry as
  `FLAG` and must be resolved before that metric ships.

---

## 7. Engine Responsibilities & Dependencies

The canonical pipeline (forward + learning loop):

```
Market Data
   ↓ (ticks, state)
Feature Engineering
   ↓ (feature_vector, derived_scores)
Scanner Engine
   ↓ (candidates / scanner hits)
Probability Engine
   ↓ (probability, confidence, EV)
Brain AI
   ↓ (brain_score synthesis)
Risk Engine
   ↓ (risk_decision, position_size)
Capital Allocation Engine
   ↓ (allocation)
Execution Engine
   ↓ (orders, positions)
Outcome Engine
   ↓ (outcome, R-multiple)
Learning Engine
   ↓ (model update, learning progress)
Pattern Discovery Engine
   ↓ (discovered patterns)
Adaptive Weight Engine
   ↓ (weight updates)
Meta AI
   ↓ (what-to-learn-next, self-review)
   ↓
Updated Future Decisions  (feeds back into Probability / Brain AI / Risk / Capital)
```

### Dependency Rules
- **Acyclic forward chain.** Each engine depends only on upstream events.
- **Learning loop is a feedback edge.** Meta AI reweights downstream engines via
  `WEIGHTS_UPDATED_EVENT` — it does not recompute their decisions.
- **Projection services are leaves.** They consume events from all engines but no
  engine depends on them.

### Engine Contract Template (applies to EVERY engine)
Every engine must define:

| Field | Definition |
|-------|-----------|
| Business purpose | Why it exists; the decision it enables |
| Inputs | Events/types it consumes |
| Outputs | Authoritative values it produces |
| Events consumed | Typed event names |
| Events emitted | Typed event names |
| Authoritative data | The exact fields it owns (no one else may compute them) |
| Dependencies | Upstream engines it must wait for |
| Failure modes | How it fails (missing input, stale data, NaN, timeout) |
| Recovery | Replay, re-compute, backfill, circuit-break |
| Health checks | Liveness/readiness signals |
| KPIs | Operational metrics (latency, throughput, error rate) |
| Projection consumers | Which projection services read its output |
| Future expansion | How it evolves without redesign |

---

## 8. Read / Write / Projection Models (CQRS)

### 8.1 Write Model
- Writes are **commands** handled by the owning engine.
- Each command produces one-or-more **domain events** on the bus.
- No engine mutates another engine's state directly — it can only emit an event that
  the other engine reacts to.

### 8.2 Read Model / Projection Model
- Three projection services materialize read-models from the event log:
  - `DashboardProjectionService`
  - `MarketIntelligenceProjectionService`
  - `LearningProjectionService`
- Each projection is **immutable, append-only, rebuildable** from the event stream.
- The UI binds to projection snapshots; it never issues commands directly (commands go
  through the owning engine's API).

### 8.3 Projection snapshot contract
```
{ status: 'ready'|'partial'|'unavailable'|'stale',
  data: {...engine outputs...},
  missing: ['BREADTH_UPDATED_EVENT', ...],   // engines not yet produced
  updatedAt, sessionId }
```

---

## 9. Lifecycle

### 9.1 Engine Lifecycle
1. **Register** engine with its event subscriptions.
2. **Boot** — subscribe to events; enter `starting`.
3. **Ready** — first authoritative computation complete; emit first snapshot.
4. **Running** — consume events, compute, emit, project.
5. **Degraded** — some inputs missing; emit partial + warnings.
6. **Stopped** — on `MARKET_CLOSE` or graceful shutdown; clear session state.

### 9.2 Session Lifecycle
- `MARKET_OPEN`: reset projections to `empty/ready`; start capture.
- Trading day: engines compute; projections update.
- `MARKET_CLOSE`: freeze day state; Learning commits outcomes; projections mark
  session complete.
- Next `MARKET_OPEN`: fresh session; historical state persisted to Market Memory.

---

## 10. Data Contracts & Refresh Strategy

### 10.1 Data Contracts
Each projection exposes a versioned snapshot contract. Field names are canonical
(camelCase in API, snake_case in Python runtime, mapped by a single mapper layer).
The UI consumes canonical contracts only. No view-local field names.

### 10.2 Refresh Strategy
| Widget Class | Strategy | Effective Interval |
|--------------|----------|--------------------|
| Live KPIs / health / breadth | Event-driven + light poll | 5–15s |
| Opportunity pool / capital | Event-driven + poll | 5–15s |
| Pipeline / regime | Event-driven | 30–60s |
| Sector / industry / relative strength | Event-driven | 5–15 min |
| Learning / queues / accuracy | Poll projection | 5–10s |
| Narrative / commentary / insights | Event-driven | 1–5 min |

### 10.3 Loading-States Contract (every widget)
`loading` / `empty` / `error` / `market_closed` / `unavailable` — each with a defined
rendering (see per-page PRDs). The projection's `status` field drives which state the
UI shows. UI never fabricates a value.

---

## 11. Failure Handling, Recovery, Caching, Streaming

### 11.1 Failure Handling
- **Missing input:** engine emits `partial` + `warnings`; projection marks affected
  widgets `unavailable`/`stale`. Never defaults with fake numbers.
- **NaN / invalid:** engine rejects invalid records; emits `error` on the metric.
- **Timeouts:** per-engine circuit breaker; downstream proceeds with last-known-good.
- **Feed down:** Market Data Engine marks `feedStatus=OFFLINE`; downstream freezes.

### 11.2 Recovery
- **Replay:** projections rebuild from the durable event log on restart.
- **Backfill:** Learning/Analytics recompute outcomes from the Outcome cache.
- **Circuit break:** an engine that throws repeatedly enters `degraded`, then
  `circuit-open` after N failures; it recovers on a successful heartbeat.

### 11.3 Caching
- Projections cache last-known snapshot per engine (bounded, evictable).
- Outcome cache is bounded (e.g., 5000) to bound memory.
- Cache is a projection cache only — never a source of truth.

### 11.4 Streaming
- Market ticks stream through the Market Data feed (WebSocket) into Market State.
- Derived projections are event-driven (not streamed to the client wholesale).
- The UI may subscribe to a lightweight WS for high-frequency widgets (LTP, health),
  but business conclusions always come from projections.

---

## 12. Explainability Standard

Every scored decision exposes:
```
contributing_features[], weights[], supporting_evidence[],
conflicting_evidence[], confidence, history[]
```
- **Owner:** Explainability Engine (L16) produces the explanation; the owning engine
  (Brain AI, Risk, etc.) references it.
- **UI:** renders the explanation verbatim from the projection. Never synthesizes.
- **Auditability:** every score links to its formula ID (Formula Registry) and the
  event version that produced it.

---

## 13. Testing & Validation Strategy

| Level | Scope | Key Checks |
|-------|-------|-----------|
| Unit | Each engine | Formula correctness, state-machine transitions, event payloads |
| Integration | Engine chain | Event ordering, projection updates, no duplicate logic |
| Architecture | Cross-engine | Ownership matrix enforced (no engine computes another's value) |
| Data Quality | Feature/outcome | NaN, stale, out-of-range, drift detection |
| Projection Validation | Read-models | Projection matches event log; no fabrication |
| End-to-End | Market→Execution→Learning | Full loop integrity |
| Performance | Throughput/latency | Tick→decision latency, projection rebuild time |
| Chaos | Failure injection | Engine outage, feed drop, event loss, replay |
| Recovery | Restart/backfill | Projection rebuild, circuit-breaker reopen |

**Validation invariants:** single-owner formula check (each formula computed in exactly
one engine), projection-only-UI check (no business logic in frontend), and
state-machine legality (no invalid transitions).

---

## 14. Deployment, Observability, Health, CI/CD, Security

### 14.1 Deployment
- Engines and projection services are independently deployable units.
- Projections are horizontally scalable read replicas.
- Event bus is durable and replayable.

### 14.2 Observability
- Every engine emits `latency_ms`, `throughput`, `error_rate`, `last_event_timestamp`.
- Every projection exposes `get_runtime()` (events_seen, snapshot coverage, dropped
  events, subscription health).

### 14.3 Health Monitoring
- Liveness: engine responding to heartbeats.
- Readiness: authoritative snapshot produced (not just alive).
- Degraded: partial inputs. Down: no heartbeat.

### 14.4 CI/CD
- Build → unit → integration → architecture → e2e → performance → chaos gates.
- Promotion of a model/pattern requires the full validation pipeline (§5).

### 14.5 Security
- Commands authenticated/authorized per engine.
- Audit log of every decision and state transition.
- Secrets (broker keys) isolated; never in projections.

---

## 15. Implementation Order (Phases)

1. **Phase 1 — DDD/Architecture:** This document. Ownership matrix, domain model,
   events, state machines, formula registry, lifecycle. (Lock before any code.)
2. **Phase 2 — Backend engines:** One engine at a time; each fully production-ready:
   Market Data → Feature → Scanner → Probability → Brain AI → Risk → Capital →
   Execution → Outcome → Analytics → Pattern → Library → Learning → Adaptive Weight →
   Strategy → Governance → Explainability → Portfolio → Market Memory → Promotion →
   Monitoring → Meta AI.
3. **Phase 3 — Projection services:** Dashboard, Market Intelligence, Learning.
4. **Phase 4 — Frontend:** Pages ONLY after their projection service is complete.
5. **Phase 5 — Testing:** Unit, Integration, Architecture, Data Quality, Projection
   Validation, E2E, Performance, Chaos, Recovery.
6. **Phase 6 — Deployment:** Observability, scaling, health, CI/CD, security.

---

## 16. Ownership Checklist (ask for every build)

Whenever anything is built, the following must be answered before proceeding:

- **Who owns this?** (single engine)
- **Who produces it?** (event producer)
- **Who consumes it?** (downstream engines / projections)
- **Who validates it?** (validation owner)
- **Who explains it?** (Explainability Engine)
- **Who learns from it?** (Learning / Meta AI)
- **Who tests it?** (test owner)

> **Governing rule:** If ownership is unclear — STOP. Resolve ownership first. Never
> continue with ambiguity.

---

## 17. Final Definition

ROMALA AI is an **institutional-grade AI trading operating system** with:

- **Three projection-only read models** (Dashboard, Market Intelligence, Learning)
  that never compute, rank, derive, or narrate.
- **Canonical engines with explicit single ownership** and a fixed event-driven
  pipeline, plus a continuous learning feedback loop via Meta AI.
- **A canonical domain model** defining every entity once.
- **A typed event catalog** with ordering and delivery guarantees.
- **Formal state machines** for Opportunities, Orders, Trades, Learning Jobs, Patterns,
  and Model Promotions.
- **A single formula registry** ensuring every formula exists exactly once.
- **A CQRS + projection-based UI** where the UI renders backend projections only.
- **Full explainability and auditability** for every decision.
- **A phased implementation order** that ships each engine production-ready before
  moving forward.

The architecture is consistent across every layer, business logic exists exactly once,
and the system is capable of evolving for years without requiring redesign.
