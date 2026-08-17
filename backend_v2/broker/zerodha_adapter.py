
"""
M2 Zerodha Broker Adapter.

This adapter wraps the existing KiteClient.

The existing KiteClient remains the authoritative Zerodha
implementation. This class does not replace or modify it.
"""

from __future__ import annotations

from typing import Any

from backend_v2.broker.adapter import BrokerAdapter
from backend_v2.broker.zerodha.kite_client import KiteClient


class ZerodhaAdapter(BrokerAdapter):
    """
    BrokerAdapter implementation backed by the existing KiteClient.
    """

    name = "zerodha"

    def __init__(self, client: Any | None = None):
        self.client = client or KiteClient()

    def get_profile(self) -> Any:
        if hasattr(self.client, "get_profile"):
            return self.client.get_profile()

        return self.client.profile()

    def get_margins(self) -> Any:
        if hasattr(self.client, "get_margins"):
            return self.client.get_margins()

        return self.client.margins()

    def get_positions(self) -> Any:
        if hasattr(self.client, "get_positions"):
            return self.client.get_positions()

        return self.client.positions()

    def get_holdings(self) -> Any:
        if hasattr(self.client, "get_holdings"):
            return self.client.get_holdings()

        return self.client.holdings()

    def get_orders(self) -> Any:
        return self.client.orders()

    def get_order_history(self, order_id: str) -> Any:
        return self.client.order_history(order_id)

    def get_trades(self) -> Any:
        return self.client.trades()

    def place_order(self, **kwargs: Any) -> Any:
        return self.client.place_order(**kwargs)

    def modify_order(self, **kwargs: Any) -> Any:
        return self.client.modify_order(**kwargs)

    def cancel_order(self, **kwargs: Any) -> Any:
        return self.client.cancel_order(**kwargs)
