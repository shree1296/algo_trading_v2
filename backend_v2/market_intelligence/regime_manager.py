"""RegimeManager — state management and EventBus integration for regime.

Subscribes to TICK_UPDATE_EVENT and BREADTH_UPDATED_EVENT to maintain
regime state. Periodically computes regime snapshot and publishes
REGIME_UPDATED_EVENT.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.layer1_market.market_cache import market_cache
from backend_v2.market_intelligence.regime_engine import market_regime_engine

logger = logging.getLogger(__name__)

# Event type published by this manager
REGIME_UPDATED_EVENT = "REGIME_UPDATED_EVENT"

# Computation interval in seconds
COMPUTE_INTERVAL_SECONDS = 120.0


class RegimeManager:
    """Manages regime state, tick ingestion, and periodic computation."""

    def __init__(self, bus: Any = None) -> None:
        self._bus = bus or event_bus
        self._latest_snapshot: dict[str, Any] | None = None
        self._last_compute_time: float = 0.0
        self._tick_count: int = 0
        self._compute_count: int = 0
        self._initialized = False

    # ── Lifecycle ──────────────────────────────────────────────

    def initialize(self) -> None:
        if self._initialized:
            return
        self._bus.subscribe("TICK_UPDATE_EVENT", self._on_tick)
        self._bus.subscribe("BREADTH_UPDATED_EVENT", self._on_breadth_update)
        self._bus.subscribe("MARKET_OPEN", self._on_market_open)
        self._initialized = True
        logger.info("RegimeManager initialized")

    def shutdown(self) -> None:
        if not self._initialized:
            return
        try:
            self._bus.unsubscribe("TICK_UPDATE_EVENT", self._on_tick)
            self._bus.unsubscribe("BREADTH_UPDATED_EVENT", self._on_breadth_update)
            self._bus.unsubscribe("MARKET_OPEN", self._on_market_open)
        except Exception:
            logger.exception("RegimeManager shutdown error")
        self._initialized = False
        logger.info("RegimeManager shutdown")

    # ── Event handlers ─────────────────────────────────────────

    def _on_tick(self, **kwargs: Any) -> None:
        """Handle incoming tick data from TICK_UPDATE_EVENT.

        Receives keyword arguments: symbol, ltp, volume, oi, timestamp.
        """
        self._tick_count += 1
        payload = kwargs
        symbol = payload.get("symbol")
        if symbol not in ("NIFTY", "BANKNIFTY", "260105", "256265"):
            return

        # Record tick in price history store
        from backend_v2.market_intelligence.price_history_store import price_history_store
        price_history_store.record_tick(symbol, payload)

        # Periodic compute
        now = time.time()
        if now - self._last_compute_time >= COMPUTE_INTERVAL_SECONDS:
            self._compute_and_publish()

    def _on_breadth_update(self, payload: Any) -> None:
        """Trigger re-computation when breadth is updated."""
        self._compute_and_publish()

    def _on_market_open(self, payload: Any) -> None:
        logger.info("RegimeManager: market open")
        self._compute_and_publish()

    # ── Computation ────────────────────────────────────────────

    def _compute_and_publish(self) -> None:
        try:
            # Get VIX from global state
            from backend_v2.layer1_market.market_state import GLOBAL_STATE
            vix = GLOBAL_STATE.get("vix")

            # Get breadth snapshot
            from backend_v2.market_intelligence.breadth_manager import breadth_manager
            breadth_snapshot = breadth_manager.get_latest_snapshot()
            breadth_dict = breadth_snapshot.to_dict() if breadth_snapshot else None

            # Compute regime
            snapshot = market_regime_engine.compute(
                vix=vix,
                breadth=breadth_dict,
                symbol="NIFTY",
            )
            self._latest_snapshot = snapshot.to_dict()
            self._last_compute_time = time.time()
            self._compute_count += 1

            # Publish to EventBus
            self._bus.publish(REGIME_UPDATED_EVENT, self._latest_snapshot)

            logger.info(
                "Regime computed: %s (confidence=%.1f%%, trend=%.1f, vol=%.2f)",
                snapshot.regime, snapshot.confidence,
                snapshot.trend_strength, snapshot.volatility,
            )

        except Exception as exc:
            logger.exception("RegimeManager compute failed: %s", exc)

    # ── Read API ───────────────────────────────────────────────

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        return self._latest_snapshot

    def get_runtime(self) -> dict[str, Any]:
        return {
            "initialized": self._initialized,
            "tick_count": self._tick_count,
            "compute_count": self._compute_count,
            "last_compute_time": self._last_compute_time,
            "has_snapshot": self._latest_snapshot is not None,
            "current_regime": self._latest_snapshot.get("regime") if self._latest_snapshot else None,
        }


# Global singleton
regime_manager = RegimeManager()
