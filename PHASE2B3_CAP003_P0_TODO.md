# PHASE 2B.3 — CAP-003 C2 P0 CORRECTION & CONTROLLED IMPLEMENTATION

## Objective
Establish a clean, bootable runtime baseline enforcing C2 single-capital-owner
boundary. Fix the P0 bootstrap crash from the live-reachable broken `RiskRuntime`
and remove the Layer 8 capital DI shadow. **NO broad cleanup yet.**

## Approved Scope
- Modify ONLY `lifecycle.py` and `application.py` (+ a directly required test file).
- Do NOT deprecate/delete files yet.
- Do NOT strengthen governance validators yet.
- Do NOT modify Layer 19 capital math, RiskEngine, portfolio_service, API, frontend,
  DecisionTrace, DecisionState.
- No adapter, no `overwrite=True`, no new mutable capital state.

## Status: **COMPLETE** ✅
All 14 steps done. Full governance suite: **34 passed**. Backend bootable without
RiskRuntime construction / TypeError.

## Steps
- [x] STEP 1 — Re-verify source (risk_engine, DI container, lifecycle, application)
- [x] STEP 2 — Determine Layer 19 DI registrations (capital_manager -> L19; position_sizer internal-only)
- [x] STEP 3 — Edit lifecycle.py:
  - [x] Remove L8 `capital_manager` DI registration in `_bootstrap_layer8`
  - [x] Remove L8 `position_sizer` stub DI registration in `_bootstrap_layer8`
  - [x] Remove broken `RiskRuntime` wiring in `_wire_layer5_pipeline` (keep RiskManager)
- [x] STEP 4 — Edit application.py: remove dead `capital_orchestrator` block
- [x] STEP 5 — Bootstrap validation (no RiskRuntime construction, no TypeError)
- [x] STEP 6 — DI validation (capital_manager -> Layer 19)
- [x] STEP 7 — Capital event verification (classify occurrences)
- [x] STEP 8 — Risk runtime verification (present but not live-wired)
- [x] STEP 9 — Testing (governance, focused, full suite)
  - [x] Focused: governance/tests/test_phase2a2_decision_validators.py +
        test_phase0_validator_selfcheck.py → **8 passed**
  - [x] Full governance suite: governance/tests → **34 passed**
  - [x] Updated `test_cap003_effective_owner_is_layer8` → now
        `test_cap003_effective_owner_is_layer19` asserting Layer 8 does NOT
        register capital keys and Layer 19 is the single capital owner.
- [x] STEP 10 — Failure classification policy
  - The only failing test was the stale CAP-003 ownership assertion that encoded
    the OLD (incorrect) Layer 8-owns-capital behavior. Root cause: test asserted
    removed behavior. Fix: updated test to assert corrected architecture.
    No other failures; no runtime failures after the wiring correction.
- [x] STEP 11 — Record future governance changes (do NOT execute)
  - Future: add/strengthen a capital_ownership_validator (CAP-003) to enforce the
    Layer 19 single-capital-owner boundary permanently. Do NOT execute now.
- [x] STEP 12 — Confirm architectural state
  - Layer 8 = RISK authority only; registers stop_loss_engine / risk_validator /
    risk_engine only.
  - Layer 19 = SINGLE capital authority; registers capital_manager (DI key).
  - `layer8_risk.capital_manager` refs in lifecycle = 0 (shadow removed).
  - RiskRuntime is NOT in the live bootstrap graph (only in explanatory comment);
    RiskManager(risk_engine=...) is the risk authority.
  - `layer19_capital.capital_manager` present in lifecycle.
- [x] STEP 13 — Create PHASE2B3_CAP003_P0_IMPLEMENTATION_REPORT.md
- [x] STEP 14 — Git diff audit
  - Changes confined to: `backend_v2/core/lifecycle.py`,
    `backend_v2/core/application.py`,
    `governance/tests/test_phase2a2_decision_validators.py`,
    `PHASE2B3_CAP003_P0_TODO.md`,
    `PHASE2B3_CAP003_P0_IMPLEMENTATION_REPORT.md`.
  - No changes to Layer 19 capital math, RiskEngine, portfolio_service, API,
    frontend, DecisionTrace, DecisionState, or governance validators.
