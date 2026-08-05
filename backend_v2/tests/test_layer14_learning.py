import pytest

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer14_learning.adaptive_learning import AdaptiveLearning
from backend_v2.layer14_learning.learning_manager import LearningManager
from backend_v2.layer14_learning.learning_runtime import LearningRuntime
from backend_v2.layer14_learning.model_version_manager import ModelVersionManager
from backend_v2.layer14_learning.threshold_optimizer import ThresholdOptimizer
from backend_v2.layer14_learning.weight_optimizer import WeightOptimizer
from backend_v2.storage.learning_repository import LearningRepository


def test_learning_runtime_subscribes_to_analytics_and_pattern_events():
    bus = EventBus()
    repo = LearningRepository()
    version_manager = ModelVersionManager()
    weight_optimizer = WeightOptimizer()
    threshold_optimizer = ThresholdOptimizer()
    adaptive_learning = AdaptiveLearning(
        repository=repo,
        version_manager=version_manager,
        weight_optimizer=weight_optimizer,
        threshold_optimizer=threshold_optimizer,
    )
    manager = LearningManager(
        adaptive_learning=adaptive_learning,
        repository=repo,
        version_manager=version_manager,
        event_bus=bus,
    )
    runtime = LearningRuntime(bus=bus, manager=manager)
    runtime.initialize()

    published = []
    bus.subscribe("MODEL_UPDATED_EVENT", lambda payload: published.append(payload))

    bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"metrics": {"confidence": 0.8}})
    assert published
    assert repo.list("AI_LEARNING_STATE")
    assert repo.list("AI_MODEL_VERSION")
    assert repo.list("AI_MODEL_HISTORY")
    assert published[0]["version"] == "v1"
    assert published[0]["active_model"]["version"] == "v1"


def test_lifecycle_initializes_layer14_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer14"]["status"] == "READY"
    assert lifecycle.service_registry.has("learning_manager")
    assert lifecycle.service_registry.has("adaptive_learning")
    assert lifecycle.service_registry.has("learning_runtime")
    assert lifecycle.service_registry.has("learning_repository")
    assert lifecycle.service_registry.has("model_version_manager")


def test_dependency_container_learning_providers():
    container = DependencyContainer()
    container.register("learning_manager", object())
    container.register("learning_repository", LearningRepository())
    container.register("adaptive_learning", AdaptiveLearning(
        repository=LearningRepository(),
        version_manager=ModelVersionManager(),
        weight_optimizer=WeightOptimizer(),
        threshold_optimizer=ThresholdOptimizer(),
    ))
    container.register("learning_runtime", LearningRuntime(manager=LearningManager(
        adaptive_learning=AdaptiveLearning(
            repository=LearningRepository(),
            version_manager=ModelVersionManager(),
            weight_optimizer=WeightOptimizer(),
            threshold_optimizer=ThresholdOptimizer(),
        ),
        repository=LearningRepository(),
        version_manager=ModelVersionManager(),
        event_bus=EventBus(),
    )))
    set_dependency_container(container)

    from backend_v2.core.dependencies import (
        get_learning_manager,
        get_learning_repository,
        get_adaptive_learning,
        get_learning_runtime,
    )

    assert get_learning_manager() is container.resolve("learning_manager")
    assert get_learning_repository() is container.resolve("learning_repository")
    assert get_adaptive_learning() is container.resolve("adaptive_learning")
    assert get_learning_runtime() is container.resolve("learning_runtime")
