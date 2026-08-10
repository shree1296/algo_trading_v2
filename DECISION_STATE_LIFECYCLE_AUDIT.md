# DECISION_STATE_LIFECYCLE_AUDIT — Phase 2B

**Scope:** Verify every `DecisionState` usage repo-wide and determine the real
producers of each of the 8 canonical states.
**Status:** `COMPLETE / VERIFIED`.

---

## 1. CANONICAL MODEL

`DecisionState` (`str, Enum`) in `backend_v2/layer19_capital/decision_trace.py`
is the single authoritative domain model. All 8 states are declared:

```
ACCEPT, REJECT, WATCH, WAIT, EXIT, PARTIAL, SCALE_IN, SCALE_OUT
```

`from_legacy` mapping (preserved, verified by tests):
`TRADE → ACCEPT`, `REJECT → REJECT`, `DELAY → WAIT`, `MONITOR/None/else → WATCH`.

---

## 2. WHERE EACH STATE IS PRODUCED

**The ONLY producer of `decision_state` is `EVEngine._decide`** (via
`EVEngine.compute_ev` → `DecisionState.from_legacy(decision)`). The legacy
`_decide` returns one of `TRADE / REJECT / DELAY / MONITOR`, which maps to the
canonical set.

### ACCEPT
- **Produced:** YES — `_decide` returns `"TRADE"` when EV ≥ `min_ev` and
  decision_score ≥ `min_decision_score` (positive EV, not high-risk, not
  rejected). Mapped via `from_legacy("TRADE")` → `ACCEPT`.
- **Consumed:** gates capital allocation; dashboard "AI Accepted".

### REJECT
- **Produced:** YES — `_decide` returns `"REJECT"` when blocked/rejected,
  high-risk, or negative EV. Mapped via `from_legacy("REJECT")` → `REJECT`.
- **Consumed:** filtered by `CapitalCompetition`; excluded from dashboard
  Accepted/Watching.

### WATCH
- **Produced:** YES — `compute_ev` returns `"MONITOR"` on the
  `INSUFFICIENT_DATA` path (missing/invalid payload, or probability/entry == 0).
  Mapped via `from_legacy("MONITOR")` → `WATCH`.
- **Consumed:** dashboard "AI Watching".

### WAIT
- **Produced:** YES — `_decide` returns `"DELAY"` when EV or decision_score is
  below threshold. Mapped via `from_legacy("DELAY")` → `WAIT`.
- **Consumed:** dashboard "AI Watching" (below-threshold wait).

### EXIT
- **Produced:** NO — declared in the enum but **no legitimate producer exists**.
- **Classification:** `DEFINED / NOT YET PRODUCED`.

### PARTIAL
- **Produced:** NO — declared but **no producer exists**.
- **Classification:** `DEFINED / NOT YET PRODUCED`.

### SCALE_IN
- **Produced:** NO — declared but **no producer exists**.
- **Classification:** `DEFINED / NOT YET PRODUCED`.

### SCALE_OUT
- **Produced:** NO — declared but **no producer exists**.
- **Classification:** `DEFINED / NOT YET PRODUCED`.

---

## 3. USAGE MATRIX

| State | Declared | Produced | Producer | Consumed | Classification |
|---|---|---|---|---|---|
| ACCEPT | ✅ | ✅ | EVEngine._decide (TRADE) | capital gate / dashboard | PRODUCED |
| REJECT | ✅ | ✅ | EVEngine._decide (REJECT) | CapitalCompetition / dashboard | PRODUCED |
| WATCH | ✅ | ✅ | EVEngine (MONITOR, INSUFFICIENT_DATA) | dashboard | PRODUCED |
| WAIT | ✅ | ✅ | EVEngine._decide (DELAY) | dashboard | PRODUCED |
| EXIT | ✅ | ❌ | — | none | DEFINED / NOT YET PRODUCED |
| PARTIAL | ✅ | ❌ | — | none | DEFINED / NOT YET PRODUCED |
| SCALE_IN | ✅ | ❌ | — | none | DEFINED / NOT YET PRODUCED |
| SCALE_OUT | ✅ | ❌ | — | none | DEFINED / NOT YET PRODUCED |

**Signal vs Decision:** `SignalEngine` produces `signal.action`
(BUY/SELL/NEUTRAL) — a RAW_SIGNAL, not a `DecisionState`. It does NOT write
`decision_state`. `CurrentDecisionService` is an observer/display state machine
and does not produce `DecisionState`.

---

## 4. VERIFICATION EVIDENCE

- `rg` scan of `decision_state|DecisionState` across `backend_v2` shows the
  **only** `DecisionState.from_legacy` + `decision_state` writes are in
  `ev_engine.py` and `expected_value_models.py` (the canonical path).
- `decision_ownership_validator` (DEC-001/002/003) and
  `decision_trace_validator` (TRACE-003) confirm EVEngine is the sole final
  decision producer and SignalEngine does not write decision_state.
- Governance `decision_registry.json` declares `DECISION.FINAL.DECISION`
  owner `ENG.CAPITAL`; `canonical_data_dictionary.json` /
  `state_ownership_matrix.json` declare `FIELD.DECISION.STATE` owner
  `ENG.CAPITAL`.

---

## 5. IMPORTANT — NO FABRICATED LIFECYCLE PRODUCERS

Per the instruction, EXIT/PARTIAL/SCALE_IN/SCALE_OUT are **NOT** given a
fabricated producer. They are documented as `DEFINED / NOT YET PRODUCED`. This
is the correct disposition — these are domain states with no legitimate runtime
producer yet (they would come from a future position-lifecycle manager, e.g.
Layer 9, which is out of Phase 2B scope).

---

## VERDICT

- ONE canonical `DecisionState` authority: `DecisionState` enum.
- ONE final decision producer: `EVEngine._decide`.
- Produced set: `{ACCEPT, REJECT, WATCH, WAIT}`.
- Not-yet-produced set: `{EXIT, PARTIAL, SCALE_IN, SCALE_OUT}` (documented,
  not fabricated).
