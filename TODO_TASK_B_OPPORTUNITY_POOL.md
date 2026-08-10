# Task B — Active Opportunity Pool (frontend read-model + rendering)

Scope: extend existing `/opportunities` contract + active Opportunity Pool read-model.
No new endpoints, no new data sources, no parallel tree, no frontend business logic,
no backend changes, no Task A changes.

## Steps
- [x] Plan approved
- [x] Step 1 — Extend Opportunity contract (API + read-model) with nullable backend-owned fields
- [x] Step 2 — useDashboard.ts pass-through adapter + fix quantity (use backend quantity, not entry)
- [x] Step 3 — ActiveOpportunityPool table/detail surfaces backend-owned decision intelligence
- [x] Step 4 — DetailsDrawer 5 tabs (OVERVIEW/DECISION/RISK/CAPITAL/EXPLAIN)
- [x] Step 5 — Replace actions (DECISION DETAILS / AI REPORT)
- [x] Step 6 — Validation (tsc build; Python syntax if available)

## Validation gate
- [x] npx tsc -b --noEmit  (TSC_EXIT=0 — clean)
- [x] Attempt Python syntax validation — NOT RUN (python/py not on PATH)
- [x] No Task A files changed
- [x] No backend files changed (Task B is frontend read-model only)
- [x] No frontend calculations/derivations (formatting-only helpers; all values backend-owned nullable)
- [x] 5 drawer tabs (OVERVIEW / DECISION / RISK / CAPITAL / EXPLAIN)
- [x] 2 replacement actions (DECISION DETAILS / AI REPORT — no approve/execute/place order)
- [x] quantity from backend quantity (useDashboard.ts maps `qty` from `o.quantity`)
- [x] DecisionTrace displayed verbatim (EXPLAIN tab renders trace fields incl. timestamp)
