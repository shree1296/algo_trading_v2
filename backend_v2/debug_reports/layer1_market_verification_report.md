# Layer 1 Market — Comprehensive Verification Report

**Date:** 2025-07-17  
**Scope:** `market_feed.py`, `market_state.py`, `subscription_manager.py`  
**Data Flow:** KiteTicker WebSocket → LIVE_QUOTES → Option Chain API → Frontend

---

## 1. FILE: `market_feed.py` — WebSocket Manager

### 1.1 `startup()` / `start()`

| Aspect | Status | Notes |
|--------|--------|-------|
| Session validation | ✅ OK | Validates access token + profile before connecting |
| Ticker creation | ✅ OK | Creates KiteTicker with callbacks as attributes |
| Connection with timeout | ✅ OK | 30s timeout; event-based `_connected_event` synchronization |
| Health monitor start | ✅ OK | Separate daemon thread, 30s interval |
| State transitions | ⚠️ Minor | `INITIALIZING → CONNECTING → CONNECTED` tracked via enum |

**Issue:** `start()` sets `self.running = True` before `_validate_session()` succeeds. If validation fails, it sets `self.running = False`. Between these two lines, a concurrent health check could see `running=True` but connection not started.

### 1.2 `_connect_with_timeout()`

| Aspect | Status | Notes |
|--------|--------|-------|
| Threaded connect | ✅ OK | `self.ticker.connect(threaded=True)` |
| Event-based sync | ✅ OK | `_connected_event.wait(timeout=30)` |
| Timeout handling | ✅ OK | Returns False on timeout |

### 1.3 `_on_connect()`

| Aspect | Status | Notes |
|--------|--------|-------|
| State transition | ✅ OK | Sets CONNECTED |
| Index token subscription | ✅ OK | Subscribes to `_INDEX_TOKENS` [256265, 260105, 264969] |
| Buffered subscription flush | ✅ OK | Clears `_buffered_subscriptions` on connect |
| Retry reset | ✅ OK | `_retry_count = 0` |

### 1.4 `_on_ticks()` ⚠️ CRITICAL PATH

```python
token = int(raw_token)
symbol = TOKEN_SYMBOL_MAP.get(token)     # ← IF THIS RETURNS None, TICK IS DROPPED
if not symbol:
    logger.debug(f"⚠️ Received tick for unmapped token {token} - skipping.")
    continue
```

| Aspect | Status | Notes |
|--------|--------|-------|
| Token extraction | ✅ OK | `tick_data.get("instrument_token")` |
| Symbol lookup | 🔴 **ROOT CAUSE #1** | `TOKEN_SYMBOL_MAP` must have 256265→"NIFTY" mapping |
| Tick normalization | ✅ OK | Delegates to `TickNormalizer.normalize()` |
| LIVE_QUOTES update | ✅ OK | `update_live_quote(symbol, normalized, token=token)` |
| Event bus publish | ✅ OK | `TICK_UPDATE_EVENT` published on every valid tick |

**Root Cause #1 — TOKEN_SYMBOL_MAP not populated for index tokens:**

If `initialize_token_symbol_map()` fails at `InstrumentService.load_instruments()`, the INDEX_TOKENS (including 256265→"NIFTY") are NEVER added to `TOKEN_SYMBOL_MAP`. ALL incoming ticks from NIFTY/BANKNIFTY get silently dropped at the debug log level.

**Secondary Issue:** `TICK_UPDATE_EVENT` is published for EVERY tick including option contracts. `AnalyticsService.handle_tick()` ignores option ticks, but the event bus still fans them out to ALL subscribers on every tick — potentially thousands per second.

### 1.5 `_on_error()` / `_on_close()`

| Aspect | Status | Notes |
|--------|--------|-------|
| State transition | ✅ OK | Sets DISCONNECTED |
| Reconnect trigger | ✅ OK | Only if `self.running` is still True |
| `_connected_event` reset | ✅ OK | Cleared so pending `_connect_with_timeout` unblocks |

### 1.6 `reconnect()`

