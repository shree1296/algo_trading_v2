"""SectorRotationManager - state management and EventBus integration for sector rotation.

Subscribes to TICK_UPDATE_EVENT for periodic recomputation.
Publishes SECTOR_ROTATION_UPDATED_EVENT.

Owns:
- SectorIndexRegistry initialization (dynamic NIFTY sector index tokens)
- Sector index token subscription on the market feed
- Sector rotation recomputation scheduling
- Sector rotation snapshot projection (read-model only; engine computes)
"""

from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.market_intelligence.sector_rotation_engine import sector_rotation_engine
from backend_v2.market_intelligence.sector_index_registry import sector_index_registry
from backend_v2.market_intelligence.breadth_manager import breadth_manager
from backend_v2.market_intelligence.regime_manager import regime_manager
from backend_v2.market_intelligence.composite_manager import composite_manager
from backend_v2.layer1_market.market_cache import market_cache
from backend_v2.market_intelligence.price_history_store import price_history_store

logger = logging.getLogger(__name__)

# Event type published by this manager
SECTOR_ROTATION_UPDATED_EVENT = "SECTOR_ROTATION_UPDATED_EVENT"

# Computation interval in seconds (rate-limited to avoid excessive recomputation)
COMPUTE_INTERVAL_SECONDS = 60.0


