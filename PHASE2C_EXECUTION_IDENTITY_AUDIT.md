# PHASE 2C — EXECUTION IDENTITY AUDIT

**Scope:** Search all execution/order identifiers and determine canonical execution owner,
order owner, position owner, whether an execution identity exists, whether it is persisted,
and whether it is propagated from DecisionTrace.
**Constraint:** Do **NOT** invent a new execution ID.

---

## 1. IDENTIFIER SEARCH

Searched across `backend_v2` (`rg`):

| Identifier | Found in | Authority |
|---|---|---|
| `trace_id` | Signal/risk/execution-manager/position/prediction/outcome | `trace_id_service` (live path) |
| `decision_id` | — | NOT FOUND (no such field) |
| `opportunity_id` | EVEngine / OpportunityAllocator / EVRepository | read/competition path only |
| `signal_id` | — | NOT FOUND (signals keyed by symbol/candidate in manager cache) |
| `order_id` | `Execution`, `ExecutionResult`, `OrderStatusTracker`, `PositionManager`, `ExecutionManager` | Layer 9 |
| `execution_id` | — | NOT FOUND |
| `position_id` | — | NOT FOUND (positions keyed by symbol/instrument via `PositionManager`) |
| `trade_id` | — | NOT FOUND |
| `broker_order_id` | `Execution`, `ExecutionManager` | Layer 9 |
| `parent_order_id` | — | NOT FOUND |

---

## 2. CANONICAL OWNERS

### 2.1 Canonical execution owner

`Layer 9 ExecutionEngine` (`backend_v2/layer9_execution/execution_engine.py`) is the producer
of `Execution` objects. It is orchestrated by `ExecutionManager` (the runtime owner).

### 2.2 Canonical order owner

`Layer 9 OrderBuilder` / `OrderManager` / `OrderStatusTracker` / `OrderRouter` / `OrderMonitor`
own the order lifecycle. The broker's `order_id` / `broker_order_id` / `exchange_order_id`
are the native order identities.

### 2.3 Canonical position owner

`Layer 9 PositionManager` (`backend_v2/layer9_execution/position_manager.py`). Positions are
keyed by an instrument key (symbol + option_type + strike + expiry) via
`extract_instrument_from_payload`, **not** by a numeric position_id.

---

## 3. EXECUTION CONTRACT AUDIT

`backend_v2/core/contracts/execution.py`:

```python
@dataclass(slots=True)
class Execution:
    symbol: str
    action: str = "hold"
    quantity: int = 0
    order_id: str | None = None
    broker: str | None = None
    status: str | None = None
    slippage: dict[str, Any] | None = None
    metadata: dict[str, Any] | None = None
    instrument: dict[str, Any] | None = None
    broker_order_id: str | None = None
    exchange_order_id: str | None = None
    rejection_reason: str | None = None
    latency: float | None = None
    broker_response: dict[str, Any] | None = None
```

**Finding:** The `Execution` contract has `order_id`, `broker_order_id`, `exchange_order_id`
but **NO `trace_id`** and **NO `decision_id` / `execution_id` / `opportunity_id`**.

`ExecutionResult` (`layer9_execution/execution_result.py`) has `order_id` only — **NO trace_id**.

`ExecutionEngine`, `OrderBuilder`, `OrderManager`, `OrderStatusTracker`, `OrderRouter`,
`OrderMonitor` — confirmed by `rg` to contain **NO `trace_id`** reference.

---

## 4. IDENTITY QUESTIONS

| Question | Answer |
|---|---|
| Does `Execution` have an authoritative identity? | **Partial** — `order_id`/`broker_order_id` (broker-native), but no decision/trace/execution identity |
| Does `ExecutionManager` create one? | It creates `order_id` via broker; it preserves the **live trace_id** in `position_data["trace_id"]` and `POSITION_OPENED_EVENT`, but NOT on the `Execution` object |
| Does broker `order_id` serve as identity? | YES for the order; it is the native order identity |
| Does `position_id` serve as identity? | NO — there is no `position_id`; positions are keyed by instrument symbol |
| Is there a parent/child order relationship? | NO `parent_order_id` field found |
| Is execution identity persisted? | `order_id`/`broker_order_id` persisted in `PositionManager` position_data and `OrderStatusTracker`; live `trace_id` persisted in position_data |
| Is execution identity propagated to OutcomeRuntime? | Outcomes keyed by `prediction_id`; the live `trace_id` is forwarded as metadata, but NOT any execution/order id on the `Execution` contract |

---

## 5. PROPAGATION FROM DECISIONTRACE

Does the live execution path receive a `DecisionTrace` identity?

- `ExecutionManager.handle_risk_approved` reads `trace_id` from the risk-approved payload
  (which originates from `trace_id_service`, NOT from `DecisionTrace`).
- No code path injects `DecisionTrace.trace_id` into the `Execution` contract.
- The `Execution` / `ExecutionResult` contracts have no trace field at all.

**Conclusion:** The `DecisionTrace` identity is **NOT propagated** into execution.

---

## 6. MULTIPLE COMPETING IDENTITIES

| Module | Identity used | Competing? |
|---|---|---|
| Live pipeline (Signal/Risk/ExecutionManager) | `trace_id_service` | Primary live lineage |
| EV/read path | `DecisionTrace.trace_id` (opportunity_id/ev_ts) | Independent (never joined) |
| Broker orders | `order_id` / `broker_order_id` / `exchange_order_id` | Broker-native |

These are **independent identity systems**, not multiple competing implementations of a
single execution id. There is no single canonical execution identity that ties the execution
back to the decision.

---

## 7. VERDICT

> **NO CANONICAL EXECUTION IDENTITY EXISTS.**

- The `Execution` contract has broker-native order ids but **no** decision/trace/execution
  identity.
- The live trace lineage is carried by `ExecutionManager` `position_data` / events, not on
  the `Execution` contract.
- There is no field linking an execution to the `DecisionTrace`.

No new execution ID is introduced in this phase.
