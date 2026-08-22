
"""
Central IndStocks-only broker resolver.
"""

from __future__ import annotations

from backend_v2.broker.broker_policy import (
    get_active_broker,
)

from backend_v2.broker.runtime_guard import (
    assert_runtime_broker,
)


def get_indstocks_broker():

    get_active_broker()

    from backend_v2.broker.registry import get_broker

    broker = get_broker()

    return assert_runtime_broker(
        broker=broker,
        component="central_broker_resolver",
    )
