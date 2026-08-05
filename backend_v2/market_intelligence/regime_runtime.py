"""RegimeRuntime — lifecycle integration for the regime subsystem."""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.market_intelligence.regime_manager import regime_manager, REGIME_UPDATED_EVENT

logger = logging.getLogger(__name__)


class RegimeRuntime:
    """Lifecycle wrapper for the regime subsystem."""

    def __init__(self) -> None:
        self._initialized = False

    def start(self) -> None:
        if self._initialized:
            return
        regime_manager.initialize()
        self._initialized = True
        logger.info("RegimeRuntime started")

    def stop(self) -> None:
        if not self._initialized:
            return
        regime_manager.shutdown()
        self._initialized = False
        logger.info("RegimeRuntime stopped")

    def get_runtime(self) -> dict[str, Any]:
        return {
            "service": "RegimeRuntime",
            "initialized": self._initialized,
            "regime_manager": regime_manager.get_runtime(),
        }

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        return regime_manager.get_latest_snapshot()

    def get_event_types(self) -> list[str]:
        return [REGIME_UPDATED_EVENT]


# Global singleton
regime_runtime = RegimeRuntime()
