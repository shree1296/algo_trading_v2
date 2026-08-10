# DECISION TRACE AUDIT — Phase 2A

**Scope:** Search for existing trace/explainability/history structures and map the
current implementation against the target DecisionTrace candidate fields.
**Status:** `PARTIAL` — an immutable `DecisionTrace` EXISTS (produced by EVEngine),
but it is thin: many candidate fields are MISSING. There is also a separately-scoped
`layer16_explainability.PredictionTrace` that must NOT be duplicated.
**Rule:** DO NOT create a second competing trace model.

---

## 1. EXISTING TRACE STRUCTURES

| Structure | File | Class | Role |
|---|---|---|---|
| `DecisionTrace` | `backend_v2/layer19_capital/decision_trace.py` | `DecisionTrace` (frozen dataclass, line ~82) | Canonical immutable audit record produced by EVEngine |
| `DecisionState` | `backend_v2/layer19_capital/decision_trace.py` | `DecisionState` (Enum, line 31) | Canonical decision states |
| `PredictionTrace` | `backend_v2/layer16_explainability/prediction_trace.py` | `PredictionTrace` | Explainability-scoped model trace (feature attribution) |
| `ExpectedValueResult.decision_trace` | `backend_v2/layer19_capital/expected_value_models.py` | field | Embeds the `DecisionTrace` in the EV result |

**Confirm no competing EV/decision trace exists downstream:**
- Consumers (OpportunitiesService, explainability, research) read the trace /
  decision_state; none *reconstruct* the trace.

---

## 2. CURRENT DecisionTrace FIELDS (source of truth)

From `backend_v2/layer19_capital/decision_trace.py`:

| Field | Type | Producer sets it |
|---|---|---|
| `probability` | float | EVEngine (payload `probability`) |
| `expected_value` | float | EVEngine (`ev`) |
| `risk_score` | float | EVEngine (payload `risk_score`) |
| `capital_score` | float | EVEngine (payload `capital_score`) |
| `allocation_rank` | int | EVEngine (payload `allocation_rank`) |
| `rejection_reason` | str | EVEngine (set when REJECT) |
| `selected_features` | tuple[str] | EVEngine (payload `selected_features`) |
| `model_version` | str | EVEngine (default `"ev_f1"`) |
| `timestamp` | float | `time.time()` default |

**The trace is emitted once in `EVEngine.compute_ev` (line ~124) and never mutated
(frozen dataclass).**

---

## 3. CANDIDATE FIELD MAP

Target DecisionTrace candidate fields. Mark each: EXISTS / PARTIAL / MISSING /
DUPLICATED / WRONG_OWNER / UNKNOWN.

| Candidate field | Current state | Notes / Evidence |
|---|---|---|
| `identity` (trace id) | MISSING | No id field on DecisionTrace; `record_id` exists on EVRepository (`ev_<ts>_<n>`) |
| `timestamp` | EXISTS | `DecisionTrace.timestamp` (default `time.time`) |
| `opportunity_id` | MISSING | On EVRepository record / ExpectedValueResult, but NOT on DecisionTrace |
| `strategy` | MISSING | Not captured on the trace |
| `symbol` | MISSING | On ExpectedValueResult, not on DecisionTrace |
| `market_context` | MISSING | Not captured (Layer 17 MarketContext not embedded) |
| `features` | PARTIAL | `selected_features` tuple present (names only, not values) |
| `probability` | EXISTS | `DecisionTrace.probability` |
| `EV` | EXISTS | `expected_value` field |
| `risk` | PARTIAL | `risk_score` field present |
| `confidence` | MISSING | Not on DecisionTrace |
| `model_version` | EXISTS | `model_version="ev_f1"` |
| `decision_state` | MISSING | `ExpectedValueResult.decision_state` exists but is NOT stored on the trace itself |
| `reasoning` | PARTIAL | `rejection_reason` present (only for REJECT); full reasoning dict lives on `ExpectedValueResult.reasoning`, not the trace |
| `allocation` | PARTIAL | `capital_score` + `allocation_rank` present, no explicit allocation plan |
| `capital_required` | MISSING | Not captured |
| `portfolio_context` | MISSING | Not captured |
| `decision_version` | MISSING | No decision-version field |
| `outcome_reference` | MISSING | No linkage to Layer 10 outcome |

---

## 4. CLASSIFICATION OF EXISTING PIECES

| Piece | Classification | Owning layer |
|---|---|---|
| `DecisionTrace` (frozen dataclass) | **EXISTS** — canonical artifact | Layer 19 |
| `DecisionState` enum | **EXISTS** | Layer 19 |
| `ExpectedValueResult.decision_state` (+ to_dict serialization) | **PARTIAL** — decision state carried on result, not trace | Layer 19 |
| `ExpectedValueResult.reasoning` | **PARTIAL** — reasoning dict on result, not trace | Layer 19 |
| `PredictionTrace` (Layer 16) | **DUPLICATED-concern** — explainability-scoped; must NOT be merged into/competing with DecisionTrace | Layer 16 |
| `EVRepository` records | **PARTIAL** — persistence store carrying `opportunity_id`, `symbol`, `record_id` | Layer 19 |

---

## 5. VIOLATIONS / RISKS

| # | Severity | Finding |
|---|---|---|
| TR1 | P2 | `DecisionTrace` is missing `opportunity_id`, `symbol`, `confidence`, `reasoning`, `decision_state`, `decision_version`, `outcome_reference`, `market_context`, `portfolio_context`, `capital_required`. Not yet a *complete* canonical decision artifact |
| TR2 | P2 | `ExpectedValueResult.reasoning` and `decision_state` live on the result, not on the `DecisionTrace` — partial duplication of decision context across two objects |
| TR3 | P2 | `PredictionTrace` (Layer 16) is a separate explainability trace — must be clearly scoped as feature-attribution, NOT a competing decision trace, or downstream may read the wrong one |
| TR4 | P2 | No `outcome_reference` — the Learning/Layer 10 loop cannot yet link a decision to its outcome via the trace alone |
| TR5 | P3 | `opportunity_id` / identity only exists on EVRepository record, not the trace |

---

## 6. RECOMMENDED REMEDIATION (audit-only; Phase 2B)

The audit proves a **single canonical** `DecisionTrace` already exists and is the
correct place to extend. Do NOT create a second model.

1. **P2 (Phase 2B)** — Extend `DecisionTrace` (additive fields): `opportunity_id`,
   `symbol`, `confidence`, `reasoning`, `decision_state`, `decision_version`,
   `outcome_reference`. Backward-compatible (all optional / defaulted).
2. **P2** — Keep `PredictionTrace` (Layer 16) as a *separate* explainability
   artifact; document the boundary (decision trace = what decision + why;
   prediction trace = feature attribution).
3. **P2** — Add `decision_trace_validator.py` to enforce: exactly one DecisionTrace
   type; only EVEngine writes it; immutable.
4. **P2** — Add `outcome_reference` linkage target (Layer 10) once its shape is settled.

---

## DO NOT MODIFY YET

| File | Reason | Dependency / Preceding Decision |
|---|---|---|
| `backend_v2/layer19_capital/decision_trace.py` | Canonical trace owner; will be extended (Phase 2B), NOT replaced | Requires Phase 2B scope approval |
| `backend_v2/layer19_capital/ev_engine.py` | Only producer of trace; leave intact | None during audit |
| `backend_v2/layer16_explainability/prediction_trace.py` | Separate explainability trace; must not be merged | Requires boundary ADR |

