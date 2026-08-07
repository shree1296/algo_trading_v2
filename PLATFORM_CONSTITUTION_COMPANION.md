# ROMALA AI — Platform Constitution Companion Specifications

**Document:** Companion to `ENTERPRISE_ARCHITECTURE.md` (Platform Constitution, v1.0)
**Purpose:** Six living specifications that every future implementation MUST obey.
**Constraint:** Analysis-only. No code, no API wire schemas, no DB DDL.

> These specifications future-proof the platform for 5–10 years of evolution without
> redesign. They prevent semantic drift, duplicate ownership, cyclic dependencies,
> non-auditable decisions, and unreplayable time.

---

## Preamble — How the Constitution and Companion interact

- `ENTERPRISE_ARCHITECTURE.md` = the **Constitution** (Domain Model, Ownership Matrix,
  Events, State Machines, Formula Registry, Lifecycle, Testing, Deployment).
- This document = the **Companion** (six registries/specs the Constitution references
  but does not yet fully define).
- The six companion specs are the **authoritative extension points**. Any entity,
  field, event, decision, feature, strategy, or architectural change must be registered
  here before it is implemented.

Companion specifications:
1. Canonical Data Dictionary — every field, unit, owner, version.
2. Engine Contract Registry — capabilities, inputs, outputs, SLAs, constraints.
3. Event Schema Registry — formalized event payloads, versions, producers, consumers.
4. Decision Registry — every business decision, its owner, evidence, governing formula.
5. Feature & Strategy Registry — every engineered feature and trading strategy.
6. Architecture Decision Records (ADR) — rationale for every architectural change.

Plus the foundational cross-cutting specs: AI Memory Architecture, Dependency Graph,
AI Explainability Standard, Engine Lifecycle States, AI Governance, and Time
Architecture, which the six registries depend on.

---

# SPECIFICATION 1 — Canonical Data Dictionary

**Purpose.** Define every field *once* globally: type, unit, range, precision,
nullability, owner, source formula, version, and deprecation status. This prevents
semantic drift years later (e.g., `brainScore` meaning different things in different
places).

**Field contract columns:**
| Column | Meaning |
|--------|---------|
| Field | Canonical name (lowerCamel in API, snake_case in runtime) |
| Type | `float` / `int` / `string` / `bool` / `enum` / `timestamp` / `object` / `array` |
| Owner | Single engine that produces it |
| Unit | `%` / `R` / `points` / `₹` / `count` / `ms` / `n/a` |
| Range | Valid domain (e.g., `0–100`, `any`, `non-negative`) |
| Precision | Decimal places / rounding |
| Nullable | `yes` / `no` / `conditional` (with condition) |
| Formula | Registry ID (or `raw`) |
| Version | Field version |
| Deprecated | `no` / `yes` (with replacement) |

## 1.1 Core metric fields (excerpt — full registry lives in `CANONICAL_DATA_DICTIONARY.md`)