| Aspect | Status | Notes |
|--------|--------|-------|
| Full restart | ✅ OK | Calls `stop()` then `start()` |
| Thread safety | ✅ OK | `_reconnect_lock` prevents concurrent reconnects |
| Max retries | ⚠️ Limited | Only 3 max retries; after that, manual restart needed |
| Backoff | ✅ OK | Exponential: 5s, 15s, 45s |

**Issue:** After 3 consecutive reconnect failures, `_trigger_reconnect()` silently returns. The health monitor continues running but the WebSocket stays in FAILED state permanently. No log warning is emitted for permanent failure.

### 1.7 Health Monitor

| Aspect | Status | Notes |
|--------|--------|-------|
| Thread | ✅ OK | Daemon thread, 30s interval |
| Stale tick detection | ✅ OK | 60s threshold |
| Connection state check | ✅ OK | Triggers reconnect if not CONNECTED |
| `health_check()` endpoint | ✅ OK | Returns detailed status dict |

**Issue:** `_health_check_internal()` calls `_trigger_reconnect()` but does NOT return a health status FAIL from `health_check()`. The health check might say "FAIL" status but the monitor has already exhausted retries.

---

## 2. FILE: `market_state.py` — LIVE_QUOTES Cache

### 2.1 `LIVE_QUOTES`

| Aspect | Status | Notes |
|--------|--------|-------|
| Source of truth | ✅ OK | Single global dict for ALL market data |
| Thread safety | ✅ OK | Protected by `MARKET_STATE_LOCK` (RLock) |
| Concurrent access | ⚠️ Risk | RLock can cause deadlocks if not careful with nested acquisitions |

### 2.2 `update_live_quote()`

| Aspect | Status | Notes |
|--------|--------|-------|
| Tick validation | ✅ OK | Calls `validate_tick()` before storing |
| Symbol validation | ✅ OK | Rejects None/empty symbols |
| Token validation | ✅ OK | Rejects non-positive token values |
| Latency recording | ✅ OK | Records broker/processing latency |
| Canonical schema | ✅ OK | All required fields enforced |
| Dual-key storage | ✅ OK | Stored under BOTH symbol and token keys |

```python
with MARKET_STATE_LOCK:
    LIVE_QUOTES[symbol] = canonical    # e.g., LIVE_QUOTES["NIFTY"] = {...}
    if token is not None:
        LIVE_QUOTES[token] = canonical  # e.g., LIVE_QUOTES[256265] = {...}
```

### 2.3 `TOKEN_SYMBOL_MAP`

**CRITICAL — ROOT CAUSE #1 LOCATED HERE:**

```python
def initialize_token_symbol_map() -> int:
    try:
        from backend_v2.data.instrument_service import InstrumentService
        df = InstrumentService.load_instruments()   # ← FAILS HERE if CSV missing/corrupt
        
        with MARKET_STATE_LOCK:
            TOKEN_SYMBOL_MAP.clear()
            
            # CRITICAL: Add hardcoded index tokens first
            INDEX_TOKENS = {
                256265: "NIFTY",        # ← NEVER REACHED if load_instruments fails
                260105: "BANKNIFTY",    # ← NEVER REACHED
                264969: "INDIA VIX",    # ← NEVER REACHED
            }
            TOKEN_SYMBOL_MAP.update(INDEX_TOKENS)
            ...
    except Exception as e:
        logger.error(f"❌ Failed to initialize TOKEN_SYMBOL_MAP: {e}")
        return 0  # ← Returns 0, TOKEN_SYMBOL_MAP remains completely EMPTY
```

**BUG:** `InstrumentService.load_instruments()` is called BEFORE the hardcoded INDEX_TOKENS are added. If `load_instruments()` fails (CSV missing, corrupted, pandas error), the index tokens 256265→NIFTY, 260105→BANKNIFTY, 264969→VIX are NEVER added to `TOKEN_SYMBOL_MAP`.

