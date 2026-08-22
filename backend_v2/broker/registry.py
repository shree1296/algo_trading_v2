"""
Central Broker Registry.

RUNTIME POLICY
==============

This runtime is currently IndStocks-only.

Allowed runtime broker:

    indstocks

Zerodha implementations may remain in the repository for
historical/testing purposes, but they MUST NOT be resolved
through this registry.

Architecture:

    Market Data  -> IndStocks
    Execution    -> IndStocks
    Portfolio    -> IndStocks
    Capital      -> IndStocks
"""

from __future__ import annotations

import os
from typing import Any

from backend_v2.broker.indstocks_adapter import IndStocksAdapter


class UnknownBrokerError(RuntimeError):
    """Raised when an unsupported broker is requested."""


class BrokerRegistry:
    """
    Central runtime broker registry.

    Only IndStocks is available at runtime.
    """

    _BROKERS = {
        "indstocks": IndStocksAdapter,
    }

    @classmethod
    def get(
        cls,
        broker_name: str | None = None,
    ) -> Any:

        requested = (
            broker_name
            or os.getenv("ACTIVE_BROKER")
            or os.getenv("BROKER")
            or os.getenv("DEFAULT_BROKER")
            or "indstocks"
        )

        normalized = str(
            requested
        ).strip().lower()

        # ---------------------------------------------------------------------
        # HARD RUNTIME POLICY
        # ---------------------------------------------------------------------

        if normalized != "indstocks":

            raise UnknownBrokerError(
                "Broker runtime policy violation: "
                f"requested={normalized!r}. "
                "Only 'indstocks' is enabled."
            )

        adapter_class = cls._BROKERS["indstocks"]

        return adapter_class()


def get_broker(
    broker_name: str | None = None,
) -> Any:
    """
    Resolve the active runtime broker.

    The runtime policy permits IndStocks only.
    """

    return BrokerRegistry.get(
        broker_name
    )