| Field | Type | Owner | Unit | Range | Precision | Nullable | Formula | Ver |
|-------|------|-------|------|-------|-----------|----------|---------|-----|
| `brainScore` | float | Brain AI | points | 0–100 | 0 | no | `F_BRAIN_SCORE` | 1.0 |
| `confidence` | float | Probability | % | 0–100 | 1 | no | `F_CONFIDENCE` | 1.0 |
| `ev` | float | Probability | R | any (≥0) | 2 | no | `F_EV` | 1.0 |
| `probability` | float | Probability | % | 0–100 | 1 | no | `F_PROBABILITY` | 1.0 |
| `overallAccuracy` | float | Analytics | % | 0–100 | 1 | yes | `F_ACCURACY` | 1.0 |
| `ece` | float | Analytics | % | 0–100 | 1 | yes | `F_CALIB_ECE` | 1.0 |
| `capitalRequired` | float | Capital Allocation | ₹ | ≥0 | 0 | no | `F_CAPITAL_REQ` | 1.0 |
| `riskBudgetUsedPct` | float | Capital Allocation | % | 0–100 | 0 | no | `F_CAPITAL_RISKBUDGET` | 1.0 |
| `positionSize` | int | Risk | qty | ≥0 | 0 | no | `F_RISK_POSITIONSIZE` | 1.0 |
| `stopLoss` | float | Risk | price | ≥0 | 2 | no | `raw` | 1.0 |
| `rMultiple` | float | Outcome | R | any | 2 | no | `F_OUTCOME_RMULT` | 1.0 |
| `overallStrength` | float | Strategy | points | 0–100 | 1 | yes | `F_COMPOSITE` | 1.0 |
| `breadthScore` | float | Strategy | points | 0–100 | 1 | yes | `F_BREADTH` | 1.0 |
| `industryRating` | enum | Strategy | letter | A–E | n/a | yes | `F_RATING` | 1.0 |
| `importance` | float | Pattern Discovery | % | 0–100 | 0 | no | `F_IMPORTANCE` | 1.0 |
| `stability` | float | Learning | points | 0–100 | 1 | yes | `F_STABILITY` | 1.0 |
| `driftScore` | float | Learning | points | 0–100 | 1 | yes | `F_DRIFT` | 1.0 |
| `weightDelta` | float | Adaptive Weight | points | any | 3 | no | `F_WEIGHTDELTA` | 1.0 |
| `latencyMs` | float | Monitoring | ms | ≥0 | 1 | no | `raw` | 1.0 |

## 1.2 Dictionary rules
- **One definition per field.** No view-local redefinitions.
- **Owner gates changes.** Only the owning engine may change a field's semantics.
- **Deprecation is explicit.** A deprecated field keeps its definition but is marked
  with a replacement and a removal version.
- **Versioned.** Every field carries a version; consumers pin it for auditability.

---

# SPECIFICATION 2 — Engine Contract Registry

**Purpose.** Every engine advertises what it **produces**, **consumes**, and **cannot do**,
plus formal inputs/outputs, latency SLA, availability, consistency, and idempotency.
This is how engines evolve independently.

**Engine contract columns:**
| Column | Meaning |
|--------|---------|
| Produces ✓ | Authoritative values the engine owns |
| Consumes ✓ | Events/types it reads |
| Cannot ✗ | Explicitly out-of-scope (prevents boundary creep) |
| Latency SLA | End-to-end compute budget |
| Availability | Uptime target |
| Consistency | `Strong` / `Eventual` |
| Idempotent | Whether re-processing an event is safe |

## 2.1 Contracts (excerpt — full registry in `ENGINE_CONTRACT_REGISTRY.md`)

### Brain AI
```
Produces ✓    BrainScore, OpportunityRanking, DecisionExplanation, Evidence
Consumes ✓    Probability, Confidence, ScannerHits, RiskAssessment
Cannot ✗      Execute orders, learn patterns, change weights, allocate capital
Latency SLA   < 100 ms
Availability  99.99%
Consistency   Strong
Idempotent    Yes
```

### Risk Engine
```
Produces ✓    RiskDecision, PositionSize, StopLoss, RiskApproval
Consumes ✓    Opportunity, BrainScore, Probability, EV, Liquidity
Cannot ✗      Allocate capital, execute orders, compute brain score
Latency SLA   < 50 ms
Availability  99.99%
Consistency   Strong
Idempotent    Yes
```

### Capital Allocation Engine
```
Produces ✓    Allocation, CapitalReserve, RiskBudgetUsage, KellyFraction
Consumes ✓    RiskDecision, PortfolioExposure, BrainScore
Cannot ✗      Execute orders, set risk, compute probability
Latency SLA   < 50 ms
Availability  99.99%
Consistency   Strong
Idempotent    Yes
```

