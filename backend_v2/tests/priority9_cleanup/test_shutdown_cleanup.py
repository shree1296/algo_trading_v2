import asyncio
import time
from typing import Callable

import pytest
from backend_v2.core.event_bus import event_bus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.layer1_market.subscription_manager import DynamicSubscriptionManager
from backend_v2.mock_market.market_feed import MockMarketFeed
from backend_v2.tests.priority9_cleanup.cleanup_assertions import (
    assert_dependency_container_empty,
    assert_event_bus_clean,
    assert_service_registry_empty,
    assert_thread_names_terminated,
)


def _reset_shared_runtime_state() -> None:
    event_bus.clear()
    ServiceRegistry().clear()
    DependencyContainer().clear()


def test_lifecycle_shutdown_resets_shared_runtime_state(monkeypatch) -> None:
    monkeypatch.setenv("MARKET_MODE", "MOCK")
    _reset_shared_runtime_state()

    lifecycle_manager = LifecycleManager(
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    lifecycle_manager.bootstrap()

    event_count_before = len(event_bus.subscribers.get("FEATURE_VECTOR_UPDATED_EVENT", []))
    event_bus.subscribe("TEST_CLEANUP_EVENT", lambda payload: None)
    assert len(event_bus.subscribers.get("TEST_CLEANUP_EVENT", [])) == 1
    assert event_count_before >= 1

    asyncio.run(lifecycle_manager.shutdown())

    assert_service_registry_empty(ServiceRegistry())
    assert_dependency_container_empty(DependencyContainer())
    assert_event_bus_clean(
        event_bus,
        permitted_event_counts={"FEATURE_VECTOR_UPDATED_EVENT": 1},
    )
    assert LifecycleManager._bootstrapped is False
    assert lifecycle_manager.service_registry is None
    assert lifecycle_manager.dependency_container is None


def test_lifecycle_restart_after_shutdown_is_safe(monkeypatch) -> None:
    monkeypatch.setenv("MARKET_MODE", "MOCK")
    _reset_shared_runtime_state()

    first_lifecycle = LifecycleManager(service_registry=ServiceRegistry(), dependency_container=DependencyContainer())
    first_lifecycle.bootstrap()
    asyncio.run(first_lifecycle.shutdown())

    second_lifecycle = LifecycleManager(service_registry=ServiceRegistry(), dependency_container=DependencyContainer())
    result = second_lifecycle.bootstrap()

    assert result["layer1"]["status"] == "READY"
    assert result["layer1"]["initialized"] is True
    assert second_lifecycle.service_registry is not None
    assert second_lifecycle.dependency_container is not None
    assert second_lifecycle.service_registry.get("event_bus") is event_bus
    assert second_lifecycle.dependency_container.resolve("market_feed") is not None
    assert second_lifecycle.dependency_container.resolve("market_feed").is_running is False

    asyncio.run(second_lifecycle.shutdown())
    _reset_shared_runtime_state()


def test_dynamic_subscription_manager_shutdown_releases_threads(monkeypatch) -> None:
    monkeypatch.setenv("MARKET_MODE", "MOCK")
    _reset_shared_runtime_state()

    # Ensure the subscription manager starts in a separate thread.
    monkeypatch.setattr(
        "backend_v2.layer1_market.market_state.initialize_token_symbol_map",
        lambda: 0,
    )

    manager = DynamicSubscriptionManager(MockMarketFeed())
    manager.startup()

    time.sleep(0.1)

    assert manager._monitor_thread is not None
    assert manager._monitor_thread.is_alive()

    manager.disconnect()

    assert not manager._monitor_thread or not manager._monitor_thread.is_alive()
    assert manager._executor is None
    assert_thread_names_terminated({"SubscriptionManagerMonitorThread"})
