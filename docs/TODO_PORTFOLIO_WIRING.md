# Portfolio Page Backend/Frontend Wiring Implementation — TODO

Approved plan. Architecture follows the Trading Cockpit / Opportunities production pattern:

```
Frontend (pure presentation)
  ↓ hooks
  ↓ REST API (thin portfolio_router)
  ↓ portfolio_mapper.py (DTO translation only)
  ↓ portfolio_service.py (READ MODEL / projection only)
  ↓ Domain Engines (PortfolioEngine, CapitalEngine, OutcomeEngine, AnalyticsManager,
    ExecutionManager, BrokerAccountService, ExplainabilityEngine, StatisticsEngine)
  ↓ EventBus (single source of runtime lineage)
```

## Workstreams

- [x] W0. Exploration complete — architecture understood, engines/events identified
- [x] W1. Create `backend_v2/services/portfolio_service.py` (read-model, projection only)
- [x] W2. Create `backend_v2/api/portfolio_mapper.py` (DTO translation only)
- [x] W3. Refactor `backend_v2/api/portfolio_router.py` to thin passthrough
- [x] W4. Register `portfolio_service` in ServiceRegistry + `application.py` lifespan
- [x] W5. Add `get_portfolio_service` to `core/dependencies.py`
- [x] W6. Add `/debug/portfolio-runtime` to `routes/runtime_debug.py`
- [x] W7. Add 11 portfolio endpoints + ownership defs to `validation_models.py`
- [x] W8. Frontend: `portfolioApi.ts` equity-curve timeframe param
- [x] W9. Frontend: `useEquityCurve.ts` pass timeframe; `EquityCurvePanel.tsx` remove client filter
- [x] W10. Create `backend_v2/tests/test_portfolio_runtime_debug.py`
- [x] W11. Run validators + compile all changed files
- [x] W12. Generate `PORTFOLIO_PAGE_BACKEND_WIRING_REPORT.md`
- [x] W13. Generate `PORTFOLIO_RUNTIME_OWNERSHIP.md`
- [x] W14. Generate `PORTFOLIO_PRODUCTION_CERTIFICATION.md`

## Validation Results

**75/75 checks passed** — no failures.

- Backend files compile: 7/7
- `dependencies.__all__` includes `get_portfolio_service`: passed
- `application.py` lifecycle wiring: 5/5 (import, register, start, stop, include_router)
- `portfolio_router` endpoints: 17/17 (11 routes + DI + no business logic)
- `portfolio_service` read APIs: 14/14 (12 methods + EventBus + singleton)
- `runtime_debug` endpoint: 3/3
- `validation_models` portfolio defs: 34/34 (10 API definitions + 11 widgets + 114 ownership rows)
- Frontend timeframe wiring: 5/5 (API, hook, panel, no client filter)
- `pytest` runtime debug tests: 2/2 passed
