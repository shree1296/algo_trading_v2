# PHASE 2C — TRACE PROPAGATION AUDIT

**Scope:** Trace the live `trace_id` and the `DecisionTrace.trace_id` through the pipeline
and determine exactly where identity is PRESERVED / TRANSFORMED / DROPPED / RECREATED /
MISSING.
**Constraint:** Audit-only. NO code modification.

---

## 1. LIVE TRACE_ID (`trace_id_service`) PROPAGATION

| Stage | Identity state | Classification |
|---|---|---|
| ScannerManager (L5) | `trace_id_service.next_id()` → `YYYYMMDD-HHMMSS-XXXXXX` | ORIGIN |
| ProbabilityManager (L6) | payload trace_id; `ensure_id()` fallback | PRESERVED (or ensured) |
| SignalManager (L7) | `SIGNAL_GENERATED_EVENT.trace_id` | PRESERVED |
| SignalEngine (L7) | `signal.trace_id` + `metadata.decision_trace` | PRESERVED |
| RiskManager (L8) | requires trace_id (rejects if missing) | PRESERVED (strict) |
| RiskEngine (L8) | `_extract_trace_id(payload)` → `capital_engine.allocate(trace_id=...)` | PRESERVED |
| CapitalAllocationResult (L19) | `result.trace_id = signal trace_id` | **PRESERVED** |
| ExecutionManager (L9) | `position_data["trace_id"]`, `POSITION_OPENED_EVENT.trace_id` | PRESERVED (in position/events) |
| PredictionLifecycleManager (L10) | prediction `trace_id` | PRESERVED |
| OutcomeRuntime (L10) | outcome `trace_id` | PRESERVED |

**Live trace_id is consistently PRESERVED** from Scanner → Risk → Allocation →
ExecutionManager → Position → Prediction → Outcome.

---

## 2. DECISIONTRACE (`DecisionTrace.trace_id`) PROPAGATION

| Stage | Identity state | Classification |
|---|---|---|
| EVEngine.compute_ev | `trace_id = opportunity_id or ev_<ts>`; builds DecisionTrace | ORIGIN |
| ExpectedValueResult | carries `decision_trace` | PRESERVED (in result) |
| EVRepository.save | persists `trace_id` in record | PRESERVED (persisted) |
| OpportunityAllocator / CapitalCompetition | read path; may consume EV result | PRESERVED (read) |
| Signal / live path | — | **NOT PROPAGATED** |
| Risk / Allocation (live) | receives live `trace_id_service`, not DecisionTrace.trace_id | **NOT PROPAGATED** |
| Execution | Execution contract has no trace field | **DROPPED / MISSING** |
| Outcome | forwards live trace_id | **NOT PROPAGATED** (DecisionTrace trace_id absent) |
| Learning | — | **NOT PROPAGATED** |

**DecisionTrace.trace_id is PRESERVED only on the read/EV/competition path and is NEVER
propagated into the live execution lineage.**

---

## 3. WHERE IDENTITY IS LOST

| Boundary | What happens |
|---|---|
| DecisionTrace → live trace_id | **DROPPED / RECREATED** — two independent identities; no join |
| DecisionTrace → Execution | **MISSING** — Execution contract has no trace/decision field |
| DecisionTrace → Outcome | **MISSING** — outcome carries live trace_id + prediction_id only |
| Execution contract → trace | **MISSING** — `Execution`/`ExecutionResult` have no trace_id field |

---

## 4. RECREATED TRACE_ID ANALYSIS

Per the task rule: *"A recreated trace_id must be treated as a potential architecture
violation unless there is an explicitly documented boundary."*

- `EVEngine.compute_ev` creates a **new** trace_id (`ev_<ts>` when no opportunity_id) — this
  is a **separate** identity system, not a re-creation of the same lineage.
- `ScannerManager.next_id` creates the live trace at the pipeline origin — documented boundary.
- `ProbabilityManager.ensure_id()` recreates a trace_id **only when absent** — documented
  fallback, not a re-creation of an existing live trace.

**No undocumented re-creation of a single shared lineage was found.** The gap is that the
two lineages are independent, not that one is incorrectly re-created.

---

## 5. VERDICT

The **live pipeline** preserves `trace_id_service` end-to-end (Scanner → Outcome). The
**DecisionTrace** identity is preserved only on the read/EV/competition path. The two are
**independent identities** with **no join** — the DecisionTrace identity is effectively
**DROPPED** at the DecisionTrace → live signal boundary.

This is the first broken link in the autonomous lifecycle (see
`PHASE2C_DECISION_LIFECYCLE_AUDIT.md` Section 8).
