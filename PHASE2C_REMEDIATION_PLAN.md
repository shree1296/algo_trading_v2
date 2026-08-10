# PHASE 2C — REMEDIATION PLAN

**Status:** `EXPLICIT ARCHITECTURE APPROVED — REMEDIATION AUTHORIZED FOR FUTURE IMPLEMENTATION (NOT STARTED)`
**Important:** This plan **identifies** the broken boundaries and the **approved remediation
design** (Option D). It does **NOT** implement any fix in this phase. The architecture is
approved for future remediation; implementation must NOT begin in this turn. The next gate is
`PHASE 2C REMEDIATION IMPLEMENTATION`.

> **Architecture Decision:** `PHASE2C_ARCHITECTURE_DECISION.md` — Canonical lifecycle identity
> = `trace_id_service.trace_id`; DecisionTrace = immutable decision artifact (not lifecycle
> anchor); no new execution identity (surface live trace on Execution/ExecutionResult); outcome
> keyed by `prediction_id` + explicit decision/lifecycle reference; Learning BLOCKED until
> Decision→Execution→Outcome lineage is provable.

---

## 1. BROKEN BOUNDARIES (from audit)

| # | Boundary | Severity | Classification |
|---|---|---|---|
| B1 | **DecisionTrace → live trace_id** | P0 | NO_JOIN — two independent identities; first broken link |
| B2 | **Execution contract → trace/decision identity** | P0 | MISSING — no trace_id on Execution/ExecutionResult |
| B3 | **Outcome → DecisionTrace** | P1 | MISSING — outcome keyed by prediction_id, carries live trace_id only |
| B4 | **Outcome → Learning (LearningDatasetBuilder)** | P1 | DEAD — builder registered, never invoked |
| B5 | **Learning consumes DecisionTrace** | P1 | MISSING / DUPLICATE_RECONSTRUCTION — LearningManager reconstructs from analytics/patterns |

---

## 2. AFFECTED OWNERS

| Boundary | Affected owner |
|---|---|
| B1 DecisionTrace ↔ live trace | Layer 19 (EVEngine/DecisionTrace), Layer 5-7 (live trace origin), Layer 19 (allocation) |
| B2 Execution trace | Layer 9 (Execution/ExecutionResult contracts, ExecutionManager) |
| B3 Outcome → DecisionTrace | Layer 10 (OutcomeRuntime/OutcomeManager), Layer 19 (DecisionTrace) |
| B4 LearningDatasetBuilder | Layer 10 (builder), Layer 14 (Learning) |
| B5 Learning inputs | Layer 14 (LearningManager/AdaptiveLearning), Layer 11 (analytics) |

---

## 3. EXISTING AUTHORITATIVE IDENTITIES

| Identity | Owner | Persisted | Used on live path |
|---|---|---|---|
| `trace_id_service.trace_id` (`YYYYMMDD-HHMMSS-XXXXXX`) | ScannerManager origin | in-memory/current + carried in events/position | **YES** — the live lineage |
| `DecisionTrace.trace_id` (opportunity_id / ev_ts) | EVEngine | EVRepository | **NO** — read path only |
| `prediction_id` | PredictionLifecycleManager | PredictionRepository | **YES** — outcome key |
| `order_id` / `broker_order_id` | Layer 9 broker | PositionManager/OrderStatusTracker | **YES** — order owner |

---

## 4. CANDIDATE SAFE CORRELATION STRATEGIES

Because the two identities are independent, the remediation must establish a **canonical
join** without breaking either lineage. Candidate strategies (NOT yet chosen):

### Strategy A — Propagate live trace_id onto DecisionTrace (join at EV)
- On the live path, when EVEngine participates, carry the live `trace_id` into the
  `DecisionTrace` (additive field, e.g. treat the live trace_id as the canonical identity).
- **Pros:** single lineage; outcome already carries live trace_id — minimal downstream change.
- **Cons:** requires EV to run on the live path (currently it does not); touches EVEngine.

### Strategy B — Correlate DecisionTrace to live trace via opportunity/candidate
- Store `opportunity_id`/`candidate_id` on the live prediction and join DecisionTrace to
  prediction by that key.
- **Pros:** no change to identity systems; uses existing shared keys.
- **Cons:** `opportunity_id` is not currently carried into PredictionLifecycleManager;
  correlation is derived, not canonical.

### Strategy C — Add trace_id to Execution/ExecutionResult contracts (additive)
- Add a `trace_id` field to the `Execution` / `ExecutionResult` contracts so the live
  identity is carried on the execution artifact itself.
- **Pros:** closes B2 directly; additive/backward-compatible.
- **Cons:** touches Layer 9 contracts; must be coordinated with the join (B1).

### Strategy D — Wire LearningDatasetBuilder to the outcome event (additive)
- Invoke the existing builder on `OUTCOME_RESOLVED_EVENT` / `PREDICTION_EVALUATED_EVENT`
  to persist a learning row keyed by `prediction_id` (and live trace_id).
