"""ProbabilityAdapter — specialized adapter for the Probability engine.

Provides a seam for Probability Engine 2.0 (adaptive calibration, confidence,
expected value). Keeps the legacy engine untouched; this adapter only exposes
the uniform contract and surfaces the key probability outputs.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from backend_v2.layer15_governance.engine_contract import EngineState
from .generic_adapter import GenericAdapter


class ProbabilityAdapter(GenericAdapter):
    """Surfaces probability/confidence/EV outputs under the EngineContract."""

    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("engine_id", "ENG.PROBABILITY")
        kwargs.setdefault("layer", "layer6_probability")
        kwargs.setdefault("runtime_class", "compute")
        super().__init__(**kwargs)
        self._last: Dict[str, Any] = {}

    def process(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        prob = event.get("probability")
        if prob is None and self._handler is not None:
            out = self._handler(event) if self.context is None else self._handler(self.context, event)
            if isinstance(out, dict):
                self._last = out
                return out
        self._last = {
            "probability": prob,
            "confidence": event.get("confidence"),
            "expected_value": event.get("expected_value"),
        }
        return dict(self._last)

    def health(self) -> Dict[str, Any]:
        return {"status": "OK" if self.state == EngineState.READY else "WARNING",
                "has_last": bool(self._last)}
