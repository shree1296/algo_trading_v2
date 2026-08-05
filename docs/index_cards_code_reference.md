# NIFTY / BANKNIFTY Index Cards — Complete Code Reference

## Overview

The index cards system displays real-time NIFTY 50 and BANKNIFTY data (LTP, PCR, Max Pain, Sentiment, Regime, ATM Strike, Option Chain) on the frontend dashboard. Uses a **dual-data strategy**: WebSocket streaming for low-latency ticks, backed by HTTP polling every 500ms for reliability.

### Data Flow Diagram

```
Zerodha KiteConnect
      ↓ (ticks at ~50-100ms)
market_feed.py → update_live_quote() → LIVE_QUOTES dict
      ↓                                    ↓
Event Bus (TICK_UPDATE_EVENT)         REST API (/api/v1/market/index-cards)
      ↓                                    ↓
WebSocket (/api/v1/ws/index-stream)      HTTP Polling (every 500ms)
      ↓                                    ↓
useIndexStream.ts (frontend hook) ←────────┘
      ↓
NiftyCard.tsx / BankNiftyCard.tsx (React components)
```

---

## 1. Backend Data Layer — `market_state.py`

**File:** `backend_v2/layer1_market/market_state.py`

### Shared State Dictionaries

| Variable | Description |
|---|---|
| `LIVE_QUOTES` | Volatile real-time cache. Written by market_feed on every tick. Cleared by `cleanup_stale_quotes()`. Keyed by CSV trading symbol (e.g. "NIFTY 50") and numeric instrument token. |
| `LAST_KNOWN_QUOTES` | Persistent fallback cache. NEVER cleared by stale cleanup. Written once per index symbol. Also persisted to disk. Survives restarts. |
| `LAST_KNOWN_OPTION_CONTRACT_QUOTES` | Persistent fallback for option contracts (CE/PE). Persisted to disk. |
| `MARKET_STATE_LOCK` | `threading.RLock()` for concurrent access. |

### `update_live_quote()` — Key Function

```python
def update_live_quote(symbol: str, payload: dict, token: Optional[int] = None) -> Optional[dict]:
    """Store a validated tick into LIVE_QUOTES and update persistent fallback caches.

    Handles CSV trading symbol variants:
    - "NIFTY 50" → also writes LAST_KNOWN_QUOTES["NIFTY"]
    - "NIFTY BANK" → also writes LAST_KNOWN_QUOTES["BANKNIFTY"]
    """
```

---

## 2. Backend REST Endpoint — `/api/v1/market/index-cards`

**File:** `backend_v2/api/option_chain_router.py`

### Route Definition

```python
@router.get("/market/index-cards")
def index_cards(option_chain: Any = Depends(get_option_chain_manager)) -> dict[str, Any]:
```

### `_resolve_quote()` — Multi-Key Lookup

```python
def _resolve_quote(symbol: str) -> dict:
    if symbol == "NIFTY":
        lookup_keys = ["NIFTY", "NIFTY 50", 256265, "256265"]
    elif symbol == "BANKNIFTY":
        lookup_keys = ["BANKNIFTY", "NIFTY BANK", 260105, "260105"]
    else:
        lookup_keys = [symbol]

    # Fallback chain:
    # 1. LIVE_QUOTES (multi-key)
    # 2. LAST_KNOWN_QUOTES (multi-key)
    # 3. MarketStatusService (REST call)
    # 4. {} empty dict
```

### `_get_analytics()` — Analytics from Cache

```python
def _get_analytics(symbol: str) -> dict | None:
    # Reads from option_chain_cache (in-memory) → disk snapshot fallback
    # Returns: { pcr, max_pain, sentiment, regime, chain_quality, atm, spot, expiry }
```

### `_get_option_chain()` — Chain from Cache

```python
def _get_option_chain(symbol: str) -> dict | None:
    # Reads from option_chain_cache → disk snapshot fallback
    # Returns: { atm, spot, pcr, max_pain, expiry, chain: [{strike, ce_ltp, ...}] }
```

### Response Shape

```json
{
  "NIFTY": { "ltp": 23767.45, "volume": 0, "oi": 0, "timestamp": 1784905379.43 },
  "BANKNIFTY": { "ltp": 56693.5, "volume": 0, "oi": 0, "timestamp": 1784905379.43 },
  "niftyAnalytics": {
    "pcr": 0.85, "max_pain": 23500, "sentiment": "NEUTRAL",
    "regime": "STABLE", "chain_quality": {}, "atm": 23750,
    "spot": 23767.45, "expiry": "2026-07-30"
  },
  "bankniftyAnalytics": { ... },
  "niftyOptionChain": {
    "atm": 56700, "spot": 56693.5, "pcr": 0.82, "max_pain": 56500,
    "expiry": "2026-07-30",
    "chain": [ { "strike": 56500, "ce_ltp": 123.45, "pe_ltp": 89.10, ... } ]
  },
  "bankniftyOptionChain": { ... },
  "timestamp": 1784905379.43
}
```

