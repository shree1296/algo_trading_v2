from __future__ import annotations

from typing import Any

from backend_v2.core.registry import ServiceRegistry


class ResearchRegistry:
    """Register Layer 21 research services in the shared service registry."""

    def __init__(self, registry: ServiceRegistry | None = None) -> None:
        self.registry = registry or ServiceRegistry()

    def register_all(self, research_manager: Any, research_engine: Any, research_runtime: Any, research_repository: Any) -> None:
        self.registry.register("research_manager", research_manager)
        self.registry.register("research_engine", research_engine)
        self.registry.register("research_runtime", research_runtime)
        self.registry.register("research_repository", research_repository)
