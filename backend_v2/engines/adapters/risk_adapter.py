"""RiskAdapter — specialized adapter for the Risk engine.

Exposes position sizing / stop-loss / capital-required decisions behind the
EngineContract. Legacy risk logic is untouched; the adapter only standardizes
the interface and surfaces the decision outputs.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from backend_v2.layer15_governance.engine_contract import EngineState
from .generic_adapter import GenericAdapter


class RiskAdapter(GenericAdapter):
    """Surfaces risk decisions under the EngineContract."""

    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("engine_id", "ENG.RISK")
        kwargs.setdefault("layer", "layer8_risk")
        kwargs.setdefault("runtime_class", "decision")
        super().__init__(**kwargs)
        self._last: Dict[str, Any] = {}

    def process(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if self._handler is not None:
            out = self._handler(event) if self.context is None else self._handler(self.context, event)
            if isinstance(out, dict):
                self._last = out
                return out
        self._last = {
            "approved": event.get("approved", True),
            "position_size": event.get("position_size"),
            "stop_loss": event.get("stop_loss"),
            "capital_required": event.get("capital_required"),
        }
        return dict(self._last)

    def health(self) -> Dict[str, Any]:
        return {"status": "OK" if self.state == EngineState.READY else "WARNING",
                "has_last": bool(self._last)}
