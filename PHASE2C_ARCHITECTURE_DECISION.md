# PHASE 2C — ARCHITECTURE DECISION

**Phase:** Phase 2C Architecture Review (post-audit)
**Mode:** Decision/documentation ONLY. No production code, schema, contract, or wiring changes.
**Status:** `EXPLICIT ARCHITECTURE APPROVED — REMEDIATION AUTHORIZED FOR FUTURE IMPLEMENTATION (NOT STARTED)`

This document distinguishes four stages explicitly and does NOT collapse them:

```
AUDIT FINDING
     ↓
ARCHITECTURE DECISION
     ↓
APPROVED REMEDIATION DESIGN
     ↓
FUTURE IMPLEMENTATION
```

---

## STAGE 1 — AUDIT FINDING (verified, not reinterpreted)

The repository has **two independent identity systems**:

| | DecisionTrace.trace_id | trace_id_service.trace_id |
|---|---|---|
| Producer | EVEngine | ScannerManager (`next_id`) |
| Format | `opportunity_id` or `ev_<epoch_ms>` | `YYYYMMDD-HHMMSS-XXXXXX` |
| Path | read/competition | live signal→risk→allocation→execution→prediction→outcome |
| Persisted | EVRepository | position_data, prediction, outcome |
| Propagation | read path only | end-to-end live path |

**B1 (first broken link):** DecisionTrace → live trace_id — NO canonical join.
**B2:** Execution/ExecutionResult has no lifecycle decision/trace identity.
**B3:** Outcome keyed by prediction_id; no DecisionTrace/opportunity reference.
**B4:** LearningDatasetBuilder registered but never invoked (dead).
**B5:** Learning reconstructs decision context instead of consuming DecisionTrace.
**B6:** OutcomeRuntime lifecycle wiring incomplete.
**B7:** Execution has broker-native order ids but no canonical lifecycle identity.

---

## STAGE 2 — ARCHITECTURE DECISION

### 2.1 Canonical Lifecycle Identity — Candidate Evaluation

| Candidate | Origin | Uniqueness | Lifecycle duration | Persistence | Propagation | Execution linkage | Outcome linkage | Learning linkage | Replayability | Proves full "saw→…→learned"? |
|---|---|---|---|---|---|---|---|---|---|---|
| **A. trace_id_service.trace_id** | ScannerManager (live origin) | High (time+seq) | Full (saw→outcome) | position/prediction/outcome | End-to-end live | YES (position_data) | YES (outcome metadata) | Potential (once join made) | High (deterministic sequence) | **YES — only candidate covering saw→evaluated→decided→allocated→executed→outcome** |
| **B. DecisionTrace.trace_id** | EVEngine (read path) | Medium (opp_id may repeat; else ev_ts) | Read path only | EVRepository | Read path only | NO | NO | NO (read-path calibration only) | Medium | **NO — never reaches execution/outcome** |
| **C. prediction_id** | PredictionLifecycleManager (execution stage) | High | Outcome lifecycle only | PredictionRepository | Prediction→outcome | Indirect (from position) | YES (canonical outcome key) | Would-be | High | **NO — does not cover saw/evaluated/decided/allocated** |
| **D. explicit mapping** | n/a (derived) | Depends on key | Depends on key | Requires new mapping store | Depends on key | Depends | Depends | Depends | Depends | Only if mapped to a full-coverage key |
| **E. other (opportunity_id / candidate_id)** | EV read path / scanner | Medium | Partial | Not propagated to prediction | NO — not carried into PredictionLifecycleManager | NO | NO | NO | Medium | **NO — not propagated end-to-end** |

### 2.2 Decision

> **CANONICAL LIFECYCLE IDENTITY = `trace_id_service.trace_id`**

Rationale (evidence-based, not convenience):
1. It is the **only** repository identity that is actually propagated end-to-end across the
   live path (Scanner → Risk → Allocation → ExecutionManager → Position → Prediction → Outcome),
   i.e. it alone can cover the full autonomous lifecycle from "AI saw" through "outcome observed".
2. It is **unique** (timestamp + zero-padded sequence) and **deterministically replayable**.
3. It already has **execution linkage** (preserved in position_data) and **outcome linkage**
   (forwarded as outcome metadata).
4. It is **persisted** across position, prediction, and outcome.
5. It does **not** require joining or reinterpreting an unrelated identity.

`DecisionTrace.trace_id` is **NOT** suitable as the lifecycle anchor because it is produced
on the read/competition path, is derived from `opportunity_id` (which may not be unique per
decision), and is **never propagated** to execution or outcome.

`prediction_id` is **NOT** suitable as the lifecycle anchor because it originates at the
execution stage and cannot prove the earlier "saw / evaluated / decided / allocated" steps.

