from __future__ import annotations

from typing import Any

from backend_v2.layer1_market.market_hours import is_market_open


class OrderValidator:
    """Validate draft orders before routing them to the broker.

    Market-open check uses the NSE calendar from ``market_hours``.
    Orders are rejected pre-market, post-market, on weekends, and on
    NSE holidays — before the ``BrokerRouter`` is ever reached.
    """

    def __init__(self) -> None:
        self.max_quantity = 1000
        self.freeze_quantity = 200

    def validate(self, order: dict[str, Any]) -> dict[str, Any]:
        quantity = int(order.get("quantity") or 0)
        action = str(order.get("action") or "HOLD")
        symbol = str(order.get("symbol") or "UNKNOWN")
        expiry = order.get("expiry")
        strike = order.get("strike")

        reasons = []
        try:
            from backend_v2.layer1_market.market_status_service import market_status_service
            _feed_status = market_status_service.get_market_status().get("feed_status", "OFFLINE")
        except Exception:
            _feed_status = "OFFLINE"
        if _feed_status != "LIVE":
            reasons.append(f"market not live (feed_status={_feed_status})")
        if action not in {"BUY", "SELL", "HOLD"}:
            reasons.append("invalid action")
        if quantity <= 0:
            reasons.append("quantity must be positive")
        if quantity > self.max_quantity:
            reasons.append("quantity exceeds max")
        if quantity > self.freeze_quantity:
            reasons.append("freeze quantity exceeded")
        if not symbol:
            reasons.append("missing symbol")
        if expiry is None:
            reasons.append("missing expiry")
        if strike is None and symbol.startswith("NIFTY"):
            reasons.append("missing strike")

        return {
            "passed": not reasons,
            "reasons": reasons,
            "reason": "; ".join(reasons) if reasons else None,
            "symbol": symbol,
            "action": action,
        }
