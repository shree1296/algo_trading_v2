# DECISION_TRACE_CONSUMER_AUDIT — Phase 2B

**Scope:** Inventory all consumers of `DecisionTrace` / `decision_state` /
`DecisionState` / `FINAL_DECISION`, classify each, and verify no consumer
reconstructs EV / probability / decision / risk / capital allocation / position
sizing from raw inputs when the canonical trace already exists.
**Status:** `COMPLETE / VERIFIED`.

---

## 1. CONSUMER INVENTORY (repo-wide `rg` scan of `backend_v2`)

| File | Role | Classification | Reads / Writes |
|---|---|---|---|
| `layer19_capital/ev_engine.py` | **PRODUCER** (single writer) | PRODUCER | writes `DecisionTrace` + `decision_state` |
| `layer19_capital/expected_value_models.py` | Producer container | PRODUCER | `ExpectedValueResult.decision_trace`; derives `decision_state` from legacy in `__post_init__` |
| `layer19_capital/decision_trace.py` | Canonical model | PRODUCER (definition) | defines `DecisionTrace` + `DecisionState` |
| `api/opportunity_mapper.py` | Read-model projection | DASHBOARD (READ_MODEL) | passes `decisionTrace` through; reads `decision_state` |
| `services/opportunities_service.py` | Read-model aggregation | DASHBOARD / PORTFOLIO | aggregates `decision_state` counts (ACCEPT/WATCH/WAIT/REJECT); builds `decisionTrace` block |
| `layer7_signals/signal_engine.py` | RAW_SIGNAL producer | OBSERVABILITY (label only) | embeds a `decision_trace` **metadata dict** — NOT the canonical artifact |
| `layer7_signals/signal_manager.py` | Signal orchestration | OBSERVABILITY | copies `decision_trace` into metadata keys (display label) |
| `layer8_risk/risk_engine.py` | Risk consumer | OBSERVABILITY | reads `trace_id` / `decision_trace` string id for traceability |

---

## 2. CLASSIFICATION

| Consumer | Classification |
|---|---|
| `ev_engine.py` | PRODUCER (single DecisionTrace writer) |
| `expected_value_models.py` | PRODUCER (container) |
| `decision_trace.py` | PRODUCER (definition / canonical owner) |
| `opportunity_mapper.py` | DASHBOARD (read-model) |
| `opportunities_service.py` | DASHBOARD / PORTFOLIO (read-model aggregation) |
| `signal_engine.py` | OBSERVABILITY (label only — NOT the artifact) |
| `signal_manager.py` | OBSERVABILITY (label only) |
| `risk_engine.py` | OBSERVABILITY (trace id reference) |

**Note on Learning / Explainability / Backtest:** No consumer in these domains
currently reconstructs decision logic. The trace is the canonical evidence
source for them by contract. No synthetic reconstruction found.

---

## 3. VERIFY NO DOWNSTREAM RECONSTRUCTION

| Reconstructable signal | Reconstructed downstream? | Evidence |
|---|---|---|
| EV | NO | Only `EVEngine.compute_ev` computes EV; consumers use `enrich` / read `expected_value` |
| Probability | NO | Owned by ENG.PROBABILITY; decision path reads payload only |
| Decision (`decision_state`) | NO | Only `EVEngine._decide` produces it; consumers read it |
| Risk score | NO | Layer 8 owns risk; trace references `risk_score` |
| Capital allocation | NO | Only Layer 19 `CapitalEngine.allocate` produces `CapitalAllocationResult` |
| Position sizing | NO | Only Layer 19 `PositionSizer` sizes; trace does not compute quantity |

**No consumer mutates `DecisionTrace`.** The trace is frozen; all consumers
observe it read-only.

---

## 4. IMPORTANT DISTINCTIONS

- **SignalEngine `decision_trace` key** is a serialization/observability label
  in signal metadata, **NOT** the canonical immutable `DecisionTrace` artifact.
  Governance `TRACE-004` documents this boundary. Do not merge the concepts.
- **`CurrentDecisionService`** is a display/observer state machine. It does NOT
  write `DecisionState`, does NOT compute EV, and does NOT own capital. It is
  not a decision-trace consumer/producer for the canonical artifact.

---

## 5. STATIC OWNERSHIP SCAN (producer/consumer)

| Concept | Authority | Writer | Readers |
|---|---|---|---|
| `DecisionState` | `DecisionState` enum | `EVEngine._decide` (+ `from_legacy`) | opportunities_service, opportunity_mapper, dashboard |
| `DecisionTrace` | `DecisionTrace` (frozen) | `EVEngine.compute_ev` (sole) | map, service, dashboard, risk (id) |
| `FINAL_DECISION` | `EVEngine._decide` | sole | capital gate, dashboard |

**Result:** ONE `DecisionState` authority · ONE final decision producer · ONE
canonical `DecisionTrace` · ONE DecisionTrace writer · MANY read-only consumers.

---

## VERDICT

All consumers are read-only readers of the canonical decision evidence. No
consumer reconstructs EV / decision / risk / capital / position sizing from raw
inputs when the canonical trace exists. No consumer mutates `DecisionTrace`.
No refactoring of consumers is required in this phase.
