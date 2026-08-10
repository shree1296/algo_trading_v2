# PHASE 2C — DECISION LIFECYCLE AUDIT

**Phase:** Phase 2C — Decision Lifecycle / Outcome Architecture Audit
**Status:** `AUDIT COMPLETE — REMEDIATION REQUIRED`
**Scope:** Establish exactly where the DecisionTrace lifecycle chain currently ends.
**Constraint:** Audit-only. NO production code, schema, identity, or model changes.
**Prerequisites:** Phase 2A, CAP-003, Phase 2B, Phase 2B.5 CLOSED/PASS.

---

## 1. EXECUTIVE SUMMARY

The repository contains **two independent identity systems** that never join:

| System | Identity | Format | Producer | Where used |
|---|---|---|---|---|
| **DecisionTrace identity** | `trace_id` on `DecisionTrace` | `opportunity_id` or `ev_<epoch_ms>` | `EVEngine.compute_ev` | Read / competition path (OpportunityAllocator, CapitalCompetition, dashboards) |
| **Live runtime trace identity** | `trace_id_service.trace_id` | `YYYYMMDD-HHMMSS-XXXXXX` | `ScannerManager` (`next_id`) | Live signal → risk → execution → outcome path |

**Core finding:** The live execution lineage uses the `trace_id_service` identity. The
`DecisionTrace` (and the EV decision it records) is produced only on the read/competition
path and is **not joined** to the live trace identity. The system therefore **cannot
currently prove** that the decision evaluated by EVEngine is the same decision that was
executed and whose outcome was later observed.

This is a **lifecycle-integrity gap** (see Section 8 — First Broken Link).

---

## 2. DECISIONTRACE IDENTITY AUDIT

### 2.1 How DecisionTrace identity is generated

Source of truth: `backend_v2/layer19_capital/ev_engine.py` (`compute_ev`).

```python
trace_id = str(opp_id) if opp_id else f"ev_{int(time.time() * 1000)}"
decision_trace = DecisionTrace(
    trace_id=trace_id,
    opportunity_id=str(opp_id) if opp_id else None,
    ...
)
```

| Field | Created where | Deterministic | Persisted | Propagated | Recreated downstream |
|---|---|---|---|---|---|
| `trace_id` | EVEngine.compute_ev | YES when `opportunity_id` present; time-based when absent | YES (in `ExpectedValueResult.to_dict()` → `EVRepository.save`) | In `ExpectedValueResult.decision_trace` only | NO downstream field uses it in the live path |
| `opportunity_id` | EVEngine.compute_ev (from payload `opportunity_id` / `candidate_id` / `id`) | YES | YES (EVRepository record) | On `ExpectedValueResult` only | NO |
| `decision_version` | EVEngine (`"ev_f1"`) | YES (constant) | YES | On trace only | NO |
| `model_version` | EVEngine (`"ev_f1"`) | YES (constant) | YES | On trace only | NO |

`DecisionTrace` is a **frozen dataclass** — it is emitted once and never mutated.

### 2.2 Comparison with `trace_id_service`

Source of truth: `backend_v2/core/trace_id_service.py`.

```python
# next_id()
self._current_trace_id = now.strftime("%Y%m%d-%H%M%S-") + f"{self._sequence:06d}"
```

| Attribute | DecisionTrace.trace_id | trace_id_service.trace_id |
|---|---|---|
| Format | `opportunity_id` OR `ev_<epoch_ms>` | `YYYYMMDD-HHMMSS-XXXXXX` |
| Producer | `EVEngine` | `ScannerManager.next_id` |
| Determinism | Derived from opportunity_id when present | Sequence-based, time seeded |
| Persistence | EVRepository record | In-memory current; carried in events |
| Scope | Decision/EV read path | Whole live pipeline |

### 2.3 Identity classification

| Candidate | Classification |
|---|---|
| DecisionTrace.trace_id vs trace_id_service.trace_id | **INDEPENDENT IDENTITIES** |

**Do NOT infer equivalence from similar naming.** Source evidence shows:

- No code path copies `DecisionTrace.trace_id` into `trace_id_service`.
- No code path reads `trace_id_service` to build a `DecisionTrace`.
- The two format schemes are disjoint.

---

## 3. LIVE TRACE IDENTITY AUDIT

Trace `trace_id_service` through the actual runtime:

