"""MarketLeadersManager - state management and EventBus integration for leaders.

Subscribes to TICK_UPDATE_EVENT. Publishes MARKET_LEADERS_UPDATED_EVENT.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.market_intelligence.market_leaders_engine import market_leaders_engine
from backend_v2.layer1_market.market_cache import market_cache

logger = logging.getLogger(__name__)

# Event type published by this manager
MARKET_LEADERS_UPDATED_EVENT = "MARKET_LEADERS_UPDATED_EVENT"

# Computation interval in seconds
COMPUTE_INTERVAL_SECONDS = 30.0


class MarketLeadersManager:
    """Manages market leaders state and periodic computation.

    Responsibilities:
    - Subscribe to TICK_UPDATE_EVENT
    - Periodically project market leaders
    - Cache latest snapshot for read access
    - Publish MARKET_LEADERS_UPDATED_EVENT
    """

    def __init__(self, bus: Any = None) -> None:
        self._bus = bus or event_bus
        self._latest_snapshot: dict[str, Any] | None = None
        self._last_compute_time: float = 0.0
        self._event_count: int = 0
        self._compute_count: int = 0
        self._initialized = False

    # ---- Lifecycle ----

    def initialize(self) -> None:
        if self._initialized:
            return
        self._bus.subscribe("TICK_UPDATE_EVENT", self._on_tick)
        self._bus.subscribe("MARKET_OPEN", self._on_market_open)
        self._initialized = True
        logger.info("MarketLeadersManager initialized")

    def shutdown(self) -> None:
        if not self._initialized:
            return
        try:
            self._bus.unsubscribe("TICK_UPDATE_EVENT", self._on_tick)
            self._bus.unsubscribe("MARKET_OPEN", self._on_market_open)
        except Exception:
            logger.exception("MarketLeadersManager shutdown error")
        self._initialized = False
        logger.info("MarketLeadersManager shutdown")

    # ---- Event handlers ----

    def _on_tick(self, **kwargs: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_market_open(self, payload: Any) -> None:
        logger.info("MarketLeadersManager: market open - forcing projection")
        self._compute_and_publish()

    # ---- Computation ----

    def _conditionally_compute(self) -> None:
        now = time.time()
        if now - self._last_compute_time < COMPUTE_INTERVAL_SECONDS:
            return
        self._compute_and_publish()

    def _compute_and_publish(self) -> None:
        try:
            quotes = market_cache.get_all_quotes()
            snapshot = market_leaders_engine.compute(quotes=quotes)
            self._latest_snapshot = snapshot.to_dict()
            self._last_compute_time = time.time()
            self._compute_count += 1

            self._bus.publish(MARKET_LEADERS_UPDATED_EVENT, self._latest_snapshot)

            logger.info(
                "Market leaders projected: %d 52w highs, %d 52w lows, "
                "%d breakouts, %d breakdowns, trace=%s",
                len(snapshot.highs_52w), len(snapshot.lows_52w),
                len(snapshot.strong_breakouts), len(snapshot.weak_breakdowns),
                snapshot.trace_id,
            )

        except Exception as exc:
            logger.exception("MarketLeadersManager projection failed: %s", exc)

    # ---- Read API ----

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        return self._latest_snapshot

    def get_runtime(self) -> dict[str, Any]:
        return {
            "initialized": self._initialized,
            "event_count": self._event_count,
            "compute_count": self._compute_count,
            "last_compute_time": self._last_compute_time,
            "has_snapshot": self._latest_snapshot is not None,
            "highs_52w_count": (
                len(self._latest_snapshot.get("highs_52w", []))
                if self._latest_snapshot else 0
            ),
            "lows_52w_count": (
                len(self._latest_snapshot.get("lows_52w", []))
                if self._latest_snapshot else 0
            ),
            "latest_trace_id": (
                self._latest_snapshot.get("trace_id")
                if self._latest_snapshot else None
            ),
        }


# Global singleton
market_leaders_manager = MarketLeadersManager()
