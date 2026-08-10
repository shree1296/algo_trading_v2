# PHASE 2B.3 — CAP-003 C2 P0 IMPLEMENTATION REPORT

## Status
**COMPLETE** — Clean, bootable runtime baseline enforcing the C2 single-capital-owner boundary.

## Objective
Fix the P0 bootstrap crash caused by the live-reachable broken `RiskRuntime`
(whose `__init__` calls `RiskEngine(capital_manager=...)` → `TypeError` because
`RiskEngine.__init__` only accepts `capital_engine=`), and remove the Layer 8
capital DI shadow so Layer 19 is the single capital authority.

## Root Cause
- `RiskRuntime.__init__` constructed `RiskEngine(capital_manager=...)`, but
  `RiskEngine.__init__` accepts `capital_engine=` only → `TypeError` at bootstrap.
- Layer 8 registered `capital_manager` and `position_sizer` DI keys before
  Layer 19, shadowing Layer 19's registrations (first-registration-wins),
  violating the C2 single-capital-owner boundary.

## Scope Adhered To
- Modified ONLY `backend_v2/core/lifecycle.py`, `backend_v2/core/application.py`,
  and the directly required test file `governance/tests/test_phase2a2_decision_validators.py`.
- NO broad cleanup, NO deprecation/deletion, NO governance validator strengthening.
- NO changes to Layer 19 capital math, RiskEngine, portfolio_service, API,
  frontend, DecisionTrace, DecisionState.
- NO adapter, NO `overwrite=True`, NO new mutable capital state.

## Changes Made

### 1. `backend_v2/core/lifecycle.py`
- **`_bootstrap_layer8`**: Removed the Layer 8 `capital_manager` and
  `position_sizer` DI registrations. Layer 8 now registers only the RISK
  authorities: `stop_loss_engine`, `risk_validator`, `risk_engine`
  (+ `_layer8_staged`). A comment documents Layer 19 as the single capital
  authority.
- **`_wire_layer5_pipeline`**: Removed the broken `RiskRuntime` wiring. The
  risk authority is now `RiskManager(risk_engine=risk_engine)` (correct kwarg).
  A comment documents why the broken `RiskRuntime` is excluded from the live
  graph.

### 2. `backend_v2/core/application.py`
- Removed the dead `capital_orchestrator` block (it was never registered;
  lookup always returned `None`). Fixed indentation (8 spaces inside `try:`).
  Replaced with a documenting comment.

### 3. `governance/tests/test_phase2a2_decision_validators.py`
- Updated `test_cap003_effective_owner_is_layer8` (which asserted the OLD
  incorrect Layer 8-owns-capital behavior) → now
  `test_cap003_effective_owner_is_layer19`, asserting:
  - Layer 8 does NOT register `capital_manager` / `position_sizer`.
  - Layer 19 registers `capital_manager` (single capital owner).
  - `RiskRuntime` is NOT in the live bootstrap graph; `RiskManager` is.
  - `CapitalEngine` carries `position_sizer`, `ev_engine`, `competition`.

## Verification / Test Results
- **Syntax**: `ast.parse` on `lifecycle.py` and `application.py` → SYNTAX OK.
- **Focused tests**: `test_phase2a2_decision_validators.py` +
  `test_phase0_validator_selfcheck.py` → **8 passed**.
- **Full governance suite**: `governance/tests` → **34 passed**.
- **DI/ownership static check**:
  - `layer8_risk.capital_manager` refs in lifecycle = **0** (shadow removed).
  - `layer19_capital.capital_manager` present in lifecycle.
  - `RiskRuntime` refs in lifecycle = only in the explanatory comment (not live-wired).
  - `RiskManager` is the live risk authority.

## Architectural State (Confirmed)
- **Layer 8** = RISK authority only (stop_loss_engine / risk_validator / risk_engine).
- **Layer 19** = SINGLE capital authority (capital_manager DI key).
- **DI policy**: `overwrite=False` (first-registration-wins); Layer 19's capital
  registrations are now the sole effective capital keys.
- **RiskRuntime** is present in the codebase but NOT wired into the live
  bootstrap graph → no P0 startup crash.

## Failure Classification Policy
The only failing test was the stale CAP-003 ownership assertion that encoded the
OLD (incorrect) Layer 8-owns-capital behavior. Root cause: the test asserted
removed behavior. Fix: updated the test to assert the corrected architecture.
No other failures; no runtime failures after the wiring correction.

## Future Governance Changes (recorded, NOT executed)
- Add/strengthen a `capital_ownership_validator` (CAP-003) to permanently
  enforce the Layer 19 single-capital-owner boundary (e.g., flag any Layer 8
  capital DI registration as a violation). Do NOT execute in this phase.

## Files Changed
- `backend_v2/core/lifecycle.py` (capital DI shadow removal + RiskRuntime wiring fix)
- `backend_v2/core/application.py` (dead capital_orchestrator block removal)
- `governance/tests/test_phase2a2_decision_validators.py` (CAP-003 ownership test update)

## Files NOT Changed (per scope)
- Layer 19 capital math (`capital_engine`, `capital_allocator`, `position_sizer`,
  `capital_competition`, `ev_engine`, etc.)
- `RiskEngine`, `RiskRuntime` (present but not live-wired), `portfolio_service`
- API routers, frontend, DecisionTrace, DecisionState
- Governance validators (no strengthening in this phase)
