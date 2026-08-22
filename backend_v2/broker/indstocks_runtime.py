"""
Authoritative IndStocks runtime broker facade.

All runtime broker domains resolve through this module.

    Market Data -> IndStocks
    Execution   -> IndStocks
    Portfolio   -> IndStocks
"""

from __future__ import annotations

from typing import Any

from backend_v2.broker.runtime_guard import (
    assert_indstocks_only,
)


def get_runtime_broker() -> Any:

    assert_indstocks_only()

    from backend_v2.broker.registry import (
        get_broker,
    )

    return get_broker(
        "indstocks"
    )


def get_market_data_broker() -> Any:

    return get_runtime_broker()


def get_execution_broker() -> Any:

    return get_runtime_broker()


def get_portfolio_broker() -> Any:

    return get_runtime_broker()
