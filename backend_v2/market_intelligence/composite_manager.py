"""CompositeManager - state management and EventBus integration for composite strength.

Subscribes to BREADTH_UPDATED_EVENT and REGIME_UPDATED_EVENT.
Computes composite strength snapshot and publishes MARKET_COMPOSITE_UPDATED_EVENT.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.market_intelligence.composite_engine import composite_strength_engine
from backend_v2.market_intelligence.regime_manager import regime_manager
from backend_v2.market_intelligence.breadth_manager import breadth_manager

logger = logging.getLogger(__name__)

# Event type published by this manager
MARKET_COMPOSITE_UPDATED_EVENT = "MARKET_COMPOSITE_UPDATED_EVENT"

# Computation interval in seconds
COMPUTE_INTERVAL_SECONDS = 30.0


class CompositeManager:
    """Manages composite strength state and periodic computation.

    Responsibilities:
    - Subscribe to BREADTH_UPDATED_EVENT and REGIME_UPDATED_EVENT
    - Periodically compute composite strength snapshot
    - Cache latest snapshot for read access
    - Publish MARKET_COMPOSITE_UPDATED_EVENT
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
        self._bus.subscribe("BREADTH_UPDATED_EVENT", self._on_breadth_update)
        self._bus.subscribe("REGIME_UPDATED_EVENT", self._on_regime_update)
        self._bus.subscribe("MARKET_OPEN", self._on_market_open)
        self._initialized = True
        logger.info("CompositeManager initialized - subscribed to breadth and regime events")

    def shutdown(self) -> None:
        if not self._initialized:
            return
        try:
            self._bus.unsubscribe("BREADTH_UPDATED_EVENT", self._on_breadth_update)
            self._bus.unsubscribe("REGIME_UPDATED_EVENT", self._on_regime_update)
            self._bus.unsubscribe("MARKET_OPEN", self._on_market_open)
        except Exception:
            logger.exception("CompositeManager shutdown error")
        self._initialized = False
        logger.info("CompositeManager shutdown")

    # ---- Event handlers ----

    def _on_breadth_update(self, payload: Any) -> None:
        self._event_count += 1
        self._compute_and_publish()

    def _on_regime_update(self, payload: Any) -> None:
        self._event_count += 1
        self._compute_and_publish()

    def _on_market_open(self, payload: Any) -> None:
        logger.info("CompositeManager: market open")
        self._compute_and_publish()

    # ---- Computation ----

    def _compute_and_publish(self) -> None:
        now = time.time()
        if now - self._last_compute_time < COMPUTE_INTERVAL_SECONDS:
            return

        try:
            breadth_snapshot = breadth_manager.get_latest_snapshot()
            breadth_dict = breadth_snapshot.to_dict() if breadth_snapshot else None

            regime_dict = regime_manager.get_latest_snapshot()

            from backend_v2.layer1_market.market_state import GLOBAL_STATE
            vix = GLOBAL_STATE.get("vix")

            snapshot = composite_strength_engine.compute(
                breadth=breadth_dict,
                regime=regime_dict,
                vix=vix,
            )
            self._latest_snapshot = snapshot.to_dict()
            self._last_compute_time = now
            self._compute_count += 1

            self._bus.publish(MARKET_COMPOSITE_UPDATED_EVENT, self._latest_snapshot)

            logger.info(
                "Composite strength computed: strength=%.1f%%, composite=%.1f%%, "
                "confidence=%.1f%%, label=%s, sentiment=%s",
                snapshot.overall_market_strength,
                snapshot.composite_strength,
                snapshot.confidence,
                snapshot.strength_label,
                snapshot.sentiment_label,
            )

        except Exception as exc:
            logger.exception("CompositeManager compute failed: %s", exc)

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
            "latest_overall_strength": (
                self._latest_snapshot.get("overall_market_strength")
                if self._latest_snapshot else None
            ),
            "latest_composite": (
                self._latest_snapshot.get("composite_strength")
                if self._latest_snapshot else None
            ),
        }


# Global singleton
composite_manager = CompositeManager()
