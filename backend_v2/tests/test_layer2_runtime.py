"""Layer 2 runtime orchestration tests for backend_v2."""

import pytest
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import (
    get_runtime_manager,
    get_scheduler,
    get_service_monitor,
    get_runtime_state,
)
from backend_v2.layer2_runtime import RuntimeManager, RuntimeState, Scheduler, ServiceMonitor


class TestLayer2RuntimeInitialization:
    """Verify Layer 2 orchestration registration through bootstrap."""

    def test_bootstrap_registers_layer2(self):
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer(),
        )

        result = lm.bootstrap()

        assert result is not None
        assert "layer2" in result
        assert result["layer2"]["status"] == "READY"
        assert result["layer2"]["initialized"] is True

        assert lm.service_registry.has("runtime_manager")
        assert lm.service_registry.has("scheduler")
        assert lm.service_registry.has("heartbeat")
        assert lm.service_registry.has("service_monitor")
        assert lm.service_registry.has("startup_pipeline")
        assert lm.service_registry.has("shutdown_pipeline")

    def test_dependency_provider_resolves_layer2_services(self):
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer(),
        )
        lm.bootstrap()

        runtime_state = get_runtime_state()
        scheduler = get_scheduler()
        monitor = get_service_monitor()
        manager = get_runtime_manager()

        assert isinstance(runtime_state, RuntimeState)
        assert isinstance(scheduler, Scheduler)
        assert isinstance(monitor, ServiceMonitor)
        assert isinstance(manager, RuntimeManager)

    def test_runtime_manager_transitions(self):
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer(),
        )
        lm.bootstrap()

        manager = get_runtime_manager()
        state = get_runtime_state()

        assert manager.status()["status"] in {"NOT_STARTED", "READY"}
        manager.initialize()
        assert state.runtime_mode == "INITIALIZED"
        assert state.overall_health == "READY"
        assert manager.status()["status"] == "READY"

        manager.start()
        assert manager.status()["status"] == "RUNNING"
        assert state.runtime_mode == "RUNNING"
        assert state.overall_health == "RUNNING"

        manager.pause()
        assert manager.status()["status"] == "PAUSED"
        assert state.runtime_mode == "PAUSED"

        manager.resume()
        assert manager.status()["status"] == "RUNNING"
        assert state.runtime_mode == "RUNNING"

        manager.stop()
        assert manager.status()["status"] == "STOPPED"
        assert state.runtime_mode == "STOPPED"
        assert state.overall_health == "STOPPED"

    def test_startup_shutdown_pipeline_sequence(self):
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer(),
        )
        lm.bootstrap()

        startup = lm.dependency_container.resolve("startup_pipeline")
        shutdown = lm.dependency_container.resolve("shutdown_pipeline")

        assert startup is not None
        assert shutdown is not None

        steps = startup.run()
        assert isinstance(steps, list)
        assert steps[0] == "Layer0"
        assert "Layer1" in steps

        # Shutdown pipeline should use registered services without raising
        shutdown.run()

    def test_service_monitor_records_status(self):
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer(),
        )
        lm.bootstrap()

        monitor = get_service_monitor()
        monitor.update_status("TestService", "OK")

        report = monitor.get_report()
        assert report["TestService"]["status"] == "OK"

    def test_schema_of_layer2_services(self):
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer(),
        )
        lm.bootstrap()

        container = lm.dependency_container
        assert container.resolve("runtime_state") is not None
        assert container.resolve("scheduler") is not None
        assert container.resolve("heartbeat") is not None
        assert container.resolve("service_monitor") is not None
        assert container.resolve("runtime_manager") is not None
        assert container.resolve("startup_pipeline") is not None
        assert container.resolve("shutdown_pipeline") is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
