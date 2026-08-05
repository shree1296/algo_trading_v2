from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer19_capital.capital_engine import CapitalEngine
from backend_v2.layer19_capital.capital_manager import CapitalManager
from backend_v2.layer19_capital.capital_runtime import CapitalRuntime
from backend_v2.layer19_capital.capital_validator import CapitalValidator
from backend_v2.storage.capital_repository import CapitalRepository


def test_lifecycle_initializes_layer19_capital_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer19"]["status"] == "READY"
    assert lifecycle.service_registry.has("capital_manager")
    assert lifecycle.service_registry.has("capital_engine")
    assert lifecycle.service_registry.has("capital_runtime")
    assert lifecycle.service_registry.has("capital_registry")


def test_dependency_container_capital_providers():
    container = DependencyContainer()
    repository = CapitalRepository()
    manager = CapitalManager(repository=repository)
    runtime = CapitalRuntime(manager=manager)

    container.register("capital_repository", repository)
    container.register("capital_manager", manager)
    container.register("capital_runtime", runtime)

    from backend_v2.core.dependencies import (
        get_capital_allocator,
        get_capital_engine,
        get_capital_manager,
        get_capital_repository,
        get_capital_runtime,
        get_kelly_optimizer,
        get_opportunity_allocator,
        get_scanner_budget,
        set_dependency_container,
    )

    set_dependency_container(container)

    assert get_capital_repository() is repository
    assert get_capital_manager() is manager
    assert get_capital_runtime() is runtime
    assert get_capital_engine() is not None
    assert get_capital_allocator() is not None
    assert get_kelly_optimizer() is not None
    assert get_scanner_budget() is not None
    assert get_opportunity_allocator() is not None


def test_capital_optimization_and_repository_persistence():
    repository = CapitalRepository()
    engine = CapitalEngine()
    manager = CapitalManager(repository=repository, engine=engine)
    payload = {
        "positions": [
            {"symbol": "TCS", "expected_return": 0.2, "confidence": 0.8},
            {"symbol": "HDFC", "expected_return": 0.15, "confidence": 0.65},
        ],
        "total_capital": 1000000,
        "reserved_capital": 150000,
        "portfolio_win_probability": 0.6,
        "win_loss_ratio": 1.8,
        "scanner_targets": ["Momentum", "Mean Reversion", "Gamma"],
    }

    result = manager.optimize(payload)

    assert result["valid"]
    assert result["allocation"]["allocated_capital"] > 0
    assert result["sizing"]["kelly_fraction"] >= 0
    assert result["budget"]["scanner_budgets"]
    assert repository.get_latest("CAPITAL_PLANS") is not None


def test_capital_runtime_subscribes_to_portfolio_summary_events():
    bus = EventBus()
    repository = CapitalRepository()
    manager = CapitalManager(repository=repository)
    runtime = CapitalRuntime(manager=manager, bus=bus)
    runtime.start()

    published: list[dict[str, Any]] = []
    bus.subscribe("CAPITAL_ALLOCATION_COMPLETE_EVENT", lambda payload: published.append(payload))

    summary_payload = {"total_capital": 1000000, "portfolio_win_probability": 0.62, "win_loss_ratio": 1.7, "positions": [{"symbol": "INFY", "expected_return": 0.18, "confidence": 0.7}], "scanner_targets": ["Momentum"]}
    bus.publish_threadsafe("PORTFOLIO_SUMMARY_EVENT", summary_payload)

    assert repository.get_latest("CAPITAL_PLANS") is not None


def test_thread_safety_of_capital_manager():
    repository = CapitalRepository()
    manager = CapitalManager(repository=repository)

    def task() -> None:
        manager.optimize({"positions": [{"symbol": "INFY", "confidence": 0.7, "expected_return": 0.18}]})

    with ThreadPoolExecutor(max_workers=5) as ex:
        futures = [ex.submit(task) for _ in range(10)]
        for future in futures:
            future.result()

    assert len(repository.list("CAPITAL_PLANS")) >= 10
