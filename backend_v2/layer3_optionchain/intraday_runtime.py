from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.event_bus import EventBus, event_bus
from backend_v2.core.underlying_registry import UnderlyingRegistry

logger = logging.getLogger(__name__)


class IntradayAnalyticsRuntime:
    """Runtime-owned intraday timeline store for option analytics."""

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
        logger.info("IntradayAnalyticsRuntime initialized")

    def shutdown(self) -> None:
        if not self._initialized:
            return
        try:
            self._bus.unsubscribe("OPTION_CHAIN_UPDATED_EVENT", self._on_option_chain_updated)
        except Exception:
            logger.exception("IntradayAnalyticsRuntime shutdown failed")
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
            logger.exception("Failed to update intraday runtime for option chain payload")

    def _build_snapshot(self, symbol: str, payload: dict[str, Any]) -> dict[str, Any]:
        base = payload or {}
        chain = base.get("chain") or []
        total_oi = sum(float(row.get("ce_oi", 0) or 0) + float(row.get("pe_oi", 0) or 0) for row in chain if isinstance(row, dict))
        total_volume = sum(float(row.get("ce_volume", 0) or 0) + float(row.get("pe_volume", 0) or 0) for row in chain if isinstance(row, dict))
        iv_values: list[float] = []
        for row in chain:
            if not isinstance(row, dict):
                continue
            ce_iv = row.get("ce_iv")
            pe_iv = row.get("pe_iv")
            if ce_iv is not None and ce_iv != 0:
                iv_values.append(float(ce_iv) * 100)
            if pe_iv is not None and pe_iv != 0:
                iv_values.append(float(pe_iv) * 100)
        avg_iv = sum(iv_values) / len(iv_values) if iv_values else 0.0
        prev = self._snapshots.get(symbol)
        now = time.strftime("%H:%M", time.localtime())
        updated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        return {
            "instrument": symbol,
            "expiry": base.get("expiry") or "",
            "oiTimeline": self._append_point(prev.get("oiTimeline", []) if prev else [], {"time": now, "value": round(total_oi, 2)}),
            "pcrTimeline": self._append_point(prev.get("pcrTimeline", []) if prev else [], {"time": now, "value": round(float(base.get("pcr") or 0), 2)}),
            "maxPainTimeline": self._append_point(prev.get("maxPainTimeline", []) if prev else [], {"time": now, "value": round(float(base.get("max_pain") or 0), 2)}),
            "ivTimeline": self._append_point(prev.get("ivTimeline", []) if prev else [], {"time": now, "value": round(avg_iv, 2)}),
            "volumeTimeline": self._append_point(prev.get("volumeTimeline", []) if prev else [], {"time": now, "value": round(total_volume, 2)}),
            "greeksTimeline": self._append_point(prev.get("greeksTimeline", []) if prev else [], {
                "time": now,
                "delta": round(float(base.get("flow_bias") or 0), 4),
                "gamma": 0.0,
                "theta": 0.0,
                "vega": 0.0,
            }),
            "updatedAt": updated_at,
        }

    @staticmethod
    def _append_point(existing: list[dict[str, Any]], point: dict[str, Any]) -> list[dict[str, Any]]:
        history = list(existing or [])
        history.append(point)
        return history[-20:]

    def get_latest_snapshot(self, symbol: str) -> dict[str, Any] | None:
        return self._snapshots.get(symbol)

    def get_runtime(self) -> dict[str, Any]:
        return {
            "initialized": self._initialized,
            "event_count": self._event_count,
            "symbol_count": len(self._snapshots),
        }
