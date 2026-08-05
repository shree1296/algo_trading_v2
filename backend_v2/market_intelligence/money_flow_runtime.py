"""MoneyFlowRuntime - lifecycle integration for the money flow subsystem."""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.market_intelligence.money_flow_manager import (
    money_flow_manager,
    MONEY_FLOW_UPDATED_EVENT,
)

logger = logging.getLogger(__name__)


class MoneyFlowRuntime:
    """Lifecycle wrapper for the money flow subsystem."""

    def __init__(self) -> None:
        self._initialized = False

    def start(self) -> None:
        if self._initialized:
            return
        money_flow_manager.initialize()
        self._initialized = True
        logger.info("MoneyFlowRuntime started")

    def stop(self) -> None:
        if not self._initialized:
            return
        money_flow_manager.shutdown()
        self._initialized = False
        logger.info("MoneyFlowRuntime stopped")

    def get_runtime(self) -> dict[str, Any]:
        return {
            "service": "MoneyFlowRuntime",
            "initialized": self._initialized,
            "money_flow_manager": money_flow_manager.get_runtime(),
        }

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        return money_flow_manager.get_latest_snapshot()

    def get_event_types(self) -> list[str]:
        return [MONEY_FLOW_UPDATED_EVENT]


# Global singleton
money_flow_runtime = MoneyFlowRuntime()

