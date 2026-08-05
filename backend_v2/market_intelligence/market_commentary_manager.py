"""MarketCommentaryManager - state management and EventBus integration for commentary.

Subscribes to all downstream engine events. Publishes MARKET_COMMENTARY_UPDATED_EVENT.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.market_intelligence.market_commentary_engine import market_commentary_engine
from backend_v2.market_intelligence.breadth_manager import breadth_manager
from backend_v2.market_intelligence.regime_manager import regime_manager
from backend_v2.market_intelligence.composite_manager import composite_manager
from backend_v2.market_intelligence.sector_rotation_manager import sector_rotation_manager
from backend_v2.market_intelligence.money_flow_manager import money_flow_manager
from backend_v2.market_intelligence.relative_strength_manager import relative_strength_manager
from backend_v2.market_intelligence.industry_ranking_manager import industry_ranking_manager
from backend_v2.market_intelligence.market_leaders_manager import market_leaders_manager

logger = logging.getLogger(__name__)

# Event types published by this manager
MARKET_COMMENTARY_UPDATED_EVENT = "MARKET_COMMENTARY_UPDATED_EVENT"

# Computation interval in seconds
COMPUTE_INTERVAL_SECONDS = 60.0


class MarketCommentaryManager:
    """Manages market commentary state and periodic generation.

    Responsibilities:
    - Subscribe to all downstream engine events
    - Periodically synthesize commentary
    - Cache latest snapshot for read access
    - Publish MARKET_COMMENTARY_UPDATED_EVENT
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
        self._bus.subscribe("BREADTH_UPDATED_EVENT", self._on_downstream_update)
        self._bus.subscribe("REGIME_UPDATED_EVENT", self._on_downstream_update)
        self._bus.subscribe("MARKET_COMPOSITE_UPDATED_EVENT", self._on_downstream_update)
        self._bus.subscribe("SECTOR_ROTATION_UPDATED_EVENT", self._on_downstream_update)
        self._bus.subscribe("MONEY_FLOW_UPDATED_EVENT", self._on_downstream_update)
        self._bus.subscribe("RELATIVE_STRENGTH_UPDATED_EVENT", self._on_downstream_update)
        self._bus.subscribe("INDUSTRY_RANKING_UPDATED_EVENT", self._on_downstream_update)
        self._bus.subscribe("MARKET_LEADERS_UPDATED_EVENT", self._on_downstream_update)
        self._bus.subscribe("MARKET_OPEN", self._on_market_open)
        self._initialized = True
        logger.info("MarketCommentaryManager initialized")

    def shutdown(self) -> None:
        if not self._initialized:
            return
        try:
            self._bus.unsubscribe("BREADTH_UPDATED_EVENT", self._on_downstream_update)
            self._bus.unsubscribe("REGIME_UPDATED_EVENT", self._on_downstream_update)
            self._bus.unsubscribe("MARKET_COMPOSITE_UPDATED_EVENT", self._on_downstream_update)
            self._bus.unsubscribe("SECTOR_ROTATION_UPDATED_EVENT", self._on_downstream_update)
            self._bus.unsubscribe("MONEY_FLOW_UPDATED_EVENT", self._on_downstream_update)
            self._bus.unsubscribe("RELATIVE_STRENGTH_UPDATED_EVENT", self._on_downstream_update)
            self._bus.unsubscribe("INDUSTRY_RANKING_UPDATED_EVENT", self._on_downstream_update)
            self._bus.unsubscribe("MARKET_LEADERS_UPDATED_EVENT", self._on_downstream_update)
            self._bus.unsubscribe("MARKET_OPEN", self._on_market_open)
        except Exception:
            logger.exception("MarketCommentaryManager shutdown error")
        self._initialized = False
        logger.info("MarketCommentaryManager shutdown")

    # ---- Event handlers ----

    def _on_downstream_update(self, payload: Any) -> None:
        self._event_count += 1
        self._conditionally_generate()

    def _on_market_open(self, payload: Any) -> None:
        logger.info("MarketCommentaryManager: market open - forcing generation")
        self._generate_and_publish()

    # ---- Generation ----

    def _conditionally_generate(self) -> None:
        now = time.time()
        if now - self._last_compute_time < COMPUTE_INTERVAL_SECONDS:
            return
        self._generate_and_publish()

    def _generate_and_publish(self) -> None:
        try:
            snapshot = market_commentary_engine.generate(
                breadth=breadth_manager.get_latest_snapshot(),
                regime=regime_manager.get_latest_snapshot(),
                composite=composite_manager.get_latest_snapshot(),
                sector_rotation=sector_rotation_manager.get_latest_snapshot(),
                money_flow=money_flow_manager.get_latest_snapshot(),
                relative_strength=relative_strength_manager.get_latest_snapshot(),
                industry_ranking=industry_ranking_manager.get_latest_snapshot(),
                market_leaders=market_leaders_manager.get_latest_snapshot(),
            )
            self._latest_snapshot = snapshot.to_dict()
            self._last_compute_time = time.time()
            self._compute_count += 1

            self._bus.publish(MARKET_COMMENTARY_UPDATED_EVENT, self._latest_snapshot)

            logger.info(
                "Market commentary generated: regime=%s, highlights=%d, trace=%s",
                snapshot.regime, len(snapshot.sector_highlights), snapshot.trace_id,
            )

        except Exception as exc:
            logger.exception("MarketCommentaryManager generation failed: %s", exc)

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
            "latest_trace_id": (
                self._latest_snapshot.get("trace_id")
                if self._latest_snapshot else None
            ),
        }


# Global singleton
market_commentary_manager = MarketCommentaryManager()