### Execution Engine
```
Produces ✓    Order, Fill, Position, Trade, Slippage
Consumes ✓    Allocation, RiskDecision
Cannot ✗      Decide to trade, allocate capital, compute EV
Latency SLA   < 200 ms (to broker)
Availability  99.95%
Consistency   Strong (order) / Eventual (broker sync)
Idempotent    Yes (order idempotency keys)
```

### Learning Engine
```
Produces ✓    LearningJob, ModelVersion, LearningProgress, QualityMetrics
Consumes ✓    Outcome, Analytics, PatternDiscovery
Cannot ✗      Decide live trades, compute live brain score
Latency SLA   Async (batch)
Availability  99.9%
Consistency   Eventual
Idempotent    Yes
```

## 2.2 Contract rules
- **Cannot list is binding.** An engine must never perform a stated `Cannot`.
- **Consume-only.** Engines consume events; they never pull another engine's internals.
- **SLA is the contract.** A contract violation is an incident, not a delay.

---

# SPECIFICATION 3 — Event Schema Registry

**Purpose.** Formalize every event payload with a version, producer, consumers,
mandatory fields, and optional fields — the same philosophy as the Formula Registry.

**Event schema columns:**
| Column | Meaning |
|--------|---------|
| Event | Canonical name |
| Version | Schema version |
| Producer | Single engine |
| Consumers | Downstream engines / projections |
| Mandatory fields | Required, type-anchored to Data Dictionary |
| Optional fields | Optional, type-anchored |
| Ordering key | Aggregate root for ordered delivery |
| Idempotency | Natural key for dedupe |

## 3.1 Schemas (excerpt — full registry in `EVENT_SCHEMA_REGISTRY.md`)

### OpportunityEvaluatedEvent — v2
```
Producer    Probability → Brain AI
Consumers   Risk, DashboardProjection
Mandatory   opportunityId (uuid), brainScore (d.AI), probability (d.AI),
            confidence (d.AI), ev (d.AI)
Optional    notes[], factors[]
Ordering    opportunityId
Idempotency opportunityId + version
```

### RiskDecisionEvent — v1
```
Producer    Risk Engine
Consumers   CapitalAllocation, DashboardProjection
Mandatory   opportunityId, approved (bool), positionSize, stopLoss, reason
Optional    target1, target2, liquidityPass
Ordering    opportunityId
Idempotency opportunityId
```

### CapitalAllocatedEvent — v1
```
Producer    Capital Allocation Engine
Consumers   Execution, DashboardProjection
Mandatory   opportunityId, capitalAllocated, reserved, riskBudgetUsed
Optional    kellyFraction, approvedAt
```

### OrderFilledEvent — v1
```
Producer    Execution Engine
Consumers   Outcome, Portfolio, DashboardProjection
Mandatory   orderId, tradeId, symbol, qty, fillPrice, timestamp
Optional    slippage
Ordering    orderId
Idempotency orderId + fillId
```

### OutcomeResolvedEvent — v1
```
Producer    Outcome Engine
Consumers   Analytics, Learning, DashboardProjection
Mandatory   tradeId, predictionId, outcome, pnl, rMultiple
Optional    duration, factors
Ordering    tradeId
Idempotency tradeId + outcome
```

### PATTERN_DISCOVERED_EVENT — v1
```
Producer    Pattern Discovery Engine
Consumers   Learning, LearningProjection
Mandatory   patternName, discoveryTime, occurrences, confidence, status
Optional    featureImportance[], winningConditions[], failureConditions[]
```

## 3.2 Schema rules
- **Versioned, forward-compatible.** Consumers tolerate new optional fields.
- **Mandatory fields are never dropped.** A breaking change = new major version.
- **Producer-only authoring.** Only the producer may populate its event's fields.

---

# SPECIFICATION 4 — Decision Registry

**Purpose.** Own every *decision* (not just formulas). Each decision records its owner,
governing formula, evidence inputs, and output set. This makes AI decisions auditable.

