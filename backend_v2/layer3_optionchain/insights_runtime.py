from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.event_bus import EventBus, event_bus
from backend_v2.core.underlying_registry import UnderlyingRegistry

logger = logging.getLogger(__name__)


class InsightsRuntime:
    """Runtime-owned option analytics insight generator."""

    def __init__(self, bus: EventBus | None = None) -> None:
        self._bus = bus or event_bus
        self._snapshots: dict[str, dict[str, Any]] = {}
        self._initialized = False
        self._event_count = 0

    def initialize(self) -> None:
        if self._initialized:
            return
        self._bus.subscribe("OPTION_CHAIN_UPDATED_EVENT", self._on_option_chain_updated)
        self._initialized = True
        logger.info("InsightsRuntime initialized")

    def shutdown(self) -> None:
        if not self._initialized:
            return
        try:
            self._bus.unsubscribe("OPTION_CHAIN_UPDATED_EVENT", self._on_option_chain_updated)
        except Exception:
            logger.exception("InsightsRuntime shutdown failed")
        self._initialized = False

    def _on_option_chain_updated(self, payload: Any) -> None:
        if payload is None:
            return
        try:
            symbol = payload.get("symbol") or payload.get("underlying")
            if not symbol:
                return
            symbol = UnderlyingRegistry.normalize_symbol(str(symbol)) or str(symbol)
            self._snapshots[symbol] = self._build_snapshot(symbol, payload)
            self._event_count += 1
        except Exception:
            logger.exception("Failed to update insights runtime for option chain payload")

    def _build_snapshot(self, symbol: str, payload: dict[str, Any]) -> dict[str, Any]:
        base = payload or {}
        pcr = float(base.get("pcr") or 1.0)
        max_pain = float(base.get("max_pain") or 0)
        spot = float(base.get("spot") or 0)
        pcr_sentiment = str(base.get("pcr_sentiment") or "Neutral")
        if pcr_sentiment.lower() == "bullish":
            bias = "Bullish"
        elif pcr_sentiment.lower() == "bearish":
            bias = "Bearish"
        else:
            bias = "Neutral"

        factors: list[str] = []
        if pcr >= 1.2:
            factors.append(f"PCR at {pcr:.2f} — bullish bias")
        elif pcr <= 0.8:
            factors.append(f"PCR at {pcr:.2f} — bearish bias")
        else:
            factors.append(f"PCR at {pcr:.2f} — neutral")

        if max_pain > 0 and spot > 0:
            dist_pct = abs(spot - max_pain) / spot * 100
            factors.append(f"Max Pain at {max_pain:,.0f} ({dist_pct:.1f}% from spot)")

        summary_parts = [f"Current Bias: {bias}", f"PCR at {pcr:.2f}."]
        if max_pain > 0:
            summary_parts.append(f"Max Pain at {max_pain:,.0f} is shaping the pin.")
        expected_move = "N/A"
        if max_pain > 0 and spot > 0:
            expected_move = f"{abs(spot - max_pain):,.0f} pts towards {max_pain:,.0f}"

        return {
            "instrument": symbol,
            "expiry": base.get("expiry") or "",
            "bias": bias,
            "summary": "\n".join(summary_parts),
            "expectedMove": expected_move,
            "confidence": min(95, 60 + int(abs(pcr - 1.0) * 20)),
            "factors": factors[:5],
            "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }

    def get_latest_snapshot(self, symbol: str) -> dict[str, Any] | None:
        return self._snapshots.get(symbol)

    def get_runtime(self) -> dict[str, Any]:
        return {
            "initialized": self._initialized,
            "event_count": self._event_count,
            "symbol_count": len(self._snapshots),
        }
