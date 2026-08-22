
"""
Central Broker Policy.

Algo Trading V2 currently operates in strict IndStocks-only mode.

Runtime architecture:

    Market Data   -> IndStocks
    Portfolio     -> IndStocks
    Capital       -> IndStocks
    Execution     -> IndStocks

Zerodha modules may remain in the repository for compatibility or migration,
but they are forbidden from production runtime resolution.
"""

from __future__ import annotations

import os


INDSTOCKS = "indstocks"


def normalize_broker(value):
    if value is None:
        return None

    return str(value).strip().lower()


def get_active_broker() -> str:

    configured = (
        os.getenv("ACTIVE_BROKER")
        or os.getenv("BROKER")
        or os.getenv("DEFAULT_BROKER")
        or INDSTOCKS
    )

    broker = normalize_broker(configured)

    if broker != INDSTOCKS:
        raise RuntimeError(
            "BROKER POLICY VIOLATION: "
            f"runtime broker must be '{INDSTOCKS}', "
            f"but resolved '{broker}'"
        )

    return INDSTOCKS


def assert_indstocks_only(
    broker=None,
    component: str = "unknown",
) -> None:

    if broker is None:
        return

    broker_name = broker.__class__.__name__.lower()
    module_name = broker.__class__.__module__.lower()

    forbidden = (
        "zerodha",
        "kite",
    )

    for value in forbidden:

        if value in broker_name or value in module_name:

            raise RuntimeError(
                "BROKER POLICY VIOLATION: "
                f"component '{component}' resolved forbidden broker "
                f"'{broker.__class__.__module__}.{broker.__class__.__name__}'"
            )


def get_broker_roles() -> dict[str, str]:

    broker = get_active_broker()

    return {
        "market_data": broker,
        "execution": broker,
        "portfolio": broker,
        "capital": broker,
    }
