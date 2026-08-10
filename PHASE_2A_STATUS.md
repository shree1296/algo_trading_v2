# PHASE 2A — CONSOLIDATED ARCHITECTURE AUDIT STATUS (VERIFIED)

**Scope:** Phase 2A (Backend Intelligence & Decision Integrity) — production
architecture audit. **Audit-first; no implementation performed in this pass.**
**Method:** Repo-wide scan + primary-source verification of every claim below.

---

## EXECUTIVE VERDICT

The Phase 2A audit is **COMPLETE and VERIFIED**. The four Phase 2A validators
are implemented, registered in the governance runner, and green
(`governance_runner` exit **0**; `34 passed`). EV ownership, decision ownership,
and DecisionTrace immutability are **PROVEN** from source. The single remaining
architectural defect is **CAP-003**: capital runtime ownership is unresolved —
Layer 8 wins the `capital_manager`/`position_sizer` DI keys (first-registration
wins) and the intended Layer 19 `capital_orchestrator` is never registered
(dead reference).

**Phase 2B is CONDITIONALLY READY (decision scope safe; capital scope blocked).**

---

## PHASE 2A STATUS

| Item | Status | Evidence |
|---|---|---|
| EV ownership | **PASS** | `layer19_capital/ev_engine.py` single owner of F_EV; `ExpectedValueResult` canonical typed output; `OpportunityAllocator`/`CapitalCompetition` consume (never recompute); validator green |
| Capital ownership | **PARTIAL / VIOLATION** | Layer 19 owns math, BUT Layer 8 `CapitalManager`+`PositionSizer`(stub) win DI keys; `capital_orchestrator` orphaned (CAP-003) — **P1 blocker** |
| Decision ownership | **PASS** | `EVEngine._decide` single FINAL producer of `decision_state`; `SignalEngine` = RAW_SIGNAL only; `CurrentDecisionService` = observer/display state-machine; validator green |
| DecisionState | **PASS** | Formal enum `DecisionState` EXISTS (ACCEPT/REJECT/WATCH/WAIT/EXIT/PARTIAL/SCALE_IN/SCALE_OUT); `from_legacy` maps TRADE→ACCEPT etc.; lifecycle states additive (Phase 2B) |
| DecisionTrace | **PARTIAL** | `DecisionTrace` frozen dataclass EXISTS, immutable, EVEngine producer; missing fields (identity/opportunity_id/symbol/confidence/EV/risk/capital/portfolio_context/outcome_reference) — **Phase 2B** |
| OpportunityAllocator | **PASS** | Orchestration/ranking only; consumes EV from EVEngine; ranks by EV; does NOT compute EV/probability/risk/confidence |
| CapitalCompetition | **PASS** | Functionally stateless; all state in constructor config; pure `compete()` evaluation → returns plan; uses `self._lock` only |
| EVRepository | **PASS** | Persistence-only: `save/recent/for_opportunity/count`; `history_stats` is aggregation only (no EV formula) |
| Duplicate intelligence | **VIOLATIONS FOUND** | No EV-formula duplicate (PROVEN). Violations: (1) two `CapitalManager` impls under one DI key; (2) Layer 8 `PositionSizer` stub shadows Layer 19 impl; (3) `capital_orchestrator` orphaned; (4) registry owner misattribution (P0) |
| Validator coverage | **PASS** | 4 Phase 2A validators implemented + registered in `governance_runner.py` + green (exit 0) |
| Test coverage | **PASS** | 34 governance tests pass; `test_phase2a2_decision_validators.py` present |

---

## 1. EV OWNERSHIP — PASS

**Canonical owner:** `backend_v2/layer19_capital/ev_engine.py::EVEngine`
**Canonical result contract:** `ExpectedValueResult` (`expected_value_models.py`)
**Formula:** `F_EV = (WinProb × AvgWin) − (LossProb × AvgLoss) − (Slippage + Fees)`, confidence-damped, emitted on 0-100 scale.

**Consumers (read-only, no recompute):**
- `OpportunityAllocator.rank_all` → `ev_engine.enrich(item)` (Single owner preserves `expected_value`/`expectedValue` keys)
- `CapitalCompetition.compete` → `ev_engine.compute_ev` + `enrich`
- `OpportunityAllocator.prioritize` → reuses `rank_all`
- `opportunities_service` / `opportunity_mapper` (read consumed order)

