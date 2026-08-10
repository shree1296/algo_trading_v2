# EV OWNERSHIP AUDIT — Phase 2A

**Owner of this audit:** Phase 2A (Backend Intelligence & Decision Integrity)
**Scope:** Repository-wide search for expected-value mathematics and its consumers.
**Method:** Source-level proof. Every finding cites file + line + class/function.
**Status:** `PARTIAL` — one canonical owner exists, but the governance registry
declares the wrong owner and there are adjacent decision-producing points.

---

## 1. CANONICAL OWNER (LEGITIMATE_OWNER)

**Owner:** `EVEngine`

| Evidence | Detail |
|---|---|
| File | `backend_v2/layer19_capital/ev_engine.py` |
| Class | `EVEngine` |
| Function | `compute_ev(self, payload) -> ExpectedValueResult` (line 69) |
| Result | `ExpectedValueResult` (typed canonical contract) |
| Formula | `EV = (WinProbability x AverageWin) - (LossProbability x AverageLoss) - (Slippage + Fees)`, then confidence-dampened `ev *= (0.5 + confidence/200)`, emitted on 0-100 scale |
| Formula ID | `F_EV` |

**Result contract owner:**

| Evidence | Detail |
|---|---|
| File | `backend_v2/layer19_capital/expected_value_models.py` |
| Class | `ExpectedValueResult` (dataclass) |
| Fields | `ev`, `ev_decimal`, `expected_value`, `win_probability`, `loss_probability`, `average_win`, `average_loss`, `slippage_estimate`, `fees_estimate`, `confidence_dampening`, `decision_score`, `decision`, `reasoning`, `decision_state`, `decision_trace`, `opportunity_id`, `symbol`, `formula_id="F_EV"` |
| Note | `__post_init__` derives `decision_state` from legacy `decision` (line ~129) |

---

## 2. TARGET ARCHITECTURE

```
EVEngine  (backend_v2/layer19_capital/ev_engine.py::EVEngine.compute_ev)
    │
    ▼
ExpectedValueResult  (backend_v2/layer19_capital/expected_value_models.py)
    │
    └─► consumers READ, never recompute
```

---

## 3. ALL CONSUMERS (LEGITIMATE_CONSUMER)

These read EV, they do not recreate the mathematics:

| # | File | Class/Function | Usage | Layer |
|---|---|---|---|---|
| C1 | `backend_v2/layer19_capital/opportunity_allocator.py` | `OpportunityAllocator.rank_all` (line 42) | calls `ev_engine.enrich(item)` (line 60); sorts by `expected_value` (line 64) | 19 |
| C2 | `backend_v2/layer19_capital/capital_competition.py` | `CapitalCompetition.compete` (line 53) | calls `ev_engine.compute_ev(item)` + `ev_engine.enrich(item)` (lines 94-95); filters & ranks by EV | 19 |
| C3 | `backend_v2/layer19_capital/capital_engine.py` | `CapitalEngine` | wires `ev_engine = EVEngine()` (line 60) | 19 |
| C4 | `backend_v2/services/opportunities_service.py` | `OpportunitiesService` (line 459) | `ranked = self._allocator.rank_all(...)` — consumes allocator EV rank | 19/API |
| C5 | `backend_v2/api/opportunities_router.py` | route | invokes OpportunitiesService | API |
| C6 | `backend_v2/api/opportunity_mapper.py` | mapper | serializes `expectedValue`/`rank` outputs | API |
| C7 | `backend_v2/layer16_explainability/` | ExplainabilityEngine | consumes EV/result (declared) | 16 |

**Consumer classification:** All above are `LEGITIMATE_CONSUMER`. None recompute EV.
`OpportunityAllocator`, `CapitalCompetition`, `CapitalEngine`, and
`OpportunitiesService` all read `ExpectedValueResult` / EV fields only.

---

## 4. DUPLICATE CALCULATIONS / ADJACENT EV-LIKE MATHEMATICS

### D1 — Probability (LEGITIMATE_INPUT, NOT EV)

| | |
|---|---|
| File | `backend_v2/layer6_probability/probability_engine.py`, `scoring_engine.py`, `confidence_engine.py`, `brain_score_engine.py` |
| What | Produces `probability`, `confidence`, `brain_score` — upstream INPUTS to EV |
| Classification | `LEGITIMATE_OWNER` for probability/confidence, **NOT** an EV duplicate |
| Why not EV | These produce win-probability, not expectancy; EV consumes them |

### D2 — SignalEngine entry/exit decision (RAW_SIGNAL / INTERMEDIATE_DECISION)

| | |
|---|---|
| File | `backend_v2/layer7_signals/signal_engine.py` |
| Class/Function | `SignalEngine._generate_trade_signal` (line ~93) |
| Formula | Builds `entry`/`exit` signal from `win_probability`, `brain_score`, `confidence` thresholds |
| Classification | `RAW_SIGNAL` / `INTERMEDIATE_DECISION` — a **decision-producing point separate from EV** (see DECISION_OWNERSHIP_AUDIT) |
| Relation to EV | Does NOT compute EV; consumes raw probability to emit BUY/SELL/NEUTRAL signal |

