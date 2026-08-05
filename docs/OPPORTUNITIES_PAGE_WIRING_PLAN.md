# Opportunities Page — Backend/Frontend Wiring Plan

## Status: EXPLORATION COMPLETE — ARCHITECTURAL PROOF VERIFIED — READY FOR IMPLEMENTATION

---

## ARCHITECTURAL PROOF — No Existing Runtime Owner for Opportunity Read Model

**Question:** Does any existing service already maintain the complete opportunity lifecycle?

**Answer (repository evidence):** **NO.** No single runtime owner for an opportunity exists.

| Candidate | Evidence | What it owns | Gap |
|---|---|---|---|
| `ScannerManager.get_candidates()` | `layer5_scanners/scanner_manager.py:172` | Scanner candidates only (L5) | No probability/signal/risk/execution/outcome |
| `CurrentDecisionService` | `core/current_decision_service.py` | **ONE** current decision for **ONE** symbol | Single-symbol state machine, not a ranked universe |
| `ShadowDashboardService` | `services/shadow_dashboard_service.py` | Prediction/history aggregation (L10 shadow) | Stateless repository queries, no live opportunity detail |
| `OpportunityAllocator.prioritize()` | `layer19_capital/opportunity_allocator.py` | Sorts a **passed-in** payload only | No state, no caching, no lifecycle |
| `CapitalEngine.process()` | `layer19_capital/capital_engine.py` | Capital allocation math | No opportunity read-model state |
| `OutcomeManager` | `layer10_outcomes/outcome_manager.py` | Outcome cache/persistence | Outcomes only, keyed by prediction_id |

**Conclusion:** Creating `OpportunitiesService` as a **read-model / projection service** is architecturally justified. It is the Opportunities equivalent of `CurrentDecisionService`.

---

## APPROVED IMPLEMENTATION CONSTRAINTS

1. **Read-model only** — Never publishes business decisions. Only caches runtime snapshots and exposes read APIs.
2. **Never calculates runtime metrics** — No probability, EV, risk, confidence, AI-reasoning, or execution calculations. All values come from existing engines via EventBus.
3. **One opportunity = one runtime record** — Exactly one record per `candidate_id`. Never duplicates signal/probability/execution.
4. **Preserve Trace ID** — Every opportunity record carries the pipeline Trace ID from creation through execution.
5. **Preserve Event lineage** — Each field records its originating EventBus event and runtime producer.
6. **`opportunity_mapper.py` maps ONLY** — Runtime DTO → API DTO. Never calculates, derives, enriches, or ranks.
7. **Service lifecycle identical to `CurrentDecisionService`** — Singleton, `start()`/`stop()`, EventBus subscription, no special startup path.
8. **Ranking delegated to `OpportunityAllocator.prioritize()`** — The service calls it, never re-implements it.

**Additional deliverables:**
- `OPPORTUNITIES_PAGE_BACKEND_WIRING_REPORT.md` — full 6-workstream report
- `OPPORTUNITIES_RUNTIME_OWNERSHIP.md` — field-level ownership matrix (UI Field → Runtime Owner → Event → Service → API → Hook → Derived → Hardcoded) for every stage (Opportunity → Scanner → Probability → Signal → Risk → Liquidity → Capital → Execution → Outcome → Learning) with producer, EventBus event, service, timestamp, Trace ID.

---

## Information Gathered

### Backend Runtime Pipeline (Verified from source)

```
Zerodha Feed → LIVE_QUOTES (L1) → FeatureManager (L4) → FEATURE_VECTOR_UPDATED_EVENT
→ ScannerManager (L5) → SCANNER_CANDIDATE_EVENT
  payload: candidate_id, instrument, scanner{id,name}, scanner_name, score/scanner_score,
           rank, rank_score, composite_score, ltp, oi, trend, strength_label,
           metadata{patterns, scanner_name, ...}, trace_id, latency_ms,
           underlying_metadata, feature_metadata
→ ProbabilityManager (L6) → PROBABILITY_UPDATED_EVENT
  payload: symbol, win_probability, loss_probability, probability, confidence, brain_score,
           metadata{pattern_type, specialist_model, scoring_models, risk_discount, regime,
                    pattern_boost_type, confidence_boost}, scanner_score, specialist_model,
           scoring_models, candidate_id, trace_id, instrument, generated_at
→ SignalManager (L7) → SIGNAL_GENERATED_EVENT
  payload: symbol, action, strength, confidence, timestamp, score, probability, brain_score,
           scanner, pattern, regime, intelligence{scanner, scanner_score, strategy, pattern,
           regime, probability, confidence, brain_score, specialist_model, scoring_models},
           metadata, scanner_score, specialist_model, scoring_models, candidate_id,
           instrument, trace_id, rejected, latency_ms
→ RiskManager (L8) → RISK_APPROVED_EVENT / RISK_BLOCKED_EVENT
  payload: approved, approval_reason, symbol, action, freshness_ok, brain_score_ok,
           liquidity_ok, capital_ok, liquidity_checks{spread_pct, volume, oi, slippage, iv,
           gamma, bid_ask_imbalance, oi_change_pct, days_to_expiry}, reasons,
           rejected_rules, max_risk, max_exposure, trace_id, instrument, metadata,
           scanner, scanner_score, strategy, pattern, regime, probability, confidence,
           brain_score, intelligence, rejection{stage, rule, reason}, risk_latency_ms
→ ExecutionManager (L9) → EXECUTION_CREATED_EVENT / ORDER_EXECUTED_EVENT / POSITION_OPENED_EVENT
  payload: symbol, order_id, entry_price, quantity, stop_loss, target, status,
           instrument, approval_reason, risk_reasons, trace_id, candidate_id, brain_score,
           scanner_score, probability, confidence, scanner, pattern, regime, strategy
  get_account_summary() → {capital, availableMargin, dailyPnL}
→ Capital (L19) → CAPITAL_ALLOCATED_EVENT / CAPITAL_REJECTED_EVENT
  OpportunityAllocator.prioritize() sorts by expected_return × confidence (backend ranking)
→ OutcomeManager (L10) → OUTCOME_RESOLVED_EVENT
  latest_outcomes cache, PredictionRepository, OutcomeRepository
```