**Duplicate calculations:** **NONE detected** for EV/probability-reward. The
`rg` scan found no second EV formula. `EVRepository.history_stats` computes only
aggregates (win_rate/avg_win/avg_loss) from stored records — not EV.

---

## 2. CAPITAL OWNERSHIP — PARTIAL / VIOLATION (CAP-003)

**Verified DI conflict (from `lifecycle.py` + `dependency_container.py`):**
- `_bootstrap_layer8` (idx 8) registers `capital_manager` = Layer 8 `CapitalManager`
  and `position_sizer` = Layer 8 `PositionSizer` (stub) **first**.
- `_bootstrap_layer19` (idx 19) registers Layer 19 `capital_manager` — **IGNORED**
  (first-registration-wins, overwrite=False).
- `dependency_container.register(name, instance, overwrite=False)` — duplicate
  key → warning + ignore. `ServiceRegistry.register` same semantics.

**Effective runtime owners:**

| Component | Effective DI owner | Notes |
|---|---|---|
| `capital_manager` | Layer 8 `CapitalManager` | stateful: `can_allocate/available_capital/allocate/deallocate/record_loss/reset_daily` |
| `position_sizer` | Layer 8 `PositionSizer` **STUB** | no `size()`; Layer 19 full impl never DI-registered under this key |
| `capital_engine` | Layer 19 `CapitalEngine` | used by `RiskEngine` (L8) + `portfolio_service` (direct) |
| `opportunity_allocator` | Layer 19 | single owner of ranking order |
| `capital_orchestrator` | **NOT REGISTERED** | `application.py:242` `get("capital_orchestrator")` → None; **dead reference** |

**Independent capital paths (not DI):**
- `risk_runtime.py:24` constructs its own local Layer 8 `CapitalManager()`.
- `portfolio_service._capital_engine = CapitalEngine()` (direct, Layer 19).
- `capital_orchestrator` lazily resolves DI `capital_manager` (Layer 8) and
  calls `can_allocate`/`available_capital` — but is never initialized, so this
  path never runs.

**Consequence:** There are **multiple independent capital objects**. EV-authored
Layer 19 math is authoritative for the read-model, but the event-driven capital
gate (`CAPITAL_ALLOCATED_EVENT`/`CAPITAL_REJECTED_EVENT`) is dead because
`capital_orchestrator` never runs; `LIQUIDITY_APPROVED_EVENT` is instead handled
by `CurrentDecisionService` as a display transition.

**Recommended disposition (decision only, not implemented):** Option C —
explicit compatibility adapter/interface boundary preserving the Layer 8
interface while routing math to Layer 19. Requires Layer 19 to expose
`can_allocate()`/`available_capital`/`deallocate()`.

---

## 3. DECISION AUTHORITY — PASS

**Proven chain:**
- **RAW_SIGNAL producer:** `SignalEngine` (`signal_engine.py`) — produces
  `signal.action` (BUY/SELL/NEUTRAL); `confirmed` is an observability flag;
  does NOT write `decision_state`.
- **FINAL_DECISION producer:** `EVEngine._decide` → `DecisionState.from_legacy`
  → writes `decision_state` (sole writer).
- **Consumer/observer:** `CurrentDecisionService` — pure state machine; resolves
  NO capital manager, performs NO `can_allocate/allocate/deallocate/record_loss`,
  reads NO `available_capital`, computes NO EV. It only reflects published events
  for display (`_on_capital_allocated`/`_on_capital_rejected`).

**Findings:** Capital gate state transitions in `CurrentDecisionService` are
**effectively DEAD** at runtime because the only publisher
(`CapitalOrchestrator`) is never registered. `SignalEngine` embeds a
`decision_trace` dict in metadata as a serialization label — **NOT** the canonical
`DecisionTrace` artifact.

---

## 4. DECISIONSTATE — PASS

