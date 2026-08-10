# TODO — Active Opportunity Pool Real-Time AI Decision Intelligence

## Backend (extend existing contracts only — no new endpoint)
- [ ] 1. `opportunity_mapper.py` — extend `map_opportunity` to pass through `decisionState`, `decisionScore`, `evReasoning`, `decisionTrace` (from ev_detail), `capital`, `capitalPercent`, `priority`, `aiRank`, `quantity`, `risk`, `rewardRisk`, `liquidity`, `rejectedFactors`, `availability`. No `0.0` availability fallbacks for trading-intelligence fields.
- [ ] 2. `opportunity_mapper.py` — extend `map_summary` to preserve `statistics.decisionTrace` + `topReasoning` (currently dropped).
- [ ] 3. `opportunities_service.py` — surface per-opportunity `decision_state`, `decision_trace`, `ev_reasoning` (already enriched); wire CapitalCompetition (Layer 19) to attach `priority`/`capital`/`capital_percent` per allocated row. Make `probability`/`confidence`/`brainScore` nullable (None, not 0.0) when unavailable.

## Frontend types (extend, no parallel models)
- [ ] 4. `widgets/OpportunityPool/types.ts` — extend `Opportunity` with nullable decision/capital/risk/reasoning fields.
- [ ] 5. `types/dashboard.types.ts` — extend `Opportunity` + `OpportunityDetail` with Decision/DecisionState/AI Rank/EV/capital/risk/reasoning fields (nullable).

## Frontend read-model (no derivation, no `?? 0`)
- [ ] 6. `hooks/useDashboard.ts` — map backend fields 1:1 with N/A fallback (never 0). Remove `?? 0` fallbacks. Remove frontend capitalReq derivation from `entry`.

## Frontend components (card-level edits only — no redesign)
- [ ] 7. `components/ActiveOpportunityPool.tsx` — table: Decision, Decision State, AI Rank (`#N`), Capital (backend), EV (N/A when null), Probability (N/A when null). Preserve styling/filter/selection.
- [ ] 8. Side panel tabs `OVERVIEW / DECISION / RISK / CAPITAL / EXPLAIN`; bottom actions → read-only `DECISION DETAILS`/`AI REPORT`.

## Validation
- [ ] 9. Frontend `tsc --noEmit` (via node_modules) + backend `py_compile` on modified files.
</content>
