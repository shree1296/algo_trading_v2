from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer18_portfolio.portfolio_manager import PortfolioManager
from backend_v2.layer18_portfolio.portfolio_runtime import PortfolioRuntime
from backend_v2.storage.portfolio_repository import PortfolioRepository


def test_lifecycle_initializes_layer18_portfolio_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer18"]["status"] == "READY"
    assert lifecycle.service_registry.has("portfolio_manager")
    assert lifecycle.service_registry.has("portfolio_engine")
    assert lifecycle.service_registry.has("portfolio_runtime")
    assert lifecycle.service_registry.has("portfolio_registry")


def test_dependency_container_portfolio_providers():
    container = DependencyContainer()
    repository = PortfolioRepository()
    manager = PortfolioManager(repository=repository, bus=EventBus())
    runtime = PortfolioRuntime(manager=manager)

    container.register("portfolio_repository", repository)
    container.register("portfolio_manager", manager)
    container.register("portfolio_runtime", runtime)

    from backend_v2.core.dependencies import (
        get_correlation_engine,
        get_exposure_engine,
        get_hedge_recommender,
        get_index_risk_engine,
        get_portfolio_engine,
        get_portfolio_manager,
        get_portfolio_probability,
        get_portfolio_runtime,
        get_sector_risk_engine,
        set_dependency_container,
    )

    set_dependency_container(container)

    assert get_portfolio_manager() is manager
    assert get_portfolio_runtime() is runtime
    assert get_portfolio_engine() is not None
    assert get_correlation_engine() is not None
    assert get_exposure_engine() is not None
    assert get_sector_risk_engine() is not None
    assert get_index_risk_engine() is not None
    assert get_hedge_recommender() is not None
    assert get_portfolio_probability() is not None


def test_portfolio_analysis_and_repository_persistence():
    repository = PortfolioRepository()
    manager = PortfolioManager(repository=repository, bus=EventBus())
    payload = {
        "positions": [
            {"symbol": "RELIANCE", "sector": "IT", "side": "LONG", "exposure": 120000, "delta": 3000, "gamma": 150, "theta": -40, "vega": 120},
            {"symbol": "HDFCBANK", "sector": "BANKING", "side": "LONG", "exposure": 90000, "delta": 2200, "gamma": 100, "theta": -30, "vega": 90},
            {"symbol": "TCS", "sector": "IT", "side": "SHORT", "exposure": 70000, "delta": -1800, "gamma": -80, "theta": 20, "vega": -40},
        ]
    }

    result = manager.analyze_portfolio(payload)

    assert result is not None
    assert result["correlation"]["correlation"] >= 0.0
    assert result["exposure"]["net_exposure"] != 0
    assert result["sector_risk"]["sector_concentration"]
    assert result["hedge"]["suggested_hedge"]
    assert result["probability"]["portfolio_risk_score"] >= 0.0
    assert repository.get_latest("PORTFOLIO_SUMMARY") is not None
    assert repository.get_latest("PORTFOLIO_PROBABILITIES") is not None


def test_hedge_recommendation_and_event_publication():
    bus = EventBus()
    repository = PortfolioRepository()
    manager = PortfolioManager(repository=repository, bus=bus)
    runtime = PortfolioRuntime(manager=manager)
    runtime.initialize()

    published: list[dict[str, Any]] = []
    bus.subscribe("HEDGE_RECOMMENDATION_EVENT", lambda payload: published.append(payload))

    manager.analyze_portfolio({"positions": [{"symbol": "SBIN", "sector": "BANKING", "side": "LONG", "exposure": 200000}]})

    assert published
    assert repository.get_latest("HEDGE_HISTORY") is not None


def test_thread_safety_of_portfolio_manager():
    repository = PortfolioRepository()
    manager = PortfolioManager(repository=repository, bus=EventBus())

    def task() -> None:
        manager.analyze_portfolio({"positions": [{"symbol": "INFY", "sector": "IT", "side": "LONG", "exposure": 100000}]})

    with ThreadPoolExecutor(max_workers=5) as ex:
        futures = [ex.submit(task) for _ in range(10)]
        for future in futures:
            future.result()

    assert len(repository.list("PORTFOLIO_SUMMARY")) >= 10
