
"""
Runtime broker guard.

Use this at service boundaries to ensure Zerodha/Kite objects cannot
accidentally enter the active production pipeline.
"""

from __future__ import annotations

from backend_v2.broker.broker_policy import (
    assert_indstocks_only,
)


def assert_runtime_broker(
    broker,
    component: str,
):

    if broker is None:
        raise RuntimeError(
            f"{component}: broker is None"
        )

    assert_indstocks_only(
        broker=broker,
        component=component,
    )

    return broker