class SectorRotationManager:
    """Manages sector rotation state and periodic computation.

    Responsibilities:
    - Initialize SectorIndexRegistry (dynamic sector index identity)
    - Subscribe sector index tokens on the market feed
    - Subscribe to TICK_UPDATE_EVENT / BREADTH / REGIME / MONEY_FLOW events
    - Periodically compute sector rotation snapshot
    - Cache latest snapshot for read access
    - Publish SECTOR_ROTATION_UPDATED_EVENT
    """

    def __init__(self, bus: Any = None) -> None:
        self._bus = bus or event_bus
        self._latest_snapshot: dict[str, Any] | None = None
        self._last_compute_time: float = 0.0
        self._event_count: int = 0
        self._compute_count: int = 0
        self._initialized = False

    # ---- Lifecycle ----

    def initialize(self) -> None:
        if self._initialized:
            return

        # 1) Load the dynamic NIFTY sector index registry.
        try:
            loaded = sector_index_registry.initialize()
            logger.info("SectorIndexRegistry initialized: %d sector indices", loaded)
        except Exception:
            logger.exception("SectorIndexRegistry initialization failed")

        # 2) Subscribe sector index tokens on the market feed so real ticks
        #    flow through the Zerodha lineage into Market Cache.
        self._subscribe_sector_tokens()

        # 3) Subscribe to runtime events.
        self._bus.subscribe("TICK_UPDATE_EVENT", self._on_tick)
        self._bus.subscribe("BREADTH_UPDATED_EVENT", self._on_breadth_update)
        self._bus.subscribe("REGIME_UPDATED_EVENT", self._on_regime_update)
        self._bus.subscribe("MONEY_FLOW_UPDATED_EVENT", self._on_money_flow_update)
        self._bus.subscribe("MARKET_OPEN", self._on_market_open)
        self._initialized = True
        logger.info(
            "SectorRotationManager initialized - subscribed to tick, breadth, regime, and money flow events"
        )

    def shutdown(self) -> None:
        if not self._initialized:
            return
        try:
            self._bus.unsubscribe("TICK_UPDATE_EVENT", self._on_tick)
            self._bus.unsubscribe("BREADTH_UPDATED_EVENT", self._on_breadth_update)
            self._bus.unsubscribe("REGIME_UPDATED_EVENT", self._on_regime_update)
            self._bus.unsubscribe("MONEY_FLOW_UPDATED_EVENT", self._on_money_flow_update)
            self._bus.unsubscribe("MARKET_OPEN", self._on_market_open)
        except Exception:
            logger.exception("SectorRotationManager shutdown error")
        self._initialized = False
        logger.info("SectorRotationManager shutdown")

    # ---- Market feed subscription ----

    @staticmethod
    def _subscribe_sector_tokens() -> None:
        """Subscribe all NIFTY sector index tokens on the live market feed.

        The subscription goes through the authoritative WebsocketManager so
        the tokens are part of the real Zerodha tick lineage. If the feed is
        not connected yet, the tokens are buffered by the manager.
        """
        tokens = sector_index_registry.get_all_tokens()
        if not tokens:
            logger.warning("No sector index tokens to subscribe")
            return
        try:
            from backend_v2.layer1_market.market_feed import websocket_manager

            websocket_manager.subscribe(tokens)
            logger.info("Subscribed %d sector index tokens on market feed", len(tokens))
        except Exception:
            logger.exception("Failed to subscribe sector index tokens on market feed")

    # ---- Event handlers ----

    def _on_tick(self, **kwargs: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_breadth_update(self, payload: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_regime_update(self, payload: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_money_flow_update(self, payload: Any) -> None:
        self._event_count += 1
        self._conditionally_compute()

    def _on_market_open(self, payload: Any) -> None:
        logger.info("SectorRotationManager: market open - forcing recomputation")
        self._compute_and_publish()

    # ---- Computation ----

    def _conditionally_compute(self) -> None:
        now = time.time()
        if now - self._last_compute_time < COMPUTE_INTERVAL_SECONDS:
            return
        self._compute_and_publish()

    def _compute_and_publish(self) -> None:
        try:
            breadth_snapshot = breadth_manager.get_latest_snapshot()
            breadth_dict = breadth_snapshot.to_dict() if breadth_snapshot else None

            regime_dict = regime_manager.get_latest_snapshot()

            composite_snapshot = composite_manager.get_latest_snapshot()

            # Read authoritative per-sector money flow from MoneyFlowEngine
            # (projected through the money flow manager). This is read-only;
            # money flow calculations are owned by MoneyFlowEngine.
            sector_money_flow: dict[str, float] | None = None
            try:
                from backend_v2.market_intelligence.money_flow_manager import money_flow_manager

                mf_snapshot = money_flow_manager.get_latest_snapshot()
                if mf_snapshot:
                    sector_money_flow = {
                        item["sector"]: float(item.get("flow", 0.0))
                        for item in mf_snapshot.get("sector_flow", [])
                    }
            except ImportError:
                # MoneyFlowEngine not yet available — engine will emit 0.0
                # with warnings instead of fabricating.
                pass
            except Exception:
                logger.exception("Failed to read money flow for sector rotation")

            snapshot = sector_rotation_engine.compute(
                market_cache=market_cache,
                price_history_store=price_history_store,
                breadth=breadth_dict,
                regime=regime_dict,
                composite=composite_snapshot,
                sector_money_flow=sector_money_flow,
            )
            self._latest_snapshot = snapshot.to_dict()
            self._last_compute_time = time.time()
            self._compute_count += 1

            self._bus.publish(SECTOR_ROTATION_UPDATED_EVENT, self._latest_snapshot)

            logger.info(
                "Sector rotation computed: %d sectors, confidence=%.1f%%, trace=%s",
                snapshot.sector_count,
                snapshot.confidence,
                snapshot.trace_id,
            )

        except Exception as exc:
            logger.exception("SectorRotationManager compute failed: %s", exc)

    # ---- Read API ----

    def get_latest_snapshot(self) -> dict[str, Any] | None:
        return self._latest_snapshot

    def get_runtime(self) -> dict[str, Any]:
        registry_runtime = {}
        try:
            registry_runtime = sector_index_registry.get_runtime()
        except Exception:
            logger.exception("P3-1: suppressed exception in sector_rotation_manager.py:213 function=<module>")
        return {
            "initialized": self._initialized,
            "event_count": self._event_count,
            "compute_count": self._compute_count,
            "last_compute_time": self._last_compute_time,
            "has_snapshot": self._latest_snapshot is not None,
            "sector_count": (
                self._latest_snapshot.get("sector_count", 0)
                if self._latest_snapshot else 0
            ),
            "latest_trace_id": (
                self._latest_snapshot.get("trace_id")
                if self._latest_snapshot else None
            ),
            "registry": registry_runtime,
        }


# Global singleton
sector_rotation_manager = SectorRotationManager()