`layer19_capital/decision_trace.py::DecisionState` (str Enum) is the single
source of truth:
- Defined: ACCEPT, REJECT, WATCH, WAIT, EXIT, PARTIAL, SCALE_IN, SCALE_OUT.
- `from_legacy`: TRADE→ACCEPT, REJECT→REJECT, DELAY→WAIT, MONITOR/None→WATCH.
- Used: ACCEPT/REJECT/WAIT/WATCH are emitted; EXIT/PARTIAL/SCALE_IN/SCALE_OUT
  are additive lifecycle states not yet produced (Phase 2B).
- No random string constants; all consumers read `decision_state`.

---

## 5. DECISIONTRACE — PARTIAL (exists; thin)

`DecisionTrace` (`layer19_capital/decision_trace.py`) is a **frozen dataclass**,
immutable (PROVEN), produced once per evaluated opportunity by EVEngine.

**Field coverage vs target:**

| Field | Status |
|---|---|
| identity | MISSING (Phase 2B) |
| timestamp | EXISTS (`timestamp`) |
| opportunity_id | MISSING (Phase 2B) |
| strategy | MISSING (Phase 2B) |
| symbol | MISSING (Phase 2B) |
| market_context | MISSING (Phase 2B) |
| features | PARTIAL (`selected_features`) |
| probability | EXISTS |
| EV | EXISTS (`expected_value`) |
| risk | PARTIAL (`risk_score`) |
| confidence | MISSING (Phase 2B) |
| model_version | EXISTS (`model_version`) |
| decision_state | MISSING (Phase 2B) |
| reasoning | MISSING (Phase 2B) |
| allocation | PARTIAL (`allocation_rank`, `capital_score`) |
| capital_required | PARTIAL (`capital_score`) |
| portfolio_context | MISSING (Phase 2B) |
| decision_version | MISSING (Phase 2B) |
| outcome_reference | MISSING (Phase 2B) |

`DecisionTrace ≠ PredictionTrace` (Layer 16) — PROVEN different types
(stage-path trace vs decision artifact). Do NOT create a second DecisionTrace.

---

## 6. OPPORTUNITYALLOCATOR — PASS

`layer19_capital/opportunity_allocator.py`:
- Receives already-scored opportunities, enriches each with EV **via the EV
  Engine** (single owner), ranks by EV (confidence tie-break).
- Does **NOT** compute EV/probability/risk/confidence/brain score/market
  regime/features/signals/prediction.
- Correct orchestration/ranking component. `prioritize` reuses `rank_all` (top 5).

---

## 7. CAPITALCOMPETITION — PASS (stateless)

`layer19_capital/capital_competition.py`:
- All state is constructor configuration (`max_exposure_pct`,
  `max_per_sector_pct`, `max_per_trade_pct`, `total_capital`).
- No `self.previous_allocations`, `self.last_plan`, `self.cached_candidates`,
  `self.previous_plan`, or module/global mutable state.
- `compete()` is a pure evaluation: EV-enrich → filter negative-EV/reject →
  sort by EV → greedy-allocate → return plan. Uses `self._lock` for thread
  safety only.
- **Note:** creates its own `EVEngine()` (a consumer, not a second EV owner).

---

## 8. EVREPOSITORY — PASS (persistence-only)

`layer19_capital/ev_repository.py`:
- `save/recent/for_opportunity/count` — pure persistence.
- `history_stats()` — aggregation of stored records (win_rate/avg_win/avg_loss/
  positive_ev_ratio) for calibration; **does not compute EV**.
- No `calculate()/recalculate()/compute_ev()/calculate_ev()` methods. No
  domain mathematics. **PASS.**

---

## 9. DUPLICATE INTELLIGENCE INVENTORY — VIOLATIONS FOUND

| Duplicate | Owner | Duplicate | Layer | File | Action |
|---|---|---|---|---|---|
| Capital manager state | Layer 19 | Layer 8 stateful `CapitalManager` | 8/19 | `layer8_risk/capital_manager.py` | RESOLVE (CAP-003) |
| Position sizing impl | Layer 19 | Layer 8 stub registered under `position_sizer` | 8/19 | `layer8_risk/position_sizer.py` | RESOLVE (alias/remove) |
| Capital decision bridge | Layer 19 | `capital_orchestrator` orphaned (never registered) | 19 | `capital_orchestrator.py` | RESOLVE (register or remove) |
| Registry owner misattribution | Layer 19 (code) | `state_ownership_matrix.json` lists EV/qty/positionSize → ENG.PROBABILITY/ENG.RISK | GOV | `state_ownership_matrix.json` | RECONCILE (P0) |

