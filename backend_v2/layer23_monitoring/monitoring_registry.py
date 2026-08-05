from __future__ import annotations

from typing import Any


def register_all(service_registry, dependency_container, monitoring_engine, monitoring_manager, monitoring_runtime, monitoring_repository) -> None:
    """Register monitoring services into the service registry and dependency container.

    This follows the project's registration pattern used by other layers.
    """
    # Register repository
    service_registry.register("monitoring_repository", monitoring_repository)
    dependency_container.register("monitoring_repository", monitoring_repository)

    # Register engine
    service_registry.register("monitoring_engine", monitoring_engine)
    dependency_container.register("monitoring_engine", monitoring_engine)

    # Register manager
    service_registry.register("monitoring_manager", monitoring_manager)
    dependency_container.register("monitoring_manager", monitoring_manager)

    # Register runtime
    service_registry.register("monitoring_runtime", monitoring_runtime)
    dependency_container.register("monitoring_runtime", monitoring_runtime)

    # Diagnostic flag
    service_registry.register("_layer23_initialized", True)
