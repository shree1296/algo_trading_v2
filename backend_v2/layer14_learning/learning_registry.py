from __future__ import annotations

from backend_v2.core.registry import ServiceRegistry


class LearningRegistry:
    """Register Layer 14 learning services in the shared service registry."""

    def __init__(self, registry: ServiceRegistry | None = None) -> None:
        self.registry = registry or ServiceRegistry()

    def register_all(
        self,
        learning_manager: Any,
        adaptive_learning: Any,
        weight_optimizer: Any,
        threshold_optimizer: Any,
        model_version_manager: Any,
        learning_runtime: Any,
    ) -> None:
        self.registry.register("learning_manager", learning_manager)
        self.registry.register("adaptive_learning", adaptive_learning)
        self.registry.register("weight_optimizer", weight_optimizer)
        self.registry.register("threshold_optimizer", threshold_optimizer)
        self.registry.register("model_version_manager", model_version_manager)
        self.registry.register("learning_runtime", learning_runtime)
