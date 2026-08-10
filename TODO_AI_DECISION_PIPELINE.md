# AI Decision Pipeline — Implementation Tracker

Contract: `{id, title, state, primary:{value}|null, secondary:{value}|null, source, lastUpdated}`.
Backend = single source of truth. Frontend renders exactly as received; N/A when null/unavailable.

## Backend — `core/current_decision_service.py`
- [ ] Rename first stage `scorer` -> `scanner` in `PIPELINE_STAGES`
- [ ] Rewrite `_build_pipeline()` to emit per-stage: `state`, `primary`, `secondary`, `source`, `lastUpdated`
- [ ] Market-closed / no-data => `state:"N/A"`, `primary:null`, `secondary:null`, `lastUpdated:null`
- [ ] Each stage exposes ONLY its owning layer's metric (no fabricated values)

## Frontend
- [ ] `widgets/TradingObjective/types.ts` — extend `PipelineStage` with `state/primary/secondary/source/lastUpdated`
- [ ] `dashboard.types.ts` — add `primaryValue`/`secondaryValue` to display `PipelineStage`
- [ ] `useDashboard.ts` — map backend stages -> display (N/A when null; no derived metrics)
- [ ] `PipelineStatus.tsx` — render primary/secondary/state; keep exact horizontal layout
- [ ] `TradingObjectiveSection.tsx` — update title to "AI DECISION PIPELINE" (layout unchanged)

## Verification
- [ ] Backend `py_compile` OK
- [ ] Frontend `npx tsc --noEmit` -> 0 errors
