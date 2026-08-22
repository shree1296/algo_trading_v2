"""
IndStocks Runtime Guard

Central runtime broker policy.

This module intentionally provides compatibility functions used by older
runtime modules while enforcing an IndStocks-only runtime policy.
"""

from __future__ import annotations

import os
from typing import Any


INDSTOCKS_BROKER_NAME = "indstocks"


class BrokerRuntimeError(RuntimeError):
    """Raised when runtime broker policy is violated."""


def _normalized(value: Any) -> str:
    if value is None:
        return ""

    return str(value).strip().lower()


def get_runtime_broker_name() -> str:
    """
    Resolve the configured runtime broker name.

    Environment priority:
        ACTIVE_BROKER
        BROKER
        DEFAULT_BROKER

    Default:
        indstocks
    """

    for key in (
        "ACTIVE_BROKER",
        "BROKER",
        "DEFAULT_BROKER",
    ):
        value = _normalized(
            os.getenv(key)
        )

        if value:
            return value

    return INDSTOCKS_BROKER_NAME


def assert_indstocks_runtime() -> str:
    """
    Enforce the global IndStocks-only runtime policy.
    """

    broker_name = get_runtime_broker_name()

    if broker_name != INDSTOCKS_BROKER_NAME:
        raise BrokerRuntimeError(
            "Runtime broker policy violation: "
            f"expected '{INDSTOCKS_BROKER_NAME}', "
            f"received '{broker_name}'."
        )

    zerodha_enabled = _normalized(
        os.getenv("ZERODHA_ENABLED")
    )

    if zerodha_enabled in (
        "true",
        "1",
        "yes",
        "on",
    ):
        raise BrokerRuntimeError(
            "Runtime broker policy violation: "
            "ZERODHA_ENABLED must not be enabled "
            "for the IndStocks-only runtime."
        )

    return broker_name


def assert_runtime_broker(
    broker: Any = None,
    expected: str = INDSTOCKS_BROKER_NAME,
) -> Any:
    """
    Compatibility guard expected by existing runtime modules.

    Usage patterns supported:

        assert_runtime_broker()

        assert_runtime_broker(broker)

        assert_runtime_broker(
            broker,
            expected="indstocks",
        )

    The function returns the broker object unchanged after validation.

    If no broker object is supplied, the configured runtime broker name
    is validated and returned as a string.
    """

    expected_name = _normalized(
        expected
    ) or INDSTOCKS_BROKER_NAME

    if expected_name != INDSTOCKS_BROKER_NAME:
        raise BrokerRuntimeError(
            "Only IndStocks is permitted as the runtime broker. "
            f"Requested expected broker: '{expected_name}'."
        )

    assert_indstocks_runtime()

    if broker is None:
        return INDSTOCKS_BROKER_NAME

    broker_name = None

    if hasattr(
        broker,
        "broker_name",
    ):
        candidate = getattr(
            broker,
            "broker_name",
        )

        try:
            broker_name = (
                candidate()
                if callable(candidate)
                else candidate
            )
        except Exception:
            broker_name = None

    if broker_name is not None:
        normalized_name = _normalized(
            broker_name
        )

        if normalized_name and normalized_name != INDSTOCKS_BROKER_NAME:
            raise BrokerRuntimeError(
                "Runtime broker instance violation: "
                f"expected '{INDSTOCKS_BROKER_NAME}', "
                f"received '{normalized_name}'."
            )

    return broker


def assert_runtime_broker_name(
    broker_name: Any,
) -> str:
    """
    Validate an explicit broker name.

    Compatibility helper for modules that validate broker identifiers
    before resolving a broker object.
    """

    normalized_name = _normalized(
        broker_name
    )

    if normalized_name != INDSTOCKS_BROKER_NAME:
        raise BrokerRuntimeError(
            "Runtime broker policy violation: "
            f"expected '{INDSTOCKS_BROKER_NAME}', "
            f"received '{normalized_name}'."
        )

    assert_indstocks_runtime()

    return normalized_name


def is_indstocks_runtime() -> bool:
    """
    Return True when the configured runtime is valid for IndStocks.
    """

    try:
        assert_indstocks_runtime()
        return True

    except Exception:
        return False


__all__ = [
    "BrokerRuntimeError",
    "INDSTOCKS_BROKER_NAME",
    "get_runtime_broker_name",
    "assert_indstocks_runtime",
    "assert_runtime_broker",
    "assert_runtime_broker_name",
    "is_indstocks_runtime",
]
