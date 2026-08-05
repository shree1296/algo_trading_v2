from __future__ import annotations

import importlib
import pkgutil

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry


def test_repository_contracts_are_available() -> None:
    package = importlib.import_module("backend_v2.storage")
    for _, module_name, _ in pkgutil.iter_modules(package.__path__):
        if module_name.endswith("_repository"):
            module = importlib.import_module(f"backend_v2.storage.{module_name}")
            cls = getattr(module, next(
                name for name in dir(module)
                if name.endswith("Repository") and name != "Repository"
            ))
            repo = cls()
            assert hasattr(repo, "save")
            assert hasattr(repo, "list")
            assert hasattr(repo, "get_latest")
            assert repo.get_latest("MISSING_NAMESPACE") is None


def test_lifecycle_marks_layer22_and_layer23_ready_after_bootstrap() -> None:
    lifecycle = LifecycleManager(
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )

    result = lifecycle.bootstrap()

    assert result["layer22"]["status"] == "READY"
    assert result["layer22"]["initialized"] is True
    assert result["layer23"]["status"] == "READY"
    assert result["layer23"]["initialized"] is True
    assert lifecycle.service_registry.has("monitoring_manager")
    assert lifecycle.dependency_container.resolve("monitoring_manager") is not None
