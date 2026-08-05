# Option Analytics — Implementation Plan

## Guiding Principle

Wire only what exists. Do not invent analytics. Do not manufacture data.

For each widget:
- If the engine exists, wire it through a runtime and projection service.
- If the runtime is partial, expose what exists and document the gap.
- If the runtime is missing, return a clear non-production status rather than fabricating values.

---

## Phase 0: Runtime Ownership Certification

### Deliverables
- [x] Create runtime ownership matrix
- [x] Create production gap analysis
- [x] Create backend wiring report

### Goals
- Confirm the ownership chain for every UI field.
- Determine whether the current router is an API adapter or an analytics owner.
- Identify the minimum runtime set required to make the page production-safe.

---

## Phase 1: Create Option Analytics Projection Service

**File**: `backend_v2/services/option_analytics_projection_service.py`

### Responsibilities
- Subscribe to authoritative option-chain events
- Cache the latest snapshots by symbol/expiry
- Expose read-model methods for each endpoint
- Never compute analytics itself
- Never derive market bias, skew, support/resistance, or AI insights

### Initial event subscriptions
- `OPTION_CHAIN_UPDATED_EVENT`
- `PCR_UPDATED_EVENT` (if emitted by a dedicated runtime)
- `MAX_PAIN_UPDATED_EVENT` (if emitted by a dedicated runtime)
- `IV_UPDATED_EVENT` (if emitted by a dedicated runtime)
- `GREEKS_UPDATED_EVENT` (if emitted by a dedicated runtime)
- `OI_ANALYTICS_UPDATED_EVENT` (if emitted by a dedicated runtime)
- `AI_INSIGHTS_UPDATED_EVENT` (if emitted by a dedicated runtime)

### Read methods
- `get_chain_summary(symbol, expiry)`
- `get_option_chain(symbol, expiry)`
- `get_greeks(symbol, expiry)`
- `get_iv_smile(symbol, expiry)`
- `get_pcr_max_pain(symbol, expiry)`
- `get_oi_analytics(symbol, expiry)`
- `get_intraday_analytics(symbol, expiry)`
- `get_option_insights(symbol, expiry)`

---

## Phase 2: Create Option Analytics Mapper

**File**: `backend_v2/api/option_analytics_mapper.py`

### Responsibilities
- Translate server-side snapshot payloads into the frontend DTOs
- Convert snake_case to camelCase
- Preserve the contract exactly for each endpoint
- Perform no analytics, no ranking, no derivation

### Mapper methods
- `map_chain_summary_response(payload)`
- `map_option_chain_response(payload)`
- `map_greeks_response(payload)`
- `map_iv_smile_response(payload)`
- `map_pcr_max_pain_response(payload)`
- `map_oi_analytics_response(payload)`
- `map_intraday_response(payload)`
- `map_insights_response(payload)`

---

## Phase 3: Refactor Router to Thin Passthrough

**File**: `backend_v2/api/option_analytics_router.py`

### Required change
- Remove inline analytics calculations from the router
- Delegate to the projection service
- Return empty or not-implemented responses when the runtime is missing
- Preserve the existing endpoint paths and parameters

### Endpoint mapping
| Endpoint | Delegation |
|---|---|
| `/api/v1/option-analytics/summary` | `projection.get_chain_summary()` |
| `/api/v1/option-analytics/chain` | `projection.get_option_chain()` |
| `/api/v1/option-analytics/greeks` | `projection.get_greeks()` |
| `/api/v1/option-analytics/iv-smile` | `projection.get_iv_smile()` |
| `/api/v1/option-analytics/pcr-maxpain` | `projection.get_pcr_max_pain()` |
| `/api/v1/option-analytics/oi` | `projection.get_oi_analytics()` |
| `/api/v1/option-analytics/intraday` | `projection.get_intraday_analytics()` |
| `/api/v1/option-analytics/insights` | `projection.get_option_insights()` |

---

## Phase 4: Add Dependency Provider

**File**: `backend_v2/core/dependencies.py`

### Required change
- Add `get_option_analytics_projection_service()` returning the singleton projection service.

---

## Phase 5: Register the Service in Application Lifespan

**File**: `backend_v2/core/application.py`

### Required change
- Import the new projection service
- Register the service with the lifecycle manager
- Start it in startup lifecycle
- Stop it in shutdown lifecycle

---

## Phase 6: Wire Dynamic Instruments and Expiries

### Backend
- Use `OptionChainService.get_supported_symbols()` for instruments
- Use `ExpiryManager.get_available_expiries(symbol)` for expiries

### Frontend
- Update `OptionAnalyticsProvider.tsx` to fetch available instruments and expiries dynamically rather than relying on hardcoded arrays.
- Extend `optionAnalyticsApi.ts` with endpoints for instruments and expiries if the backend exposes them.

---

## Phase 7: Implement Missing Runtimes

### Required for production completeness
1. `chain_summary_runtime`
2. `pcr_max_pain_runtime`
3. `iv_smile_runtime`
4. `oi_analytics_runtime`
5. `intraday_analytics_runtime`
6. `insight_runtime`

### Scope rule
- Only implement the runtime if the corresponding frontend field is expected to be production-ready.
- If the runtime is not yet available, return a clear empty/not-implemented response rather than pretending to compute it.

---

## Phase 8: Validation and Certification

### Reports to generate
- [x] `OPTION_ANALYTICS_RUNTIME_MATRIX.md`
- [x] `OPTION_ANALYTICS_GAP_ANALYSIS.md`
- [ ] `OPTION_ANALYTICS_IMPLEMENTATION_PLAN.md`
- [ ] `OPTION_ANALYTICS_BACKEND_WIRING_REPORT.md`

### Final certification criteria
- Every endpoint has a clear owner chain.
- The router is a thin adapter.
- The projection service owns the response contract.
- Missing runtimes are documented as gaps rather than simulated.
