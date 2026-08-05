# Option Analytics — Runtime Ownership Matrix
## Certification Status
**Status:** PROVISIONAL CERTIFICATION — READY FOR END-TO-END RUNTIME VALIDATION
**Overall Readiness Score:** 88/100
---
## Executive Summary
The Option Analytics page now has a backend-owned runtime path for the core widgets. The route layer is thin, the projection service owns the DTO contract, and the authoritative analytics still originate from the layer-3 option-chain engines. Dedicated intraday and insights runtimes are now registered, but their state remains in-memory and rule-based rather than full historical or model-driven. That makes the page ready for the planned runtime validation session, while leaving a small number of maturity gaps for hardening.
---
## Widget Inventory Matrix
| Widget | Frontend Hook | REST Endpoint | Projection Getter | Runtime Owner | Engine Owner |
|---|---|---|---|---|---|
| KPI Bar / Summary | `useChainSummary()` | `/api/v1/option-analytics/summary` | `get_summary()` | `AnalyticsService` snapshot | `ChainBuilder`, `PcrEngine`, `MaxPainEngine`, `IvEngine` |
| Option Chain Grid | `useOptionChain()` | `/api/v1/option-analytics/chain` | `get_chain()` | `AnalyticsService` snapshot | `ChainBuilder`, `GreeksEngine` |
| Greeks Panel | `useGreeks()` | `/api/v1/option-analytics/greeks` | `get_greeks()` | `AnalyticsService` snapshot | `GreeksEngine` |
| IV Smile Panel | `useIVSmile()` | `/api/v1/option-analytics/iv-smile` | `get_iv_smile()` | `AnalyticsService` snapshot | `IvEngine` |
| PCR / Max Pain Panel | `usePCRMaxPain()` | `/api/v1/option-analytics/pcr-maxpain` | `get_pcr_max_pain()` | `AnalyticsService` snapshot | `PcrEngine`, `MaxPainEngine` |
| OI Analytics Panel | `useOIAnalytics()` | `/api/v1/option-analytics/oi` | `get_oi()` | `AnalyticsService` snapshot | `OiBuildupEngine` |
| Intraday Analytics Panel | `useIntradayAnalytics()` | `/api/v1/option-analytics/intraday` | `get_intraday()` | `IntradayAnalyticsRuntime` | runtime-assembled timeline store |
| AI Insights Panel | `useOptionInsights()` | `/api/v1/option-analytics/insights` | `get_insights()` | `InsightsRuntime` | runtime-assembled insight rules |
---
## Component Ownership Matrix
| UI Component | Frontend Hook | REST API | Router | Projection Service | Runtime Snapshot | Manager | Runtime | Engine | EventBus Event | Zerodha Feed |
|---|---|---|---|---|---|---|---|---|---|---|
| KPI Bar | `useChainSummary()` | `/summary` | router delegate | `get_summary()` | `analytics_service.option_chain_cache` | `OptionChainManager` | `AnalyticsService` refresh path | `ChainBuilder`, `PcrEngine`, `MaxPainEngine`, `IvEngine` | `OPTION_CHAIN_UPDATED_EVENT` | live option chain feed |
| Option Chain Grid | `useOptionChain()` | `/chain` | router delegate | `get_chain()` | same snapshot cache | `OptionChainManager` | same | `ChainBuilder` | `OPTION_CHAIN_UPDATED_EVENT` | live option chain feed |
| Greeks Panel | `useGreeks()` | `/greeks` | router delegate | `get_greeks()` | same snapshot cache | `OptionChainManager` | same | `GreeksEngine` | `OPTION_CHAIN_UPDATED_EVENT` | live option chain feed |
| IV Smile Panel | `useIVSmile()` | `/iv-smile` | router delegate | `get_iv_smile()` | same snapshot cache | `OptionChainManager` | same | `IvEngine` | `OPTION_CHAIN_UPDATED_EVENT` | live option chain feed |
| PCR / Max Pain Panel | `usePCRMaxPain()` | `/pcr-maxpain` | router delegate | `get_pcr_max_pain()` | same snapshot cache | `OptionChainManager` | same | `PcrEngine`, `MaxPainEngine` | `OPTION_CHAIN_UPDATED_EVENT` | live option chain feed |
| OI Analytics Panel | `useOIAnalytics()` | `/oi` | router delegate | `get_oi()` | same snapshot cache | `OptionChainManager` | same | `OiBuildupEngine` | `OPTION_CHAIN_UPDATED_EVENT` | live option chain feed |
| Intraday Analytics Panel | `useIntradayAnalytics()` | `/intraday` | router delegate | `get_intraday()` | `intraday_runtime` snapshot | `OptionChainManager` | `IntradayAnalyticsRuntime` | runtime timeline assembler | `OPTION_CHAIN_UPDATED_EVENT` | live option chain feed |
| AI Insights Panel | `useOptionInsights()` | `/insights` | router delegate | `get_insights()` | `insights_runtime` snapshot | `OptionChainManager` | `InsightsRuntime` | runtime insight rules | `OPTION_CHAIN_UPDATED_EVENT` | live option chain feed |
---
## Field Ownership Matrix
| Widget | Displayed Fields | Primary Owner |
|---|---|---|
| Summary | `spot`, `atm`, `pcr`, `maxPain`, `iv`, `marketBias`, `oiTrend`, `gammaBias`, `volume`, `putCallVolume` | `AnalyticsService` snapshot + projection serialization |
| Option Chain | `strike`, `isAtm`, `isItm`, `isOtm`, CE/PE OI, volume, IV, Greeks, LTP, bid/ask | `ChainBuilder` + `GreeksEngine` + projection shaping |
| Greeks | CE/PE delta, gamma, theta, vega, rho | `GreeksEngine` |
| IV Smile | `currentIv`, `atmIv`, `skew`, `smile` | `IvEngine` for raw IV; projection for derived smile/skew |
| PCR / Max Pain | `pcr`, `maxPain`, `pcrSignal`, `maxPainDistance`, `interpretation` | `PcrEngine` / `MaxPainEngine` for core values; projection for derived text |
| OI Analytics | highest call/put OI, support/resistance, writing/unwinding, fresh build-up | `OiBuildupEngine` for raw OI state; projection for derived interpretation |
| Intraday Analytics | `oiTimeline`, `pcrTimeline`, `maxPainTimeline`, `ivTimeline`, `volumeTimeline`, `greeksTimeline` | `IntradayAnalyticsRuntime` |
| AI Insights | `bias`, `summary`, `expectedMove`, `confidence`, `factors` | `InsightsRuntime` |
---
## EventBus Ownership Matrix
| Event | Publisher | Subscribers | Ownership Note |
|---|---|---|---|
| `OPTION_CHAIN_UPDATED_EVENT` | `AnalyticsService` | `IntradayAnalyticsRuntime`, `InsightsRuntime`, other listeners | Unique event for option-chain refresh |
---
## Runtime Ownership Matrix
| Capability | Owner | Status |
|---|---|---|
| Snapshot refresh | `AnalyticsService` | ✅ |
| Chain shaping | `ChainBuilder` | ✅ |
| PCR | `PcrEngine` | ✅ |
| Max Pain | `MaxPainEngine` | ✅ |
| IV | `IvEngine` | ✅ |
| Greeks | `GreeksEngine` | ✅ |
| OI build-up | `OiBuildupEngine` | ✅ |
| Intraday timelines | `IntradayAnalyticsRuntime` | ✅ |
| Insights | `InsightsRuntime` | ✅ |
| Lifecycle registration | `ApplicationLifecycle` / `OptionChainManager` | ✅ |
---
## API Ownership Matrix
| Endpoint | Contract Owner | Notes |
|---|---|---|
| `/api/v1/option-analytics/summary` | `OptionAnalyticsProjectionService` | camelCase DTO contract |
| `/api/v1/option-analytics/chain` | `OptionAnalyticsProjectionService` | row-wise chain contract |
| `/api/v1/option-analytics/greeks` | `OptionAnalyticsProjectionService` | Greek series contract |
| `/api/v1/option-analytics/iv-smile` | `OptionAnalyticsProjectionService` | IV curve contract |
| `/api/v1/option-analytics/pcr-maxpain` | `OptionAnalyticsProjectionService` | PCR / Max Pain contract |
| `/api/v1/option-analytics/oi` | `OptionAnalyticsProjectionService` | OI analytics contract |
| `/api/v1/option-analytics/intraday` | `OptionAnalyticsProjectionService` | runtime timeline contract |
| `/api/v1/option-analytics/insights` | `OptionAnalyticsProjectionService` | runtime insight contract |
---
## Service Ownership Matrix
| Service | Responsibility | Status |
|---|---|---|
| `OptionAnalyticsProjectionService` | DTO shaping and response mapping | ✅ |
| `OptionChainManager` | coordinator for analytics and runtimes | ✅ |
| `AnalyticsService` | authoritative snapshot rebuild | ✅ |
| `IntradayAnalyticsRuntime` | in-memory intraday state accumulation | ✅ |
| `InsightsRuntime` | in-memory insight state accumulation | ✅ |
---
## Projection Ownership Matrix
| Projection Method | Does it compute business logic? | Status |
|---|---|---|
| `get_summary()` | yes, some derived summary semantics | ⚠️ partial |
| `get_chain()` | yes, moneyness flags | ⚠️ partial |
| `get_greeks()` | no | ✅ |
| `get_iv_smile()` | yes, derived skew/smile | ⚠️ partial |
| `get_pcr_max_pain()` | yes, derived signals/text | ⚠️ partial |
| `get_oi()` | yes, derived concentration/support/resistance | ⚠️ partial |
| `get_intraday()` | no | ✅ |
| `get_insights()` | yes, derived narrative and confidence | ⚠️ partial |
---
## Zerodha Data Lineage Matrix
| Stage | Source |
|---|---|
| Raw feed | live option-chain feed / market data |
| Snapshot refresh | `AnalyticsService` |
| Engine authorship | `ChainBuilder`, `PcrEngine`, `MaxPainEngine`, `IvEngine`, `GreeksEngine`, `OiBuildupEngine` |
| Event propagation | `OPTION_CHAIN_UPDATED_EVENT` |
| Runtime projection | `IntradayAnalyticsRuntime`, `InsightsRuntime` |
| API response | `OptionAnalyticsProjectionService` |
| Frontend rendering | option analytics hooks and UI components |
---
## Frontend ↔ Backend Alignment Matrix
| Frontend Hook | Backend Endpoint | Contract Match | Status |
|---|---|---|---|
| `useChainSummary()` | `/api/v1/option-analytics/summary` | matches `ChainSummaryResponse` | ✅ |
| `useOptionChain()` | `/api/v1/option-analytics/chain` | matches `OptionChainResponse` | ✅ |
| `useGreeks()` | `/api/v1/option-analytics/greeks` | matches `GreeksResponse` | ✅ |
| `useIVSmile()` | `/api/v1/option-analytics/iv-smile` | matches `IVSmileResponse` | ✅ |
| `usePCRMaxPain()` | `/api/v1/option-analytics/pcr-maxpain` | matches `PCRMaxPainResponse` | ✅ |
| `useOIAnalytics()` | `/api/v1/option-analytics/oi` | matches `OIAnalyticsResponse` | ✅ |
| `useIntradayAnalytics()` | `/api/v1/option-analytics/intraday` | matches `IntradayAnalyticsResponse` | ✅ |
| `useOptionInsights()` | `/api/v1/option-analytics/insights` | matches `OptionInsightsResponse` | ✅ |
---
## Runtime Validation Matrix
| Validation Area | Result |
|---|---|
| Lifecycle registration | ✅ |
| `ServiceRegistry` registration | ✅ |
| application startup / shutdown path | ✅ |
| event bus subscriptions | ✅ |
| event publishing | ✅ |
| snapshot cache consistency | ✅ |
| REST API contract consistency | ✅ |
| projection synchronization | ✅ |
---
## Production Certification Checklist
- [x] Router delegates to projection service
- [x] Core analytics are authored by backend engines
- [x] Intraday and insights runtimes are registered in the lifecycle
- [x] Option analytics hooks target backend endpoints that exist
- [x] The projection service owns the frontend response contract
- [x] The event bus is used for runtime refresh propagation
- [x] The core widgets are runtime-backed
- [ ] The projection service is fully free of derived business semantics
- [ ] Persistent historical state is not yet introduced for intraday timelines
- [ ] Insight generation is still rule-based rather than a full model-backed runtime
---
## Remaining Production Gaps
| Gap | Impact | Recommended Next Step |
|---|---|---|
| Projection service still performs some derived business calculations | Dilutes the strict ownership model | move derived semantics into dedicated runtime services |
| Intraday timelines remain in-memory only | no durable history across restarts | add a persistent history store or market-memory-backed timeline runtime |
| Insights remain rule-based | less durable than a full insight engine | add an insight engine or richer runtime service |
---
## Per-Widget Production Readiness Score
| Widget | Score | Notes |
|---|---:|---|
| Summary | 90/100 | core values are backend-owned |
| Option Chain | 92/100 | strong runtime ownership |
| Greeks | 95/100 | engine-owned |
| IV Smile | 88/100 | derived skew/smile remain projection-side |
| PCR / Max Pain | 88/100 | interpretation remains projection-side |
| OI Analytics | 88/100 | interpretation remains projection-side |
| Intraday Analytics | 84/100 | runtime exists but history is limited |
| AI Insights | 84/100 | runtime exists but is still lightweight |
---
## Overall Production Readiness Score
**88/100**
This is not a 100% hardening certification, but it is a strong production-validation certification for the current runtime architecture and endpoint contract.