**Impact:** All NIFTY/BANKNIFTY ticks get silently dropped in `_on_ticks()` with only a debug-level log: `"Received tick for unmapped token 256265 - skipping."`

**Also note:** This function is called at minimum twice during startup:
1. In `_initialize_layer1()` during `bootstrap()`
2. In `subscription_manager.startup()`

If the CSV fails, both calls fail, and `TOKEN_SYMBOL_MAP` remains empty forever.

### 2.4 `initialize_token_symbol_map()` — Also responsible for option token mapping

| Aspect | Status | Notes |
|--------|--------|-------|
| NFO-OPT mapping | ✅ OK | Maps tokens for all options and futures |
| NSE spot mapping | ✅ OK | Maps NSE segment tokens |
| Index tokens | 🔴 BUG | Added AFTER `load_instruments()` — never reached on failure |
| Thread safety | ✅ OK | Uses `MARKET_STATE_LOCK` |

---

## 3. FILE: `subscription_manager.py` — Dynamic Option Subscription

### 3.1 `startup()`

| Aspect | Status | Notes |
|--------|--------|-------|
| Token map init | ✅ OK | Calls `initialize_token_symbol_map()` defensively |
| Initial subscription | ⚠️ Race condition | `_compute_required_tokens()` reads `LIVE_QUOTES` for spot price — but websocket may not have delivered ticks yet |
| Async monitor launch | ✅ OK | Falls back to thread if no running event loop |

**Race Condition:** `_compute_required_tokens()` needs `LIVE_QUOTES.get(256265, {}).get("ltp")` to know where ATM is. But `startup()` runs immediately after `market_feed.startup()`. The WebSocket may not have connected and received first ticks yet. If spot is 0 or None, `_compute_required_tokens()` returns empty set, and no option tokens are subscribed initially.

The `monitor_and_update()` async task fixes this on its first 30-second cycle when spot data becomes available.

### 3.2 `_update_subscriptions()`

| Aspect | Status | Notes |
|--------|--------|-------|
| Spot lookup | ✅ OK | `LIVE_QUOTES.get(spot_token, {}).get("ltp")` |
| ATM calculation | ✅ OK | `min(range(...), key=lambda i: abs(strike - spot))` |
| Window selection | ✅ OK | ATM ±30 strikes (61 total) per expiry |
| Subscription delta | ✅ OK | Computes `to_subscribe` and `to_unsubscribe` |
| Token deduplication | ✅ OK | Uses set operations |

**Performance Issue:** `_update_subscriptions()` iterates through ALL 8 expiries and ALL strikes within ±30 for each. On each iteration, it calls `OptionChainService._get_chain_base()` which may hit the cache after the first call. But `_get_chain_base()` calls `InstrumentService.load_instruments()` on cache miss — which is fine since it's cached.

**But wait — `_update_subscriptions()` calls `OptionChainService._get_chain_base()` up to 16 times (2 indices × 8 expiries). Each call checks the cache first. With a warm cache this is fast.**

### 3.3 ATM Selection & Option Token Calculation

| Aspect | Status | Notes |
|--------|--------|-------|
| Strike window | ✅ OK | ATM ±30 for each expiry |
| CE/PE token extraction | ✅ OK | `s["ce_token"]` and `s["pe_token"]` from chain base |
| Token validation | ✅ OK | `int(s["ce_token"])` conversion |
| `subscribe()` call | ✅ OK | Delegates to `ws_manager.subscribe()` |

**Issue:** The ATM window uses fixed ±30 strikes. For BANKNIFTY with 100-point strikes, this is a wide window (±3000 points) = ~61 strikes × 2 contracts per strike × 1 expiry × 8 expiries = potentially 976 tokens. For NIFTY with 50-point strikes, this is ±1500 points. This is a lot of tokens to subscribe to.

### 3.4 Token Map Initialization in Startup

The startup sequence calls `initialize_token_symbol_map()` which loads the CSV. If the CSV is large (`data/instruments.csv`), this could be slow. The cached version in `InstrumentService._cached_df` helps on subsequent calls.

---

## 4. FULL DATA FLOW TRACE

