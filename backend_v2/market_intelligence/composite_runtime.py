"""CompositeRuntime - lifecycle integration for the composite strength subsystem."""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.market_intelligence.composite_manager import (
    composite_manager,
    MARKET_COMPOSITE_UPDATED_EVENT,
)

logger = logging.getLogger(__name__)


class CompositeRuntime:
    """Lifecycle wrapper for the composite strength subsystem."""

    def __init__(self) -> None:
        self._initialized = False

    def start(self) -> None:
        if self._initialized:
            return
        composite_manager.initialize()
        self._initialized = True
        logger.info("CompositeRuntime started")

    def stop(self) -> None:
        if not self._initialized:
            return
        composite_manager.shutdown()
        self._initialized = False
        logger.info("CompositeRuntime stopped")

    def get_runtime(self) -> dict[str, Any]:
        return {
            "service": "CompositeRuntime",
            "initialized": self._initialized,
            "composite_manager": composite_manager.get_runtime(),
        }

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        return composite_manager.get_latest_snapshot()

    def get_event_types(self) -> list[str]:
        return [MARKET_COMPOSITE_UPDATED_EVENT]


# Global singleton
composite_runtime = CompositeRuntime()
