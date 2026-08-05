from __future__ import annotations

from typing import Any

from .broker_router import BrokerRouter
from .execution_engine import ExecutionEngine
from .execution_monitor import ExecutionMonitor
from .order_builder import OrderBuilder
from .order_validator import OrderValidator
from .slippage_engine import SlippageEngine


class ExecutionRegistry:
    """Register execution components for the layer runtime."""

    def __init__(self) -> None:
        self._components: dict[str, Any] = {}

    def initialize(self, execution_engine: ExecutionEngine | None = None) -> None:
        self.register("order_builder", OrderBuilder())
        self.register("order_validator", OrderValidator())
        self.register("broker_router", BrokerRouter())
        self.register("slippage_engine", SlippageEngine())
        self.register("execution_monitor", ExecutionMonitor())

        if execution_engine is None:
            raise RuntimeError("ExecutionRegistry.initialize(execution_engine=...) must be provided")

        self.register("execution_engine", execution_engine)


    def register(self, name: str, component: Any) -> None:
        self._components[name] = component

    def get(self, name: str, default: Any = None) -> Any:
        return self._components.get(name, default)
