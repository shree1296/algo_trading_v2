"""HeatmapManager - state management and EventBus integration for the heatmap.

Subscribes to downstream engine events. Publishes HEATMAP_UPDATED_EVENT.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.market_intelligence.heatmap_engine import heatmap_engine
from backend_v2.market_intelligence.sector_index_registry import sector_index_registry
from backend_v2.market_intelligence.sector_rotation_manager import sector_rotation_manager
from backend_v2.market_intelligence.relative_strength_manager import relative_strength_manager
from backend_v2.market_intelligence.money_flow_manager import money_flow_manager
from backend_v2.market_intelligence.composite_manager import composite_manager
from backend_v2.layer1_market.market_cache import market_cache

logger = logging.getLogger(__name__)

# Event type published by this manager
HEATMAP_UPDATED_EVENT = "HEATMAP_UPDATED_EVENT"

# Computation interval in seconds
COMPUTE_INTERVAL_SECONDS = 60.0


class HeatmapManager:
    """Manages heatmap state and periodic projection.

    Responsibilities:
    - Initialize SectorIndexRegistry (dynamic sector identity)
    - Subscribe to downstream engine events
    - Periodically project heatmap cells
    - Cache latest snapshot for read access
    - Publish HEATMAP_UPDATED_EVENT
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
        self._bus.subscribe("SECTOR_ROTATION_UPDATED_EVENT", self._on_downstream_update)
        self._bus.subscribe("RELATIVE_STRENGTH_UPDATED_EVENT", self._on_downstream_update)
        self._bus.subscribe("MONEY_FLOW_UPDATED_EVENT", self._on_downstream_update)
        self._bus.subscribe("MARKET_COMPOSITE_UPDATED_EVENT", self._on_downstream_update)
        self._bus.subscribe("MARKET_OPEN", self._on_market_open)
        self._initialized = True
        logger.info("HeatmapManager initialized")

    def shutdown(self) -> None:
        if not self._initialized:
            return
        try:
            self._bus.unsubscribe("TICK_UPDATE_EVENT", self._on_tick)
            self._bus.unsubscribe("SECTOR_ROTATION_UPDATED_EVENT", self._on_downstream_update)
            self._bus.unsubscribe("RELATIVE_STRENGTH_UPDATED_EVENT", self._on_downstream_update)
            self._bus.unsubscribe("MONEY_FLOW_UPDATED_EVENT", self._on_downstream_update)
            self._bus.unsubscribe("MARKET_COMPOSITE_UPDATED_EVENT", self._on_downstream_update)
            self._bus.unsubscribe("MARKET_OPEN", self._on_market_open)
        except Exception:
            logger.exception("HeatmapManager shutdown error")
        self._initialized = False
        logger.info("HeatmapManager shutdown")

    # ---- Event handlers ----

    def _on_tick(self, **kwargs: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_downstream_update(self, payload: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_market_open(self, payload: Any) -> None:
        logger.info("HeatmapManager: market open - forcing projection")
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
            composite_snapshot = composite_manager.get_latest_snapshot()

            snapshot = heatmap_engine.compute(
                market_cache=market_cache,
                sector_rotation=rotation_snapshot,
                relative_strength=rs_snapshot,
                composite=composite_snapshot,
                money_flow=mf_snapshot,
            )
            self._latest_snapshot = snapshot.to_dict()
            self._last_compute_time = time.time()
            self._compute_count += 1

            self._bus.publish(HEATMAP_UPDATED_EVENT, self._latest_snapshot)

            logger.info(
                "Heatmap projected: %d cells, confidence=%.1f%%, trace=%s",
                snapshot.cell_count,
                snapshot.confidence,
                snapshot.trace_id,
            )

        except Exception as exc:
            logger.exception("HeatmapManager projection failed: %s", exc)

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
            "cell_count": (
                self._latest_snapshot.get("cell_count", 0)
                if self._latest_snapshot else 0
            ),
            "latest_trace_id": (
                self._latest_snapshot.get("trace_id")
                if self._latest_snapshot else None
            ),
        }


# Global singleton
heatmap_manager = HeatmapManager()