### 2.3 Important Distinction (identity relationship)

The two `trace_id` values are **independent identities** and are **NOT assumed equal**.
The architecture decision is:

> Keep `DecisionTrace.trace_id` as the **immutable decision-artifact identity** and make
> `trace_id_service.trace_id` the **lifecycle anchor**, with an **explicit reference**
> between them (the DecisionTrace should be associated with a live lifecycle trace when the
> EV decision participates on the live path). They do **not** become one identity; they remain
> distinct roles with an explicit correlation.

### 2.4 DecisionTrace Role

**Decision:** `B + D` — **immutable decision artifact** that is also the **decision-side
correlation point** (not the lifecycle anchor). Repository evidence (frozen dataclass, single
EVEngine producer, emitted once, never mutated) supports its role as an immutable decision
artifact. It is **not** the lifecycle anchor (it does not propagate to execution/outcome).

### 2.5 Execution Identity

**Conclusion:** A **new** execution identity is **not required**. The live `trace_id_service`
identity already serves as the canonical lifecycle correlation for execution: it is preserved
in `position_data` and events by `ExecutionManager`. `order_id` / `broker_order_id` /
`exchange_order_id` are **broker-native** order identities (not lifecycle). The remediation
need is to **surface the already-carried live trace on the execution contract/result** so the
execution artifact itself bears the lifecycle identity — not to invent a new one.

| Identifier | Classification |
|---|---|
| `Execution.order_id` / `broker_order_id` / `exchange_order_id` | **BROKER-NATIVE** |
| `ExecutionManager` position/event `trace_id` | **CANONICAL (lifecycle)** — already carried, not on contract |
| `Execution` / `ExecutionResult` trace field | **NOT SUITABLE (absent)** — needs additive surfacing (future) |
| `position_id` | **NOT SUITABLE** — none exists; positions keyed by instrument |

**Answer:** No new execution identity needs to be created. The canonical lifecycle identity
is `trace_id_service.trace_id`; it must be surfaced on the execution contract (additive).

### 2.6 Outcome Identity

**Decision:** `prediction_id` is **sufficient as the outcome-lifecycle key** (it is the
canonical key for the prediction/outcome lifecycle and is persisted). However, an **explicit
upstream decision/execution linkage is required** for the full chain: the outcome already
carries the live `trace_id` (lifecycle anchor), so the missing piece is the **DecisionTrace
reference** (via the live trace correlation) so an outcome can be traced back to the decision
artifact. `prediction_id` alone cannot prove the decision; the live `trace_id` + a
DecisionTrace reference closes the chain.

### 2.7 Learning Lineage

A complete learning record **requires** the joined chain:
- `DecisionTrace` (decision artifact + decision state + EV/belief)
- `allocation` (CapitalAllocationResult)
- `execution` (status/quantity/price)
- `outcome` (PnL / WIN-LOSS)

The existing prediction/outcome artifacts already carry the **live trace_id** + many
intelligence fields, but they do **not** carry the `DecisionTrace` (EV decision artifact)
reference. Until the DecisionTrace ↔ live trace join (B1) exists, a learning record cannot be
proven complete. The `LearningDatasetBuilder` schema is **not changed**; its future invocation
must receive the joined lineage.

---

## STAGE 3 — APPROVED REMEDIATION DESIGN (direction only, NOT implemented)

### Option comparison

| Criterion | A (propagate live trace into DecisionTrace) | B (independent + explicit mapping) | C (use existing shared key) | D (live trace anchor + DecisionTrace artifact ref) |
|---|---|---|---|---|
| Identity uniqueness | High | High | Medium (opp_id may repeat) | **High** |
| Existing propagation | Requires EV on live path | Needs mapping store | **Not propagated** to prediction | **Uses existing live propagation** |
| Persistence | EVRepository + live | New mapping store | Predicted only | Existing (position/prediction/outcome) |
| Execution linkage | Would need EV on live | Through mapping | NO | **YES (position_data)** |
| Outcome linkage | Would need EV on live | Through mapping | NO | **YES (outcome metadata)** |
| Learning linkage | Would gain | Through mapping | NO | **Once DecisionTrace ref added** |
| Replayability | Medium | High | Medium | **High** |
| Failure handling | Couples L19 to live | Mapping must be consistent | Key may be absent | **Live trace already present** |
| Coupling | L19 ↔ live scanner | Low | Low | **Low** |
| Backward compatibility | Low (behavior change) | High | High | **High** |
| Architectural clarity | Medium | Medium | Low | **High** |
| Implementation risk | High | Medium | Low | **Low-Medium** |
| Governance risk | High (EV ownership change) | Medium | Low | **Low** |