**Decision columns:**
| Column | Meaning |
|--------|---------|
| Decision | Business decision name |
| Owner | Single engine |
| Formula | Governing formula ID(s) |
| Evidence | Inputs that inform it |
| Outputs | Possible decision values |
| Invariants | Guards (e.g., only when capital available) |

## 4.1 Decisions (excerpt — full registry in `DECISION_REGISTRY.md`)

| Decision | Owner | Formula | Evidence | Outputs | Invariants |
|----------|-------|---------|----------|---------|-----------|
| Enter Trade | Brain AI | `F_BRAIN_SCORE`, `F_EV`, `F_CONFIDENCE` | Scanner, Probability, Risk | `BUY_CALL`, `BUY_PUT`, `SELL_CALL`, `SELL_PUT`, `NO_TRADE` | BrainScore ≥ threshold; EV ≥ min; probability ≥ min |
| Allocate Capital | Capital Allocation | `F_CAPITAL_KELLY`, `F_CAPITAL_RISKBUDGET` | RiskDecision, PortfolioExposure | `ALLOCATE`, `RESERVE`, `WAIT` | Risk approved; budget available |
| Set Position Size | Risk | `F_RISK_POSITIONSIZE` | Capital, Volatility, Liquidity | `size` | ≤ per-trade risk cap |
| Promote Pattern | Promotion | `F_ACCURACY`, `F_CONFIDENCE`, win-rate | Analytics, Risk | `PROMOTE`, `REJECT`, `HOLD` | Passed validation + risk gates |
| Retire Strategy | Strategy/Analytics | `F_ACCURACY`, `F_STABILITY` | Analytics, Learning | `RETIRE`, `HOLD` | Degraded below threshold |
| Change Weight | Adaptive Weight | `F_WEIGHTDELTA` | Learning, Outcome | `delta` | Confirmed improvement |
| Rollback Model | Learning | `F_ACCURACY`, `F_CALIB_ECE` | Analytics | `ROLLBACK`, `KEEP` | Regression detected |

## 4.2 Decision rules
- **Every decision is explainable** (§ Explainability Standard) and auditable.
- **Every decision links to its governing formula** (Formula Registry) and evidence
  (Data Dictionary fields).
- **Decision outputs are enumerated** — no free-form decisions.

---

# SPECIFICATION 5 — Feature & Strategy Registry

**Purpose.** Every engineered feature and every trading strategy becomes a first-class,
versioned entity with ownership, dependencies, and lifecycle.

## 5.1 Feature Registry columns
| Column | Meaning |
|--------|---------|
| Feature | Canonical name |
| Owner | Feature Engineering (always) |
| Formula | `F_FEATURE_*` ID |
| Depends on | Input features/indicators |
| Consumers | Engines that read it |
| Version | Feature version |
| Status | `Active` / `Deprecated` |

### Excerpt (full in `FEATURE_REGISTRY.md`)
| Feature | Owner | Formula | Depends on | Consumers | Ver | Status |
|---------|-------|---------|-----------|-----------|-----|--------|
| Momentum Score | Feature Eng | `F_FEATURE_MOMENTUM` | EMA20, EMA50, price | Scanner, Brain, Learning | 3 | Active |
| OI Score | Feature Eng | `F_FEATURE_OI` | OI, OI change | Scanner, MarketIntel | 2 | Active |
| Greeks Score | Feature Eng | `F_FEATURE_GREEKS` | delta, gamma, theta, vega | Scanner, OptionsIntel | 2 | Active |
| Volatility Score | Feature Eng | `F_FEATURE_VOL` | IV, realized vol | Scanner, Strategy | 3 | Active |
| PCR Score | Feature Eng | `F_FEATURE_PCR` | PCR ratio | Scanner, Strategy | 1 | Active |
| Market Structure Score | Feature Eng | `F_FEATURE_STRUCT` | S/R, structure | Scanner, Strategy | 2 | Active |

