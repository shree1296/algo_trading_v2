from __future__ import annotations

from backend_v2.core.registry import ServiceRegistry


class GovernanceRegistry:
    """Register Layer 15 governance services in the shared service registry."""

    def __init__(self, registry: ServiceRegistry | None = None) -> None:
        self.registry = registry or ServiceRegistry()

    def register_all(
        self,
        governance_manager: Any,
        approval_engine: Any,
        rollback_manager: Any,
        model_registry: Any,
        audit_tracker: Any,
        governance_runtime: Any,
    ) -> None:
        self.registry.register("governance_manager", governance_manager)
        self.registry.register("approval_engine", approval_engine)
        self.registry.register("rollback_manager", rollback_manager)
        self.registry.register("model_registry", model_registry)
        self.registry.register("audit_tracker", audit_tracker)
        self.registry.register("governance_runtime", governance_runtime)