### Verified Backend Owners Per Domain

| Domain | Owner (file) | Method |
|---|---|---|
| Scanner candidates | `layer5_scanners/scanner_manager.py` | `get_candidates()` |
| Probability/Confidence/Brain | `layer6_probability/probability_engine.py` | `score_candidate()` |
| Signal/Action/Strategy | `layer7_signals/signal_manager.py` | `get_signals_for_symbol()` |
| Risk decision + liquidity checks | `layer8_risk/risk_engine.py` | `evaluate()` |
| Execution/broker readiness | `layer9_execution/execution_manager.py` | `get_account_summary()`, `get_positions()`, `get_margins()` |
| Outcome/history | `layer10_outcomes/outcome_manager.py` + `storage/prediction_repository.py` | `latest_outcomes`, `get_strategy_accuracy()` |
| AI explanation | `layer16_explainability/explainability_engine.py` | `get_current_reasoning(decision)` |
| Market regime | `layer17_strategy/market_context.py` | `get_regime()` / `evaluate()` |
| Capital/Kelly/opportunity ranking | `layer19_capital/capital_engine.py` | `process()`, `opportunity_allocator.prioritize()` |
| Technical snapshot | `layer3_optionchain/` via `option_chain_router.py` | `option_chain_cache`, `pcr`, `max_pain`, `atm`, `spot` |

### DI Container Dependencies Available (verified in `core/dependencies.py`)

`get_scanner_manager`, `get_probability_manager`, `get_signal_manager`, `get_risk_manager`,
`get_execution_manager`, `get_outcome_manager`, `get_learning_manager`, `get_market_context`,
`get_opportunity_allocator`, `get_capital_engine`, `get_broker_account_service`,
`get_explainability_engine`, `get_prediction_trace`, `get_option_chain_manager`,
`get_analytics_service`, `get_event_bus`

### Frontend (Complete — No Redesign)

- `OpportunitiesPage.tsx` — layout container (registered at `/opportunities` in `App.tsx` + `config/moduleRegistry.tsx`)
- `services/opportunityApi.ts` — 7 endpoints → `/api/v1/opportunities*` (**WILL 404 — no backend router exists**)
- `hooks/useOpportunities.ts` + `useOpportunitySummary.ts` — `usePolling`-based
- `hooks/useOpportunityFilters.ts` — presentation-only filter state
- `hooks/useOpportunityDetails.ts` — 5 parallel fetches (detail, risk, technical, history, execution)
- Components: KPI Bar, Filters Bar, Table, Drawer + 7 sub-sections (all memoized/null-safe)
- Filters are presentation-only (client-side) — no recalculation/ranking

### Key Finding — MISSING BACKEND

**No `opportunities_router.py` / `opportunities_service.py` exists.** All 7 frontend
endpoints will return 404. The complete backend must be created following the established
singleton-service + router + mapper pattern (mirrors `CurrentDecisionService`,
`signal_router` + `signal_mapper`).

---

## Implementation Plan — 6 Workstreams

### Workstream 1: Backend OpportunitiesService + Router (FOUNDATION)

**Files to CREATE:**
1. `backend_v2/services/opportunities_service.py` — Singleton service (EventBus observer)
2. `backend_v2/api/opportunity_mapper.py` — Pure mapping functions (internal → frontend contract)
3. `backend_v2/api/opportunities_router.py` — FastAPI router with 7 endpoints

**Files to MODIFY:**
4. `backend_v2/core/dependencies.py` — add `get_opportunities_service()` getter
5. `backend_v2/core/application.py` — register router + service in lifespan

