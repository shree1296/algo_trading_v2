from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry


def test_signal_lifecycle_integration():
    lifecycle = LifecycleManager(
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    # _bootstrap_layer7 registers signal engine + supporting signal services.
    lifecycle._bootstrap_layer7()
    assert lifecycle.service_registry.has("signal_engine")
    assert lifecycle.dependency_container.resolve("signal_engine") is not None
    assert lifecycle.service_registry.has("signal_registry")
    assert lifecycle.service_registry.has("entry_signal")
    assert lifecycle.service_registry.has("exit_signal")
    assert lifecycle.service_registry.has("risk_filter")
    assert lifecycle.service_registry.has("confirmation_engine")
