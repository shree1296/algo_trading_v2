"""BreadthManager — state management and EventBus integration for breadth.

Subscribes to TICK_UPDATE_EVENT to maintain price history.
Periodically computes breadth snapshot and publishes BREADTH_UPDATED_EVENT.
Caches the latest snapshot for read access.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.contracts.market_breadth import MarketBreadthSnapshot
from backend_v2.layer1_market.market_cache import market_cache
from backend_v2.market_intelligence.breadth_engine import breadth_engine
from backend_v2.market_intelligence.price_history_store import price_history_store

logger = logging.getLogger(__name__)

# Event type published by this manager
BREADTH_UPDATED_EVENT = "BREADTH_UPDATED_EVENT"

# Computation interval in seconds
COMPUTE_INTERVAL_SECONDS = 60.0


class BreadthManager:
    """Manages breadth state, tick ingestion, and periodic computation.

    Responsibilities:
    - Subscribe to TICK_UPDATE_EVENT for price history maintenance
    - Periodically compute breadth snapshot via BreadthEngine
    - Cache latest snapshot for read access
    - Publish BREADTH_UPDATED_EVENT
    """

    def __init__(self, bus: Any = None) -> None:
        self._bus = bus or event_bus
        self._latest_snapshot: MarketBreadthSnapshot | None = None
        self._last_compute_time: float = 0.0
        self._tick_count: int = 0
        self._compute_count: int = 0
        self._initialized = False

    # ── Lifecycle ──────────────────────────────────────────────

    def initialize(self) -> None:
        """Subscribe to EventBus events."""
        if self._initialized:
            return
        self._bus.subscribe("TICK_UPDATE_EVENT", self._on_tick)
        self._bus.subscribe("MARKET_OPEN", self._on_market_open)
        self._bus.subscribe("MARKET_CLOSE", self._on_market_close)
        self._initialized = True
        logger.info("BreadthManager initialized — subscribed to TICK_UPDATE_EVENT")

    def shutdown(self) -> None:
        """Unsubscribe from EventBus events."""
        if not self._initialized:
            return
        try:
            self._bus.unsubscribe("TICK_UPDATE_EVENT", self._on_tick)
            self._bus.unsubscribe("MARKET_OPEN", self._on_market_open)
            self._bus.unsubscribe("MARKET_CLOSE", self._on_market_close)
        except Exception:
            logger.exception("BreadthManager shutdown error")
        self._initialized = False
        logger.info("BreadthManager shutdown")

    # ── Event handlers ─────────────────────────────────────────

    def _on_tick(self, **kwargs: Any) -> None:
        """Handle incoming tick data.

        Receives keyword arguments from TICK_UPDATE_EVENT publish:
        symbol, ltp, volume, oi, timestamp.

        Records tick in PriceHistoryStore and triggers periodic computation.
        """
        self._tick_count += 1

        # Build payload dict from kwargs
        payload = kwargs

        symbol = payload.get("symbol")
        if not symbol:
            return

        # Record tick in price history store
        price_history_store.record_tick(symbol, payload)

        # Check if it's time to compute breadth
        now = time.time()
        if now - self._last_compute_time >= COMPUTE_INTERVAL_SECONDS:
            self._compute_and_publish()

    def _on_market_open(self, payload: Any) -> None:
        """Handle market open — reset session state."""
        logger.info("BreadthManager: market open — resetting session")
        price_history_store.reset_session()

    def _on_market_close(self, payload: Any) -> None:
        """Handle market close — compute final snapshot."""
        logger.info("BreadthManager: market close — computing final breadth")
        self._compute_and_publish()

    # ── Computation ────────────────────────────────────────────

    def _compute_and_publish(self) -> None:
        """Compute breadth snapshot and publish to EventBus."""
        try:
            # Get all quotes from market cache
            quotes = market_cache.get_all_quotes()
            symbols = market_cache.get_symbols()

            # Filter to equity-like symbols (indices + stocks)
            # Broadly include all symbols that have LTP data
            equity_symbols = [
                s for s in symbols
                if isinstance(s, str) and not s.endswith("CE") and not s.endswith("PE") and not s.endswith("EX")
            ]

            # Compute breadth
            snapshot = breadth_engine.compute(quotes, equity_symbols)
            self._latest_snapshot = snapshot
            self._last_compute_time = time.time()
            self._compute_count += 1

            # Publish to EventBus
            self._bus.publish(BREADTH_UPDATED_EVENT, snapshot.to_dict())

            logger.info(
                "Breadth computed: %d advancers, %d decliners, ratio=%.2f, score=%.1f%% (latency=%.1fms)",
                snapshot.advancers,
                snapshot.decliners,
                snapshot.advance_decline_ratio,
                snapshot.breadth_score,
                snapshot.latency_ms,
            )

        except Exception as exc:
            logger.exception("BreadthManager compute failed: %s", exc)

    # ── Read API ───────────────────────────────────────────────

    def get_latest_snapshot(self) -> MarketBreadthSnapshot | None:
        """Get the latest computed breadth snapshot."""
        return self._latest_snapshot

    def get_runtime(self) -> dict[str, Any]:
        """Return runtime diagnostics."""
        return {
            "initialized": self._initialized,
            "tick_count": self._tick_count,
            "compute_count": self._compute_count,
            "last_compute_time": self._last_compute_time,
            "has_snapshot": self._latest_snapshot is not None,
            "known_symbols": len(price_history_store.get_known_symbols()),
            "latest_snapshot": self._latest_snapshot.to_dict() if self._latest_snapshot else None,
        }


# Global singleton
breadth_manager = BreadthManager()
