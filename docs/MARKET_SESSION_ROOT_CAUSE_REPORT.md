# Market Session Root Cause Report

## Root Cause

The first incorrect runtime owner is the function `market_session_status()` in [backend_v2/core/engine_trace.py](backend_v2/core/engine_trace.py).

It currently decides that the market is open only when the feed status returned by [backend_v2/layer1_market/market_status_service.py](backend_v2/layer1_market/market_status_service.py) is exactly `"LIVE"`.

That is incorrect at runtime because the market-status service returns `"REST"` during live market hours when the system has no fresh websocket ticks but does have a valid REST quote fallback. The market is still open, but the gate is incorrectly marking it as CLOSED.

## Affected Files

- [backend_v2/core/engine_trace.py](backend_v2/core/engine_trace.py)
- [backend_v2/core/current_decision_service.py](backend_v2/core/current_decision_service.py)
- [backend_v2/layer1_market/market_status_service.py](backend_v2/layer1_market/market_status_service.py)
- [backend_v2/core/market_calendar.py](backend_v2/core/market_calendar.py)
- [backend_v2/core/nse_holidays.py](backend_v2/core/nse_holidays.py)
- [backend_v2/layer1_market/market_state.py](backend_v2/layer1_market/market_state.py)
- [backend_v2/core/lifecycle.py](backend_v2/core/lifecycle.py)

## Execution Path

1. [backend_v2/core/current_decision_service.py](backend_v2/core/current_decision_service.py) calls `market_session_status()` from [backend_v2/core/engine_trace.py](backend_v2/core/engine_trace.py).
2. `market_session_status()` calls `market_status_service.get_market_status()` from [backend_v2/layer1_market/market_status_service.py](backend_v2/layer1_market/market_status_service.py).
3. `MarketStatusService.get_market_status()` calls `self._calendar.is_market_open()` from [backend_v2/core/market_calendar.py](backend_v2/core/market_calendar.py).
4. `MarketCalendar.is_market_open()` evaluates:
   - weekday
   - holiday flag via [backend_v2/core/nse_holidays.py](backend_v2/core/nse_holidays.py)
   - session window 09:15 to 15:30 IST
5. If the calendar says open, the market-status service then evaluates live quotes, REST quotes, and snapshot fallback.
6. The runtime trace showed that the calendar is open and the service returns a valid REST quote payload, but the session gate still turns that into CLOSED because it requires `feed_status == "LIVE"`.

## Dependency Chain

### 1. Session gate
- [backend_v2/core/engine_trace.py](backend_v2/core/engine_trace.py)
- Function: `market_session_status()`
- Calls: `market_status_service.get_market_status()`

### 2. Market status provider
- [backend_v2/layer1_market/market_status_service.py](backend_v2/layer1_market/market_status_service.py)
- Functions called:
  - `self._calendar.is_market_open()`
  - `_get_live_quotes()`
  - `_get_rest_quotes()`
  - `_get_snapshot()`
  - `_build_response_from_data()`

### 3. Calendar service
- [backend_v2/core/market_calendar.py](backend_v2/core/market_calendar.py)
- Function: `is_market_open()`
- Calls: `is_trading_holiday()`

### 4. Holiday calendar
- [backend_v2/core/nse_holidays.py](backend_v2/core/nse_holidays.py)
- Function: `is_trading_holiday()`

### 5. Market-state dependencies
- [backend_v2/layer1_market/market_state.py](backend_v2/layer1_market/market_state.py)
- Provides:
  - `LIVE_QUOTES`
  - `LAST_KNOWN_QUOTES`
  - `MARKET_STATE_LOCK`
  - index token mappings

### 6. Lifecycle injection
- [backend_v2/core/lifecycle.py](backend_v2/core/lifecycle.py)
- Injects:
  - snapshot service into `market_status_service`
  - kite client into `market_status_service`

## How the logic works

### Current time / timezone
- The runtime trace used Asia/Kolkata.
- Observed value: `2026-08-03T10:19:18.597394+05:30`

### Weekday / calendar date
- Observed weekday: `0` (Monday)
- Observed calendar date: `2026-08-03`

### Holiday detection
- Observed holiday flag: `False`
- The date is not in the NSE holiday set.

### Session timings
- Session start: `09:15`
- Session end: `15:30`
- Observed result from the calendar: `calendar_is_market_open True`

## Evidence

The runtime trace produced these values:

- `current_datetime 2026-08-03T10:19:18.597394+05:30`
- `timezone Asia/Kolkata`
- `weekday 0`
- `calendar_date 2026-08-03`
- `holiday_flag False`
- `session_start 2026-08-03T09:15:00+05:30`
- `session_end 2026-08-03T15:30:00+05:30`
- `calendar_is_market_open True`
- `market_status_service_status {'market_open': True, 'feed_status': 'REST', 'data_source': 'rest', ...}`

That shows the market is open and the market-status service has a valid quote source, but the gating function still returns CLOSED because it uses a stricter check than the service contract.

## Verification of suspected causes

- Timezone conversion: not the issue
- UTC vs IST mismatch: not the issue
- Weekend logic: not the issue
- Holiday logic: not the issue
- Exchange calendar: not the issue
- Stale cached session state: not the issue
- Lifecycle initialization: not the issue
- Missing market calendar: not the issue
- Incorrect clock provider: not the issue
- Incorrect dependency injection: not the issue

The real defect is the gate logic in [backend_v2/core/engine_trace.py](backend_v2/core/engine_trace.py): it expects `feed_status == "LIVE"` instead of honoring the provider's own `market_open` boolean and the broader set of valid open states (`LIVE`, `REST`, and possibly `SNAPSHOT` depending on policy).

## Recommended Fix

Align the gate with the actual contract of [backend_v2/layer1_market/market_status_service.py](backend_v2/layer1_market/market_status_service.py):

- prefer the `market_open` boolean returned by the service
- use the service's `feed_status` only as a secondary signal for data freshness/source
- avoid treating `REST` as CLOSED during market hours

In other words, the correct gating condition should be based on the market-status provider's open/closed state rather than an exact `"LIVE"` string match.

## Confidence Level

High.

The runtime evidence is consistent and direct: the calendar says the market is open, the market-status service reports an open market and valid quote data, and the only failing condition is the strict `feed_status == "LIVE"` check in the session gate.
