# PHASE 2 DUPLICATE INTELLIGENCE INVENTORY — Phase 2A

**Purpose:** One consolidated inventory of duplicate calculations (EV, probability,
risk, confidence, position sizing, capital requirement, allocation, quantity,
decision, market regime, brain score, signal generation).
**Status:** `VIOLATIONS FOUND` — two registry-owner contradictions (P0) and one
coexisting duplicate capital path (P1, orphaned). No duplicate **EV formula**
exists in production code.

---

## 1. INVENTORY TABLE

For each duplicate: OWNER / DUPLICATE / LAYER / FILE / FUNCTION / FORMULA-LOGIC /
CALLERS / RECOMMENDED_ACTION.

| # | Domain | Owner (canonical) | Duplicate | Layer | File / Function | Formula/Logic | Callers | Recommended Action |
|---|---|---|---|---|---|---|---|---|
| 1 | EV (registry) | `ENG.CAPITAL` / EVEngine | registry says `ENG.PROBABILITY` | 19 / GOV | `state_ownership_matrix.json` FIELD.OPPORTUNITY.EXPECTED.VALUE | write_owner=ENG.PROBABILITY (WRONG) | ownership_validator | **FIX_REGISTRY** |
| 2 | positionSize (registry) | Layer 19 PositionSizer `ENG.CAPITAL` | registry says `ENG.RISK` | 19 / GOV | `state_ownership_matrix.json` FIELD.RISK.POSITION.SIZE | write_owner=ENG.RISK (WRONG) | ownership_validator | **FIX_REGISTRY** |
| 3 | qty (registry) | Layer 19 `ENG.CAPITAL` | registry says `ENG.RISK` | 19 / GOV | `state_ownership_matrix.json` FIELD.OPPORTUNITY.QTY | write_owner=ENG.RISK (WRONG) | ownership_validator | **FIX_REGISTRY** |
| 4 | capitalRequired (registry) | Layer 19 `ENG.CAPITAL` | registry says `ENG.RISK` | 19 / GOV | `state_ownership_matrix.json` FIELD.OPPORTUNITY.CAPITAL.REQUIRED | write_owner=ENG.RISK (WRONG) | ownership_validator | **FIX_REGISTRY** |
| 5 | capital allocation (code) | Layer 19 `CapitalEngine`→`CapitalAllocator`/`PositionSizer`/`CapitalCompetition` | Layer 8 `capital_manager.CapitalManager` (stateful) | 8 vs 19 | `layer8_risk/capital_manager.py` | allocated_capital, daily_loss, open_exposure, max_exposure, available_capital, can_allocate/allocate/record_loss/reset_daily | none (not called from risk/execution) | **DEPRECATE** (after call-chain confirmed) or **DECIDE** |
| 6 | position sizing (code) | Layer 19 `PositionSizer.size` | Layer 8 `position_sizer.PositionSizer` (stub, no size) | 8 vs 19 | `layer8_risk/position_sizer.py` | `__init__` only | nothing (would be no-op) | **DELETE stub** / **WRAP** |
| 7 | market regime (registry) | `ENG.STRATEGY` | `FIELD.MARKET.REGIME` read by PROJECTION.MARKET_INTELLIGENCE | 17 | `state_ownership_matrix.json` | write_owner=ENG.STRATEGY (correct) | reader leaf | **KEEP** (no dup) |
| 8 | brain score | Layer 6 `brain_score_engine` | consumers read it, don't compute | 6 | `layer6_probability/brain_score_engine.py` | write_owner=ENG.BRAIN.AI (correct) | EV/prob consumers | **KEEP** (no dup) |
| 9 | probability | Layer 6 `ProbabilityEngine` | consumers (Signal, EV) read, don't recompute | 6 | `layer6_probability/probability_engine.py` | win_probability production | SignalEngine, EVEngine | **KEEP** (legit input) |
| 10 | risk | Layer 8 `RiskEngine` + Layer 19 CapitalEngine consume | no second risk engine writes capital | 8/19 | `layer8_risk/risk_engine.py`, `layer19_capital/capital_engine.py` | risk validates; capital computes | execution | **KEEP** (distinct concerns) |
| 11 | decision_state | Layer 19 EVEngine `_decide` | SignalEngine `signal.action` (BUY/SELL) is a SIGNAL not a decision_state | 7 vs 19 | `layer7_signals/signal_engine.py` | raw signal thresholds | pipeline | **KEEP_AS_RAW_SIGNAL** (document via ADR) |
| 12 | signal generation | Layer 7 SignalEngine | no duplicate; Layer 19 does not generate signals | 7 | `layer7_signals/signal_engine.py` | generate_signal | execution | **KEEP** |
| 13 | EV formula | Layer 19 EVEngine | no second EV implementation in code | 19 | `layer19_capital/ev_engine.py` | only occurrence in code | OpportunityAllocator, CapitalCompetition, OpportunitiesService | **KEEP** (single owner) |

---

## 2. KEY FINDINGS

1. **Registry-owner contradictions (P0)** — `#1..#4`: the governance
   `state_ownership_matrix.json` attributes `expectedValue`, `qty`,
   `positionSize`, `capitalRequired` to `ENG.PROBABILITY` / `ENG.RISK` when the
   code proves the single owner is Layer 19 (`ENG.CAPITAL`). This is a governance
   registry defect, not a code duplicate.
2. **Coexisting capital implementation (P1)** — `#5/#6`: Layer 8 has a stateful
   `CapitalManager` and a `PositionSizer` stub that collide with Layer 19 under the
   same container keys. At runtime Layer 19 overwrites; Layer 8 is orphaned (see
   RUNTIME_OWNERSHIP_AUDIT). **Do not delete until the call-chain is fully verified.**
3. **No duplicate EV formula in production code** — EV mathematics exist only in
   `EVEngine.compute_ev`. The "duplicates" found are registry metadata and a
   `signal.action` SIGNAL (not an EV/decision duplicate).
4. `SignalEngine` produces **RAW_SIGNAL**, not `decision_state`; the only producer
   of `decision_state` is EVEngine.

---

## 3. RECOMMENDED ACTIONS SUMMARY

| Action | Items | Severity |
|---|---|---|
| FIX_REGISTRY | #1, #2, #3, #4 → set write_owner to `ENG.CAPITAL` | P0 |
| DECIDE + DEPRECATE | #5 Layer 8 CapitalManager fate | P1 |
| DELETE/WRAP | #6 Layer 8 PositionSizer stub | P1 |
| KEEP | #7..#13 (no true code duplicate; distinct concerns / legit inputs) | n/a |
| ADD_VALIDATOR | #1..#4, #13 → `ev_ownership_validator`, `capital_ownership_validator` | P0/P3 |

---

## 4. DO NOT MODIFY YET

- `governance/machine/state_ownership_matrix.json` (fix after governance-reconciliation decision)
- `backend_v2/layer8_risk/capital_manager.py` (call-chain verification first)
- `backend_v2/layer8_risk/position_sizer.py` (Layer 8 import audit first)
- `backend_v2/core/lifecycle.py`, `core/dependencies.py` (DI wiring, decision first)
- `backend_v2/layer7_signals/signal_engine.py` (raw-signal ADR first)