**Service design (`OpportunitiesService`):**
- Module-level singleton `opportunities_service = OpportunitiesService()` (mirrors `current_decision_service`)
- Subscribes to EventBus events:
  - `SCANNER_CANDIDATE_EVENT` → seed opportunity record (symbol, instrument, scanner_score, rank, ltp, oi, trend)
  - `PROBABILITY_UPDATED_EVENT` → probability, confidence, brain_score, scanner_score, specialist_model, metadata
  - `SIGNAL_GENERATED_EVENT` → action, strategy, pattern, regime, intelligence
  - `RISK_APPROVED_EVENT` / `RISK_BLOCKED_EVENT` → risk status, approval, liquidity_checks, max_risk, reasons, rejection
  - `CAPITAL_ALLOCATED_EVENT` / `CAPITAL_REJECTED_EVENT` → capital/execution readiness
  - `EXECUTION_CREATED_EVENT` / `POSITION_OPENED_EVENT` → execution status, entry, SL, target
  - `OUTCOME_RESOLVED_EVENT` → historical accuracy linkage
- Cache `_opportunities: dict[candidate_id, dict]` — ONE record per candidate (no duplicates)
- `get_opportunities()` → rank via `OpportunityAllocator.prioritize()` (backend owns ranking)
- `get_summary()` → KPI aggregates (backend computes all averages/counts)
- `get_detail(id)`, `get_risk(id)`, `get_technical(id)`, `get_history(id)`, `get_execution(id)`
- `start()`/`stop()` lifecycle (registered in application lifespan like `current_decision_service`)

### Workstream 2: KPI Bar

- `OpportunityKPIBar` → `useOpportunitySummary` → `GET /api/v1/opportunities/summary` → `service.get_summary()`
- Backend computes: `totalOpportunities`, `tradable` (risk-approved), `watchlist`,
  `averageConfidence`, `averageEV`, `marketBias` (from MarketContext), `activeStrategies`
- **No frontend calculations. No hardcoded KPI values.**

### Workstream 3: Filter Bar

- **No changes required.** Filters are presentation-only (client-side filter of backend-ranked list).
- Verify: no sorting, no ranking, no recalculation in frontend. Confirmed in code.

### Workstream 4: Opportunity Table

- `OpportunityTable` → `useOpportunities` → `GET /api/v1/opportunities` → `service.get_opportunities()`
- All 13 columns (rank, symbol, instrument, direction, strategy, probability, confidence,
  EV, brainScore, risk, liquidity, rewardRisk, action) + badge — **all backend-owned**.
- Ranking by `OpportunityAllocator.prioritize()` — backend only.

### Workstream 5: Detail Drawer

- `OpportunityDrawer` → `useOpportunityDetails(id)` → 5 parallel fetches:
  - `GET /opportunities/{id}` → summary + AI explanation + supporting/contradicting signals
  - `GET /opportunities/{id}/risk` → RiskEngine + KellyOptimizer + CapitalEngine
  - `GET /opportunities/{id}/technical` → OptionChainManager (pcr, max_pain, atm, spot) + feature metadata
  - `GET /opportunities/{id}/history` → OutcomeManager + PredictionRepository (win rate, PF, Sharpe)
  - `GET /opportunities/{id}/execution` → ExecutionManager + BrokerAccountService
- Parallel loading preserved (`Promise.all` in `useOpportunityDetails`).

### Workstream 6: Global Validation + Report

- Verify all 7 endpoints return exact frontend contract.
- Verify no hardcoded values, no frontend derivation, single ownership per field.
- Generate `OPPORTUNITIES_PAGE_BACKEND_WIRING_REPORT.md` (mirror TRADING_COCKPIT format):
  Executive Summary, 6 Workstreams, File-by-File Change Log, Component Ownership Matrix,
  API Ownership Matrix, Hook Ownership Matrix, Runtime Ownership Matrix, Data Lineage Matrix,
  Frontend ↔ Backend Alignment Matrix, API Contract Verification Matrix,
  Production Readiness Score per component + overall.

---

## Files Summary

### Create (3)
| File | Purpose |
|---|---|
| `backend_v2/services/opportunities_service.py` | Singleton EventBus observer + cache + getters |
| `backend_v2/api/opportunity_mapper.py` | Internal → frontend contract mapping (pure functions) |
| `backend_v2/api/opportunities_router.py` | 7 FastAPI endpoints |

### Modify (2)
| File | Change |
|---|---|
| `backend_v2/core/dependencies.py` | Add `get_opportunities_service()` DI getter |
| `backend_v2/core/application.py` | Import + register router; start/stop service in lifespan |

### Frontend
**No changes required** — frontend is already fully wired to the target contract.

---

## Followup Steps After Implementation

1. Compile-check all backend files (`python -m py_compile`)
2. Start server, verify `/api/v1/opportunities` returns 200 with array
3. Verify `/api/v1/opportunities/summary` returns KPI contract
4. Verify detail endpoints return correct sub-contracts
5. Run frontend, verify KPI bar + table + drawer render live data
6. Write `OPPORTUNITIES_PAGE_BACKEND_WIRING_REPORT.md`

