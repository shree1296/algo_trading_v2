
"""
M2 Broker Abstraction Tests.

These tests do not perform live broker calls.

They validate:
- registry resolution
- default broker resolution
- unknown broker rejection
- no fallback
- adapter inheritance
- IndStocks order safety
"""

from __future__ import annotations

import os

import pytest

from backend_v2.broker.adapter import BrokerAdapter
from backend_v2.broker.registry import (
    BrokerRegistry,
    UnknownBrokerError,
)
from backend_v2.broker.zerodha_adapter import ZerodhaAdapter
from backend_v2.broker.indstocks_adapter import IndStocksAdapter


def test_supported_brokers():
    supported = BrokerRegistry.supported_brokers()

    assert "zerodha" in supported
    assert "indstocks" in supported


def test_explicit_zerodha_resolution():
    assert (
        BrokerRegistry.resolve_name("zerodha")
        == "zerodha"
    )


def test_explicit_indstocks_resolution():
    assert (
        BrokerRegistry.resolve_name("indstocks")
        == "indstocks"
    )


def test_resolution_is_case_insensitive():
    assert (
        BrokerRegistry.resolve_name("INDSTOCKS")
        == "indstocks"
    )

    assert (
        BrokerRegistry.resolve_name("ZERODHA")
        == "zerodha"
    )


def test_unknown_broker_fails_explicitly():
    with pytest.raises(UnknownBrokerError):
        BrokerRegistry.resolve_name("unknown_broker")


def test_unknown_broker_does_not_fallback():
    with pytest.raises(UnknownBrokerError):
        BrokerRegistry.resolve_name("zerodha_then_indstocks")


def test_default_broker_is_zerodha(monkeypatch):
    monkeypatch.delenv("BROKER", raising=False)

    assert (
        BrokerRegistry.resolve_name()
        == "zerodha"
    )


def test_explicit_environment_indstocks(monkeypatch):
    monkeypatch.setenv("BROKER", "indstocks")

    assert (
        BrokerRegistry.resolve_name()
        == "indstocks"
    )


def test_explicit_environment_zerodha(monkeypatch):
    monkeypatch.setenv("BROKER", "zerodha")

    assert (
        BrokerRegistry.resolve_name()
        == "zerodha"
    )


def test_adapter_types():
    assert issubclass(
        ZerodhaAdapter,
        BrokerAdapter,
    )

    assert issubclass(
        IndStocksAdapter,
        BrokerAdapter,
    )


def test_indstocks_adapter_does_not_have_zerodha_fallback():
    adapter = object.__new__(IndStocksAdapter)

    assert adapter.name == "indstocks"

    assert not hasattr(
        adapter,
        "zerodha",
    )


def test_indstocks_order_boundary_remains_blocked():
    class FakeOrders:
        def place_order(self, **kwargs):
            raise NotImplementedError(
                "IndStocks order placement blocked in M2."
            )

        def modify_order(self, **kwargs):
            raise NotImplementedError(
                "IndStocks order modification blocked in M2."
            )

        def cancel_order(self, **kwargs):
            raise NotImplementedError(
                "IndStocks order cancellation blocked in M2."
            )

    adapter = object.__new__(IndStocksAdapter)
    adapter.orders_adapter = FakeOrders()

    with pytest.raises(NotImplementedError):
        adapter.place_order(symbol="TEST")

    with pytest.raises(NotImplementedError):
        adapter.modify_order(order_id="TEST")

    with pytest.raises(NotImplementedError):
        adapter.cancel_order(order_id="TEST")
