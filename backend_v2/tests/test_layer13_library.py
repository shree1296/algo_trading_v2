import pytest

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer13_library.library_runtime import LibraryRuntime
from backend_v2.layer13_library.pattern_repository import PatternRepository
from backend_v2.layer13_library.pattern_versioning import PatternVersioning
from backend_v2.layer13_library.pattern_library import PatternLibrary


def test_library_runtime_subscribes_to_discovery_events():
    bus = EventBus()
    repo = PatternRepository()
    runtime = LibraryRuntime(bus=bus, repository=repo)
    runtime.initialize()

    published = []
    bus.subscribe("PATTERN_LIBRARY_UPDATED_EVENT", lambda payload: published.append(payload))

    bus.publish_sync(
        "PATTERN_DISCOVERED_EVENT",
        {
            "discovered_patterns": [
                {
                    "scanner": "MOMENTUM",
                    "regime": "TREND",
                    "support_count": 3,
                    "outcome": "UP",
                    "predicted_probability": 0.8,
                }
            ]
        },
    )

    assert runtime.library_manager.list_active()
    assert published
    assert published[0]["patterns"]


def test_lifecycle_initializes_layer13_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer13"]["status"] == "READY"
    assert lifecycle.service_registry.has("library_manager")
    assert lifecycle.service_registry.has("pattern_library")
    assert lifecycle.service_registry.has("pattern_versioning")
    assert lifecycle.service_registry.has("library_runtime")


def test_dependency_container_library_providers():
    container = DependencyContainer()
    container.register("library_manager", object())
    container.register("pattern_library", PatternLibrary())
    container.register("pattern_versioning", PatternVersioning())
    set_dependency_container(container)

    from backend_v2.core.dependencies import get_library_manager, get_pattern_library, get_pattern_versioning

    assert get_library_manager() is container.resolve("library_manager")
    assert get_pattern_library() is container.resolve("pattern_library")
    assert get_pattern_versioning() is container.resolve("pattern_versioning")
