"""RelativeStrengthRuntime - lifecycle integration for the relative strength subsystem."""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.market_intelligence.relative_strength_manager import (
    relative_strength_manager,
    RELATIVE_STRENGTH_UPDATED_EVENT,
)

logger = logging.getLogger(__name__)


class RelativeStrengthRuntime:
    """Lifecycle wrapper for the relative strength subsystem."""

    def __init__(self) -> None:
        self._initialized = False

    def start(self) -> None:
        if self._initialized:
            return
        relative_strength_manager.initialize()
        self._initialized = True
        logger.info("RelativeStrengthRuntime started")

    def stop(self) -> None:
        if not self._initialized:
            return
        relative_strength_manager.shutdown()
        self._initialized = False
        logger.info("RelativeStrengthRuntime stopped")

    def get_runtime(self) -> dict[str, Any]:
        return {
            "service": "RelativeStrengthRuntime",
            "initialized": self._initialized,
            "relative_strength_manager": relative_strength_manager.get_runtime(),
        }

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        return relative_strength_manager.get_latest_snapshot()

    def get_event_types(self) -> list[str]:
        return [RELATIVE_STRENGTH_UPDATED_EVENT]


# Global singleton
relative_strength_runtime = RelativeStrengthRuntime()

