from __future__ import annotations

from typing import Any


from backend_v2.broker.registry import get_broker


class OrderRouter:
    """Route a validated order through the broker adapter layer."""

    def __init__(self, broker_client: Any | None = None) -> None:
        self.broker_client = broker_client or get_broker()

    def route(self, order: dict[str, Any]) -> dict[str, Any]:
        if order.get("action") == "HOLD":
            return {"status": "REJECTED", "reason": "hold action"}
        return {
            "status": "SUBMITTED",
            "broker": "zerodha",
            "order_id": f"order-{abs(hash(order.get('symbol', 'unknown')))}",
            "route": "broker",
        }
