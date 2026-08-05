from __future__ import annotations

from typing import Any

from .capital_engine import CapitalEngine
from .capital_registry import CapitalRegistry


class CapitalManager:
    """Manage capital optimization state and event interaction."""

    def __init__(
        self,
        repository: Any | None = None,
        engine: CapitalEngine | None = None,
        bus: Any | None = None,
    ) -> None:
        self.repository = repository
        self.engine = engine or CapitalEngine()
        self.bus = bus

    def optimize(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        result = self.engine.process(payload)
        if self.repository is not None and result.get("valid"):
            self.repository.save_capital_plan(result)
        return result

    def register(self, registry: CapitalRegistry) -> None:
        registry.register("Layer19 CapitalManager", self)
