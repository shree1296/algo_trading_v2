"""
Central IndStocks Runtime Facade.

All runtime consumers should resolve broker access through this module.

Do not import Zerodha/Kite classes from application services,
market feeds, portfolio services, execution layers or routers.
"""

from __future__ import annotations

from typing import Any

from backend_v2.broker.registry import get_broker


class IndStocksRuntimeBroker:

    def __init__(self) -> None:

        self._broker = get_broker()

        broker_name = (
            f"{self._broker.__class__.__module__}."
            f"{self._broker.__class__.__name__}"
        ).lower()

        if "indstock" not in broker_name:

            raise RuntimeError(
                "BROKER POLICY VIOLATION: "
                f"Expected IndStocks runtime broker, got {broker_name}"
            )

    @property
    def raw(self) -> Any:
        return self._broker

    def __getattr__(self, name: str) -> Any:
        return getattr(
            self._broker,
            name,
        )


_runtime_broker: IndStocksRuntimeBroker | None = None


def get_runtime_broker() -> IndStocksRuntimeBroker:

    global _runtime_broker

    if _runtime_broker is None:

        _runtime_broker = (
            IndStocksRuntimeBroker()
        )

    return _runtime_broker


def get_market_data_broker() -> IndStocksRuntimeBroker:
    return get_runtime_broker()


def get_execution_broker() -> IndStocksRuntimeBroker:
    return get_runtime_broker()


def get_portfolio_broker() -> IndStocksRuntimeBroker:
    return get_runtime_broker()
