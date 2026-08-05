from __future__ import annotations


def register_all(service_registry, dependency_container, production_repository, promotion_validator, promotion_engine, promotion_manager, promotion_runtime):
    # Register into service registry
    service_registry.register("production_repository", production_repository)
    service_registry.register("promotion_validator", promotion_validator)
    service_registry.register("promotion_engine", promotion_engine)
    service_registry.register("promotion_manager", promotion_manager)
    service_registry.register("promotion_runtime", promotion_runtime)

    # Register dependency providers
    dependency_container.register("get_production_repository", lambda: production_repository)
    dependency_container.register("get_promotion_validator", lambda: promotion_validator)
    dependency_container.register("get_promotion_engine", lambda: promotion_engine)
    dependency_container.register("get_promotion_manager", lambda: promotion_manager)
    dependency_container.register("get_promotion_runtime", lambda: promotion_runtime)
