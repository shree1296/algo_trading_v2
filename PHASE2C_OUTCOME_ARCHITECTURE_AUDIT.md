# PHASE 2C — OUTCOME ARCHITECTURE AUDIT

**Scope:** Determine whether an authoritative outcome model/service exists; who creates
outcomes, who owns outcome truth, whether persisted, whether they reference executions /
DecisionTrace / opportunity_id, and whether outcomes link back to the original decision.
**Constraint:** Do **NOT** create an outcome model during this audit.

---

## 1. SEARCH TERMS

Searched `backend_v2` for: `outcome`, `outcome_reference`, `PnL`, `realized_pnl`,
`unrealized_pnl`, `exit`, `closed`, `trade_result`, `win`, `loss`, `performance`,
`execution_result`.

Key components found:

| Component | File | Role |
|---|---|---|
| `OutcomeEvaluator` | `layer10_outcomes/outcome_evaluator.py` | Simulates trade PnL from price bars; builds outcome dict |
| `OutcomeManager` | `layer10_outcomes/outcome_manager.py` | Caches, persists, publishes outcome |
| `OutcomeRuntime` | `layer10_outcomes/outcome_runtime.py` | Consumes final lifecycle events, persists outcomes keyed by `prediction_id` |
| `OutcomeTracker` | `layer10_outcomes/outcome_tracker.py` | Tracking |
| `OutcomeRegistry` | `layer10_outcomes/outcome_registry.py` | Registry |
| `PredictionLifecycleManager` | `layer10_outcomes/prediction_lifecycle_manager.py` | Owns prediction state machine; creates prediction on POSITION_OPENED |
| `OutcomeRepository` | `storage/outcome_repository.py` | Persistence (OUTCOMES, DATASET, history) |
| `PredictionRepository` | `storage/prediction_repository.py` | Persists predictions + evaluation_result |

---

## 2. WHO CREATES OUTCOMES

- **`OutcomeEvaluator.evaluate_prediction`** builds the outcome dict (with `pnl`, `pnl_pct`,
  `outcome` WIN/LOSS, `exit_price`, MFE/MAE, risk-reward, etc.) from simulated trade on
  price bars.
- **`OutcomeRuntime._handle_event`** (on `PREDICTION_EVALUATED_EVENT` / `PredictionEvaluatedEvent`)
  assembles the persisted outcome, keyed by `prediction_id`, and calls
  `OutcomeManager.update_latest(prediction_id, outcome)`.
- **`OutcomeManager.update_latest`** persists to `PredictionRepository` (as `latest_outcome`)
  and `OutcomeRepository.save_outcome`, and publishes `OUTCOME_RESOLVED_EVENT`.

---

## 3. WHO OWNS OUTCOME TRUTH

**`OutcomeEvaluator`** is the authoritative producer of the outcome *valuation* (PnL,
WIN/LOSS) from market price data. **`OutcomeRuntime` + `OutcomeManager`** are the authoritative
*persistence* owners keyed by `prediction_id`. `PredictionRepository` is the persisted
source of truth for the prediction lifecycle and its `evaluation_result`.

---

## 4. OUTCOME IDENTITY & REFERENCES

| Question | Answer |
|---|---|
| outcome identity | **`prediction_id`** (created by PredictionLifecycleManager on POSITION_OPENED) |
| execution reference | **No canonical execution id** (see EXECUTION_IDENTITY_AUDIT); outcome carries live `trace_id` + `order_id` (from position) as metadata, not an execution contract id |
| position reference | Indirect — prediction created from POSITION_OPENED_EVENT carrying `order_id` |
| trace reference | The **live `trace_id_service`** trace_id is forwarded as metadata |
| decision reference | **NO** — outcome does not reference `DecisionTrace.trace_id` or `opportunity_id` |
| persistence | YES — `PredictionRepository` (evaluation_result) + `OutcomeRepository` (OUTCOMES) |
| lifecycle closure | Prediction state machine CREDITED → ACTIVE → WAITING_FOR_EVALUATION → EVALUATED → LEARNED/ARCHIVED |

---

## 5. OUTCOME → DECISION LINK

Does the outcome link back to the original decision?

**NO.** The outcome carries the live `trace_id` (trace_id_service) and `prediction_id`, but
there is **no `DecisionTrace` reference** and **no `opportunity_id`** on the outcome. Because
the live trace_id and the DecisionTrace trace_id are independent identities (see
DECISION_LIFECYCLE_AUDIT), the outcome **cannot** be linked back to the EV decision artifact.

---

## 6. CLASSIFICATION

| Concern | Classification |
|---|---|
| Outcome model (OutcomeEvaluator dict) | **CANONICAL_OUTCOME** — single authoritative producer of PnL/WIN/LOSS |
| Outcome persistence (OutcomeRepository/PredictionRepository) | **CANONICAL_OUTCOME / PERSISTENCE** — keyed by prediction_id |
| Outcome keyed by prediction_id | **PERSISTENCE** — canonical for the prediction lifecycle |
| Outcome → live trace_id | **DERIVED_LINK** — forwarded metadata |
| Outcome → order_id | **DERIVED_LINK** — from position, not an execution contract |
| Outcome → DecisionTrace.trace_id | **MISSING** |
| Outcome → opportunity_id | **MISSING** |
| `SignalEngine.metadata.decision_trace` (thin dict) | **DISPLAY_ONLY** — not a persisted outcome/decision object |
| OutcomeTracker / OutcomeRegistry | **DISPLAY_ONLY / REGISTRY** |
| Shadow report generator | **DISPLAY_ONLY** |

---

## 7. VERDICT

An authoritative **outcome valuation** (`OutcomeEvaluator`) and **persistence**
(`OutcomeRuntime`/`OutcomeManager`/repositories) exist, keyed by `prediction_id`. However:

- Outcomes reference the **live trace_id** and `prediction_id`, **not** the `DecisionTrace`
  or `opportunity_id`.
- There is **no authoritative outcome model** that links an outcome back to the original EV
  decision artifact.

No outcome model is created in this phase.
