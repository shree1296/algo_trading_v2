"""Broker-specific tick normalization to canonical schema.

Converts Zerodha broker ticks into a normalized internal format
with latency and delta calculations.
"""

import time
from typing import Any, Dict, Optional, Tuple


class TickNormalizer:
    """Broker-specific tick → internal canonical tick schema.

    Normalizer is stateless except optional helpers that require history.
    For OI/volume deltas, callers should pass previous values or maintain
    caches externally.
    """

    @staticmethod
    def _best_bid_ask_from_depth(depth: Any) -> Tuple[float, float]:
        try:
            buy_depth = (depth or {}).get("buy", []) or []
            sell_depth = (depth or {}).get("sell", []) or []
            best_bid = buy_depth[0]["price"] if buy_depth else 0.0
            best_ask = sell_depth[0]["price"] if sell_depth else 0.0
            return float(best_bid or 0.0), float(best_ask or 0.0)
        except Exception:
            return 0.0, 0.0

    @staticmethod
    def normalize(
        broker_tick: Dict[str, Any],
        *,
        previous: Optional[Dict[str, Any]] = None,
        received_timestamp: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Return canonical tick dict.

        Canonical keys (subset + your spec):
        - ltp, volume, oi, change_oi
        - depth (full depth), bid_ask_spread
        - spread, spread_pct
        - timestamp (broker timestamp preferred)
        - event_timestamp, received_timestamp
        - plus optional: spot_ltp, previous_price, price_change, volume_change, volume_acceleration
        """

        received_ts = received_timestamp if received_timestamp is not None else time.time()
        event_ts = broker_tick.get("timestamp") or broker_tick.get("ts") or received_ts

        prev_oi = (previous or {}).get("oi", broker_tick.get("oi", 0) or 0)
        prev_vol = (previous or {}).get("volume", 0) or 0
        prev_prev_vol = (previous or {}).get("prev_volume", prev_vol) or prev_vol
        prev_ltp = (previous or {}).get("ltp", broker_tick.get("last_price", 0) or 0) or 0

        oi = broker_tick.get("oi", 0) or 0
        volume = (
            broker_tick.get("volume")
            or broker_tick.get("vtt")
            or broker_tick.get("volume_traded")
            or broker_tick.get("vol")
            or 0
        )

        # Price fields
        ltp = broker_tick.get("last_price") or broker_tick.get("ltp")
        if ltp is None:
            # fallback aliases
            ltp = broker_tick.get("close") or broker_tick.get("average_price") or 0

        spot_ltp = broker_tick.get("spot_ltp") or broker_tick.get("spotPrice")
        previous_price = broker_tick.get("previous_price") or broker_tick.get("prev_price") or prev_ltp
        price_change = (ltp or 0) - (previous_price or 0)

        # Deltas / acceleration
        change_oi = (oi or 0) - (prev_oi or 0)
        volume_change = (volume or 0) - (prev_vol or 0)
        volume_acceleration = (volume_change or 0) - ((prev_vol - (prev_prev_vol or 0)) if prev_vol is not None else 0)

        depth = broker_tick.get("depth") or broker_tick.get("market_depth") or {}
        best_bid, best_ask = TickNormalizer._best_bid_ask_from_depth(depth)
        spread = (best_ask - best_bid) if (best_bid > 0 and best_ask > 0) else 0.0
        spread_pct = (spread / best_bid * 100.0) if best_bid else 0.0

        bid_ask_spread = {
            "bid": best_bid,
            "ask": best_ask,
            "spread": spread,
            "spread_pct": spread_pct,
        }

        return {
            # Required
            "ltp": ltp,
            "volume": volume,
            "oi": oi,
            "change_oi": change_oi,
            "market_depth": depth,
            "bid_ask_spread": bid_ask_spread,
            "timestamp": event_ts,
            # Staleness / latency
            "event_timestamp": event_ts,
            "received_timestamp": received_ts,
            # Helpful extras (alignment with your spec)
            "spot_ltp": spot_ltp if spot_ltp is not None else ltp,
            "previous_price": previous_price,
            "price_change": price_change,
            "depth": depth,
            "spread": spread,
            "spread_pct": spread_pct,
            "volume_change": volume_change,
            "volume_acceleration": volume_acceleration,
            # Optional metadata for analytics
            "_raw": None,
        }
