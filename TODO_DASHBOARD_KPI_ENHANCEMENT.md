# Dashboard Top KPI Enhancement — EV Engine & Decision Intelligence Integration

Authority: Dashboard Top KPI Enhancement prompt (architect-approved plan)
Rule: Dashboard frozen — only data + labels of 3 KPI cards change. Backend owns all calculations. Frontend is READ MODEL only. Additive + reversible.

## Approved Plan
- [ ] Step 1 — Create `backend_v2/layer19_capital/decision_trace.py`:
  - [ ] `DecisionState` enum: ACCEPT/REJECT/WATCH/WAIT/EXIT/PARTIAL/SCALE_IN/SCALE_OUT
  - [ ] `DecisionTrace` frozen dataclass (probability, expected_value, risk_score, capital_score, allocation_rank, rejection_reason, selected_features, model_version, timestamp)
- [ ] Step 2 — Add `decision_state` to `ExpectedValueResult` (additive, keep `decision` legacy)
  - [ ] Map: TRADE→ACCEPT, DELAY→WAIT, MONITOR→WATCH, REJECT→REJECT
  - [ ] Expose ONLY `decision_state` to the API (not `decision`)
- [ ] Step 3 — `EVEngine` emits `decision_state` + `DecisionTrace` in `compute_ev()`/`enrich()`
- [ ] Step 4 — `OpportunityAllocator` enriches with `decision_state`
- [ ] Step 5 — Enhance `OpportunitiesService.get_summary()`:
  - [ ] `expectedValue`: { average, portfolio, changePct, status }
  - [ ] `decisionEngine`: { accepted, watching, waiting, rejected, status }
  - [ ] Return null + explicit status when live data unavailable (never fabricated 0)
- [ ] Step 6 — `map_summary` in opportunity_mapper to expose grouped contract
- [ ] Step 7 — Frontend `useDashboard.ts`: replace Tradable→AI Accepted, Watchlist→AI Watching, Avg EV→Expected Value (null→N/A, no layout change)
- [ ] Step 8 — Frontend types update (dashboard.types.ts, OpportunityPool/types.ts)
- [ ] Step 9 — Validation:
  - [ ] `python -m compileall backend_v2`
  - [ ] import verification
  - [ ] frontend typecheck (tsc)
  - [ ] unit tests updated

## Constraint Enforcement
- [ ] Dashboard layout unchanged
- [ ] No frontend EV/Accepted/Watching computation
- [ ] No new endpoint
- [ ] Backend extends existing summary endpoint
- [ ] decision_state is the canonical API contract (decision stays internal)
</content>