## 5.2 Strategy Registry columns
| Column | Meaning |
|--------|---------|
| Strategy | Canonical name |
| Owner | Strategy Engine |
| Status | `Shadow` / `Paper` / `Active` / `Degraded` / `Retired` |
| Confidence | Current confidence (0–100) |
| Suitable regimes | Regimes it is valid in |
| Learning enabled | Whether it participates in the learning loop |
| Current weight | Adaptive weight |
| Dependencies | Features/scanners it consumes |

### Excerpt (full in `STRATEGY_REGISTRY.md`)
| Strategy | Owner | Status | Confidence | Regimes | Learning | Weight | Depends on |
|----------|-------|--------|-----------|---------|----------|--------|-----------|
| Breakout | Strategy Eng | Active | 82% | Trending | Yes | 1.15 | Momentum, Structure |
| Mean Reversion | Strategy Eng | Shadow | 71% | Ranging | Yes | 0.90 | PCR, Structure |
| Gamma Squeeze | Strategy Eng | Paper | 77% | Volatile | Yes | 1.00 | Greeks, Vol |
| Expiry Anomaly | Strategy Eng | Active | 74% | High Vol | Yes | 0.85 | OI, Vol |

## 5.3 Rules
- **Feature/Strategy ownership is immutable.** Only the owning engine computes them.
- **Lifecycle is tracked.** Status transitions follow the state machines (§5 of the
  Constitution).
- **Dependencies are acyclic** (see Dependency Graph).

---

# SPECIFICATION 6 — Architecture Decision Records (ADR)

**Purpose.** Capture the rationale for every significant architectural change over
time. This becomes the living history of the platform's evolution.

## 6.1 ADR template
```
ADR-###   Title
Status    Proposed | Accepted | Deprecated | Superseded
Decider   Roles
Date
Version
Context   Why the decision is needed
Decision  What was decided
Reason    Why this option over alternatives
Impact    Consequences, risks, costs
AlternativesConsidered
Related   ADRs, specs, events, formulas affected
```

## 6.2 Initial ADRs (seeded)
```
ADR-001  Brain Score is owned by Brain AI (not Probability)
         Status: Accepted
         Decision: Brain AI synthesizes Brain Score from Probability/Confidence/Scanner.
         Reason: Brain Score is a multi-input decision, not a single probability.
         Impact: Probability owns confidence/EV; Brain AI owns the composite score.
         Related: Formula F_BRAIN_SCORE, Decision "Enter Trade".

ADR-002  Scanner consumes Layer-4 sub-scores as evidence (never re-derives)
         Status: Accepted
         Decision: Scanner Engine performs evidence fusion only.
         Reason: Single source of truth for momentum/OI/greeks/vol/structure.
         Impact: No duplicate feature formulas; Feature Engineering owns all scores.
         Related: Feature Registry, Feature Engineering contract.

ADR-003  UI is projection-only; three projection services are the only read models
         Status: Accepted
         Decision: Dashboard/MarketIntelligence/Learning projections feed the UI.
         Reason: No business logic in frontend; single source of truth.
         Impact: UI never computes/ranks/derives/narrates.
         Related: Read Models, Projection snapshot contract.

ADR-004  Formula Registry is the single authority for all business formulas
         Status: Accepted
         Decision: Every formula registered once with one owner + version.
         Reason: Prevents formula drift across engines and UI.
         Impact: UI prohibited from running formulas.
         Related: F_* IDs, Data Dictionary.

ADR-005  Event bus is durable and replayable; projections rebuild from event log
         Status: Accepted
         Decision: At-least-once delivery; idempotent consumers; replay on restart.
         Reason: Recovery and auditability without fabricated state.
         Impact: Projections are append-only read models.
         Related: Event Catalog, Recovery, Time Architecture.
```

## 6.3 ADR rules
- **Every architectural change requires an ADR** before implementation.
- **ADR supersession is explicit** (a new ADR marks the old one superseded).
- **ADRs are immutable** once accepted; amendments are new ADRs.