### 4.1 Tick Processing Pipeline

```
KiteTicker WebSocket
    │
    ▼
_on_ticks(ws, ticks)
    │  raw_token = tick_data.get("instrument_token")
    │  token = int(raw_token)
    │
    ├─► TOKEN_SYMBOL_MAP.get(token)  →  symbol
    │       │
    │       ├─ "NIFTY" / "BANKNIFTY" / option symbol  →  CONTINUE
    │       └─ None  →  SKIP (debug log)
    │
    ├─► TickNormalizer.normalize(tick_data, previous=previous, received_timestamp=now)
    │       → canonical dict with ltp, volume, oi, change_oi, depth, etc.
    │
    ├─► update_live_quote(symbol, normalized, token=token)
    │       │  LIVE_QUOTES[symbol] = canonical   (e.g., "NIFTY" or "NIFTY24J0738500CE")
    │       │  LIVE_QUOTES[token] = canonical    (e.g., 256265 or 12345678)
    │       └─ Returns canonical dict
    │
    └─► event_bus.publish_threadsafe("TICK_UPDATE_EVENT", symbol=symbol, ltp=..., ...)
            │
            ├─► OptionChainManager.handle_tick()
            │       │  symbol in {"NIFTY", "BANKNIFTY"}?
            │       ├─ YES → AnalyticsService.handle_tick()
            │       │           │  chain = _build_chain_from_live_quotes(symbol)
            │       │           │  snapshot = chain_builder.build_snapshot(...)
            │       │           │  self.latest_snapshot = snapshot
            │       │           │  self.option_chain_cache[symbol] = snapshot
            │       │           └─ publish OPTION_CHAIN_UPDATED_EVENT
            │       │
            │       └─ NO  → return (ignore option contract ticks)
            │
            └─► DynamicSubscriptionManager._handle_tick()
                    └─ return None (read-only callback)
```

### 4.2 Option Chain API Request Pipeline

```
Frontend: useOptionChain() hook
    │  polls /api/v1/market/nifty-option-chain every 2.5s
    │  polls /api/v1/market/banknifty-option-chain every 2.5s
    │
    ▼
option_chain_router.py:nifty_option_chain()
    │
    ├─► analytics._build_chain_from_live_quotes("NIFTY", expiry)
    │       │
    │       ├─► OptionChainService._get_chain_base("NIFTY", expiry)
    │       │       │  Loads instruments.csv
    │       │       │  Filters for NIFTY, NFO-OPT, expiry
    │       │       │  Groups by strike → ce_token, pe_token, ce_symbol, pe_symbol
    │       │       └─ Returns list of strike dicts
    │       │
    │       └─► For each strike:
    │               ce_quote = LIVE_QUOTES.get(ce_symbol, {})  ← SYMBOL key
    │               pe_quote = LIVE_QUOTES.get(pe_symbol, {})
    │               If empty, fallback:
    │                   LIVE_QUOTES.get(int(ce_token), {})      ← TOKEN key
    │
    │   ⚠️ ce_symbol format: e.g., "NIFTY24J0738500CE"
    │   ⚠️ LIVE_QUOTES key populated by _on_ticks → update_live_quote(ce_symbol, ...)
    │   ⚠️ This only works if TOKEN_SYMBOL_MAP has the option token→symbol mapping
    │
    ├─► spot = LIVE_QUOTES.get("NIFTY", {}).get("ltp", 25000.0)
    │   ⚠️ Default 25000.0 if NIFTY ticks never flowed (TOKEN_SYMBOL_MAP issue)
    │
    ├─► chain_builder.build_snapshot("NIFTY", chain, spot, expiry)
    │       → computes PCR, max pain, OI buildup, IV, Greeks, etc.
    │
    └─► option_chain_mapper.map_snapshot_to_current_response(snapshot, "NIFTY", expiry)
            → Returns {symbol, expiry, spot, atm, chain[...], pcr, max_pain, ...}
```

---

## 5. ROOT CAUSES: Why NIFTY/BANKNIFTY Don't Reach Frontend

