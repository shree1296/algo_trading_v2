"""IndustryRankingManager - state management and EventBus integration for industry ranking.

Subscribes to SECTOR_ROTATION / RELATIVE_STRENGTH / MONEY_FLOW events.
Publishes INDUSTRY_RANKING_UPDATED_EVENT.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.market_intelligence.industry_ranking_engine import industry_ranking_engine
from backend_v2.market_intelligence.sector_index_registry import sector_index_registry
from backend_v2.market_intelligence.sector_rotation_manager import sector_rotation_manager
from backend_v2.market_intelligence.relative_strength_manager import relative_strength_manager
from backend_v2.market_intelligence.money_flow_manager import money_flow_manager
from backend_v2.market_intelligence.breadth_manager import breadth_manager
from backend_v2.layer1_market.market_cache import market_cache

logger = logging.getLogger(__name__)

# Event type published by this manager
INDUSTRY_RANKING_UPDATED_EVENT = "INDUSTRY_RANKING_UPDATED_EVENT"

# Computation interval in seconds
COMPUTE_INTERVAL_SECONDS = 60.0


class IndustryRankingManager:
    """Manages industry ranking state and periodic computation.

    Responsibilities:
    - Initialize SectorIndexRegistry (dynamic sector identity)
    - Subscribe to downstream engine events
    - Periodically compute industry ranking snapshot
    - Cache latest snapshot for read access
    - Publish INDUSTRY_RANKING_UPDATED_EVENT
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
        self._bus.subscribe("SECTOR_ROTATION_UPDATED_EVENT", self._on_sector_rotation_update)
        self._bus.subscribe("RELATIVE_STRENGTH_UPDATED_EVENT", self._on_relative_strength_update)
        self._bus.subscribe("MONEY_FLOW_UPDATED_EVENT", self._on_money_flow_update)
        self._bus.subscribe("BREADTH_UPDATED_EVENT", self._on_breadth_update)
        self._bus.subscribe("MARKET_OPEN", self._on_market_open)
        self._initialized = True
        logger.info("IndustryRankingManager initialized")

    def shutdown(self) -> None:
        if not self._initialized:
            return
        try:
            self._bus.unsubscribe("SECTOR_ROTATION_UPDATED_EVENT", self._on_sector_rotation_update)
            self._bus.unsubscribe("RELATIVE_STRENGTH_UPDATED_EVENT", self._on_relative_strength_update)
            self._bus.unsubscribe("MONEY_FLOW_UPDATED_EVENT", self._on_money_flow_update)
            self._bus.unsubscribe("BREADTH_UPDATED_EVENT", self._on_breadth_update)
            self._bus.unsubscribe("MARKET_OPEN", self._on_market_open)
        except Exception:
            logger.exception("IndustryRankingManager shutdown error")
        self._initialized = False
        logger.info("IndustryRankingManager shutdown")

    # ---- Event handlers ----

    def _on_sector_rotation_update(self, payload: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_relative_strength_update(self, payload: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_money_flow_update(self, payload: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_breadth_update(self, payload: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_market_open(self, payload: Any) -> None:
        logger.info("IndustryRankingManager: market open - forcing recomputation")
        self._compute_and_publish()

    # ---- Computation ----

    def _conditionally_compute(self) -> None:
        now = time.time()
        if now - self._last_compute_time < COMPUTE_INTERVAL_SECONDS:
            return
        self._compute_and_publish()

    def _compute_and_publish(self) -> None:
        try:
            rotation_snapshot = sector_rotation_manager.get_latest_snapshot()
            rs_snapshot = relative_strength_manager.get_latest_snapshot()
            mf_snapshot = money_flow_manager.get_latest_snapshot()
            breadth_snapshot = breadth_manager.get_latest_snapshot()
            breadth_dict = breadth_snapshot.to_dict() if breadth_snapshot else None

            snapshot = industry_ranking_engine.compute(
                market_cache=market_cache,
                sector_rotation=rotation_snapshot,
                relative_strength=rs_snapshot,
                money_flow=mf_snapshot,
                breadth=breadth_dict,
            )
            self._latest_snapshot = snapshot.to_dict()
            self._last_compute_time = time.time()
            self._compute_count += 1

            self._bus.publish(INDUSTRY_RANKING_UPDATED_EVENT, self._latest_snapshot)

            logger.info(
                "Industry ranking computed: %d industries, confidence=%.1f%%, trace=%s",
                snapshot.item_count,
                snapshot.confidence,
                snapshot.trace_id,
            )

        except Exception as exc:
            logger.exception("IndustryRankingManager compute failed: %s", exc)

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
industry_ranking_manager = IndustryRankingManager()

