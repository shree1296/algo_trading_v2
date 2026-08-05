"""SectorRotationRuntime - lifecycle integration for the sector rotation subsystem."""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.market_intelligence.sector_rotation_manager import (
    sector_rotation_manager,
    SECTOR_ROTATION_UPDATED_EVENT,
)

logger = logging.getLogger(__name__)


class SectorRotationRuntime:
    """Lifecycle wrapper for the sector rotation subsystem."""

    def __init__(self) -> None:
        self._initialized = False

    def start(self) -> None:
        if self._initialized:
            return
        sector_rotation_manager.initialize()
        self._initialized = True
        logger.info("SectorRotationRuntime started")

    def stop(self) -> None:
        if not self._initialized:
            return
        sector_rotation_manager.shutdown()
        self._initialized = False
        logger.info("SectorRotationRuntime stopped")

    def get_runtime(self) -> dict[str, Any]:
        return {
            "service": "SectorRotationRuntime",
            "initialized": self._initialized,
            "sector_rotation_manager": sector_rotation_manager.get_runtime(),
        }

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        return sector_rotation_manager.get_latest_snapshot()

    def get_event_types(self) -> list[str]:
        return [SECTOR_ROTATION_UPDATED_EVENT]


# Global singleton
sector_rotation_runtime = SectorRotationRuntime()