### 🔴 ROOT CAUSE #1: `initialize_token_symbol_map()` fails to add index tokens when CSV load fails

**File:** `market_state.py`, function `initialize_token_symbol_map()`

**Problem:** `InstrumentService.load_instruments()` is called BEFORE the hardcoded INDEX_TOKENS are added to `TOKEN_SYMBOL_MAP`. If the CSV file (`data/instruments.csv`) is missing, empty, malformed, or pandas throws an exception during loading, the entire function fails and returns 0 — the index tokens are NEVER added.

**Effect on data flow:**
```
TOKEN_SYMBOL_MAP is empty or missing 256265→"NIFTY"
    │
    ▼
TICK arrives with instrument_token=256265
    │
    ▼
TOKEN_SYMBOL_MAP.get(256265) returns None
    │
    ▼
"Received tick for unmapped token 256265 - skipping."  (debug level log)
    │
    ▼
NIFTY tick NOT stored in LIVE_QUOTES
    │
    ▼
Option chain endpoint reads LIVE_QUOTES.get("NIFTY", {}) → {} → spot=25000.0 (default)
    │
    ▼
Option chain shows stale/zero data on frontend
```

## ✅ FIXES APPLIED (2025-07-17)

### ✅ FIX #1 (RC#1): `initialize_token_symbol_map()` — Index tokens now safe

**File:** `backend_v2/layer1_market/market_state.py`

**Changes:**
1. **STEP 1** — Hardcoded INDEX_TOKENS (256265→"NIFTY", 260105→"BANKNIFTY", 264969→"INDIA VIX") are now added **BEFORE** attempting to load `instruments.csv`. This always succeeds — no file I/O required.
2. **STEP 2** — CSV loading + NFO/NSE token mapping runs AFTER index tokens are safe.
3. **On failure** — Returns the existing count (≥3 index tokens) instead of 0. Logs a WARNING instead of ERROR.
4. Index token mapping log is at INFO level so it's visible in production logs regardless of debug setting.

### ✅ FIX #2 (RC#2): Option chain rebuild throttled to max 1x/sec per symbol

**File:** `backend_v2/layer3_optionchain/analytics_service.py`

**Changes:**
1. Added `_last_rebuild_time: dict[str, float]` and `_rebuild_min_interval: float = 1.0`
2. `handle_tick()` now checks: if last rebuild was < 1 second ago, only update the cached spot price (not the full chain rebuild). This decouples live spot updates from the expensive chain rebuild + IV/Greeks/PCR computation.
3. Full rebuild only occurs when throttle interval has elapsed, or when `_build_chain_from_live_quotes()` is called directly (e.g., from the REST API endpoint).

### ✅ FIX #3 (RC#4): Reconnect exhaustion now logs WARNING

**File:** `backend_v2/layer1_market/market_feed.py`

**Changes:**
1. `_trigger_reconnect()` now checks `_retry_count >= _DEFAULT_MAX_RETRIES` FIRST and emits a WARNING-level log: `"Reconnect max retries (3) exhausted. WebSocket will remain in FAILED state. Manual restart required..."`
2. This prevents silent failure where the system appears running but no ticks flow.
3. The early return is reordered: retry check before state/thread checks to ensure the warning is always emitted once after exhaustion.

### 🟡 ROOT CAUSE #3: Startup race condition (not fixed — monitoring recommended)

**File:** `subscription_manager.py`, `startup()`

**Status:** Not fixed in this batch. The 5-second initial sleep in `monitor_and_update()` and the 30-second polling interval mean subscription tokens will be acquired within ~35 seconds of startup once spot data flows. This is acceptable for non-mission-critical startup timing.

---

## 6. VERIFICATION SUMMARY

