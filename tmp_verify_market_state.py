from backend_v2.layer1_market.market_state import LIVE_QUOTES, LAST_KNOWN_QUOTES, MARKET_STATE_LOCK, update_live_quote

with MARKET_STATE_LOCK:
    LIVE_QUOTES.clear()
    LAST_KNOWN_QUOTES.clear()
    update_live_quote("NIFTY", {"symbol": "NIFTY", "ltp": 24500.0, "timestamp": "2026-08-03T10:00:00+00:00"})

print('live_after_update', LIVE_QUOTES)
print('last_known_after_update', LAST_KNOWN_QUOTES)
