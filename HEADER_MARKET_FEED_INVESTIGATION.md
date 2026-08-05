# HEADER_MARKET_FEED_INVESTIGATION

**Question:** Why does the global header show "Market: CLOSED" and "Feed: DISCONNECTED" even though the market is live?

**Result:** The header is **correctly reporting the backend state**. The root cause is that the **WebSocket market feed is genuinely in a `FAILED` state** — it is not connected and is not delivering fresh ticks. Because there is no fresh data, the backend conservatively labels the market `CLOSED`.

---

## 1. What the header displays

| Header metric | Data source | Value shown | Why |
|---------------|-------------|-------------|-----|
| **Market** | `GET /api/v1/dashboard/header` → `marketStatus` | `CLOSED` | `market_open=false` (feed stale) |
| **Feed** | `GET /api/v1/monitoring/projection` → `websocket.connected` | `DISCONNECTED` | WebSocket `connection="failed"`, `connected=false` |

---

## 2. Live probe results (actual backend responses)

### System clock
```
2026-08-04 09:26:08 +05:30  (Tuesday, within NSE session 09:15–15:30)
```

### `GET /api/v1/dashboard/header`
```json
{
  "marketStatus":  "CLOSED",
  "nifty":  24774.3,
  "feed_status":  "STALE",
  "data_source":  "live",
  "quote_timestamp":  "2026-08-03T17:13:21.274200+00:00",
  "market_open":  false
}
```
- Note `quote_timestamp` = **2026-08-03 17:13 UTC** = **2026-08-03 22:43 IST** → **yesterday's data**.
- `feed_status` = `STALE`, age ≈ **10.7 hours** stale.

### `GET /api/v1/monitoring/projection` → `websocket`
```json
{
  "connection":  "failed",
  "connected":  false,
  "lastTickTimestamp":  null,
  "subscriptionCount":  38,
  "activeSubscriptionCount":  0
}
```

---

## 3. Root cause chain

### A. Feed is DISCONNECTED because the WebSocket is in `FAILED` state
- `market_feed.py` → `WebsocketManager._trigger_reconnect()`:
  ```python
  if self._retry_count >= _DEFAULT_MAX_RETRIES:   # = 3
      logger.warning(
          "Reconnect max retries (%d) exhausted. WebSocket will remain in FAILED state. "
          "Manual restart required to re-establish broker connection."
      )
      return
  ```
- Once **3 reconnect attempts** fail, the manager **stays in `FAILED` permanently** and does **not** auto-retry. It requires a **manual restart**.
- `health_check()` returns `connection="FAILED"` → `monitoring_router._resolve_websocket_status()` → `connected=false` → header shows **DISCONNECTED**.

### B. Market is CLOSED because the feed is stale (no fresh ticks)
- `market_status_service.get_market_status()`:
  - Calendar (`MarketCalendar`) says **open** (Tue 09:26 IST).
  - It reads `LIVE_QUOTES` / `LAST_KNOWN_QUOTES` → the last tick is from **yesterday** (2026-08-03 22:43 IST).
  - Tick age > `TICK_STALE_THRESHOLD_SECONDS` (90s) → `tick_is_fresh = False`.
  - Since calendar says open but data is stale → `market_open = false`, `feed_status = "STALE"`.
- `dashboard_header_service.get_dashboard_header()`:
  - `market_open = false` → `market_status = "CLOSED"`.
- So the market is labeled **CLOSED** because the system cannot confirm live trading — there is simply **no fresh feed data**.

---

## 4. Why the header is "correct"

The header is a **read-only mirror of backend health**. It does not fabricate state. Given:
- WebSocket `connection = "failed"` (no live ticks),
- last quote timestamp is from yesterday (stale),

the backend conservatively reports `marketStatus = CLOSED` and `feedStatus = DISCONNECTED`. This is the intended fail-safe behavior — the platform refuses to claim the market is live when it cannot ingest fresh ticks.

---

## 5. The real fix (not a UI bug)

The root cause is **backend connectivity**, not the header. To restore a live header:

1. **Restart the market feed / WebSocket connection.**
   - The `WebsocketManager` is stuck in `FAILED` after exhausting retries. Restart the backend/feed so it re-attempts `_validate_session()` → `_create_ticker()` → `_connect_with_timeout()`.
2. **Verify broker/session validity.**
   - If `_validate_session()` fails (no access token / expired profile), the feed cannot connect. Re-authenticate the Zerodha Kite session.
3. **Confirm network / broker credentials.**
   - `KiteTicker` connection timing out or erroring → check API key, access token, and outbound network to `ws://kiteconnect.zerodha.com`.

Once fresh ticks flow (`_on_ticks` updates `_last_tick_time` and `LIVE_QUOTES`), `market_status_service` will see `tick_is_fresh=True` → `market_open=True`, `feed_status="LIVE"` → header will show **Market: LIVE** and **Feed: LIVE**.

---

## 6. Optional robustness improvement (frontend/backend)

The core issue is that the WS gets **stuck in FAILED with no auto-recovery**. A resilience improvement would be:

- **Backend** (`market_feed.py`): Add a **scheduled retry** even after max retries are exhausted (e.g. a periodic supervisor that attempts reconnection every N minutes instead of giving up permanently). This prevents the "stuck in FAILED until manual restart" condition.
- **Header** (`useHeaderMetrics.ts`): The `feedStatus` already correctly reflects the 3-state contract (LIVE/DEGRADED/DISCONNECTED). No change needed for correctness.

---

## 7. Summary table

| Item | Value | Verdict |
|------|-------|---------|
| System clock | 2026-08-04 09:26 IST (Tuesday) | Market session open |
| WebSocket state | `FAILED` / `connected=false` | **Feed genuinely disconnected** |
| Last quote | 2026-08-03 22:43 IST (yesterday) | **Stale, ~10.7 h old** |
| Header "Market" | `CLOSED` | Correct (no fresh data) |
| Header "Feed" | `DISCONNECTED` | Correct (WS failed) |
| Root cause | WS reconnect exhausted → `FAILED`; no auto-retry | Requires backend restart + session re-auth |
| Fix | Restart feed, re-auth broker session | Restores LIVE once ticks flow |

---

## 8. Recommendation

The header is **not** buggy — it is accurately reporting a real backend outage. To make the market show LIVE again:

1. Restart the engine/feed process (or call `websocket_manager.reconnect()`).
2. Ensure the broker session is authenticated and tokens are valid.
3. Confirm the KiteTicker can reach the broker WebSocket endpoint.

Consider adding a **supervisor auto-reconnect** in `market_feed.py` so the feed never remains permanently stuck in `FAILED` after a transient network blip.
