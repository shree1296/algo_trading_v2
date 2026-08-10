# DECISION OWNERSHIP AUDIT — Phase 2A

**Scope:** Identify every place a final trading decision is created, modified,
overridden, reconstructed, persisted, serialized, or displayed.
**Status:** `PARTIAL` — one FINAL_DECISION owner exists (EVEngine), but there is a
RAW_SIGNAL producer (SignalEngine) and multiple persistence/serialization points.
The key question is whether SignalEngine is a legitimate RAW_SIGNAL feeding the
FINAL decision, or a competing decision authority.

---

## 1. DECISION VOCABULARY (used throughout this audit)

| Term | Meaning |
|---|---|
| RAW_SIGNAL | A raw, unvalidated directional signal (e.g. BUY/SELL/NEUTRAL from thresholds) |
| INTERMEDIATE_DECISION | A decision that has passed some validation but is not the final authority |
| FINAL_DECISION | The single authoritative decision that gates capital/execution |
| EXECUTION_COMMAND | The order/action sent to the broker |

---

## 2. DECISION-PRODUCING POINTS

### P1 — EVEngine._decide() → FINAL_DECISION (canonical owner)

| | |
|---|---|
| File | `backend_v2/layer19_capital/ev_engine.py` |
| Class/Function | `EVEngine._decide(...)` (line ~150) |
| Output | `decision` ∈ {TRADE, REJECT, DELAY, MONITOR} + `decision_score` + `reasoning` |
| Canonical state | `DecisionState.from_legacy(decision)` → `decision_state` (ACCEPT/REJECT/WATCH/WAIT) |
| Classification | **FINAL_DECISION** (single owner) |
| Evidence | `compute_ev` builds `decision_trace` and `decision_state` (lines ~120-140); `enrich()` writes `decision`, `decision_state`, `decision_score` (lines 289-291) |

### P2 — SignalEngine._generate_trade_signal() → RAW_SIGNAL / INTERMEDIATE_DECISION

| | |
|---|---|
| File | `backend_v2/layer7_signals/signal_engine.py` |
| Class/Function | `SignalEngine._generate_trade_signal` (line ~93) |
| Output | `Signal` with `action` ∈ {BUY, SELL, NEUTRAL} |
| Inputs | `win_probability`, `brain_score`, `confidence` thresholds |
| Classification | **RAW_SIGNAL / INTERMEDIATE_DECISION** — produces a directional signal, NOT the final capital-gated decision |
| Evidence | `generate_signal` (line ~150) orchestrates risk filter → confirmation → entry/exit; `_attach_observability_metadata` sets `confirmed` only for BUY/SELL (line ~130) |

### P3 — current_decision_service (persistence/serialization of a decision)

| | |
|---|---|
| File | `backend_v2/core/current_decision_service.py` |
| Role | Stores/retrieves the "current decision" for the dashboard |
| Classification | `DECISION_CONSUMER` / persistence — does not create a new decision |

### P4 — signal_mapper / opportunity_mapper (serialization)

| | |
|---|---|
| File | `backend_v2/api/signal_mapper.py`, `backend_v2/api/opportunity_mapper.py` |
| Role | Serialize `decision_state` / `signal` for the API |
| Classification | `API_SERIALIZATION` |

### P5 — DecisionState.from_legacy (mapping, not a new decision)

| | |
|---|---|
| File | `backend_v2/layer19_capital/decision_trace.py` |
| Function | `DecisionState.from_legacy(decision)` (line ~50) |
| Role | Maps legacy `decision` → canonical `decision_state` |
| Classification | `MAPPING` — not a decision authority |

---

## 3. IS THERE ONE AUTHORITATIVE DECISION POINT?

**Yes — for the FINAL decision.** `EVEngine._decide()` is the only place that
produces the canonical `decision_state` (ACCEPT/REJECT/WATCH/WAIT) that gates
capital allocation and is persisted/serialized.

**But there is a second decision-producing point:** `SignalEngine` produces
BUY/SELL/NEUTRAL signals from raw probability/brain_score/confidence. This is a
**RAW_SIGNAL** — it does not compute EV, does not set `decision_state`, and does
not gate capital. It is a *directional* signal that feeds the pipeline.

