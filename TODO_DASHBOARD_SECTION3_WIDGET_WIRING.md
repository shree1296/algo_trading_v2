# TODO — Dashboard Section 3 (Real-Time Only) Widget Wiring

Small controlled frontend follow-up. Backend contract already established.
Only the actually-wired production widget tree is modified.

## Scope (3 files only)
- [x] `frontend/src/Dashboard/widgets/StatsRow/StatsRow.tsx`
      Replace "AI EVALUATED" (predictionCount) with "DECISION TRACE" reading
      `summary.data?.statistics?.decisionTrace?.trackedCount`; show
      `coveragePercent` only when backend supplies it (never compute).
- [x] `frontend/src/Dashboard/widgets/CapitalStatus/CapitalStatusPanel.tsx`
      Add "CAPITAL EFFICIENCY" row showing `data?.capitalEfficiency` only when
      `data?.calculationStatus === "SUCCESS"`, else N/A. (Also extend
      `widgets/CapitalStatus/types.ts` if missing fields.)
- [x] `frontend/src/Dashboard/widgets/AIInsights/AiInsightsPanel.tsx`
      Stop using `usePortfolioInsights()`. Use `useOpportunitySummary()` and
      render `summary.data?.topReasoning` (backend order, max 5, ✔/⚠ by
      polarity, N/A when empty).

## Do NOT touch
- `frontend/src/Dashboard/components/` (earlier reimplementation, not wired)
- `frontend/src/Dashboard/app/components/` (re-export shims)
- backend/ (already implements contract)

## Validation
- [x] `python tools/run_frontend_typecheck.py` (or `npm --prefix frontend run tsc`) — exit 0, no TS errors
