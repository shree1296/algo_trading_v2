"""
IndStocks Runtime Guard

Central runtime broker safety boundary.

This module provides compatibility for existing runtime callers while
enforcing an IndStocks-only broker policy.

Supported public API:

    assert_indstocks_only(...)
    assert_runtime_broker(...)
    get_runtime_broker_name()
    ensure_indstocks_runtime()

The assert_runtime_broker function intentionally accepts flexible arguments
because older callers may use:

    assert_runtime_broker(broker)
    assert_runtime_broker(broker, "portfolio")
    assert_runtime_broker(broker, component="portfolio")
    assert_runtime_broker(
        broker=broker,
        component="portfolio",
    )
"""

from __future__ import annotations

import os
from typing import Any


INDSTOCKS_NAME = "indstocks"


def _normalize_broker_name(
    broker: Any,
) -> str:
    """
    Extract and normalize a broker name safely.

    Supports:
        - "indstocks"
        - broker.broker_name
        - broker.broker_name()
        - broker.name
        - broker.name()
        - broker class/module inspection
    """

    if broker is None:
        return ""

    if isinstance(
        broker,
        str,
    ):
        return broker.strip().lower()

    for attribute in (
        "broker_name",
        "name",
        "broker",
    ):

        try:
            value = getattr(
                broker,
                attribute,
                None,
            )

            if callable(value):
                value = value()

            if value:
                return str(value).strip().lower()

        except Exception:
            pass

    try:
        module_name = (
            broker.__class__.__module__
        ).lower()

        class_name = (
            broker.__class__.__name__
        ).lower()

        combined = (
            f"{module_name}.{class_name}"
        )

        if "indstock" in combined:
            return INDSTOCKS_NAME

        return combined

    except Exception:
        return ""


def get_runtime_broker_name() -> str:
    """
    Resolve the configured runtime broker name.

    Environment remains authoritative for policy.
    """

    for key in (
        "ACTIVE_BROKER",
        "BROKER",
        "DEFAULT_BROKER",
    ):

        value = os.getenv(
            key,
            "",
        ).strip().lower()

        if value:
            return value

    return INDSTOCKS_NAME


def ensure_indstocks_runtime(
    component: str | None = None,
) -> str:
    """
    Verify that runtime policy allows only IndStocks.
    """

    configured = (
        get_runtime_broker_name()
    )

    if configured != INDSTOCKS_NAME:

        location = (
            f" for component '{component}'"
            if component
            else ""
        )

        raise RuntimeError(
            "IndStocks-only runtime policy violation"
            f"{location}: "
            f"configured broker is '{configured}', "
            f"expected '{INDSTOCKS_NAME}'."
        )

    return configured


def assert_indstocks_only(
    broker: Any = None,
    component: str | None = None,
    **kwargs: Any,
) -> Any:
    """
    Compatibility API used by runtime modules.

    If a broker object is supplied:
        - validates runtime policy
        - validates that the broker is IndStocks

    If no broker object is supplied:
        - validates configured runtime policy only

    Returns the original broker object unchanged.
    """

    if component is None:
        component = kwargs.get(
            "component"
        )

    ensure_indstocks_runtime(
        component=component
    )

    if broker is None:
        return broker

    normalized = (
        _normalize_broker_name(
            broker
        )
    )

    if (
        normalized != INDSTOCKS_NAME
        and "indstock" not in normalized
    ):

        location = (
            f" for component '{component}'"
            if component
            else ""
        )

        raise RuntimeError(
            "IndStocks-only runtime broker violation"
            f"{location}: "
            f"resolved broker '{normalized}' "
            "is not IndStocks."
        )

    return broker


def assert_runtime_broker(
    broker: Any = None,
    component: str | None = None,
    **kwargs: Any,
) -> Any:
    """
    Backward-compatible runtime broker assertion.

    IMPORTANT:
    Existing callers use different signatures.

    Supported examples:

        assert_runtime_broker(broker)

        assert_runtime_broker(
            broker,
            "portfolio",
        )

        assert_runtime_broker(
            broker,
            component="portfolio",
        )

        assert_runtime_broker(
            broker=broker,
            component="portfolio",
        )

    Any additional compatibility keyword arguments are ignored unless they
    contain a component name.
    """

    if broker is None:
        broker = kwargs.get(
            "runtime_broker"
        )

    if broker is None:
        broker = kwargs.get(
            "client"
        )

    if component is None:
        component = kwargs.get(
            "component"
        )

    return assert_indstocks_only(
        broker=broker,
        component=component,
    )
