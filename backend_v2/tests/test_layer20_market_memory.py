from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer20_market_memory.market_memory_engine import MarketMemoryEngine
from backend_v2.layer20_market_memory.market_memory_manager import MarketMemoryManager
from backend_v2.layer20_market_memory.market_memory_runtime import MarketMemoryRuntime
from backend_v2.storage.market_memory_repository import MarketMemoryRepository


def test_lifecycle_initializes_layer20_market_memory_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer20"]["status"] == "READY"
    assert lifecycle.service_registry.has("market_memory_manager")
    assert lifecycle.service_registry.has("market_memory_engine")
    assert lifecycle.service_registry.has("market_memory_runtime")
    assert lifecycle.service_registry.has("market_memory_registry")


def test_dependency_container_market_memory_providers():
    container = DependencyContainer()
    repository = MarketMemoryRepository()
    manager = MarketMemoryManager(repository=repository)
    runtime = MarketMemoryRuntime(manager=manager)

    container.register("market_memory_repository", repository)
    container.register("market_memory_manager", manager)
    container.register("market_memory_runtime", runtime)

    from backend_v2.core.dependencies import (
        get_market_memory_engine,
        get_market_memory_manager,
        get_market_memory_repository,
        get_market_memory_runtime,
        set_dependency_container,
    )

    set_dependency_container(container)

    assert get_market_memory_repository() is repository
    assert get_market_memory_manager() is manager
    assert get_market_memory_runtime() is runtime
    assert get_market_memory_engine() is not None


def test_market_memory_runtime_persists_historical_events():
    bus = EventBus()
    repository = MarketMemoryRepository()
    manager = MarketMemoryManager(repository=repository)
    runtime = MarketMemoryRuntime(manager=manager, bus=bus)
    runtime.start()

    bus.publish_threadsafe("MARKET_REGIME_EVENT", {"regime": "BULL", "confidence": 0.82, "timestamp": "2026-01-01T10:00:00Z"})
    bus.publish_threadsafe("PORTFOLIO_SUMMARY_EVENT", {"total_capital": 500000, "portfolio_win_probability": 0.6, "win_loss_ratio": 1.7, "timestamp": "2026-01-01T10:05:00Z"})
    bus.publish_threadsafe("SIGNAL_GENERATED_EVENT", {"symbol": "NIFTY", "signal": "BUY", "confidence": 0.73, "timestamp": "2026-01-01T10:06:00Z"})

    assert repository.get_latest("MARKET_REGIME_HISTORY") is not None
    assert repository.get_latest("PORTFOLIO_SUMMARY_HISTORY") is not None
    assert repository.get_latest("SIGNAL_HISTORY") is not None
    assert repository.get_latest("MARKET_MEMORY_SUMMARIES") is not None


def test_thread_safety_of_market_memory_manager():
    repository = MarketMemoryRepository()
    manager = MarketMemoryManager(repository=repository)

    def task() -> None:
        manager.record_event("SIGNAL_GENERATED_EVENT", {"symbol": "INFY", "signal": "BUY", "confidence": 0.78})

    with ThreadPoolExecutor(max_workers=5) as ex:
        futures = [ex.submit(task) for _ in range(10)]
        for future in futures:
            future.result()

    assert len(repository.list("SIGNAL_HISTORY")) >= 10