---

# CROSS-CUTTING SPECIFICATION A — AI Memory Architecture

**Purpose.** Formalize the AI's memory into layers so the Market Memory Engine is
structured, queryable, and powerful.

| Memory | Scope | Owned By | Example |
|--------|-------|----------|---------|
| Short-term memory | Today's market | Market Data / Strategy | today's ticks, breadth, regime |
| Medium-term memory | Current regime | Strategy | this regime's characteristics |
| Long-term memory | Historical patterns | Market Memory Engine | recurring patterns, regime cycles |
| Institutional memory | Successful behaviors | Market Memory Engine | what worked for institutions |
| Failure memory | Repeated mistakes | Market Memory Engine | what failed repeatedly |
| Meta memory | Learning history | Learning / Meta AI | past model versions, weight changes |

**Invariants:** Memory is append-only and queryable by time (Time Architecture). Only
the Market Memory Engine persists memory; others consume it via events.

---

# CROSS-CUTTING SPECIFICATION B — Dependency Graph (DAG)

**Purpose.** Replace the single pipeline with an explicit dependency DAG. This makes
cyclic dependencies impossible and allows independent engine evolution.

```
Brain ──depends on──► Probability, Scanner, Risk
Probability ──depends on──► Scanner, Feature
Scanner ──depends on──► Feature
Feature ──depends on──► Market Data
Risk ──depends on──► Probability, Brain, Liquidity
Capital ──depends on──► Risk, Portfolio
Execution ──depends on──► Capital, Risk
Outcome ──depends on──► Execution
Learning ──depends on──► Outcome, Analytics, PatternDiscovery
AdaptiveWeight ──depends on──► Learning, Outcome
Meta AI ──depends on──► Learning, AdaptiveWeight, MarketMemory
Strategy ──depends on──► Feature, Market Data
MarketIntelProjection ──depends on──► Strategy, Market Data
LearningProjection ──depends on──► all learning-chain engines
DashboardProjection ──depends on──► all forward-chain engines
```

**Validated invariants:** The DAG is acyclic (cycle detection in CI). No engine may
introduce a dependency edge not in the DAG.

---

# CROSS-CUTTING SPECIFICATION C — AI Explainability Standard

**Purpose.** Standardize every explanation so every AI decision is fully inspectable.

```
Decision        BUY_CALL
Reason          Momentum increasing
Evidence        [EMA, OI, Volume]           (feature fields)
Conflicts       [High VIX]                  (conflicting evidence)
Confidence      84%
Alternative      WAIT
Why rejected?    Risk too high              (governing decision)
Formula         F_BRAIN_SCORE, F_EV
History         [score deltas over time]
```

**Invariants:**
- Every scored decision MUST have an explanation from the Explainability Engine.
- Explanation exposes contributing features, weights, supporting evidence, conflicting
  evidence, confidence, and history.
- The UI renders the explanation verbatim; it never synthesizes one.

---

# CROSS-CUTTING SPECIFICATION D — Engine Lifecycle States

**Purpose.** A more operational lifecycle than `Ready/Running/Stopped`.

```
Registered ─► Starting ─► Synchronizing ─► Ready ─► Running
   │            │                            ▲
   │            └──► Degraded ───────────────┘
   │                  │
   │                  ├──► Recovering
   │                  └──► Replaying
   ├──► Stopping ─► Stopped ─► Archived
   └──► (circuit-open at Degraded after N failures)
```

| State | Meaning |
|-------|---------|
| Registered | Engine registered, not yet booted |
| Starting | Booting, subscribing |
| Synchronizing | Catching up on event log |
| Ready | First authoritative snapshot produced |
| Running | Normal operation |
| Degraded | Some inputs missing; emits partial + warnings |
| Recovering | Retrying after failure |
| Replaying | Rebuilding projection from event log |
| Stopping / Stopped | Graceful shutdown |
| Archived | Permanently retired |
| Circuit-open | Suspended after repeated failures; recovers on heartbeat |

