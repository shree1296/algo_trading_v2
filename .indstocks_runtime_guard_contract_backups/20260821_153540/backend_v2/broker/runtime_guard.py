"""
Runtime broker guard.

Ensures that no runtime service accidentally resolves Zerodha
when the application is configured for IndStocks-only operation.
"""

from __future__ import annotations

import os


class BrokerRuntimeViolation(RuntimeError):
    """Raised when a forbidden broker is requested."""


def assert_indstocks_only(
    broker_name: str | None = None,
) -> str:

    configured = (
        broker_name
        or os.getenv("ACTIVE_BROKER")
        or os.getenv("BROKER")
        or os.getenv("DEFAULT_BROKER")
        or "indstocks"
    )

    normalized = str(
        configured
    ).strip().lower()

    if normalized != "indstocks":

        raise BrokerRuntimeViolation(
            "IndStocks-only runtime policy violation: "
            f"{normalized!r} requested."
        )

    return "indstocks"
