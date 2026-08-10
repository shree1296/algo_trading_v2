# S1.4 — Layer 19 Capital Ownership Fix (Implementation Tracker)

Architecture frozen (Phase 0 complete). Phase 1 Production Stabilization Sprint.
Strategy: Layer 19 owns ALL capital allocation/sizing; Layer 8 RiskEngine only consumes/validates.
Rule: Never fabricate values — value=None + calculation_status when inputs unavailable.

## Approved reviewer refinements (Option C — full migration)
- [x] CapitalAllocationResult immutable: @dataclass(frozen=True, slots=True)
- [x] Versioned contract: version = "1.0"
- [x] RiskEngine merge via **allocation.to_dict() (no manual field copies)
- [ ] **NEW** Add `capital_deployed` (monetary notional) to CapitalAllocationResult
- [ ] **NEW** `position_size` becomes QUANTITY (units); `capital_deployed` = quantity × entry
- [ ] **NEW** Clamp `capital_deployed = min(calculated, allocated_capital, remaining_exposure)`
- [ ] **NEW** Add architectural assertions inside CapitalEngine.allocate()
- [x] Validator status-driven (SUCCESS / UNAVAILABLE / FAIL)
- [ ] **NEW** Validator tests EVERY CalculationStatus explicitly

## Implementation phases (frozen order)
- [x] Phase 1 — capital_result.py: add `capital_deployed` field (+ to_dict / without_details / values_available)
- [x] Phase 2 — position_sizer.py: emit `position_size`=qty AND `capital_deployed`=qty×entry
- [x] Phase 3 — capital_engine.py: fix indentation, add assertions, clamp capital_deployed, recompute qty
- [x] Phase 4 — layer8_risk/risk_engine.py: consume Layer 19 result ONLY; remove legacy capital math reliance
- [ ] Phase 5 — Remove legacy layer8_risk capital_manager.py + position_sizer.py ownership (deprecate math)
- [ ] Phase 6 — core/lifecycle.py: resolve capital_manager name collision in favor of Layer 19
- [ ] Phase 7 — production_pipeline_validator.py: test every status + capital_deployed invariant
- [ ] Phase 8 — PortfolioService projection: pass-through capital_deployed (read-only)

## EV Engine consolidation (single owner of EV — completed)
- [x] expected_value_models.py — canonical typed `ExpectedValueResult` (F_EV)
- [x] ev_engine.py — single owner of EV computation (enrich/expected_value aliasing)
- [x] ev_repository.py — EV persistence/replay (single owner)
- [x] capital_competition.py — EV-driven portfolio capital allocation (compete)
- [x] opportunity_allocator.py — consumes EV Engine; single owner of ranking ORDER
- [x] capital_engine.py — wired EVEngine + CapitalCompetition; added `compete()`
- [x] __init__.py — exports new modules
- [x] Compile + import verification passed (EXIT=0)

## Validation checklist (required before merge)
- [ ] python -m compileall backend_v2
- [ ] audit_capital_ownership.py returns CLEAN
- [ ] diag_s14_capital.py passes
- [ ] Production pipeline validator passes
- [ ] capital_deployed <= max_exposure invariant holds
- [ ] position_size is quantity; capital_deployed is currency
- [ ] No capital/allocation math remains outside Layer 19 (except simple projections)

