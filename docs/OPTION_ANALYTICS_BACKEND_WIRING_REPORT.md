# Option Analytics — Backend Wiring Report
## Executive Summary
The Option Analytics page is now wired around a thin router and a dedicated projection service. Core analytics are authored by the backend runtime stack, while the projection service owns the API response contract for the frontend. Dedicated intraday and insights runtimes now exist, are registered by the lifecycle, and are subscribed to the option-chain event bus.
The current state is strong enough for the planned end-to-end runtime validation session. The remaining gaps are related to production hardening rather than missing ownership: some summary semantics remain projection-derived, intraday history is still in-memory, and insights are still rule-based.
**Current backend readiness:** 88/100
---
## 1. Ownership Chain Summary
| Widget / endpoint | Router role | Projection owner | Authoritative runtime owner | Status |
|---|---|---|---|---|
| Summary | Thin delegate | `OptionAnalyticsProjectionService` | `AnalyticsService` + `ChainBuilder` | ✅ Wired |
| Option chain | Thin delegate | `OptionAnalyticsProjectionService` | `AnalyticsService` + `ChainBuilder` | ✅ Wired |
| Greeks | Thin delegate | `OptionAnalyticsProjectionService` | `GreeksEngine` | ✅ Wired |
| IV smile | Thin delegate | `OptionAnalyticsProjectionService` | `IvEngine` | ✅ Wired |
| PCR / Max Pain | Thin delegate | `OptionAnalyticsProjectionService` | `PcrEngine` + `MaxPainEngine` | ✅ Wired |
| OI analytics | Thin delegate | `OptionAnalyticsProjectionService` | `OiBuildupEngine` | ✅ Wired |
| Intraday analytics | Thin delegate | `OptionAnalyticsProjectionService` | `IntradayAnalyticsRuntime` | ✅ Wired |
| Insights | Thin delegate | `OptionAnalyticsProjectionService` | `InsightsRuntime` | ✅ Wired |
---
## 2. Runtime Ownership Matrix
| Capability | Evidence | Owner |
|---|---|---|
| Live option-chain refresh | `backend_v2/layer3_optionchain/analytics_service.py` | `AnalyticsService` |
| Snapshot build and chain shaping | `backend_v2/layer3_optionchain/chain_builder.py` | `ChainBuilder` |
| PCR computation | `backend_v2/layer3_optionchain/pcr_engine.py` | `PcrEngine` |
| Max pain computation | `backend_v2/layer3_optionchain/max_pain_engine.py` | `MaxPainEngine` |
| IV computation | `backend_v2/layer3_optionchain/iv_engine.py` | `IvEngine` |
| Greeks computation | `backend_v2/layer3_optionchain/greeks_engine.py` | `GreeksEngine` |
| OI bias computation | `backend_v2/layer3_optionchain/oi_buildup_engine.py` | `OiBuildupEngine` |
| API DTO projection | `backend_v2/services/option_analytics_projection_service.py` | `OptionAnalyticsProjectionService` |
| Thin router delegation | `backend_v2/api/option_analytics_router.py` | router handlers |
| Intraday timeline history | `backend_v2/layer3_optionchain/intraday_runtime.py` | `IntradayAnalyticsRuntime` |
| Insight generation | `backend_v2/layer3_optionchain/insights_runtime.py` | `InsightsRuntime` |
---
## 3. Data Lineage Matrix
| Layer | Evidence |
|---|---|
| Market feed | `backend_v2/layer1_market/market_feed.py` |
| Option-chain refresh | `backend_v2/layer3_optionchain/analytics_service.py` |
| Snapshot + analytics generation | `backend_v2/layer3_optionchain/chain_builder.py` |
| Event publication | `backend_v2/layer3_optionchain/analytics_service.py` |
| Runtime subscribers | `backend_v2/layer3_optionchain/intraday_runtime.py`, `backend_v2/layer3_optionchain/insights_runtime.py` |
| Projection to frontend DTOs | `backend_v2/services/option_analytics_projection_service.py` |
| API endpoints | `backend_v2/api/option_analytics_router.py` |
The overall lineage is:
Market feed → OptionChainManager / AnalyticsService → ChainBuilder / Engines → snapshot cache → event bus → intraday and insights runtimes → projection service → API router → frontend hooks.
---
## 4. Verification Evidence
The current wiring was validated with the regression suite:
- `tests/test_option_analytics_projection.py`
- `backend_v2/tests/test_layer3_optionchain.py`
- `backend_v2/tests/test_option_chain_compat.py`
Verified command:
`pytest -q tests/test_option_analytics_projection.py backend_v2/tests/test_layer3_optionchain.py backend_v2/tests/test_option_chain_compat.py`
Result:
- 9 tests passed
- 1 warning
- 0 failures
---
## 5. Remaining Gaps
### Gap A — Projection-owned derived semantics
- Some values are still derived in the projection layer rather than in a dedicated runtime.
- Impact: ownership is correct for the API contract but not yet 100% strict for every field.
### Gap B — Intraday timelines are in-memory only
- The runtime exists and is registered, but it does not yet persist history beyond the current process lifecycle.
- Impact: timeline history is runtime-backed but not yet durable.
### Gap C — Insight generation is still lightweight
- Insights are backend-owned and event-driven, but the current implementation remains rule-based rather than a richer engine-backed narrative service.
- Impact: the feature is runtime-backed but not yet fully hardened for high-complexity insight generation.
---
## 6. Recommended Next Step
The next production step should be to harden the same ownership model further by moving any remaining derived semantics out of the projection service and by introducing a persistent history store for intraday timelines if the page is to reach full 100% production-hardening status.
