"""GenericAdapter — default adapter for ~90% of engines.

Wraps a plain callable/object behind the EngineContract without requiring any
specialization. Users set engine_id/layer metadata and provide a handler
function (or object) that implements ``process``/``initialize``/``health``.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from backend_v2.layer15_governance.engine_contract import EngineContract, EngineState


class GenericAdapter(EngineContract):
    """Default wire-compatible adapter for a single engine."""

    def __init__(
        self,
        engine_id: str = "",
        layer: str = "",
        runtime_class: str = "compute",
        handler: Optional[Callable] = None,
        context: Any = None,
    ) -> None:
        super().__init__()
        self.engine_id = engine_id
        self.layer = layer
        self.runtime_class = runtime_class
        self._handler = handler
        self.context = context
        self._ready = False

    def initialize(self) -> None:
        self._ready = True
        self._transition(EngineState.READY)

    def health(self) -> Dict[str, Any]:
        return {"status": "OK" if self._ready else "WARNING", "ready": self._ready}

    def process(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if self._handler is None:
            return None
        if self.context is not None:
            return self._handler(self.context, event)
        return self._handler(event)