**No EV-formula duplicate exists** (PROVEN). No second Decision model. No second
DecisionTrace.

---

## 10. VALIDATOR / TEST COVERAGE — PASS

**Governance runner** (`governance_runner.py`) imports and registers all 4
Phase 2A validators:
`ev_ownership_validator`, `capital_ownership_validator`,
`decision_ownership_validator`, `decision_trace_validator`.

**Verified:** `governance_runner exit code: 0`; `34 passed in 2.25s`.
All 4 are architectural guards (regex/registry scans), stdlib-only, no runtime
imports, no duplicated business math.

---

## 11. P0 BLOCKERS

1. **P0-1/P0-2** — Governance `state_ownership_matrix.json` misattributes
   `expectedValue`/`qty`/`positionSize`/`capitalRequired` owners (must be
   `ENG.CAPITAL`) contradicting the implemented Layer 19 single-owner
   architecture. (Registry stale vs code; code is authoritative.)

## 12. P1 REMEDIATION

1. **CAP-003** — Resolve Layer 8 `CapitalManager` + `PositionSizer` stub
   coexistence under the shared DI keys. Recommended: Option C (compatibility
   adapter/interface boundary) — Layer 19 exposes `can_allocate()`,
   `available_capital`, `deallocate()`.
2. **CAP-ORPHAN** — Register or remove the orphaned `capital_orchestrator`.
3. Guard single `capital_manager`/`position_sizer` registration with a DI
   singleton test + validator.

## 13. P2 (Phase 2B) PREREQUISITES

1. Extend `DecisionTrace` (add opportunity_id, symbol, confidence, reasoning,
   decision_state, decision_version, outcome_reference).
2. ADR for RAW_SIGNAL (SignalEngine) vs FINAL_DECISION (EVEngine) boundary.
3. Reconcile governance registries (DEC-004 FINAL owner, CAP-002 field naming).
4. Verify `signal.confirmed` role in the execution chain (currently NOT PROVEN).

## 14. EXACT FILES REQUIRING CHANGES (Phase 2B)

- `governance/machine/state_ownership_matrix.json` (P0)
- `governance/machine/canonical_data_dictionary.json` (P0, if owner metadata)
- `backend_v2/core/lifecycle.py` (CAP-003 DI resolution)
- `backend_v2/layer8_risk/capital_manager.py` (deprecate/document)
- `backend_v2/layer8_risk/position_sizer.py` (remove/alias)
- `backend_v2/layer19_capital/decision_trace.py` (P2-1 field expansion)
- `backend_v2/layer19_capital/expected_value_models.py` (P2-3)
- `backend_v2/layer19_capital/capital_manager.py` (add L8-compat methods)
- `backend_v2/layer19_capital/capital_orchestrator.py` (register or remove)

## 15. EXACT FILES THAT MUST NOT BE CHANGED (canonical owners)

- `backend_v2/layer19_capital/ev_engine.py` (EV owner)
- `backend_v2/layer19_capital/ev_repository.py` (persistence-only)
- `backend_v2/layer19_capital/opportunity_allocator.py` (orchestrator, correct)
- `backend_v2/layer19_capital/capital_competition.py` (stateless, correct)
- `backend_v2/layer19_capital/capital_allocator.py`, `position_sizer.py`,
  `capital_result.py`, `capital_engine.py` (Layer 19 owner)
- `backend_v2/services/opportunities_service.py`, `api/opportunity_mapper.py`,
  `api/opportunities_router.py` (consumers)
- `frontend/**` (no frontend changes by mandate)

## 16. RECOMMENDED NEXT CODING TASK

**Phase 2B (conditional)** — Capital scope first (CAP-003 disposition → Option C
compatibility adapter), then DecisionTrace field expansion + DecisionState
lifecycle producers, then governance registry reconciliation. Decision-scope
Phase 2B (DecisionTrace expansion) is safe to proceed concurrently with the
current frozen DecisionTrace.

**Do NOT begin Phase 2B capital work until CAP-003 disposition is decided.**
