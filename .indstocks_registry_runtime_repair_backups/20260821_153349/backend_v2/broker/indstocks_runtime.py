
"""
Central IndStocks Runtime Broker Access.

All runtime broker access must pass through this boundary.
"""

from __future__ import annotations

from typing import Any


def _assert_indstocks(broker: Any) -> Any:

    module = type(broker).__module__.lower()
    name = type(broker).__name__.lower()

    identity = f"{module}.{name}"

    if "zerodha" in identity or "kite" in identity:

        raise RuntimeError(
            "BROKER POLICY VIOLATION: "
            "Zerodha/Kite runtime object detected while "
            "IndStocks-only mode is enabled."
        )

    return broker


def get_runtime_broker() -> Any:

    from backend_v2.broker.registry import (
        get_broker,
    )

    return _assert_indstocks(
        get_broker()
    )


def get_market_data_broker() -> Any:

    return get_runtime_broker()


def get_execution_broker() -> Any:

    return get_runtime_broker()


def get_portfolio_broker() -> Any:

    return get_runtime_broker()
