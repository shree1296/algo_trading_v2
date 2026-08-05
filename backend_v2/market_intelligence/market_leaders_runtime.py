"""MarketLeadersRuntime - lifecycle integration for the leaders subsystem."""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.market_intelligence.market_leaders_manager import (
    market_leaders_manager,
    MARKET_LEADERS_UPDATED_EVENT,
)

logger = logging.getLogger(__name__)


class MarketLeadersRuntime:
    """Lifecycle wrapper for the market leaders subsystem."""

    def __init__(self) -> None:
        self._initialized = False

    def start(self) -> None:
        if self._initialized:
            return
        market_leaders_manager.initialize()
        self._initialized = True
        logger.info("MarketLeadersRuntime started")

    def stop(self) -> None:
        if not self._initialized:
            return
        market_leaders_manager.shutdown()
        self._initialized = False
        logger.info("MarketLeadersRuntime stopped")

    def get_runtime(self) -> dict[str, Any]:
        return {
            "service": "MarketLeadersRuntime",
            "initialized": self._initialized,
            "market_leaders_manager": market_leaders_manager.get_runtime(),
        }

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        return market_leaders_manager.get_latest_snapshot()

    def get_event_types(self) -> list[str]:
        return [MARKET_LEADERS_UPDATED_EVENT]


# Global singleton
market_leaders_runtime = MarketLeadersRuntime()
