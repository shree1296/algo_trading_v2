from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer17_strategy.market_context import MarketContext
from backend_v2.layer17_strategy.strategy_engine import StrategyEngine
from backend_v2.layer17_strategy.strategy_manager import StrategyManager
from backend_v2.layer17_strategy.strategy_runtime import StrategyRuntime
from backend_v2.layer17_strategy.strategy_selector import StrategySelector
from backend_v2.layer17_strategy.strategy_validator import StrategyValidator
from backend_v2.layer17_strategy.strategy_weights import StrategyWeights
from backend_v2.storage.strategy_repository import StrategyRepository


def test_lifecycle_initializes_layer17_strategy_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer17"]["status"] == "READY"
    assert lifecycle.service_registry.has("strategy_manager")
    assert lifecycle.service_registry.has("strategy_engine")
    assert lifecycle.service_registry.has("strategy_runtime")
    assert lifecycle.service_registry.has("strategy_registry")


def test_dependency_container_strategy_providers():
    container = DependencyContainer()
    repository = StrategyRepository()
    manager = StrategyManager(repository=repository, bus=EventBus())
    runtime = StrategyRuntime(manager=manager)

    container.register("strategy_repository", repository)
    container.register("strategy_manager", manager)
    container.register("strategy_runtime", runtime)

    from backend_v2.core.dependencies import get_strategy_engine, get_strategy_manager, get_strategy_selector, get_market_context, get_strategy_weights, get_strategy_runtime
    from backend_v2.core.dependencies import set_dependency_container

    set_dependency_container(container)

    assert get_strategy_manager() is manager
    assert get_strategy_runtime() is runtime
    assert get_strategy_selector() is not None
    assert get_market_context() is not None
    assert get_strategy_weights() is not None
    assert get_strategy_engine() is not None


def test_strategy_selection_and_weight_calculation():
    repository = StrategyRepository()
    selector = StrategySelector()
    weights = StrategyWeights()
    validator = StrategyValidator()
    context = MarketContext()
    engine = StrategyEngine(selector=selector, weights=weights, validator=validator, repository=repository, market_context=context)
    manager = StrategyManager(repository=repository, engine=engine, bus=EventBus())

    result = manager.select_active_strategies({"regime": "TRENDING", "volatility": "HIGH", "liquidity": "ADEQUATE"})

    assert result is not None
    assert result["active_strategies"]
    assert result["weights"]
    assert abs(sum(result["weights"].values()) - 1.0) < 1e-9
    assert repository.get_latest("ACTIVE_STRATEGIES") is not None
    assert repository.get_latest("STRATEGY_WEIGHTS") is not None


def test_strategy_activation_and_runtime_event_publish():
    bus = EventBus()
    repository = StrategyRepository()
    manager = StrategyManager(repository=repository, bus=bus)
    runtime = StrategyRuntime(manager=manager)
    runtime.initialize()

    published: list[dict[str, Any]] = []
    bus.subscribe("ACTIVE_STRATEGIES_EVENT", lambda payload: published.append(payload))

    manager.activate_strategy("Momentum", reason="regime_shift")
    manager.disable_strategy("Momentum", reason="confidence_drop")
    manager.enable_strategy("Gamma", reason="iv_regime")

    assert repository.get_latest("ACTIVE_STRATEGIES") is not None
    assert repository.get_latest("STRATEGY_HISTORY") is not None
    assert published


def test_thread_safety_of_strategy_manager():
    repository = StrategyRepository()
    manager = StrategyManager(repository=repository, bus=EventBus())

    def task() -> None:
        manager.select_active_strategies({"regime": "SIDEWAYS", "volatility": "LOW"})

    with ThreadPoolExecutor(max_workers=5) as ex:
        futures = [ex.submit(task) for _ in range(10)]
        for future in futures:
            future.result()

    assert len(repository.list("ACTIVE_STRATEGIES")) >= 10
