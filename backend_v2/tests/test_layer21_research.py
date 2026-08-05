from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer21_research.research_engine import ResearchEngine
from backend_v2.layer21_research.research_manager import ResearchManager
from backend_v2.layer21_research.research_runtime import ResearchRuntime
from backend_v2.storage.research_repository import ResearchRepository


def test_lifecycle_initializes_layer21_research_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer21"]["status"] == "READY"
    assert lifecycle.service_registry.has("research_manager")
    assert lifecycle.service_registry.has("research_engine")
    assert lifecycle.service_registry.has("research_runtime")
    assert lifecycle.service_registry.has("research_repository")
    assert lifecycle.service_registry.has("research_registry")


def test_dependency_container_research_providers():
    container = DependencyContainer()
    repository = ResearchRepository()
    manager = ResearchManager(repository=repository)
    runtime = ResearchRuntime(manager=manager)

    container.register("research_repository", repository)
    container.register("research_manager", manager)
    container.register("research_runtime", runtime)

    from backend_v2.core.dependencies import (
        get_research_engine,
        get_research_manager,
        get_research_repository,
        get_research_runtime,
        set_dependency_container,
    )

    set_dependency_container(container)

    assert get_research_repository() is repository
    assert get_research_manager() is manager
    assert get_research_runtime() is runtime
    assert isinstance(get_research_engine(), ResearchEngine)


def test_research_runtime_subscribes_offline_events_and_publishes_completed_event():
    bus = EventBus()
    repository = ResearchRepository()
    manager = ResearchManager(repository=repository, bus=bus)
    runtime = ResearchRuntime(manager=manager, bus=bus)
    runtime.start()

    published: list[dict[str, Any]] = []
    bus.subscribe("RESEARCH_COMPLETED_EVENT", lambda payload: published.append(payload))

    bus.publish_threadsafe("MARKET_MEMORY_SUMMARY_EVENT", {"historical_data": [1, 2, 3], "experiment_id": "exp-123"})

    assert repository.get_latest("RESEARCH_EXPERIMENTS") is not None
    assert published
    assert published[0]["model_name"] == "offline_research_model"


def test_thread_safety_of_research_manager():
    repository = ResearchRepository()
    manager = ResearchManager(repository=repository)

    def task() -> None:
        manager.evaluate_event("ANALYTICS_UPDATED_EVENT", {"historical_data": [1, 2, 3], "experiment_id": "exp-thread"})

    with ThreadPoolExecutor(max_workers=5) as ex:
        futures = [ex.submit(task) for _ in range(10)]
        for future in futures:
            future.result()

    assert len(repository.list("RESEARCH_EXPERIMENTS")) >= 10
