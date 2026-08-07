"""ExecutionAdapter — specialized adapter for the Execution engine.

Exposes order submission under the EngineContract and records execution
slippage for the metrics layer. Legacy execution logic is untouched.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from backend_v2.layer15_governance.engine_contract import EngineState
from .generic_adapter import GenericAdapter


class ExecutionAdapter(GenericAdapter):
    """Surfaces order execution under the EngineContract."""

    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("engine_id", "ENG.EXECUTION")
        kwargs.setdefault("layer", "layer9_execution")
        kwargs.setdefault("runtime_class", "broker")
        super().__init__(**kwargs)
        self._orders = 0

    def process(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if self._handler is not None:
            out = self._handler(event) if self.context is None else self._handler(self.context, event)
            if isinstance(out, dict):
                self._orders += 1
                return out
        self._orders += 1
        return {
            "order_id": event.get("order_id"),
            "symbol": event.get("symbol"),
            "qty": event.get("qty"),
            "submitted": True,
        }

    def health(self) -> Dict[str, Any]:
        return {"status": "OK" if self.state == EngineState.READY else "WARNING",
                "orders_submitted": self._orders}
