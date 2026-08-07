"""MarketAdapter — specialized adapter for the Market Data engine.

Handles raw market ticks before they enter the feature pipeline. In Phase 2 the
adapter normalizes the tick payload and records latency; the actual feed logic
remains in the legacy market engine untouched.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from backend_v2.layer15_governance.engine_contract import EngineState
from .generic_adapter import GenericAdapter


class MarketAdapter(GenericAdapter):
    """Normalizes market ticks under the EngineContract."""

    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("engine_id", "ENG.MARKET.DATA")
        kwargs.setdefault("layer", "layer1_market")
        kwargs.setdefault("runtime_class", "ingest")
        super().__init__(**kwargs)
        self._ticks = 0

    def process(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        self._ticks += 1
        normalized = {
            "symbol": event.get("symbol"),
            "ltp": event.get("ltp") or event.get("last_price"),
            "ts": event.get("ts") or event.get("timestamp"),
        }
        return {"market_tick": normalized, "tick_count": self._ticks}

    def health(self) -> Dict[str, Any]:
        return {"status": "OK" if self.state == EngineState.READY else "WARNING",
                "ticks_seen": self._ticks}
