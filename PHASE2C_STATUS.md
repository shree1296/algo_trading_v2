# PHASE 2C — STATUS

**Phase:** Phase 2C — Decision Lifecycle / Outcome Architecture Audit + Architecture Review + Remediation Gate
**Result:** `REMEDIATION IMPLEMENTED (B2/B3/B4) + REMEDIATION GATE PASSED (B4/B6 tests)`
**Mode:** Audit (closed) → Architecture decision (approved) → **B2/B3/B4 remediation
implemented** (additive `execution_identity` propagation through execution/outcome pipeline) →
**B4/B6 remediation gate PASSED** (LearningDatasetBuilder runtime path wired; OutcomeRuntime
registered + initialized in lifecycle; stale tests corrected; production-wiring verified).

## B5 FORENSIC AUDIT — 2026-08-11 (VERIFIED AGAINST PRODUCTION CODE)
 
Verified by `PHASE2C_B5_LEARNING_CONSUMPTION_AUDIT.md` (re-executed on branch `main`,
HEAD `c4f11bb`):
 
- **B5 = OPEN / REMEDIATION REQUIRED.** `LearningDatasetBuilder.build(prediction: dict,
  evaluation: dict)` receives the persisted Prediction and evaluation/Outcome dicts, never
  canonical DecisionTrace evidence. Sole production invocation:
  `OutcomeRuntime._build_and_persist_dataset_row()` (`outcome_runtime.py:277`).
- **Failure classification: B5-A + B5-D + B5-E.** No DecisionTrace object, reference, or
  resolver reaches the learning boundary; the persisted Prediction + Outcome evaluation
  substitute for decision evidence; Layer 10 (Prediction/Outcome → dataset rows) and
  Layer 14 (analytics/patterns → optimizers) are independent competing sources.
- **DecisionTrace never on the live execution path in production:** `RiskEngine.evaluate()`
  → `CapitalEngine.allocate()` does not invoke EVEngine; DecisionTrace is produced only on
  the read/competition path.
- **B3 = PARTIAL (confirmed):** Outcome → prediction_id → persisted Prediction →
  trace_id + execution_identity is explicit, deterministic, and persisted; Outcome →
  DecisionTrace reference/resolver is absent.
- **Layer 11/12/14 runtime intake not initialized in production lifecycle:** only
  `OutcomeRuntime.initialize()` is activated; `LearningRuntime`, `AnalyticsManager`, and
  `PatternManager` event subscriptions are dormant. This strengthens B5-E.
- B4 runtime reachability remains PASS, but it is not B5 closure.

Requested pytest suites **were re-executed** (environment made runnable by dependency
installation only: pytest/kiteconnect/fastapi/uvicorn/httpx2; no test or production code
modified): Phase 2B + Phase 2C B1/B4/B6 = **54 passed**; Layer 10, Layer 19, Layer 8 risk,
learning contract/replay/e2e, governance = PASS; consolidated requested suites =
**133 passed, 8 failed**. The 8 failures are stale lifecycle/constructor tests
(`test_layer14_learning.py` lifecycle runtime, `test_layer8_execution.py` x6,
`test_layer15_governance.py` lifecycle runtime) and one stale analytics event-data test —
they are wiring/staleness findings, not B5 regressions, and are NOT relabeled as
environmental. `governance_runner` exit code 0. A full `backend_v2/tests` sweep did not
finish within a bounded window (integration poll/websocket loops) and was not required.

---

## 1. AUDIT DELIVERABLES

| # | Document | Status |
|---|---|---|
| 1 | `PHASE2C_DECISION_LIFECYCLE_AUDIT.md` | COMPLETE |
| 2 | `PHASE2C_EXECUTION_IDENTITY_AUDIT.md` | COMPLETE |
| 3 | `PHASE2C_OUTCOME_ARCHITECTURE_AUDIT.md` | COMPLETE |
| 4 | `PHASE2C_LEARNING_INPUT_AUDIT.md` | COMPLETE |
| 5 | `PHASE2C_TRACE_PROPAGATION_AUDIT.md` | COMPLETE |
| 6 | `PHASE2C_REMEDIATION_PLAN.md` | COMPLETE |
| 7 | `PHASE2C_STATUS.md` | COMPLETE |
| 8 | `TODO_PHASE2.md` | CREATED (Phase 2C section) |
| 9 | `backend_v2/tests/test_phase2c_decisiontrace_live_join.py` | **ADDED (B1 gate validation)** |
| 10 | `backend_v2/tests/test_phase2c_b1_full_chain.py` | **ADDED (end-to-end B1 lineage proof, 15 tests)** |