| Boundary | Input identity | Output identity | Preserved? | Recreated? |
|---|---|---|---|---|
| ScannerManager (L5) | `trace_id_service.next_id()` | `pipeline_trace_id` | n/a (origin) | Generates current |
| ProbabilityManager (L6) | payload trace_id | `trace_id_service.ensure_id()` → event trace_id | YES | NO (falls back to ensure_id only if absent) |
| SignalManager (L7) | probability trace_id | `SIGNAL_GENERATED_EVENT.trace_id` | YES | NO |
| SignalEngine (L7) | payload trace_id | `signal.trace_id` + `metadata.decision_trace` | YES | NO |
| RiskManager (L8) | signal trace_id | `RISK_APPROVED_EVENT.trace_id` (strict) | YES | NO — **rejects** if missing |
| RiskEngine (L8) | signal trace_id | `CapitalAllocationResult.trace_id` (via `capital_engine.allocate`) | YES | NO |
| ExecutionManager (L9) | risk-approved trace_id | `position_data["trace_id"]`, `POSITION_OPENED_EVENT.trace_id` | YES | NO |
| PredictionLifecycleManager (L10) | POSITION_OPENED trace_id | prediction `trace_id` | YES | NO |
| OutcomeRuntime (L10) | evaluated prediction trace_id | outcome `trace_id` | YES | NO |

**Authoritative owner of the live trace identity:** `trace_id_service`
(`ScannerManager` is the sole origin calling `next_id`).

---

## 4. DECISIONTRACE → LIVE TRACE JOIN AUDIT (CENTRAL)

This is the central Phase 2C question:

> Is there any existing mechanism that correlates `DecisionTrace.trace_id` with the live
> `trace_id_service` lineage?

Searched correlation keys across the live modules:

- `opportunity_id` — used by EVEngine / OpportunityAllocator and stored on prediction? **No.**
  `PredictionLifecycleManager._build_prediction_payload` does NOT copy `opportunity_id`.
- `trace_id` — DecisionTrace trace_id and live trace_id are **different values** by construction.
- `decision_state` — `DecisionEngine`/`OpportunitiesService` reads it from read path; the live
  signal→risk path carries `decision`/`decision_state` only in `SignalEngine.metadata.decision_trace`
  (a thin dict), not the full `DecisionTrace` object.
- `signal_id` — no canonical signal id field; signals are keyed by symbol/candidate in manager cache.
- `order_id` / `execution_id` / `position_id` / `trade_id` — see Execution Identity Audit.

### Result

| Mechanism | Classification |
|---|---|
| Existing canonical join DecisionTrace ↔ live trace | **NO_JOIN** |

**Explicit statement:** There is currently **NO canonical join** between
`DecisionTrace.trace_id` and the live `trace_id_service` lineage. The only weak, non-canonic
overlap is `SignalEngine.metadata.decision_trace` (a thin/display dict) and the shared
`symbol`/`candidate_id` strings — neither is an authoritative identity link.

---

## 5. EXECUTION IDENTITY AUDIT (summary — see EXECUTION_IDENTITY_AUDIT)

- `Execution` contract: `order_id`, `broker_order_id`, `exchange_order_id` — **NO `trace_id`**.
- `ExecutionResult`: `order_id` — **NO `trace_id`**.
- `ExecutionEngine`, `OrderBuilder`, `OrderManager`, `OrderStatusTracker`, `OrderRouter`,
  `OrderMonitor`: **NO `trace_id`** (confirmed by `rg`).
- `ExecutionManager` preserves the live trace_id in `position_data` and `POSITION_OPENED_EVENT`,
  but **not** on the `Execution` / `ExecutionResult` contracts.

**Conclusion:** `NO CANONICAL EXECUTION IDENTITY EXISTS` on the execution contract itself;
the live trace identity is carried only by ExecutionManager's position snapshot and events.

---

## 6. OUTCOME IDENTITY AUDIT (summary — see OUTCOME_ARCHITECTURE_AUDIT)

- Outcomes are keyed by **`prediction_id`** (created by `PredictionLifecycleManager` on
  `POSITION_OPENED_EVENT`).
- `OutcomeRuntime` persists outcomes by `prediction_id` and forwards the live `trace_id`,
  `candidate_id`, `symbol`, `scanner` as metadata.
- Outcomes reference **prediction_id → position → live trace_id**, but **not** `DecisionTrace`
  or `opportunity_id`.

---

## 7. END-TO-END LINEAGE TABLE

| Artifact | Canonical owner | Identity | Producer | Consumer | Persisted | Next linkage | Status |
|---|---|---|---|---|---|---|---|
| Opportunity | Scanner/read path | symbol/candidate_id | ScannerManager | EV/OpportunityAllocator/read | read-model only | → EVEngine | PARTIAL |
| DecisionTrace | Layer 19 EVEngine | trace_id (opportunity_id/ev_ts) | EVEngine | read/competition/dashboard | EVRepository | → ??? (no live join) | **BROKEN** |
| DecisionState | Layer 19 EVEngine | enum value | EVEngine._decide | read/competition | on trace | → display | PARTIAL |
| CapitalAllocationResult | Layer 19 CapitalEngine | live trace_id | CapitalEngine | RiskEngine | no dedicated repo | → Risk | DERIVED |
| Signal | Layer 7 | live trace_id | SignalManager | RiskManager | event payload | → Risk | PRESERVED |
| Execution | Layer 9 | order_id/broker_order_id | ExecutionEngine | ExecutionManager | position/event | → Position | **NO trace field** |
| Position | Layer 9 | position_key (symbol) + live trace_id | ExecutionManager | Outcome/Prediction | PositionManager | → Prediction | PRESERVED |
| Outcome | Layer 10 | **prediction_id** | OutcomeRuntime | Analytics/Learning(read) | OutcomeRepository | → Learning | PARTIAL |
| LearningDataset | Layer 10 builder | (prediction_id) | LearningDatasetBuilder | — | OutcomeRepository.DATASET | → (none) | **DEAD** |

