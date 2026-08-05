from __future__ import annotations

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import (
    get_audit_tracker,
    get_governance_manager,
    get_governance_repository,
    get_governance_runtime,
    get_model_registry,
)
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer15_governance.audit_tracker import AuditTracker
from backend_v2.layer15_governance.governance_manager import GovernanceManager
from backend_v2.layer15_governance.governance_runtime import GovernanceRuntime
from backend_v2.layer15_governance.model_registry import ModelRegistry
from backend_v2.storage.governance_repository import GovernanceRepository


def test_lifecycle_initializes_layer15_governance_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer15"]["status"] == "READY"
    assert lifecycle.service_registry.has("governance_manager")
    assert lifecycle.service_registry.has("governance_runtime")
    assert lifecycle.service_registry.has("model_registry")
    assert lifecycle.service_registry.has("governance_repository")
    assert lifecycle.service_registry.has("audit_tracker")


def test_dependency_container_governance_providers():
    container = DependencyContainer()
    governance_repository = GovernanceRepository()
    model_registry = ModelRegistry()
    audit_tracker = AuditTracker(repository=governance_repository)
    governance_manager = GovernanceManager(
        model_registry=model_registry,
        approval_engine=None,
        rollback_manager=None,
        audit_tracker=audit_tracker,
        event_bus=EventBus(),
    )
    governance_runtime = GovernanceRuntime(manager=governance_manager)

    container.register("governance_repository", governance_repository)
    container.register("model_registry", model_registry)
    container.register("audit_tracker", audit_tracker)
    container.register("governance_manager", governance_manager)
    container.register("governance_runtime", governance_runtime)

    from backend_v2.core.dependencies import (
        get_governance_manager,
        get_governance_repository,
        get_governance_runtime,
        get_model_registry,
        get_audit_tracker,
    )

    from backend_v2.core.dependencies import set_dependency_container

    set_dependency_container(container)

    assert get_governance_manager() is governance_manager
    assert get_governance_repository() is governance_repository
    assert get_governance_runtime() is governance_runtime
    assert get_model_registry() is model_registry
    assert get_audit_tracker() is audit_tracker
