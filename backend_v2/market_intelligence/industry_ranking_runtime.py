"""IndustryRankingRuntime - lifecycle integration for the industry ranking subsystem."""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.market_intelligence.industry_ranking_manager import (
    industry_ranking_manager,
    INDUSTRY_RANKING_UPDATED_EVENT,
)

logger = logging.getLogger(__name__)


class IndustryRankingRuntime:
    """Lifecycle wrapper for the industry ranking subsystem."""

    def __init__(self) -> None:
        self._initialized = False

    def start(self) -> None:
        if self._initialized:
            return
        industry_ranking_manager.initialize()
        self._initialized = True
        logger.info("IndustryRankingRuntime started")

    def stop(self) -> None:
        if not self._initialized:
            return
        industry_ranking_manager.shutdown()
        self._initialized = False
        logger.info("IndustryRankingRuntime stopped")

    def get_runtime(self) -> dict[str, Any]:
        return {
            "service": "IndustryRankingRuntime",
            "initialized": self._initialized,
            "industry_ranking_manager": industry_ranking_manager.get_runtime(),
        }

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        return industry_ranking_manager.get_latest_snapshot()

    def get_event_types(self) -> list[str]:
        return [INDUSTRY_RANKING_UPDATED_EVENT]


# Global singleton
industry_ranking_runtime = IndustryRankingRuntime()

