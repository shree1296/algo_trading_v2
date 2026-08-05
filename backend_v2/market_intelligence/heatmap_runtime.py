"""HeatmapRuntime - lifecycle integration for the heatmap subsystem."""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.market_intelligence.heatmap_manager import (
    heatmap_manager,
    HEATMAP_UPDATED_EVENT,
)

logger = logging.getLogger(__name__)


class HeatmapRuntime:
    """Lifecycle wrapper for the heatmap subsystem."""

    def __init__(self) -> None:
        self._initialized = False

    def start(self) -> None:
        if self._initialized:
            return
        heatmap_manager.initialize()
        self._initialized = True
        logger.info("HeatmapRuntime started")

    def stop(self) -> None:
        if not self._initialized:
            return
        heatmap_manager.shutdown()
        self._initialized = False
        logger.info("HeatmapRuntime stopped")

    def get_runtime(self) -> dict[str, Any]:
        return {
            "service": "HeatmapRuntime",
            "initialized": self._initialized,
            "heatmap_manager": heatmap_manager.get_runtime(),
        }

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        return heatmap_manager.get_latest_snapshot()

    def get_event_types(self) -> list[str]:
        return [HEATMAP_UPDATED_EVENT]


# Global singleton
heatmap_runtime = HeatmapRuntime()

