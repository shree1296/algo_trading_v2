# Phase 2A.2 — Decision/Capital Ownership Validators (Audit Stage)

Tracking file for the Phase 2A.2 audit ∧ validator work. This stage corrects
the Phase 2A.1 conclusion (CAP-003) and adds enforceable governance checks for
decision ownership and decision-trace integrity.

## Status Legend
- [x] DONE
- [ ] PENDING
- [~] IN PROGRESS

---

## 1. CAP-003 Correction (DI Effective Owner)
- [x] Verify `DependencyContainer.register()` default is `overwrite=False`.
      → Confirmed: first-registration-wins. Duplicate later registration is
      silently ignored (logged warning only).
- [x] Confirm bootstrap order: Layer 8 (idx 8) registers `capital_manager` /
      `position_sizer` before Layer 19 (idx 19).
      → Confirmed in `backend_v2/core/lifecycle.py`.
- [x] Establish effective runtime owner:
      → `capital_manager` = **Layer 8's stateful CapitalManager** (Layer 19
      duplicate registration is IGNORED).
      → `position_sizer`   = **Layer 8's stub** (Layer 19 full `size()` is
      NEVER registered in DI).
- [x] Prove Layer 8 interface dependency:
      → `capital_orchestrator.py` calls `capital_manager.can_allocate(...)`
      and reads `.available_capital` — only present on Layer 8 impl.
      → Falls back to `layer8_risk.capital_manager` on resolution failure.
- [x] CORRECT the Phase 2A.1 "Layer 19 wins" over-simplification.

## 2. Decision Domain Findings
- [x] decision_registry spans engines; NONE is the FINAL decision owner.
      → DEC-004 registry gap (WARNING, non-blocking).
- [x] SignalEngine produces RAW_SIGNAL (`signal.action` BUY/SELL/NEUTRAL),
      sets `confirmed=True` observability metadata; does NOT set
      `decision_state`, does NOT compute EV.
- [x] CurrentDecisionService = display/state-machine owner (persistence +
      display), never computes EV/decision.
- [x] EVEngine._decide = sole FINAL_DECISION producer via
      `DecisionState.from_legacy`.

## 3. Validators Created
- [x] `governance/validators/decision_ownership_validator.py`
      - DEC-001 canonical producer intact
      - DEC-002 SignalEngine is RAW_SIGNAL-only
      - DEC-003 duplicate decision_state writer detection
      - DEC-004 registry final-owner gap (WARNING)
- [x] `governance/validators/decision_trace_validator.py`
      - TRACE-001 pure observation (no compute)
      - TRACE-002 frozen (immutable)
      - TRACE-003 no decision_state mutation
      - TRACE-004 SignalEngine 'decision_trace' metadata label note
- [x] Registered both in `governance/validators/governance_runner.py`
- [x] Added both to `test_phase0_validator_selfcheck.py`; fixed indentation
      error on `report = ValidationReport()`.

## 4. Tests
- [x] `test_phase2a2_decision_validators.py` created:
      - clean-tree zero ERROR
      - canonical producer intact
      - duplicate writer detected (WARNING)
      - trace frozen/observation-only
      - CAP-003 Layer 8 effective owner proof
- [x] All governance tests pass:
      `python -m pytest governance/tests -q` — 8 passed for selfcheck+2A.2.
- [x] Governance runner exits 0:
      `python -m governance.validators.governance_runner`

## 5. Remaining (deferred to Phase 2B)
- [ ] Decide Layer 19 vs Layer 8 capital_manager resolution policy
      (recommend: register Layer 19 with `overwrite=True` in a single
      disabled-by-default step, back by audit) — NOT part of 2A.2.
- [ ] Possibly add a CAP-003 explicit validator once the ownership resolution
      policy is chosen (out of scope for this audit stage).

