from backend_v2.api.websocket_compat import _resolve_snapshot_quote
from backend_v2.layer1_market.market_state import LAST_KNOWN_QUOTES, LIVE_QUOTES, MARKET_STATE_LOCK


def test_resolve_snapshot_quote_uses_last_known_data_when_live_is_empty():
    with MARKET_STATE_LOCK:
        LIVE_QUOTES.clear()
        LAST_KNOWN_QUOTES.clear()

        LIVE_QUOTES["NIFTY"] = {"ltp": 22500, "timestamp": 1}
        LAST_KNOWN_QUOTES["NIFTY"] = {"ltp": 22450, "timestamp": 2}

        assert _resolve_snapshot_quote("NIFTY")["ltp"] == 22500

        LIVE_QUOTES["NIFTY"] = {}
        assert _resolve_snapshot_quote("NIFTY")["ltp"] == 22450

        LAST_KNOWN_QUOTES["NIFTY"] = {}
        assert _resolve_snapshot_quote("NIFTY") == {}