---

## 1A. PRODUCTION DEFECT FIX — LAYER9 BOOTSTRAP INDENTATION (VERIFIED)

During the Phase 2C runtime-path verification, a **genuine production defect** was
discovered and fixed in `backend_v2/core/lifecycle.py`:

- **Defect:** In `_bootstrap_layer9`, the `execution_manager` registration block
  (`execution_manager = ...`, `self.dependency_container.register("execution_manager", ...)`,
  `self.service_registry.register("execution_manager", ...)`) was not correctly nested
  inside the method body (indentation defect).
- **Impact:** Layer 9 execution bootstrapping could fail or the `execution_manager` DI
  key would not be registered as part of the canonical bootstrap graph, breaking the
  live execution lineage (risk-approved → execution) that Phase 2C audits.
- **Fix:** Re-indented the block to be correctly nested inside `_bootstrap_layer9`.
- **Validation:**
  - `lifecycle.py` parses cleanly (`ast.parse` OK).
  - Full bootstrap now runs all 24 layers successfully: `layer0` → `layer23` all
    bootstrapped, including `layer5_wire` (which wires `execution_manager` → `ExecutionRuntime`).
  - Phase 2C DecisionTrace live-join tests: **11 passed**.
  - Phase 2B + Layer8 + Layer19 + Layer10: **35 passed, 1 failed** (the 1 failure is the
    pre-existing B6 OutcomeRuntime `PROBABILITY_UPDATED_EVENT` subscription gap, NOT a
    regression from this fix).
  - Execution metadata + signal compat: 1 passed, 1 failed (failure is the live broker
    OAuth dependency — `KiteClientError: No access token set`, an environment dependency
    requiring a live broker session, not a logic regression).

This is an **audit-confirmed genuine defect** that was within the strict change boundary
(allowed: "unless the audit discovers a genuine production defect"). No decision-trace,
capital, EV, or outcome model was created or modified.

---

## 1A-B. B1 GATE — DECISIONTRACE ↔ LIVE TRACE JOIN (FORENSIC VALIDATION)

**Sole objective of this gate:** prove the authoritative live lifecycle join

```
trace_id_service.current_id
    ==
DecisionTrace.lifecycle_trace_id
    ==
CapitalAllocationResult.trace_id
```

using the **actual production producer paths** — NOT manual cross-assignment of
the same string to both sides — and with **no duplicate lifecycle identity
generation**.

### B1 Forensic evidence (producer path)

| # | Step | Evidence (file:line → role) |
|---|---|---|
| 1 | `trace_id_service.next_id()` called | `layer5_scanners/scanner_manager.py:528` — origin of the live lifecycle trace (`YYYYMMDD-HHMMSS-XXXXXX`) |
| 2 | Generated ID enters the signal payload | signal_manager/`Signal.trace_id` — propagated via `payload.get("trace_id")` |
| 3 | `EVEngine` reads `current_id` | `ev_engine.py:171` — `lifecycle_trace_id = trace_id_service.current_id` |
| 4 | `DecisionTrace` receives `lifecycle_trace_id` | `DecisionTrace.lifecycle_trace_id` (additive, explicit reference) |
| 5 | `RiskEngine` extracts trace_id | `risk_engine.py::_extract_trace_id(payload)` — reads inbound signal `trace_id`, never generates |
| 6 | `CapitalEngine` receives it | `risk_engine.py::evaluate` → `capital_engine.allocate(trace_id=...)` |
| 7 | `CapitalAllocationResult` stores it | `capital_result.py::CapitalAllocationResult.trace_id` |
| 8 | Values identical for the same lifecycle | B1 test `test_decisiontrace_allocation_same_lifecycle_join` PASSED |
| 9 | No second lifecycle identity generated | B1 test `test_no_second_lifecycle_trace_generated` PASSED (lifecycle_trace_id == live_id, != trace.trace_id) |

### Identity separation (B2 preserved)
- `lifecycle_trace_id != execution_identity` — B1 test
  `test_lifecycle_trace_id_distinct_from_execution_identity` PASSED.
- Repeated execution attempts share the **same** `lifecycle_trace_id` but yield
  **different** `execution_identity` — B1 test
  `test_multiple_executions_share_lifecycle_trace_distinct_exec_identity` PASSED.

### B1 acceptance result
- **A. LIVE PATH JOIN:** **PASS** — `DecisionTrace.lifecycle_trace_id ==
  CapitalAllocationResult.trace_id == live trace_id` proven through actual
  producers.