| Component | Lines | Critical Bugs | Minor Issues | Overall |
|-----------|-------|---------------|--------------|---------|
| `market_feed.py` | 330 | 0 | 2 | ⚠️ **NEEDS WATCH** |
| `market_state.py` | 350 | **1** (RC#1) | 1 | 🔴 **FIX IMMEDIATELY** |
| `subscription_manager.py` | 285 | 0 | 2 (RC#3) | ⚠️ **NEEDS WATCH** |
| `analytics_service.py` | 138 | 0 | 1 (RC#2) | ⚠️ **PERFORMANCE** |
| `option_chain_router.py` | 90 | 0 | 0 | ✅ OK |

### Priority Fixes:

1. **P0 — `initialize_token_symbol_map()`**
   - Move INDEX_TOKENS population before `load_instruments()` call
   - This ensures NIFTY/BANKNIFTY/VIX ticks are always mappable regardless of CSV state

2. **P1 — `_build_chain_from_live_quotes()` throttling**
   - Add debounce to prevent rebuilding option chain on every tick (5-10 times/sec)
   - Rebuild max once per second or use change-detection

3. **P1 — Reconnect exhaustion logging**
   - Add warning log when max retries exhausted and reconnect abandoned
   - Consider making max retries configurable or infinite with long backoff

4. **P2 — Startup race condition in subscription_manager**
   - Add initial delay before `_compute_required_tokens()` in startup
   - Or use `_on_connect` callback to trigger initial subscription after spot data flows

---

## 7. DEPENDENCY GRAPH

```
application.py:lifespan()
    │
    ├─ lifecycle_manager.bootstrap()
    │       │
    │       ├─ _initialize_layer1()
    │       │       │
    │       │       ├─ event_bus (singleton)
    │       │       ├─ market_state → LIVE_QUOTES, TOKEN_SYMBOL_MAP
    │       │       ├─ initialize_token_symbol_map()  ← CRITICAL: loads CSV + maps tokens
    │       │       ├─ market_cache (thin wrapper over LIVE_QUOTES)
    │       │       ├─ client_websocket (frontend WS manager)
    │       │       ├─ market_feed → websocket_manager (KiteTicker WS)
    │       │       ├─ option_chain_service → OptionChainService
    │       │       └─ subscription_manager → DynamicSubscriptionManager(market_feed)
    │       │
    │       ├─ _initialize_layer2()
    │       │       ├─ scheduler, runtime_manager, etc.
    │       │       └─ SchedulerRuntime.register_jobs()
    │       │
    │       ├─ _initialize_layer3()
    │       │       └─ OptionChainManager, AnalyticsService subscribe to TICK_UPDATE_EVENT
    │       │
    │       └─ Layers 4-23...
    │
    ├─ _start_runtime_services(lifecycle_manager)
    │       │
    │       ├─ market_feed.startup()
    │       │       ├─ Session validation
    │       │       ├─ KiteTicker creation
    │       │       ├─ _connect_with_timeout(30s)  ← BLOCKS until connected or timeout
    │       │       └─ _start_health_monitor()
    │       │
    │       └─ subscription_manager.startup()
    │               ├─ initialize_token_symbol_map()  (defensive, already done)
    │               ├─ _compute_required_tokens()  ← needs LIVE_QUOTES spot data
    │               ├─ ws_manager.subscribe(tokens)
    │               └─ monitor_and_update() async task (30s loop)
    │
    ├─ bot_log_service.start()
    ├─ engine_trace_recorder.start()
    └─ current_decision_service.start()
```

## 8. RECOMMENDATION

The most critical fix is **ROOT CAUSE #1**: restructure `initialize_token_symbol_map()` to add the hardcoded index tokens BEFORE trying to load the CSV file. This ensures NIFTY, BANKNIFTY, and INDIA VIX tokens are always mappable, and their ticks always flow into `LIVE_QUOTES`.

Without this fix:
- If `data/instruments.csv` is missing, corrupted, or takes too long to load: **NIFTY/BANKNIFTY ticks never reach LIVE_QUOTES → option chain shows zeros → frontend shows stale data**
- The only log indicating this failure is a DEBUG-level per-tick message: `"Received tick for unmapped token X - skipping."`
- At INFO log level, the system appears to be running normally while silently dropping all market data