- **Pros:** uses an existing dead builder; low risk.
- **Cons:** the row would still lack the DecisionTrace link until B1/B3 are resolved.

---

## 5. COMPARISON

| Strategy | Closes | Risk | Effort | Precondition |
|---|---|---|---|---|
| A (join at EV) | B1, B3 | Medium (EV involvement) | Medium | Decide EV on live path |
| B (correlate via candidate) | B1 (derived) | Low | Low | Carry opportunity/candidate into prediction |
| C (trace on Execution) | B2 | Low | Low | None |
| D (wire builder) | B4 | Low | Low | Requires B1/B3 for full value |

**Approved remediation design (from `PHASE2C_ARCHITECTURE_DECISION.md`):** **Option D** —
make `trace_id_service.trace_id` the **lifecycle anchor**, retain `DecisionTrace.trace_id`
strictly as the **immutable decision-artifact identity**, and add an **explicit reference**
between them. Combined with: **Strategy C** (additive `trace_id` on `Execution`/`ExecutionResult`
— no new execution identity) and **Strategy D** (wire `LearningDatasetBuilder` only after the
DecisionTrace ↔ live trace join exists). **Not implemented in this phase.**

---

## 6. ARCHITECTURAL RISKS

- **Identity collision:** joining two independent formats must not reinterpret one as the
  other (the task explicitly forbids inferring equivalence from naming).
- **Backward compatibility:** any additive field must be optional/defaulted so existing
  consumers/tests are unaffected.
- **EV on live path:** making EVEngine produce the live DecisionTrace is a behavioral change
  to the read/competition path and must be reviewed.
- **Duplicate lineage:** if both DecisionTrace.trace_id and live trace_id are kept, a mapping
  must be explicit and documented, not inferred.

---

## 7. DECISIONS (RESOLVED in `PHASE2C_ARCHITECTURE_DECISION.md`)

1. **Canonical lifecycle identity:** `trace_id_service.trace_id` (only end-to-end propagated identity).
2. **EVEngine on live path:** NOT required as a precondition — DecisionTrace remains an immutable
   decision artifact; the join is an explicit reference, not forcing EV onto the live path.
3. **DecisionTrace ↔ live trace join:** explicit reference (Option D) between DecisionTrace and
   the live lifecycle trace; never inferred from naming.
4. **Execution identity:** no new identity; additive `trace_id` on `Execution`/`ExecutionResult`
   surfacing the already-carried live trace.
5. **LearningDatasetBuilder wiring:** deferred until the DecisionTrace ↔ live trace join exists.
6. **Contract version bumps (future):** additive fields on `Execution`, `ExecutionResult`,
   `DecisionTrace` — all optional/defaulted, backward-compatible, version-bumped.

---

## 8. PRODUCTION FILES THAT WOULD EVENTUALLY REQUIRE MODIFICATION (for reference only)

- `backend_v2/layer19_capital/decision_trace.py` (additive identity link)
- `backend_v2/layer19_capital/ev_engine.py` (if EV must carry live trace_id)
- `backend_v2/core/contracts/execution.py`, `layer9_execution/execution_result.py` (additive trace_id)
- `backend_v2/layer9_execution/execution_engine.py`, `execution_manager.py` (propagate trace)
- `backend_v2/layer10_outcomes/prediction_lifecycle_manager.py` (carry opportunity/candidate)
- `backend_v2/layer10_outcomes/learning_dataset_builder.py` (invocation, if wired)
- `backend_v2/layer10_outcomes/outcome_runtime.py` (forward decision/trace link)
- `backend_v2/api/*mapper*.py` (expose new lineage fields, additive)

---

## 9. FILES THAT MUST REMAIN UNTOUCHED (Phase 2C)

- `backend_v2/layer19_capital/ev_engine.py`
- `backend_v2/layer19_capital/decision_trace.py`
- `backend_v2/layer19_capital/capital_engine.py`
- `backend_v2/layer19_capital/capital_allocator.py`
- `backend_v2/layer19_capital/position_sizer.py`
- `backend_v2/layer19_capital/capital_competition.py`
- `backend_v2/layer8_risk/**`
- `backend_v2/layer7_signals/**`
- execution modules (Layer 9)
- `OutcomeRuntime`, `LearningDatasetBuilder`
- `trace_id_service`
- `frontend/**`
- API contracts

Do NOT create: ExecutionIdentity, OutcomeEngine, DecisionTrace v2, new trace service,
new correlation service, new learning engine, new outcome model, new EV logic, new capital logic.

---

## 10. SUMMARY

The audit proves the live `trace_id_service` lineage is consistently preserved from
Scanner → Risk → Allocation → ExecutionManager → Position → Prediction → Outcome, but the
`DecisionTrace` (EV decision) is **not joined** to it, and there is **no canonical
execution identity** on the Execution contract, and **no live outcome→learning path**.

Remediation is required but **not implemented** in this phase. Wait for explicit architecture
review before Phase 2C remediation.