---

## 8. FIRST-BROKEN-LINK ANALYSIS

Candidate boundaries:

| Candidate | Status |
|---|---|
| A. Opportunity → DecisionTrace | PARTIAL — DecisionTrace derived from opportunity_id on read path |
| B. DecisionTrace → Signal | **BROKEN** — DecisionTrace not joined to live signal trace |
| C. DecisionTrace → Allocation | PARTIAL — allocation carries live trace_id, not DecisionTrace trace_id |
| D. DecisionTrace → Execution | **BROKEN** — execution has no trace field at all |
| E. Execution → Outcome | PARTIAL — outcome linked via prediction_id→position→live trace |
| F. Outcome → LearningDataset | **BROKEN/DEAD** — LearningDatasetBuilder not invoked |

**FIRST BROKEN LINK (leading candidate, evidence-supported):**

> **B. DecisionTrace → live trace_id (Signal).**
>
> The `DecisionTrace` produced by `EVEngine` on the read/competition path carries a
> `trace_id` derived from `opportunity_id`/timestamp. The live execution path originates a
> separate `trace_id_service` identity. No boundary copies one into the other. The first
> point at which authoritative lineage is lost is therefore the **DecisionTrace → live
> trace_id** join: the decision artifact and the executed artifact are not connected by any
> canonical identity.

---

## 9. AUTONOMOUS LIFECYCLE PROOF

> Can the repository currently prove *AI saw → evaluated → decided → allocated → executed →
> observed outcome → learned* using the **SAME** authoritative identity/artifact lineage?

**Answer: `NOT PROVEN`**

- `AI decided` (DecisionTrace) is on the read/competition path with a different identity.
- `AI executed` is on the live path with `trace_id_service`.
- `AI observed outcome` is keyed by `prediction_id` (linked to live trace, not DecisionTrace).
- `AI learned` is not connected (LearningDatasetBuilder dead).

**Broken boundary:** `DecisionTrace ↔ live trace_id` (and subsequently Outcome/Learning).

---

## 10. DUPLICATE INTELLIGENCE CHECK

| Concern | Duplicate? |
|---|---|
| decision identity | No duplicate — two independent systems (DecisionTrace vs trace_id_service), NOT a duplicate implementation of the same concept; they are disjoint by design |
| execution identity | No canonical one exists; only order_id/broker_order_id fields |
| outcome identity | Single — prediction_id |
| EV | Single owner EVEngine (Layer 19); no duplicate |
| capital allocation | Single owner CapitalEngine/Allocator (Layer 19); Layer 8 consumes only |
| risk approval | Single owner RiskEngine/RiskManager (Layer 8) |
| learning record construction | `LearningDatasetBuilder` (Layer 10) dead; `DatasetBuilder` (Layer 21 research) separate offline builder — not a duplicate of runtime learning |

No production code deleted or modified.

---

## 11. CLASSIFICATION SUMMARY

| Linkage | Classification |
|---|---|
| Signal → Risk (trace_id) | CANONICAL_LINK (explicit, preserved, strict) |
| Risk → Allocation (trace_id) | CANONICAL_LINK (CapitalAllocationResult.trace_id = signal trace_id) |
| Risk → ExecutionManager (trace_id) | CANONICAL_LINK (event + position_data) |
| Position → Prediction (trace_id) | CANONICAL_LINK (POSITION_OPENED → prediction) |
| Prediction → Outcome | CANONICAL_LINK (prediction_id key) |
| DecisionTrace → live trace_id | **MISSING / NO_JOIN** |
| Execution contract → trace_id | **MISSING** (no field on Execution/ExecutionResult) |
| Outcome → DecisionTrace | **MISSING** |
| Outcome → LearningDataset | **MISSING / DEAD** |

---

## 12. VERDICT

The live decision/execution/outcome lineage is consistently keyed by the
**`trace_id_service`** identity and is preserved from Scanner → Risk → Allocation →
ExecutionManager → Position → Prediction → Outcome. What is missing is the **join of the
EV `DecisionTrace` to that live lineage**, and a **canonical execution identity**, and a
**live outcome→learning path**.

The chain as specified in the task objective is **not proven end-to-end**. Remediation is
required (see `PHASE2C_REMEDIATION_PLAN.md`). No fix is implemented in this phase.
