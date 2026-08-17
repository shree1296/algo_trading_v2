
"""
M2 IndStocks Broker Adapter.

This is intentionally a composition adapter around the existing
IndStocks components.

IMPORTANT:
Live order execution is NOT enabled in M2.

The existing IndStocks order boundary remains authoritative and
must continue to reject place/modify/cancel operations.
"""

from __future__ import annotations

from typing import Any

from backend_v2.broker.adapter import BrokerAdapter
from backend_v2.broker.indstocks.client import INDstocksClient
from backend_v2.broker.indstocks.instruments import INDstocksInstruments
from backend_v2.broker.indstocks.market_data import INDstocksMarketData
from backend_v2.broker.indstocks.orders import INDstocksOrders
from backend_v2.broker.indstocks.portfolio import INDstocksPortfolio


class IndStocksAdapter(BrokerAdapter):
    """
    BrokerAdapter implementation backed by existing IndStocks
    components.

    No fallback to Zerodha is permitted.
    """

    name = "indstocks"

    def __init__(
        self,
        client: Any | None = None,
        portfolio: Any | None = None,
        market_data: Any | None = None,
        instruments: Any | None = None,
        orders: Any | None = None,
    ):
        self.client = client or INDstocksClient()

        self.portfolio = (
            portfolio
            or INDstocksPortfolio(client=self.client)
        )

        self.market_data = (
            market_data
            or INDstocksMarketData(client=self.client)
        )

        self.instruments = (
            instruments
            or INDstocksInstruments(client=self.client)
        )

        self.orders_adapter = (
            orders
            or INDstocksOrders()
        )

    def get_profile(self) -> Any:
        method = getattr(self.portfolio, "get_profile", None)

        if method is None:
            raise AttributeError(
                "IndStocks portfolio adapter does not expose "
                "get_profile()."
            )

        return method()

    def get_margins(self) -> Any:
        for name in ("get_margins", "margins"):
            method = getattr(self.portfolio, name, None)

            if callable(method):
                return method()

        raise AttributeError(
            "IndStocks portfolio adapter does not expose "
            "a margins operation."
        )

    def get_positions(self) -> Any:
        for name in ("get_positions", "positions"):
            method = getattr(self.portfolio, name, None)

            if callable(method):
                return method()

        raise AttributeError(
            "IndStocks portfolio adapter does not expose "
            "a positions operation."
        )

    def get_holdings(self) -> Any:
        for name in ("get_holdings", "holdings"):
            method = getattr(self.portfolio, name, None)

            if callable(method):
                return method()

        raise AttributeError(
            "IndStocks portfolio adapter does not expose "
            "a holdings operation."
        )

    def get_orders(self) -> Any:
        for name in ("get_orders", "orders"):
            method = getattr(self.portfolio, name, None)

            if callable(method):
                return method()

        raise AttributeError(
            "IndStocks portfolio adapter does not expose "
            "an orders operation."
        )

    def get_order_history(self, order_id: str) -> Any:
        for name in (
            "get_order_history",
            "order_history",
        ):
            method = getattr(self.portfolio, name, None)

            if callable(method):
                return method(order_id)

        raise AttributeError(
            "IndStocks portfolio adapter does not expose "
            "an order-history operation."
        )

    def get_trades(self) -> Any:
        for name in ("get_trades", "trades"):
            method = getattr(self.portfolio, name, None)

            if callable(method):
                return method()

        raise AttributeError(
            "IndStocks portfolio adapter does not expose "
            "a trades operation."
        )

    def place_order(self, *args, **kwargs):
        """
        IndStocks order execution is intentionally unavailable in M2.

        M2 establishes broker abstraction and read-only broker resolution.
        Order execution requires a separate explicitly approved milestone.
        """
        raise NotImplementedError(
            "IndStocks order execution is disabled in M2"
        )

    def modify_order(self, *args, **kwargs):
        """
        IndStocks order modification is intentionally unavailable in M2.
        """
        raise NotImplementedError(
            "IndStocks order modification is disabled in M2"
        )

    def cancel_order(self, *args, **kwargs):
        """
        IndStocks order cancellation is intentionally unavailable in M2.
        """
        raise NotImplementedError(
            "IndStocks order cancellation is disabled in M2"
        )