**RECOMMENDED ARCHITECTURE:** **Option D** — make `trace_id_service.trace_id` the **lifecycle
anchor** and retain `DecisionTrace.trace_id` strictly as the **immutable decision-artifact
identity**, with an **explicit reference** between them (DecisionTrace associated with the live
lifecycle trace when EV participates on the live path).

**WHY:** Option D uses the only identity already propagated end-to-end (best existing
propagation, execution & outcome linkage, replayability, low coupling, high backward
compatibility) and preserves `DecisionTrace` as an immutable decision artifact without
changing its semantics or EV ownership. It provides the cleanest separation:
`decision artifact identity + lifecycle identity` with an explicit reference.

**REJECTED ALTERNATIVES:**
- **Option A** (make DecisionTrace authoritative by propagating live trace into it): rejected
  — requires EV to run on the live path (behavior change), couples Layer 19 to live scanner
  layers, changes DecisionTrace semantics, and raises governance risk (EV ownership). It also
  does not solve the missing execution-contract identity.
- **Option B** (independent + explicit mapping): rejected as *primary* — viable but adds a new
  mapping store/lifecycle and failure surface when a simpler anchor (live trace) already exists.
- **Option C** (use opportunity_id/candidate_id shared key): rejected — **not propagated**
  end-to-end (opportunity_id is not carried into PredictionLifecycleManager), so it cannot
  serve as a deterministic join.

**REMAINING RISKS:**
- The DecisionTrace ↔ live trace **reference** must be explicit and documented, never inferred
  from naming (both are "trace_id").
- Surfacing the live trace on the `Execution`/`ExecutionResult` contracts is an **additive,
  versioned** change requiring contract version bump and backward compatibility.
- Wiring `LearningDatasetBuilder` and closing B3/B4/B6 are **implementation-phase** items gated
  on the DecisionTrace ↔ live trace reference existing.

---

## STAGE 4 — FUTURE IMPLEMENTATION (NOT authorized now)

### Remediation boundary for the approved design

**FILES THAT MAY REQUIRE CHANGE (future, versioned/additive only):**
- `backend_v2/layer19_capital/decision_trace.py` — additive optional reference to the live
  lifecycle trace (associated when EV participates on live path).
- `backend_v2/core/contracts/execution.py`, `backend_v2/layer9_execution/execution_result.py`
  — additive optional `trace_id` surfacing the live lifecycle identity.
- `backend_v2/layer9_execution/execution_engine.py`, `execution_manager.py` — propagate the
  already-carried live trace onto the execution artifact.
- `backend_v2/layer10_outcomes/prediction_lifecycle_manager.py` — carry opportunity/candidate
  correlation to support the DecisionTrace reference.
- `backend_v2/layer10_outcomes/outcome_runtime.py` — forward the decision/lifecycle reference.
- `backend_v2/layer10_outcomes/learning_dataset_builder.py` — future invocation (only after
  join exists).
- `backend_v2/api/*mapper*.py` — additive exposure of new lineage fields.

**FILES THAT MUST REMAIN UNCHANGED (Phase 2C):**
- `backend_v2/layer19_capital/ev_engine.py`, `decision_trace.py` (no redesign), `capital_engine.py`,
  `capital_allocator.py`, `position_sizer.py`, `capital_competition.py`
- `backend_v2/layer8_risk/**`, `backend_v2/layer7_signals/**`
- `trace_id_service`, `OutcomeRuntime` wiring, `LearningDatasetBuilder` wiring
- `frontend/**`, existing API contracts

**FILES REQUIRING ARCHITECTURE REVIEW BEFORE CHANGE:** the four execution/outcome files above
(contract versioning, learning invocation).

**NEW ARTIFACTS ALLOWED:** none in Phase 2C. Future: an explicit correlation/join record
(between DecisionTrace and live trace) if deemed necessary — pending review.

**NEW ARTIFACTS FORBIDDEN:** ExecutionIdentity, OutcomeEngine, DecisionTrace v2, new trace
service, new correlation service, new learning engine, new outcome model, new EV logic, new
capital logic.

**CONTRACTS REQUIRING VERSIONING (future):** `Execution`, `ExecutionResult`, `DecisionTrace`
(additive fields, bump version).

**DATABASE/PERSISTENCE CHANGES (future, if any):** additive fields on existing repositories
(Execution contract trace, DecisionTrace reference). No new database required for Option D.

**EVENT CHANGES (future, if any):** additive lineage fields on existing events
(`POSITION_OPENED_EVENT`, `OUTCOME_RESOLVED_EVENT`) — no new event types required.

**API CHANGES (future, if any):** additive projection of trace/decision lineage fields via
existing mappers — no contract break.

---

