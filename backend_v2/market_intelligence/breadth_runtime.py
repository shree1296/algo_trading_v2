"""BreadthRuntime — lifecycle integration for the breadth subsystem.

Provides the standard lifecycle interface (start/stop/get_runtime)
expected by the application lifecycle manager and runtime debug endpoint.
"""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.market_intelligence.breadth_engine import breadth_engine
from backend_v2.market_intelligence.breadth_manager import breadth_manager, BREADTH_UPDATED_EVENT
from backend_v2.market_intelligence.price_history_store import price_history_store

logger = logging.getLogger(__name__)


class BreadthRuntime:
    """Lifecycle wrapper for the breadth subsystem.

    Entry point for the application lifecycle manager.
    """

    def __init__(self) -> None:
        self._initialized = False

    # ── Lifecycle ──────────────────────────────────────────────

    def start(self) -> None:
        """Start the breadth runtime.

        Initializes PriceHistoryStore and BreadthManager.
        """
        if self._initialized:
            logger.info("BreadthRuntime already initialized")
            return
        price_history_store.initialize()
        breadth_manager.initialize()
        self._initialized = True
        logger.info("BreadthRuntime started")

    def stop(self) -> None:
        """Stop the breadth runtime."""
        if not self._initialized:
            return
        breadth_manager.shutdown()
        self._initialized = False
        logger.info("BreadthRuntime stopped")

    # ── Diagnostics ────────────────────────────────────────────

    def get_runtime(self) -> dict[str, Any]:
        """Return runtime diagnostics for the debug endpoint."""
        return {
            "service": "BreadthRuntime",
            "initialized": self._initialized,
            "engine_version": breadth_engine._empty_snapshot().engine_version,
            "breadth_manager": breadth_manager.get_runtime(),
        }

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        """Return the latest breadth snapshot as a dict."""
        snapshot = breadth_manager.get_latest_snapshot()
        return snapshot.to_dict() if snapshot else None

    def get_event_types(self) -> list[str]:
        """Return the event types published by this runtime."""
        return [BREADTH_UPDATED_EVENT]


# Global singleton
breadth_runtime = BreadthRuntime()
