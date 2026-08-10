# S1.4 — Capital Allocation & Pipeline Stabilization (Task Tracker)

Architecture frozen (Phase 0 complete). Phase 1 Production Stabilization Sprint.
Strategy: focus entirely on code fixes; no governance docs; no migration until runtime stable.

## Approved Plan
- [x] Step A (Investigation) — Two CapitalManagers (layer8_risk + layer19_capital); risk_manager max_exposure hardcoded 0; PositionSizer is a stub; capital_allocation_percent/position_size/risk_reward_ratio not produced by any owner.
- [ ] Step B — Layer 7 Signal Metadata (observability only):
  - [ ] Add `confirmed` field to `Signal` dataclass
  - [ ] Set `confirmed=True` on successful BUY/SELL signals
  - [ ] Add metadata: confirmation_reason, conflict_resolution, signal_quality, decision_trace, signal_version
  - [ ] No trading logic / threshold / probability changes
- [ ] Step C — Layer 6 Independence Diagnostic (scanner → probability → brain → confidence → capital)
  - [ ] Trace ownership, producer, consumer, calc function, inputs, output, timestamp, trace_id
- [ ] Step A (Real Ownership Fix):
  - [ ] Do NOT compute capital fields in RiskEngine / PortfolioService
  - [ ] Introduce typed `CapitalAllocationResult` (or equivalent) produced by CapitalEngine/CapitalAllocator
  - [ ] Fields: allocated_capital, available_capital, capital_allocation_percent, position_size, max_exposure, risk_reward_ratio, risk_score, calculation_status, reason, trace_id
  - [ ] calculation_status values (SUCCESS/MARKET_CLOSED/NO_OPTION_CHAIN/INSUFFICIENT_HISTORY/NO_LIVE_PRICE/INVALID_INPUT/CAPITAL_NOT_AVAILABLE/NOT_COMPUTED)
  - [ ] value=None + status (NOT 0) when inputs unavailable
  - [ ] PortfolioService only projects/maps results; never computes
  - [ ] Fix risk_manager max_exposure hardcoded 0 → use real CapitalManager.max_exposure
- [ ] Step D — Validator Sequence (order):
  DI → Lifecycle → Runtime → Event → Layer4 → Layer5 → Layer6 → Layer7 → Layer8 → Layer9 → Dashboard → Production → Enterprise → End-to-End

## Rule
- Never fabricate values. value=None + calculation_status when inputs missing.
- Single ownership. Typed result objects. No raw business dicts.

## Acceptance
- All validators green
- Ownership verified
- Capital allocation functioning (currently zero)
- Tag v2.0-runtime-stable only after all validators green + ownership verified