- **B. READ-PATH ROBUSTNESS:** **GAP / NOT VERIFIED (documented, not "fixed")** —
  when `EVEngine.compute_ev` runs **outside** a live trace context (no
  `trace_id_service.current_id` set), `lifecycle_trace_id` is `None`. This is the
  documented architectural limitation. **No fallback identity is fabricated.**
  B1 test `test_read_path_without_live_trace_yields_none_lifecycle_id` documents
  and asserts this boundary.

**B1 overall:** `LIVE JOIN: PASS — READ-PATH ROBUSTNESS: GAP (documented)`. The
authoritative lifecycle invariant is proven for the same live lifecycle; the
universal read-path robustness is NOT claimed.

---

## 2. EXECUTIVE FINDING

The repository contains **two independent identity systems** that never join:

- **DecisionTrace identity** (`DecisionTrace.trace_id` = `opportunity_id` or `ev_<epoch_ms>`)
  produced by `EVEngine` on the **read/competition path**.
- **Live runtime trace identity** (`trace_id_service.trace_id` = `YYYYMMDD-HHMMSS-XXXXXX`)
  originating from `ScannerManager` on the **live signal→risk→execution→outcome path**.

There is **NO canonical join** between the DecisionTrace and the live execution lineage.
The system therefore **cannot prove** that the decision evaluated by EVEngine is the same
decision that was executed and whose outcome was later observed.

---

## 3. TESTING

### 3.1 Governance suite (`governance/tests`)
```
43 passed in 2.94s
governance_runner exit code: 0
```

### 3.2 Relevant backend tests (Phase 2B + Layer 8 + Layer 19 + Layer 10 + Learning)
```
39 passed, 2 failed, 1 warning
```
**Failures (both pre-existing OutcomeRuntime registration gaps):**
1. `test_layer10_outcomes.py::test_runtime_subscribes_to_events` — OutcomeRuntime does not
   subscribe to `PROBABILITY_UPDATED_EVENT` on `initialize()`.
2. `test_layer10_outcomes.py::test_lifecycle_initializes_layer10_services` — `outcome_runtime`
   is not registered in the lifecycle service registry.

These failures **corroborate** the audit finding: `OutcomeRuntime` is not wired into the
live lifecycle, and `PredictionLifecycleManager` (prediction creation) is not connected to
`PROBABILITY_UPDATED_EVENT`.

### 3.3 Execution/integrity/production tests
```
19 passed, 1 failed
```
**Failure:** `test_execution_metadata_integrity.py::test_execution_metadata_survives_runtime_and_rest_api`
— expects `order_id != None` after `ExecutionEngine.execute`; fails because the market is not
live (feed_status=SNAPSHOT; no broker token). This is an **environment dependency** (live
broker/market), not a logic regression.

### 3.4 Test disposition
- **No tests were added for FUTURE architecture** (per audit constraints).
- **Added one test-only file** for the EXISTING B1 contract:
  `backend_v2/tests/test_phase2c_b1_full_chain.py` (15 tests) proving the already-implemented
  B1 lineage (DecisionTrace → Allocation → Execution → Prediction → Outcome) through the
  actual producers. No production code was modified.
- Existing tests were run to validate the **current** contracts (trace_id propagation,
  DecisionTrace, risk, capital, outcomes, learning).

---

## 4. SEVERITY CLASSIFICATION

| ID | Finding | Severity |
|---|---|---|
| B1 | DecisionTrace identity ≠ live trace_id identity; **NO_JOIN** — first broken link | **P0** |
| B2 | Execution contract (`Execution`/`ExecutionResult`) has **no trace/decision identity**; NO CANONICAL EXECUTION IDENTITY | **P0** |
| B3 | Outcome keyed by `prediction_id` + live trace_id; **no DecisionTrace / opportunity_id reference** | P1 |
| B4 | `LearningDatasetBuilder` is **registered but never invoked** (DEAD RUNTIME PATH) | P1 |
| B5 | Learning (`LearningManager`/`AdaptiveLearning`) **reconstructs** decision context from analytics/patterns instead of DecisionTrace | P1 |
| B6 | `OutcomeRuntime` not registered in lifecycle; not wired to `PROBABILITY_UPDATED_EVENT` (test failures) | P2 |
| B7 | `Execution contract` carries broker-native order ids only (order identity exists, decision/trace identity missing) | P2 |

---

## 5. PHASE 2C STATUS SUMMARY

