# CAPITAL OWNERSHIP AUDIT — Phase 2A

**Scope:** Who owns capital calculations in Layers 6, 7, 8, 17, 18, 19 and
supporting modules. Goal is to *prove* ownership from code, not assume it.
**Status:** `PARTIAL` — Layer 19 is the canonical allocation owner, but a legacy
Layer 8 stateful CapitalManager coexists and the governance registry misattributes
capital fields to Layer 8.

---

## 1. CANONICAL OWNER

**Owner:** Layer 19 (`CapitalEngine` → `CapitalAllocator` + `PositionSizer` + `CapitalCompetition`)

| Artifact | Class | Function | File | Layer |
|---|---|---|---|---|
| Allocation % / max_exposure / available | `CapitalAllocator` | `allocate(...) -> CapitalAllocationResult` (line ~46) | `backend_v2/layer19_capital/capital_allocator.py` | 19 |
| Position sizing (qty) / capital_deployed / risk_reward | `PositionSizer` | `size(...)` (line ~39) | `backend_v2/layer19_capital/position_sizer.py` | 19 |
| Portfolio-wide allocation | `CapitalCompetition` | `compete(...)` (line 53) | `backend_v2/layer19_capital/capital_competition.py` | 19 |
| Orchestration | `CapitalEngine` | `allocate(...)` (line ~90), `process(...)`, `compete(...)` (line 286) | `backend_v2/layer19_capital/capital_engine.py` | 19 |
| Typed contract | `CapitalAllocationResult` | (frozen dataclass) | `backend_v2/layer19_capital/capital_result.py` | 19 |
| Entry/state manager | `CapitalManager` | `allocate()`, `optimize()`, `max_exposure` | `backend_v2/layer19_capital/capital_manager.py` | 19 |

**Layer 19 genuinely owns** `capital_required`, `position_size(quantity)`,
`quantity/qty`, `allocation`, capital competition, portfolio constraints
(exposure/sector/per-trade ceilings), and risk-budget sizing. Evidence:
- `CapitalCompetition.compete` sets `item["capital"]`, `item["capital_percent"]`,
  `priority`, and enforces `max_exposure_pct` / `max_per_sector_pct` /
  `max_per_trade_pct` (lines 108-134 of `capital_competition.py`).
- `PositionSizer.size` returns `position_size` (QUANTITY), `capital_deployed`,
  `qty`, `risk_per_trade_pct` (line ~39).
- `capital_result.py` `to_dict()` + `without_details()` defines the canonical
  crossing contract; `capital_engine._assert_*_invariants` enforce exposure
  discipline (lines ~159-220).

---

## 2. LEGITIMATE_INPUT / LEGITIMATE_CONSUMER

| # | File | Class/Function | Role | Layer |
|---|---|---|---|---|
| I1 | `backend_v2/layer8_risk/risk_engine.py` | `RiskEngine` consumes `self.capital_engine` | Reads `CapitalAllocationResult`, validates, does NOT compute capital | 8 |
| I2 | `backend_v2/services/portfolio_service.py` | PortfolioService | consumes/forwards capital position/summary for API | API |
| I3 | `backend_v2/api/portfolio_mapper.py` | mapper | serializes capital/allocation for the frontend | API |
| I4 | `backend_v2/core/dependencies.py:1195` | imports `CapitalAllocator`, `KellyOptimizer`... | DI wiring (Layer 19 imports) | 19 |
| I5 | `backend_v2/services/opportunities_service.py` | `OpportunitiesService` | reads `expectedValue`/`rank` (EV), not capital allocation | 19/API |

All are `LEGITIMATE_CONSUMER` or `LEGITIMATE_INPUT`. None recalculate capital.

---

## 3. DUPLICATE / LEGACY CAPITAL IMPLEMENTATION — Layer 8

### D1 — layer8_risk.CapitalManager (LEGACY_INSTANTIATED, RUNTIME-ORPHANED)

| | |
|---|---|
| File | `backend_v2/layer8_risk/capital_manager.py` |
| Class | `CapitalManager` (line 6) |
| State | `allocated_capital`, `daily_loss`, `open_exposure`, `_position_count` (lines 33-37) |
| Mutators | `allocate()` line 83, `deallocate()` line 89, `record_loss()` line 95, `reset_daily()` line 100, `can_allocate()` line 111 |
| Computed | `max_exposure` line 55, `available_capital` line 60, `reserved_margin` line 47 |

This is a **full stateful capital-tracking implementation** (position accounting,
daily-loss circuit breaker, exposure tracking) — semantically an *active* risk
accounting component, NOT a stub.

### D2 — layer8_risk.PositionSizer (LEGACY / STUB)

| | |
|---|---|
| File | `backend_v2/layer8_risk/position_sizer.py` |
| Class | `PositionSizer` |
| Body | Only `__init__(self, risk_per_trade=0.02)` — **NO `size()` method** |
| Classification | `DEPRECATED` / stub; duplicate *symbol* only |

### Runtime resolution (confirmed in PHASE_2_RUNTIME_OWNERSHIP_AUDIT)