### D3 — RiskEngine capital consumption (LEGITIMATE_CONSUMER of Layer 19 result)

| | |
|---|---|
| File | `backend_v2/layer8_risk/risk_engine.py` |
| Class | `RiskEngine` references `self.capital_engine` |
| What | Consumes `CapitalAllocationResult` from `CapitalEngine` (Layer 19) |
| Classification | `LEGITIMATE_CONSUMER` (validates capital; does not compute EV) |

### D4 — Governance state_ownership_matrix JSON (WRONG OWNER — VIOLATION)

| | |
|---|---|
| File | `governance/machine/state_ownership_matrix.json` line 20 |
| Record | `FIELD.OPPORTUNITY.EXPECTED.VALUE` → `write_owner: "ENG.PROBABILITY"` |
| Code truth | `write_owner` must be `ENG.CAPITAL` (Layer 19 EVEngine) |
| Classification | `WRONG_OWNER` — **P0 VARCHAR** |

**This is the single most important EV finding.** The authoritative architecture
registry attributes `expectedValue` to the Probability engine (`ENG.PROBABILITY`),
but the code proves EV is owned solely by Layer 19 (`EVEngine`, `ENG.CAPITAL`).
If a validator enforced the registry as-is it would enforce the WRONG architecture.

---

## 5. PERSISTENCE / SERIALIZATION / DISPLAY / TEST (classified)

| Type | Location | Detail |
|---|---|---|
| PERSISTENCE_FIELD | `backend_v2/layer19_capital/ev_repository.py` | stores `to_dict()` EV records (append-only) |
| API_SERIALIZATION | `backend_v2/api/opportunity_mapper.py`; `expected_value_models.py::ExpectedValueResult.to_dict` | serializes `expectedValue` (camel) + `decision_state` |
| DISPLAY_ONLY | `backend_v2/engines/adapters/probability_adapter.py` | passes `expected_value` through for display/contract, does not compute |
| TEST_FIXTURE | `backend_v2/tests/test_layer19_capital.py`; `backend_v2/tests/priority6_failure/test_capital_portfolio_failures.py` | reference `EVEngine`/EV fields |

---

## 6. VIOLATIONS SUMMARY

| # | Severity | Violation | Evidence |
|---|---|---|---|
| V1 | P0 | Governance registry attributes `expectedValue.write_owner = ENG.PROBABILITY`, contradicting code owner `ENG.CAPITAL` | `state_ownership_matrix.json:20` vs `ev_engine.py:69` |
| V2 | P2 | `ExpectedValueResult.to_dict()` (line ~150) omits the legacy `decision` field from API but the codebase still carries `decision` internally — dual vocabulary (`decision` vs `decision_state`) is a decision-state fragmentation risk | `expected_value_models.py` `__post_init__` + `decision_trace.py` |
| V3 | P2 | No architecture validator asserts "only EVEngine computes EV" (see VALIDATOR_PLAN) | absence |

**No duplicate EV formula was found in production code.** The EV mathematics live
only in `EVEngine.compute_ev`. All other EV/expectancy references are consumers,
upstream probability inputs, or registry metadata.

---

## 7. RECOMMENDED REMEDIATION (audit-only; do not modify yet)

1. **P0** — Reconcile `state_ownership_matrix.json:20` to set
   `FIELD.OPPORTUNITY.EXPECTED.VALUE.write_owner = "ENG.CAPITAL"` (and add
   `ENG.CAPITAL` to read_owners subset) — **only after** confirming code-backed
   ownership is authoritative (see `PHASE_2A_REMEDIATION_PLAN.md`, Phase 2A.1).
2. **P1** — Add `ev_ownership_validator.py` to permanently enforce
   "EV is writable only by ENG.CAPITAL / EVEngine" (see VALIDATOR_PLAN).
3. **P2** — Decide whether `SignalEngine` BUY/SELL is the RAW_SIGNAL feeding the
   FINAL decision or a competing decision authority (see DECISION_OWNERSHIP_AUDIT).

**Files requiring modification (later phase):**
- `governance/machine/state_ownership_matrix.json`
- (new) `governance/validators/ev_ownership_validator.py`

**Files that should NOT be modified:**
- `backend_v2/layer19_capital/ev_engine.py`
- `backend_v2/layer19_capital/expected_value_models.py`
- `backend_v2/layer19_capital/ev_repository.py`
- `backend_v2/services/opportunities_service.py`
- `backend_v2/api/opportunities_router.py`, `opportunity_mapper.py`

---

## DO NOT MODIFY YET

| File | Reason | Dependency / Required Preceding Decision |
|---|---|---|
| `ev_engine.py`, `expected_value_models.py`, `ev_repository.py` | Canonical EV owner already correct in code | None — leave intact |
| `state_ownership_matrix.json` | Will be corrected, but only after governance reconciliation (Phase 2A.1) decides authoritative source of truth | Requires decision: "code-backed Layer 19 is authoritative" |
| `layer7_signals/signal_engine.py` | EV-adjacent decision point; must be classified (RAW_SIGNAL vs FINAL) before any change | Requires DECISION_OWNERSHIP resolution |
| `opportunities_service.py` | Working consumer; no change during audit | None |

