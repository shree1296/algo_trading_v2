"""RelativeStrengthManager - state management and EventBus integration for relative strength.

Subscribes to TICK_UPDATE_EVENT for periodic recomputation.
Publishes RELATIVE_STRENGTH_UPDATED_EVENT.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.market_intelligence.relative_strength_engine import relative_strength_engine
from backend_v2.market_intelligence.sector_index_registry import sector_index_registry
from backend_v2.market_intelligence.breadth_manager import breadth_manager
from backend_v2.market_intelligence.composite_manager import composite_manager
from backend_v2.layer1_market.market_cache import market_cache
from backend_v2.market_intelligence.price_history_store import price_history_store

logger = logging.getLogger(__name__)

# Event type published by this manager
RELATIVE_STRENGTH_UPDATED_EVENT = "RELATIVE_STRENGTH_UPDATED_EVENT"

# Computation interval in seconds
COMPUTE_INTERVAL_SECONDS = 60.0


class RelativeStrengthManager:
    """Manages relative strength state and periodic computation.

    Responsibilities:
    - Initialize SectorIndexRegistry (dynamic sector identity)
    - Subscribe to TICK_UPDATE_EVENT / BREADTH / COMPOSITE events
    - Periodically compute relative strength snapshot
    - Cache latest snapshot for read access
    - Publish RELATIVE_STRENGTH_UPDATED_EVENT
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
        if not sector_index_registry.is_loaded():
            try:
                sector_index_registry.initialize()
            except Exception:
                logger.exception("SectorIndexRegistry initialization failed")
        self._bus.subscribe("TICK_UPDATE_EVENT", self._on_tick)
        self._bus.subscribe("BREADTH_UPDATED_EVENT", self._on_breadth_update)
        self._bus.subscribe("MARKET_COMPOSITE_UPDATED_EVENT", self._on_composite_update)
        self._bus.subscribe("MARKET_OPEN", self._on_market_open)
        self._initialized = True
        logger.info("RelativeStrengthManager initialized")

    def shutdown(self) -> None:
        if not self._initialized:
            return
        try:
            self._bus.unsubscribe("TICK_UPDATE_EVENT", self._on_tick)
            self._bus.unsubscribe("BREADTH_UPDATED_EVENT", self._on_breadth_update)
            self._bus.unsubscribe("MARKET_COMPOSITE_UPDATED_EVENT", self._on_composite_update)
            self._bus.unsubscribe("MARKET_OPEN", self._on_market_open)
        except Exception:
            logger.exception("RelativeStrengthManager shutdown error")
        self._initialized = False
        logger.info("RelativeStrengthManager shutdown")

    # ---- Event handlers ----

    def _on_tick(self, **kwargs: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_breadth_update(self, payload: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_composite_update(self, payload: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_market_open(self, payload: Any) -> None:
        logger.info("RelativeStrengthManager: market open - forcing recomputation")
        self._compute_and_publish()

    # ---- Computation ----

    def _conditionally_compute(self) -> None:
        now = time.time()
        if now - self._last_compute_time < COMPUTE_INTERVAL_SECONDS:
            return
        self._compute_and_publish()

    def _compute_and_publish(self) -> None:
        try:
            breadth_snapshot = breadth_manager.get_latest_snapshot()
            breadth_dict = breadth_snapshot.to_dict() if breadth_snapshot else None

            composite_snapshot = composite_manager.get_latest_snapshot()

            snapshot = relative_strength_engine.compute(
                market_cache=market_cache,
                price_history_store=price_history_store,
                breadth=breadth_dict,
                composite=composite_snapshot,
            )
            self._latest_snapshot = snapshot.to_dict()
            self._last_compute_time = time.time()
            self._compute_count += 1

            self._bus.publish(RELATIVE_STRENGTH_UPDATED_EVENT, self._latest_snapshot)

            logger.info(
                "Relative strength computed: %d items, confidence=%.1f%%, trace=%s",
                snapshot.item_count,
                snapshot.confidence,
                snapshot.trace_id,
            )

        except Exception as exc:
            logger.exception("RelativeStrengthManager compute failed: %s", exc)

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
            "item_count": (
                self._latest_snapshot.get("item_count", 0)
                if self._latest_snapshot else 0
            ),
            "latest_trace_id": (
                self._latest_snapshot.get("trace_id")
                if self._latest_snapshot else None
            ),
        }


# Global singleton
relative_strength_manager = RelativeStrengthManager()