### Intended architecture (to be confirmed, not assumed)

```
SignalEngine (Layer 7)          EVEngine (Layer 19)
      │  RAW_SIGNAL                    │  FINAL_DECISION
      ▼                               ▼
   BUY/SELL/NEUTRAL              ACCEPT/REJECT/WATCH/WAIT
      │                               │
      └──────────────►  DecisionTrace ◄──────────────┘
                              │
                              ▼
                       CapitalCompetition
                              │
                              ▼
                         Execution
```

**If this is the intended flow, SignalEngine is NOT a violation** — it is the
RAW_SIGNAL producer, and EVEngine is the FINAL_DECISION owner.

### The violation would be

```
SignalEngine ───────► FINAL_DECISION
                         ▲
EVEngine ────────────────┘
```

where two components can independently produce authoritative decisions that gate
execution. **This is NOT currently the case** — only EVEngine sets `decision_state`
and only EVEngine's decision is consumed by CapitalCompetition (which filters on
`decision == "REJECT"`).

---

## 4. DECISION CONSUMERS

| # | File | Class/Function | Consumes | Layer |
|---|---|---|---|---|
| DC1 | `backend_v2/layer19_capital/capital_competition.py` | `compete` (line 107) | filters `decision == "REJECT"` | 19 |
| DC2 | `backend_v2/services/opportunities_service.py` | `OpportunitiesService` | reads `decision_state`/`decision` for API | 19/API |
| DC3 | `backend_v2/api/opportunity_mapper.py` | mapper | serializes `decision_state` | API |
| DC4 | `backend_v2/core/current_decision_service.py` | service | stores/retrieves current decision | core |
| DC5 | `backend_v2/layer16_explainability/` | ExplainabilityEngine | consumes decision/reasoning | 16 |

All are `DECISION_CONSUMER` — none create a new decision.

---

## 5. VIOLATIONS / RISKS

| # | Severity | Finding | Evidence |
|---|---|---|---|
| D1 | P2 | Two decision vocabularies coexist: `decision` (TRADE/REJECT/DELAY/MONITOR) and `decision_state` (ACCEPT/REJECT/WATCH/WAIT). `ExpectedValueResult.to_dict()` drops `decision` from API but keeps it internally — risk of drift | `expected_value_models.py` `__post_init__` + `to_dict` |
| D2 | P2 | No architecture validator enforces "only EVEngine produces FINAL_DECISION" | absence |
| D3 | P3 | `SignalEngine` sets `confirmed=True` for BUY/SELL — a decision-like flag that could be mistaken for FINAL_DECISION by consumers | `signal_engine.py` `_attach_observability_metadata` |
| D4 | P3 | `current_decision_service.py` persists a "current decision" — must be verified it stores EVEngine's decision, not a competing one | `current_decision_service.py` |

---

## 6. RECOMMENDED REMEDIATION (audit-only)

1. **P2** — Confirm the intended architecture: SignalEngine = RAW_SIGNAL,
   EVEngine = FINAL_DECISION. Document this in an ADR.
2. **P2** — Add `decision_ownership_validator.py` to enforce "only EVEngine
   produces `decision_state`".
3. **P3** — Reconcile `decision` vs `decision_state` vocabulary (single canonical
   state going forward).
4. **P3** — Verify `current_decision_service` stores EVEngine's decision.

---

## DO NOT MODIFY YET

| File | Reason | Dependency / Preceding Decision |
|---|---|---|
| `backend_v2/layer19_capital/ev_engine.py` | FINAL_DECISION owner; leave intact | None |
| `backend_v2/layer7_signals/signal_engine.py` | RAW_SIGNAL producer; must confirm intended flow before any change | Requires ADR on decision authority |
| `backend_v2/core/current_decision_service.py` | Persistence; verify source before change | Requires decision-authority confirmation |
| `backend_v2/api/signal_mapper.py`, `opportunity_mapper.py` | Serialization; no change during audit | None |