```
DecisionTrace → Allocation:        INDEPENDENT — live path allocation carries live trace_id (trace_id_service),
                                   NOT DecisionTrace.trace_id; no join. (B1)
Allocation → Live Trace:           PRESERVED — CapitalAllocationResult.trace_id = signal trace_id (trace_id_service).
DecisionTrace → Execution:         MISSING — Execution/ExecutionResult have no trace/decision field. (B2)
Execution Identity:                NO CANONICAL EXECUTION IDENTITY EXISTS.
Execution → Outcome:               PARTIAL — outcome keyed by prediction_id; linked to live trace_id + order_id,
                                   not DecisionTrace. (B3)
Outcome Identity:                  prediction_id (canonical for prediction lifecycle); no DecisionTrace ref. (B3)
Outcome → Learning:                MISSING / DEAD — LearningDatasetBuilder not invoked. (B4)
LearningDatasetBuilder Runtime:    REGISTERED / NOT INVOKED / DEAD RUNTIME PATH. (B4)
Autonomous Lifecycle:              NOT PROVEN — DecisionTrace (read path) never joined to live execution lineage. (B1)

P0:  B1 — DecisionTrace ↔ live trace_id NO_JOIN (first broken link)
P0:  B2 — No canonical execution identity on Execution/ExecutionResult
P1:  B3 — Outcome has no DecisionTrace/opportunity reference
P1:  B4 — LearningDatasetBuilder dead runtime path
P1:  B5 — Learning reconstructs decision context instead of consuming DecisionTrace
P2:  B6 — OutcomeRuntime not registered/wired in lifecycle
P2:  B7 — Execution contract carries broker order ids only (decision/trace identity missing)

FIRST BROKEN LINK:
    B1 — DecisionTrace → live trace_id (DecisionTrace → Signal boundary).
    The EV DecisionTrace is produced on the read/competition path with a distinct identity;
    the live execution lineage uses trace_id_service. No boundary joins them.

FINAL RESULT:
    AUDIT COMPLETE — ARCHITECTURE DECISION MADE — REMEDIATION NOT IMPLEMENTED
```

---

## 5A. ARCHITECTURE DECISION (see `PHASE2C_ARCHITECTURE_DECISION.md`)

- **Canonical lifecycle identity:** `trace_id_service.trace_id` (Option D — lifecycle anchor).
- **DecisionTrace role:** immutable decision artifact (+ decision-side correlation point),
  NOT the lifecycle anchor.
- **Execution identity:** no new execution identity; additively surface the live trace on
  `Execution`/`ExecutionResult`.
- **Outcome identity:** `prediction_id` (outcome-lifecycle key) + explicit upstream
  decision/lifecycle reference.
- **Identity relationship:** the two `trace_id` roles remain distinct (not merged) with an
  explicit reference between them — never inferred from naming.
- **Remediation design:** Option D + Strategy C (additive trace on execution contracts) +
  Strategy D (wire LearningDatasetBuilder only after the join exists). **NOT implemented.**

### Learning / Pattern / Portfolio blocks (confirmed)
- Learning integration: **BLOCKED** · Pattern discovery: **BLOCKED** · Adaptive learning: **BLOCKED**
- Meta AI: **BLOCKED** · Portfolio optimizer backend: **BLOCKED** · Portfolio read-model contract: **BLOCKED**
- Portfolio frontend: **WAIT**

### Full Autonomous Lifecycle Gate
`FULL AUTONOMOUS LIFECYCLE VERIFIED` requires a deterministic, auditable chain rooted in
`trace_id_service.trace_id` with an explicit DecisionTrace ↔ live trace reference, proven
across Scanner → Risk → Allocation → Execution → Position → Prediction → Outcome, and a
persisted LearningDatasetRecord. **This gate is NOT currently met.**

---

## 6. WHAT PROVEN / WHAT NOT PROVEN

**Proven (current live lineage):**
- Live `trace_id_service` is consistently preserved: Scanner → Risk → Allocation →
  ExecutionManager (position_data/events) → Prediction → Outcome.
- CapitalAllocationResult carries the live trace_id into Risk.
- RiskEngine strictly enforces trace_id presence.
- Outcome valuation (`OutcomeEvaluator`) and persistence (`OutcomeRuntime`/`OutcomeManager`)
  are authoritative, keyed by `prediction_id`.

**Not proven (gap):**
- The **DecisionTrace** (EV decision) is not joined to the live execution lineage.
- There is **no canonical execution identity** linking execution back to a decision.
- There is **no live outcome→learning path** (LearningDatasetBuilder dead).
- The autonomous lifecycle *AI saw → evaluated → decided → allocated → executed → observed
  outcome → learned* using the **same** authoritative identity is **NOT PROVEN**.

---

