"""Tests for backend_v2 mock market mode and lifecycle injection."""

import os

from backend_v2.config import settings
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.mock_market import MockMarketFeed


def test_market_mode_defaults_to_live():
    os.environ.pop("MARKET_MODE", None)
    assert settings.MARKET_MODE == "LIVE"


def test_market_mode_invalid_values_fall_back_to_live(monkeypatch):
    monkeypatch.setenv("MARKET_MODE", "unsupported")
    assert settings.MARKET_MODE == "LIVE"


def test_lifecycle_uses_mock_market_feed_when_market_mode_is_mock(monkeypatch):
    monkeypatch.setenv("MARKET_MODE", "MOCK")

    lm = LifecycleManager(service_registry=ServiceRegistry(), dependency_container=DependencyContainer())
    lm.bootstrap()
    result = lm.get_or_initialize_layer1()

    market_feed = lm.dependency_container.resolve("market_feed")
    assert isinstance(market_feed, MockMarketFeed)
    assert result["status"] == "READY"


def test_mock_market_feed_subscribe_unsubscribe_does_not_error():
    feed = MockMarketFeed()
    feed.startup()

    feed.subscribe([1, 2, 3])
    assert feed.subscriptions == {1, 2, 3}

    feed.unsubscribe([2])
    assert feed.subscriptions == {1, 3}
    assert feed.is_running is True

    feed.disconnect()
    assert feed.is_running is False
