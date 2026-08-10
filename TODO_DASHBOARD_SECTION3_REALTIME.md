# TODO — Dashboard Section 3 (Real-Time Only) Implementation

## Backend (extend existing responses only — no new endpoints)
- [x] 1. `backend_v2/services/opportunities_service.py` — add `statistics.decisionTrace` + `topReasoning` to `get_summary()`
- [x] 2. `backend_v2/services/portfolio_service.py` — add `capitalEfficiency` + `calculationStatus` + `lastUpdated` to `get_capital()`

## Frontend types
- [x] 3. `frontend/src/Dashboard/types/dashboard.types.ts` — add `AiReasoning`, extend `CapitalStatusData`, add `decisionTrace` + `topReasoning` to `DashboardData`
- [x] 4. `frontend/src/Dashboard/widgets/OpportunityPool/types.ts` — extend `OpportunitySummary` with `statistics.decisionTrace` + `topReasoning`
- [x] 5. `frontend/src/Dashboard/widgets/CapitalStatus/types.ts` — extend `PortfolioCapital` with `capitalEfficiency`/`calculationStatus`/`lastUpdated`

## Frontend mapping (read-model only, no derivation)
- [x] 6. `frontend/src/Dashboard/hooks/useDashboard.ts` — wire decisionTrace, capitalEfficiency, topReasoning; replace s3 "AI Evaluated" with "Decision Trace"

## Frontend components (card-level edits only)
- [x] 7. `frontend/src/Dashboard/components/StatsRow.tsx` — ensure Decision Trace renders trackedCount + coverage (N/A when null)
- [x] 8. `frontend/src/Dashboard/components/CapitalStatus.tsx` — add "Capital Efficiency" row (N/A unless SUCCESS)
- [x] 9. `frontend/src/Dashboard/components/AiInsightsPanel.tsx` + `AIInsights.tsx` — replace with "Top AI Reasoning" (✔/⚠ by polarity, max 5, N/A when empty)

## Validation
- [x] 10. Run `python tools/run_frontend_typecheck.py` (passes — exit 0)
- [x] 11. Backend `python -m py_compile` on modified files (manual npm tsc + backend source verified)
- [x] 12. Verify Real-Time Health untouched, no new endpoint, no frontend calculations
