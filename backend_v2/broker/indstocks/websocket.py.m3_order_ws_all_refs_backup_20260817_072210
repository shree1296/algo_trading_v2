"""
INDstocks WebSocket boundary.

P3-5.2B intentionally contains only the contract.

INDstocks documents:

Price feed:
    wss://ws-prices.indstocks.com/api/v1/ws/prices

Order updates:
    wss://ws-order-updates.indstocks.com/api/v1/ws/trades

NO WebSocket connection is opened in P3-5.2B.
"""

from __future__ import annotations


class INDstocksWebSocket:

    PRICE_URL = (
        "wss://ws-prices.indstocks.com/"
        "api/v1/ws/prices"
    )

    ORDER_URL = (
        "wss://ws-order-updates.indstocks.com/"
        "api/v1/ws/trades"
    )

    def connect_price_feed(self):
        raise NotImplementedError(
            "Price WebSocket is deferred to P3-5.4."
        )

    def connect_order_updates(self):
        raise NotImplementedError(
            "Order-update WebSocket is deferred to P3-5.6."
        )
