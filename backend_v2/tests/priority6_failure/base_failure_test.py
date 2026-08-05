"""Base test utilities for failure-injection tests."""

from __future__ import annotations

import asyncio
from typing import Any

from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.dependency_container import DependencyContainer


class BaseFailureTest:
    """Provide a lightweight test bootstrap that registers minimal services.

    This avoids importing and starting the full layered runtime during unit tests.
    """

    def setup_method(self, method: Any) -> None:
        # lightweight registry + DI for tests
        self.service_registry = ServiceRegistry()
        self.dependency_container = DependencyContainer()
        self.lifecycle = type("LifecycleProxy", (), {
            "service_registry": self.service_registry,
            "dependency_container": self.dependency_container,
        })()

        # register minimal expected services as simple placeholders
        class Dummy:
            def calculate_probability(self, *a, **kw):
                return 50

        class OrderRepo:
            def __init__(self):
                self._orders = []

            def all(self):
                return list(self._orders)

        dummy_prob = Dummy()
        order_repo = OrderRepo()
        self.service_registry.register("probability_engine", dummy_prob, overwrite=True)
        self.service_registry.register("order_repository", order_repo, overwrite=True)
        # mirror into dependency container for tests that use it
        try:
            self.dependency_container.register("probability_engine", dummy_prob, overwrite=True)
            self.dependency_container.register("order_repository", order_repo, overwrite=True)
        except Exception:
            pass

    def teardown_method(self, method: Any) -> None:
        # best-effort cleanup: restore injector backups
        try:
            from backend_v2.tests.priority6_failure.failure_injector import FailureInjector

            FailureInjector.restore()
        except Exception:
            pass

    def get_service(self, name: str) -> Any:
        return self.service_registry.get(name)
