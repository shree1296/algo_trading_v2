
"""
M2 Broker Registry / Factory.

Broker resolution is explicit.

Rules:
    BROKER=zerodha   -> ZerodhaAdapter
    BROKER=indstocks -> IndStocksAdapter
    unknown value   -> explicit failure

There is NO automatic fallback.
"""

from __future__ import annotations

import os
from typing import Any, Callable

from backend_v2.broker.adapter import BrokerAdapter

from backend_v2.broker.indstocks_adapter import IndStocksAdapter


class UnknownBrokerError(ValueError):
    """Raised when BROKER is not registered."""


class BrokerRegistry:
    """
    Explicit broker registry.

    No automatic fallback is performed.
    """

    _factories: dict[str, Callable[..., BrokerAdapter]] = {
        "zerodha": ZerodhaAdapter,
        "indstocks": IndStocksAdapter,
    }

    @classmethod
    def register(
        cls,
        name: str,
        factory: Callable[..., BrokerAdapter],
    ) -> None:
        normalized = str(name).strip().lower()

        if not normalized:
            raise ValueError(
                "Broker name cannot be empty."
            )

        if normalized in cls._factories:
            raise ValueError(
                f"Broker '{normalized}' is already registered."
            )

        cls._factories[normalized] = factory

    @classmethod
    def supported_brokers(cls) -> tuple[str, ...]:
        return tuple(sorted(cls._factories))

    @classmethod
    def resolve_name(
        cls,
        value: str | None = None,
    ) -> str:
        broker = (
            value
            if value is not None
            else os.getenv("BROKER", "indstocks")
        )

        broker = str(broker).strip().lower()

        if broker not in cls._factories:
            raise UnknownBrokerError(
                f"Unknown broker '{broker}'. "
                f"Supported brokers: "
                f"{', '.join(cls.supported_brokers())}. "
                f"No broker fallback is performed."
            )

        return broker

    @classmethod
    def create(
        cls,
        broker: str | None = None,
        **kwargs: Any,
    ) -> BrokerAdapter:
        name = cls.resolve_name(broker)

        adapter = cls._factories[name](**kwargs)

        if not isinstance(adapter, BrokerAdapter):
            raise TypeError(
                f"Broker factory '{name}' returned "
                f"{type(adapter).__name__}, not BrokerAdapter."
            )

        return adapter


def get_broker(
    broker: str | None = None,
    **kwargs: Any,
) -> BrokerAdapter:
    _assert_indstocks_runtime()
    """
    Canonical application-level broker factory.
    """
    return BrokerRegistry.create(
        broker=broker,
        **kwargs,
    )


# ---------------------------------------------------------------------------
# INDSTOCKS-ONLY RUNTIME POLICY
# ---------------------------------------------------------------------------

def _assert_indstocks_runtime() -> None:
    import os

    active = os.getenv(
        "ACTIVE_BROKER",
        os.getenv("BROKER", "indstocks"),
    ).strip().lower()

    if active != "indstocks":
        raise RuntimeError(
            "Broker policy violation: "
            f"ACTIVE_BROKER={active!r}; "
            "only 'indstocks' is permitted."
        )