---

## 3. Backend WebSocket — `/api/v1/ws/index-stream`

**File:** `backend_v2/api/websocket_compat.py` — `IndexWebSocketHandler`

### Symbol Normalization

```python
_SYMBOL_NORMALIZE = {
    "NIFTY": "NIFTY",
    "NIFTY 50": "NIFTY",
    "BANKNIFTY": "BANKNIFTY",
    "NIFTY BANK": "BANKNIFTY",
}
INDEX_SYMBOLS = {"NIFTY", "BANKNIFTY", "NIFTY 50", "NIFTY BANK"}
```

### Tick Coalescer (40ms flush)

```python
_COALESCE_FLUSH_MS = 40  # ~25 FPS

async def _on_tick(self, **kwargs: Any) -> None:
    canonical_symbol = _SYMBOL_NORMALIZE.get(symbol, symbol)
    async with self._coalesce_lock:
        self._coalesced_ticks[canonical_symbol] = tick_data

async def _flush_coalesced(self) -> None:
    # Drains coalesced_ticks, coalesced_analytics, coalesced_option_chain
    # Sends tick/analytics_update/option_chain_update to all connected clients
```

### `_resolve_market_status_quote()` — REST Fallback

```python
def _resolve_market_status_quote() -> dict[str, Any]:
    """Returns index quotes using MarketStatusService hybrid fallback chain.
    Priority: LIVE_QUOTES → REST Quote → Snapshot → None
    """
    status = market_status_service.get_market_status()
    nifty = status.get("nifty")
    banknifty = status.get("banknifty")
    return {"NIFTY": {ltp, volume, oi, timestamp}, "BANKNIFTY": {...}}
```

### `_resolve_snapshot_quote()` — Multi-Key Lookup

```python
def _resolve_snapshot_quote(symbol: str) -> dict[str, Any]:
    # Same multi-key lookup as REST endpoint
    if symbol == "NIFTY":
        lookup_keys = ["NIFTY", "NIFTY 50", 256265, "256265"]
    elif symbol == "BANKNIFTY":
        lookup_keys = ["BANKNIFTY", "NIFTY BANK", 260105, "260105"]
    # Checks LIVE_QUOTES → LAST_KNOWN_QUOTES
```

### `_send_snapshot()` — Full Snapshot Delivery

```python
async def _send_snapshot(self, websocket: WebSocket) -> None:
    # 1. Try MarketStatusService
    quotes = _resolve_market_status_quote()
    nifty = quotes.get("NIFTY", {})
    banknifty = quotes.get("BANKNIFTY", {})
    # 2. Fall back to direct LIVE_QUOTES
    if not nifty: nifty = _resolve_snapshot_quote("NIFTY")
    if not banknifty: banknifty = _resolve_snapshot_quote("BANKNIFTY")
    # 3. Fetch analytics + option chain from cache/disk
    snapshot = {
        "type": "snapshot",
        "indices": {"NIFTY": ..., "BANKNIFTY": ...},
        "analytics": {"NIFTY": ..., "BANKNIFTY": ...},
        "option_chains": {"NIFTY": ..., "BANKNIFTY": ...},
    }
```

---

## 4. Frontend Hook — `useIndexStream.ts`

**File:** `frontend/src/hooks/useIndexStream.ts`

### Type Definitions

```typescript
interface IndexStreamState {
  connected: boolean;
  latencyMs: number | null;
  nifty: IndexTickData | null;
  banknifty: IndexTickData | null;
  niftyAnalytics: IndexAnalyticsData | null;
  bankniftyAnalytics: IndexAnalyticsData | null;
  niftyOptionChain: IndexOptionChainData | null;
  bankniftyOptionChain: IndexOptionChainData | null;
}
```

### HTTP Polling (500ms)

```typescript
const POLL_INTERVAL_MS = 500;

const startPolling = useCallback(() => {
  const poll = async () => {
    const resp = await axios.get(`${API_BASE}/api/v1/market/index-cards`);
    const d = resp.data;
    setState((prev) => ({
      nifty: prev.nifty ?? normalizeTickData(d.NIFTY),
      banknifty: prev.banknifty ?? normalizeTickData(d.BANKNIFTY),
      niftyAnal
