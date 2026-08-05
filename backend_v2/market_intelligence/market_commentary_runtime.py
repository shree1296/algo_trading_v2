"""MarketCommentaryRuntime - lifecycle integration for the commentary subsystem."""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.market_intelligence.market_commentary_manager import (
    market_commentary_manager,
    MARKET_COMMENTARY_UPDATED_EVENT,
)

logger = logging.getLogger(__name__)


class MarketCommentaryRuntime:
    """Lifecycle wrapper for the market commentary subsystem."""

    def __init__(self) -> None:
        self._initialized = False

    def start(self) -> None:
        if self._initialized:
            return
        market_commentary_manager.initialize()
        self._initialized = True
        logger.info("MarketCommentaryRuntime started")

    def stop(self) -> None:
        if not self._initialized:
            return
        market_commentary_manager.shutdown()
        self._initialized = False
        logger.info("MarketCommentaryRuntime stopped")

    def get_runtime(self) -> dict[str, Any]:
        return {
            "service": "MarketCommentaryRuntime",
            "initialized": self._initialized,
            "market_commentary_manager": market_commentary_manager.get_runtime(),
        }

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        return market_commentary_manager.get_latest_snapshot()

    def get_event_types(self) -> list[str]:
        return [MARKET_COMMENTARY_UPDATED_EVENT]


# Global singleton
market_commentary_runtime = MarketCommentaryRuntime()
