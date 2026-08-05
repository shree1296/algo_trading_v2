# Option Analytics — Production Gap Analysis

## Methodology

For each widget, we traced the ownership chain:

```
UI Component → Hook → API → Router → Projection Service → Runtime → Manager → Engine → EventBus → Market Feed
```

If any link was missing or the router was performing the work, that gap was recorded.

---

## Workstream 1: Chain Summary / KPI Bar

### Gap 1.1 — Summary presentation fields are computed in the router
- **Current behavior**: `option_analytics_router.py` computes market bias, OI trend, gamma bias, aggregate IV, and the KPI summary values.
- **Problem**: This violates the projection architecture; the router should not be authoring analytics.
- **Missing owner**: `OptionAnalyticsProjectionService` and dedicated runtime for summary framing.
- **Impact**: KPI fields are not sourced from a dedicated runtime and are vulnerable to drift from the underlying engine payloads.
- **Remediation**: Create a projection service that subscribes to the relevant option-chain analytics events and exposes summary snapshots.

### Gap 1.2 — No dedicated summary runtime
- **Missing runtime**: `chain_summary_runtime` or similar
- **Missing event**: no dedicated summary event is emitted for the KPI strip
- **Impact**: The KPI strip has no single owner for the derived summary semantics.

---

## Workstream 2: Option Chain Grid

### Gap 2.1 — No projection service for chain DTOs
- **Current behavior**: The router reshapes the raw snapshot into the frontend chain table.
- **Problem**: The router is doing DTO shaping and moneyness classification that should be delegated to a projection layer.
- **Missing owner**: `OptionAnalyticsProjectionService`
- **Impact**: The chain endpoint is not a thin API adapter.

### Gap 2.2 — Moneyness classification is derived in the router
- **Current behavior**: `isAtm`, `isItm`, `isOtm` are computed inline.
- **Problem**: This is presentation logic, but it is currently authored in the router.
- **Remediation**: Move this logic into a projection mapper or projection service if the contract requires it.

---

## Workstream 3: Greeks Panel

### Gap 3.1 — No dedicated projection owner
- **Current behavior**: The router simply maps the snapshot rows to the frontend Greeks response.
- **Problem**: There is no dedicated projection service for Greeks.
- **Remediation**: Add `OptionAnalyticsProjectionService` and mapper entry for the Greeks endpoint.

---

## Workstream 4: IV Smile Panel

### Gap 4.1 — Derived IV metrics are authored in the router
- **Current behavior**: ATM IV, skew, and smile are computed inline in the router.
- **Problem**: These are derived analytics and should come from a dedicated runtime if the product requires them.
- **Missing runtime**: `iv_runtime` or `iv_smile_runtime`
- **Impact**: The router is acting as an analytics engine.

### Gap 4.2 — Term structure is not implemented
- **Current behavior**: The endpoint returns an empty `termStructure` array.
- **Missing owner**: no term-structure runtime or event.
- **Impact**: The widget lacks a backend source for term structure data.

---

## Workstream 5: PCR / Max Pain Panel

### Gap 5.1 — Trend and interpretation are derived in the router
- **Current behavior**: `pcrTrend`, `pcrSignal`, `maxPainMovement`, `bias`, and `interpretation` are all generated inside the router.
- **Problem**: These should originate from a dedicated runtime or projection service.
- **Missing runtime**: `pcr_runtime` / `max_pain_runtime` / `pcr_max_pain_runtime`

### Gap 5.2 — Timeline is not implemented
- **Current behavior**: `timeline` is empty.
- **Missing owner**: no timeline runtime/history store exists.
- **Impact**: The frontend expects time-series data that the backend does not provide.

### Gap 5.3 — Previous max pain is not tracked
- **Current behavior**: `maxPainPrevious` is set to the current max pain.
- **Problem**: This is not an authoritative prior value.
- **Missing owner**: history/runtime store for previous snapshots.

---

## Workstream 6: OI Analytics Panel

### Gap 6.1 — OI interpretation is derived in the router
- **Current behavior**: support/resistance, writing/unwinding, and fresh buildup are assembled in the router.
- **Problem**: These are analytics interpretations and should come from dedicated runtime ownership.
- **Missing runtime**: `oi_runtime` or `oi_analytics_runtime`

### Gap 6.2 — Strike ranking is not a first-class runtime contract
- **Current behavior**: The router ranks strikes from the chain snapshot.
- **Problem**: There is no dedicated runtime that publishes a ranked OI view.

---

## Workstream 7: Intraday Analytics Panel

### Gap 7.1 — Intraday timelines are missing entirely
- **Current behavior**: The endpoint returns empty arrays for all timeline series.
- **Problem**: The frontend is waiting on time-series data that no backend runtime owns.
- **Missing runtime**: `intraday_analytics_runtime`
- **Missing event**: no historical snapshot event or time-series store exists.
- **Impact**: The panel cannot render real intraday history.

---

## Workstream 8: AI Insights Panel

### Gap 8.1 — AI insights are generated in the router
- **Current behavior**: `get_option_insights()` composes summary text and factors directly from the snapshot.
- **Problem**: This is not a pure presentation contract and should not be owned by the API layer.
- **Missing runtime**: `insight_runtime` / `brain_runtime` / `pattern_runtime`
- **Impact**: The AI insights panel lacks a real backend owner and is effectively hand-authored by the router.

---

## Workstream 9: Instruments / Expiries

### Gap 9.1 — Frontend still uses hardcoded instrument and expiry values
- **Current behavior**: `OptionAnalyticsProvider.tsx` hardcodes instruments and expiries.
- **Problem**: The backend already has `OptionChainService.get_supported_symbols()` and `ExpiryManager.get_available_expiries(symbol)`.
- **Missing wiring**: The frontend provider and API layer are not yet connected to those authoritative sources.
- **Impact**: The selectors are not driven by the runtime.

---

## Overall Production Summary

| Area | Status | Gap |
|---|---|---|
| Engine ownership for core analytics | ✅ | Engines exist |
| Dedicated projection service | ❌ | missing |
| Dedicated mapper | ❌ | missing |
| Router thinness | ❌ | router still computes analytics |
| Intraday history runtime | ❌ | missing |
| AI insight runtime | ❌ | missing |
| Instrument/expiry runtime wiring | ⚠️ | partial |

**Overall assessment:** the page is not yet production-ready from an ownership perspective. The backend has the analytic engines, but the runtime/projection layer that should own the API contract is missing.