- `lifecycle.py:_bootstrap_layer8` (line 646) imports
  `layer8_risk.capital_manager.CapitalManager` and `layer8_risk.position_sizer.PositionSizer`,
  instantiates `CapitalManager()` (line 654), registers under key `"capital_manager"`.
- `lifecycle.py:_bootstrap_layer19` (line 1187) imports `layer19_capital.CapitalManager`,
  instantiates `manager = CapitalManager(...)` (line 1213), registers under the **SAME**
  key `"capital_manager"` (overwrites Layer 8's registration).
- The grep for `can_allocate`/`capital_manager.allocate` in
  `risk_engine.py` / `layer9_execution` returned **no calls** (no matches).

**Conclusion:** Layer 8 `CapitalManager` is instantiated and registered, then
**overwritten by Layer 19** in the dependency container. Its state mutators are not
invoked from risk_engine or execution. It does **not** reach live execution → classify
as `LEGACY_INSTANTIATED / RUNTIME-ORPHANED`, **not** an active duplicate capital path.

---

## 4. VIOLATIONS

| # | Severity | Violation | Evidence |
|---|---|---|---|
| C1 | P0 | Governance `state_ownership_matrix.json` attributes `capitalRequired`→`ENG.RISK`, `qty`→`ENG.RISK`, `positionSize`→`ENG.RISK`, `capitalAllocated`→`ENG.CAPITAL`. Code proves position sizing/quantity/capital requirement are owned by Layer 19 (`ENG.CAPITAL`), NOT Layer 8 (`ENG.RISK`) | lines 21, 22, 26, 32 of `state_ownership_matrix.json` vs `layer19_capital/position_sizer.py`, `capital_allocator.py`, `capital_result.py` |
| C2 | P1 | Two `CapitalManager` classes coexist (Layer 8 + Layer 19) under the same container key; Layer 19 overwrites | `lifecycle.py:646` + `lifecycle.py:1213` |
| C3 | P1 | `layer8_risk/position_sizer.py` is a duplicate **symbol** with no implementation — a stub | `layer8_risk/position_sizer.py` (empty body) |
| C4 | P2 | Layer 19 `CapitalManager` doesn't receive `max_capital`/`max_exposure_pct` in `_bootstrap_layer19` (uses defaults) | `lifecycle.py:1213` `CapitalManager(repository=..., engine=engine)` — no max_capital |

---

## 5. ESTABLISHED OWNERSHIP MATRIX

| Field | Code Owner (proven) | Registry Owner (declared) | Mismatch |
|---|---|---|---|
| `capitalRequired` | Layer 19 (`ENG.CAPITAL`) | `ENG.RISK` | **YES — P0** |
| `qty` (quantity) | Layer 19 `PositionSizer` (`ENG.CAPITAL`) | `ENG.RISK` | **YES — P0** |
| `positionSize` | Layer 19 `PositionSizer` (`ENG.CAPITAL`) | `ENG.RISK` | **YES — P0** |
| `capitalAllocated` | Layer 19 (`ENG.CAPITAL`) | `ENG.CAPITAL` | no |
| `riskBudgetUsed` | Layer 19 (`ENG.CAPITAL`) | `ENG.CAPITAL` | no |

---

## 6. RECOMMENDED REMEDIATION (audit-only)

1. **P0** — Reconcile `state_ownership_matrix.json` so capital/qty/positionSize
   write_owner = `ENG.CAPITAL` (Layer 19). Requires governance reconciliation
   (Phase 2A.1) after confirming code is authoritative.
2. **P1** — Determine the fate of `layer8_risk.CapitalManager`: it is runtime-orphaned.
   Either deprecate/remove from `_bootstrap_layer8` OR document it as the live-state
   position-accounting owner (a required-domain-state question). **Do not remove until
   the call chain is fully verified** (see RUNTIME_OWNERSHIP_AUDIT).
3. **P1** — Remove the duplicate stub `layer8_risk/position_sizer.py` (or alias to Layer 19)
   once Layer 8 no longer imports it.
4. **P3** — Add `capital_ownership_validator.py`.

---

## DO NOT MODIFY YET

| File | Reason | Dependency / Preceding Decision |
|---|---|---|
| `backend_v2/layer19_capital/*` | Canonical capital owner; leave intact | None |
| `backend_v2/layer8_risk/capital_manager.py` | Runtime-orphaned but not conclusively safe to delete; must complete call-chain trace first | Requires RUNTIME_OWNERSHIP decision |
| `backend_v2/layer8_risk/position_sizer.py` | Stub, but removal changes Layer 8 imports | Requires Layer 8 wiring audit |
| `backend_v2/core/lifecycle.py` (lines 646-660, 1187-1213) | Active wiring; changing it alters DI | Requires Phase 2A.2 decision |
| `backend_v2/core/dependencies.py:1279` | Active DI path | Requires Phase 2A.2 decision |
| `governance/machine/state_ownership_matrix.json` | Governance reconciliation phase | Requires "code is authoritative" decision |