---

# CROSS-CUTTING SPECIFICATION E — AI Governance

**Purpose.** Explicit governance rules enforced by the Governance Engine and CI.

**Governance rules (non-negotiable):**
1. **No engine may modify another engine.**
2. **No projection may calculate.**
3. **No UI may derive.**
4. **No engine may own a duplicate formula.**
5. **Every decision must have an explanation.**
6. **Every formula must have a version.**
7. **Every event must have a producer.**
8. **Every field must be registered in the Data Dictionary.**
9. **Every feature/strategy must be registered with an owner.**
10. **Every architectural change requires an ADR.**

Enforcement: architecture tests in CI (single-owner formula check, projection-only-UI
check, DAG acyclicity, state-machine legality, event-producer check).

---

# CROSS-CUTTING SPECIFICATION F — Time Architecture

**Purpose.** A canonical time model so replay and auditability are correct.

| Time | Meaning | Producer |
|------|---------|----------|
| Market Time | Exchange session clock | Market Data Engine |
| Exchange Time | Broker/exchange timestamp | Market Data / Broker |
| System Time | Local process clock | Monitoring |
| Event Time | When a domain event occurred | Event producer |
| Processing Time | When an engine processed it | Consumer |
| Projection Time | When a projection snapshot was generated | Projection service |
| Replay Time | Time basis during replay (reconstructed) | Event log |

**Invariants:**
- Every event carries its `eventTime` (producer) and `processingTime` (consumer).
- Projections expose `generatedAt` (projection time) and `eventVersion` (highest event
  offset applied).
- Replay uses `eventTime` for ordering reconstruction, never wall-clock of the replay
  run.

---

# Companion registry files (to be maintained as living specs)

| File | Contents |
|------|----------|
| `CANONICAL_DATA_DICTIONARY.md` | Full field registry (Spec 1) |
| `ENGINE_CONTRACT_REGISTRY.md` | Full engine contracts (Spec 2) |
| `EVENT_SCHEMA_REGISTRY.md` | Full event schemas (Spec 3) |
| `DECISION_REGISTRY.md` | Full decision registry (Spec 4) |
| `FEATURE_REGISTRY.md` | Full feature registry (Spec 5a) |
| `STRATEGY_REGISTRY.md` | Full strategy registry (Spec 5b) |
| `ARCHITECTURE_DECISION_RECORDS.md` | ADR log (Spec 6) |
| `DEPENDENCY_GRAPH.md` | Canonical dependency DAG (Spec B) |
| `AI_MEMORY_ARCHITECTURE.md` | Memory layers (Spec A) |
| `AI_GOVERNANCE.md` | Governance rules + enforcement (Spec E) |
| `TIME_ARCHITECTURE.md` | Canonical time model (Spec F) |

---

# Final Definition

The **Platform Constitution** (`ENTERPRISE_ARCHITECTURE.md`, v1.0) plus this
**Companion** form a complete enterprise platform constitution for ROMALA AI. Together
they ensure:

- **Semantic precision** forever (Canonical Data Dictionary).
- **Independent engine evolution** (Engine Contract Registry).
- **Stable, versioned integration** (Event Schema Registry, Versioned Projections).
- **Auditable AI decisions** (Decision Registry, Explainability Standard, Time
  Architecture).
- **First-class features & strategies** (Feature & Strategy Registry).
- **No cyclic dependencies** (Dependency DAG).
- **Operational lifecycle + governance** (Engine Lifecycle States, AI Governance).
- **Structured memory** for long-term learning (AI Memory Architecture).
- **A living history of why** the platform evolved as it did (ADR).

The platform is now capable of evolving for 5–10 years without architectural redesign —
every entity, field, event, decision, feature, strategy, and architectural decision is
registered exactly once, owned by exactly one engine, versioned, explainable, and
auditable.