## LEARNING AND PATTERN BLOCK

- **Learning integration:** `BLOCKED`
- **Pattern discovery:** `BLOCKED`
- **Adaptive learning:** `BLOCKED`
- **Meta AI:** `BLOCKED`

No learning implementation may begin until `Decision → Execution → Outcome` has a canonical,
provable lineage (the DecisionTrace ↔ live trace reference exists end-to-end).

## PORTFOLIO BLOCK

- **Portfolio optimizer backend:** `BLOCKED`
- **Portfolio read-model contract:** `BLOCKED`
- **Portfolio frontend:** `WAIT`

No portfolio frontend inspection/modification beyond confirming existing Phase 2B.5 closure.

---

## FULL AUTONOMOUS LIFECYCLE GATE

**Acceptance condition for `FULL AUTONOMOUS LIFECYCLE VERIFIED`:**

The following must be provable using a **deterministic and auditable identity/correlation
chain** rooted in `trace_id_service.trace_id`, with an explicit DecisionTrace ↔ live trace
reference:

```
AI SAW            → live trace created at ScannerManager (origin)
AI EVALUATED      → EV/DecisionTrace associated with the live trace (explicit reference)
AI DECIDED        → DecisionState recorded on the DecisionTrace referenced by the live trace
AI ALLOCATED      → CapitalAllocationResult.trace_id == live trace
AI EXECUTED       → Execution artifact surfaces live trace (additive) == live trace
OUTCOME OBSERVED  → Outcome.prediction_id → position → live trace (== live trace)
LEARNING RECORD   → LearningDatasetBuilder row keyed by prediction_id references live trace
                     and the DecisionTrace (via the explicit reference)
```

**Required evidence to pass the gate:**
1. A single live `trace_id` that is identical (or explicitly correlated) across
   `ScannerManager → Risk → Allocation → Execution → Position → Prediction → Outcome` for a
   single decision.
2. An explicit, documented reference from the `DecisionTrace` to that live trace (or a
   deterministic mapping) — **not** inferred from naming.
3. A persisted `CapitalAllocationResult` carrying the live trace.
4. An `Execution`/`ExecutionResult` artifact carrying the live trace (additive).
5. A persisted `Outcome` linked to the live trace and `prediction_id`.
6. A persisted `LearningDatasetRecord` (via future `LearningDatasetBuilder` invocation)
   referencing the live trace and the DecisionTrace.
7. A governance validator asserting the join is present and deterministic (no silent
   re-creation), and that the two `trace_id` roles are not conflated.

**This gate is NOT currently met.** It becomes met only after the approved remediation
(Option D) is implemented and validated in a future phase.

---

## FINAL STATUS

```
PHASE 2C AUDIT:
    CLOSED

PHASE 2C ARCHITECTURE REVIEW:
    EXPLICIT ARCHITECTURE APPROVED

CANONICAL LIFECYCLE IDENTITY:
    trace_id_service.trace_id

DECISIONTRACE ROLE:
    immutable decision artifact + decision-side correlation point

EXECUTION IDENTITY:
    no new execution identity; existing lifecycle trace surfaced additively

OUTCOME IDENTITY:
    prediction_id + explicit upstream lifecycle/DecisionTrace reference

B1 DECISIONTRACE ↔ LIVE TRACE:
    REMEDIATION AUTHORIZED — NOT IMPLEMENTED

B2 EXECUTION IDENTITY:
    REMEDIATION AUTHORIZED — NOT IMPLEMENTED

B3 OUTCOME LINK:
    REMEDIATION AUTHORIZED — NOT IMPLEMENTED

B4 LEARNING DATASET:
    BLOCKED

B5 LEARNING RECONSTRUCTION:
    BLOCKED

B6 OUTCOME RUNTIME:
    BLOCKED UNTIL REMEDIATION

B7 EXECUTION LINEAGE:
    REMEDIATION AUTHORIZED — NOT IMPLEMENTED

LEARNING INTEGRATION:
    BLOCKED

PATTERN / ADAPTIVE LEARNING:
    BLOCKED

PORTFOLIO BACKEND:
    BLOCKED

PORTFOLIO FRONTEND:
    WAIT

FULL AUTONOMOUS LIFECYCLE:
    NOT VERIFIED

PRODUCTION IMPLEMENTATION:
    NOT PERFORMED

NEXT GATE:
    PHASE 2C REMEDIATION IMPLEMENTATION
```

## APPROVAL RECORD

This architecture is approved **for future remediation only**. It does NOT mean:
remediation is implemented, the autonomous lifecycle is verified, learning is enabled, or
portfolio work can begin. The next gate is `PHASE 2C REMEDIATION IMPLEMENTATION`, which must
not be started in this turn.