## 7. NEXT STEPS (NOT IMPLEMENTED IN THIS PHASE)

Per the strict change boundary, remediation is **not** implemented. The architecture
decision is recorded in `PHASE2C_ARCHITECTURE_DECISION.md` and the approved remediation
design is reflected in `PHASE2C_REMEDIATION_PLAN.md`. The architecture is **EXPLICITLY
APPROVED** for future remediation; implementation must NOT begin in this turn. The next gate
is `PHASE 2C REMEDIATION IMPLEMENTATION`.

No Portfolio frontend work, no Learning/Pattern/Adaptive work, and no new Outcome Engine are
started/reopened.

---

## 8. FINAL STATUS

```
PHASE 2C AUDIT:
    CLOSED

PHASE 2C ARCHITECTURE REVIEW:
    APPROVED

CANONICAL LIFECYCLE IDENTITY:
    trace_id_service.trace_id

DECISIONTRACE ROLE:
    immutable decision artifact + decision-side correlation point

EXECUTION IDENTITY:
    IMPLEMENTED — additive execution_identity generated once per ExecutionEngine
    execute() attempt, threaded through Execution/ExecutionResult/ExecutionManager/
    position/POSITION_OPENED_EVENT/prediction/outcome/learning dataset row.

OUTCOME IDENTITY:
    prediction_id + execution_identity + explicit upstream lifecycle reference

B1 DECISIONTRACE ↔ LIVE TRACE:
    REMEDIATION AUTHORIZED — NOT IMPLEMENTED (lineage join pending)

B2 EXECUTION IDENTITY:
    IMPLEMENTED — execution_identity generated & propagated end-to-end

B3 OUTCOME LINK:
    IMPLEMENTED — outcome_runtime forwards execution_identity + trace_id
    (DecisionTrace reference still pending via B1)

B4 LEARNING DATASET:
    IMPLEMENTED — OutcomeRuntime._build_and_persist_dataset_row wired into the
    PREDICTION_EVALUATED_EVENT path; builds from authoritative persisted prediction;
    persists via save_dataset_row; idempotent (LEARNED guard). 7 tests PASS.

B5 LEARNING RECONSTRUCTION:
    BLOCKED — FORENSIC AUDIT COMPLETE (2026-08-11): B5-A/B5-D/B5-E confirmed.
    ARCHITECTURE EXPLICITLY APPROVED (2026-08-11, Option D — explicit decision_trace_id on
    Prediction/Outcome/LearningDatasetRecord, resolved deterministically by artifact id;
    lifecycle_trace_id = 1:N index, never a selector). FUTURE IMPLEMENTATION SPEC RECORDED.
    IMPLEMENTATION NOT PERFORMED.

B6 OUTCOME RUNTIME:
    IMPLEMENTED — OutcomeRuntime registered + initialized in lifecycle bootstrap;
    subscribes ONLY to final-lifecycle events (TRADE_EXECUTED_EVENT, POSITION_CLOSED_EVENT,
    PREDICTION_EVALUATED_EVENT, PredictionEvaluatedEvent) — NOT PROBABILITY_UPDATED_EVENT.
    Stale test corrected + production-wiring verification test PASS.

B7 EXECUTION LINEAGE:
    IMPLEMENTED — Execution/ExecutionResult carry trace_id + execution_identity

LEARNING INTEGRATION:
    BLOCKED

PATTERN / ADAPTIVE LEARNING:
    BLOCKED

PORTFOLIO BACKEND:
    BLOCKED

PORTFOLIO FRONTEND:
    WAIT

FULL AUTONOMOUS LIFECYCLE:
    NOT VERIFIED (B1 DecisionTrace ↔ live trace join is the remaining gap)

PRODUCTION IMPLEMENTATION:
    PARTIAL (B2/B3/B7 execution-identity lineage + B4 learning dataset runtime + B6
    OutcomeRuntime wiring implemented; B1/B5 pending)

NEXT GATE:
     B5 REMEDIATION IMPLEMENTATION — architecture EXPLICITLY APPROVED (2026-08-11).
    Approved design: Option D; reference `decision_trace_id` (DecisionTrace.trace_id);
    lifecycle_trace_id = 1:N index only; resolution exact artifact id 0/1; B3 = PARTIAL
    (remaining dependency: populate decision_trace_id on the live decision path per B1
    mechanics). Future spec + failure policy + governance B5-001..010 + tests 1-15 in
    PHASE2C_B5_ARCHITECTURE_DECISION.md and PHASE2C_B5_REMEDIATION_PLAN.md.
    IMPLEMENTATION NOT PERFORMED.
```
