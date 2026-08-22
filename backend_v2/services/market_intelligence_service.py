from __future__ import annotations

import logging
logger = logging.getLogger(__name__)
"""MarketIntelligenceService — projection-only read-model for Market Intelligence page.

ARCHITECTURE
------------
This service is a PURE PROJECTION of backend engine outputs. It NEVER:
- Calculates market metrics
- Calculates breadth
- Calculates regime
- Calculates sector ranking
- Calculates money flow
- Calculates heatmaps
- Calculates relative strength
- Generates commentary
- Duplicates backend logic

It ONLY reads from authoritative engines and assembles API responses.

Single ownership: MarketIntelligenceService owns the PROJECTION — not the data.
"""


import logging
import threading
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.logger import get_logger
from backend_v2.layer1_market.market_status_service import market_status_service
from backend_v2.layer1_market.market_state import GLOBAL_STATE
from backend_v2.core.contracts.market_summary import MarketSummarySnapshot

logger = get_logger(__name__)

# Subscribed event types — one per authoritative engine (single ownership)
_SUBSCRIBED_EVENTS = (
    "BREADTH_UPDATED_EVENT",
    "REGIME_UPDATED_EVENT",
    "MARKET_COMPOSITE_UPDATED_EVENT",
    "SECTOR_ROTATION_UPDATED_EVENT",
    "MONEY_FLOW_UPDATED_EVENT",
    "RELATIVE_STRENGTH_UPDATED_EVENT",
    "INDUSTRY_RANKING_UPDATED_EVENT",
    "HEATMAP_UPDATED_EVENT",
    "MARKET_LEADERS_UPDATED_EVENT",
    "MARKET_COMMENTARY_UPDATED_EVENT",
    "TICK_UPDATE_EVENT",
)


class MarketIntelligenceService:
    """Projection-only read-model for the Market Intelligence page.

    This service subscribes to engine events and caches the latest
    authoritative snapshots. It assembles API responses without
    performing any calculations.
    """

    def __init__(self, bus: Any = None) -> None:
        self._bus = bus or event_bus
        self._lock = threading.RLock()

        # Cached snapshots from authoritative engines
        self._latest_breadth: dict[str, Any] | None = None
        self._latest_regime: dict[str, Any] | None = None
        self._latest_composite: dict[str, Any] | None = None
        self._latest_sector_rotation: dict[str, Any] | None = None
        self._latest_money_flow: dict[str, Any] | None = None
        self._latest_relative_strength: dict[str, Any] | None = None
        self._latest_industry_ranking: dict[str, Any] | None = None
        self._latest_heatmap: dict[str, Any] | None = None
        self._latest_leaders: dict[str, Any] | None = None
        self._latest_commentary: dict[str, Any] | None = None
        self._latest_summary: MarketSummarySnapshot | None = None

        # Event tracking
        self._initialized = False
        self._events_seen = 0
        self._last_updated_at: str = ""

    # ── Lifecycle ──────────────────────────────────────────────

    def start(self) -> None:
        if self._initialized:
            return
        for event_type in _SUBSCRIBED_EVENTS:
            self._bus.subscribe(event_type, self._handle_event)
        self._initialized = True
        logger.info(
            "MarketIntelligenceService started — subscribed to %d event types",
            len(_SUBSCRIBED_EVENTS),
        )

    def stop(self) -> None:
        if not self._initialized:
            return
        for event_type in _SUBSCRIBED_EVENTS:
            try:
                self._bus.unsubscribe(event_type, self._handle_event)
            except Exception:
                logger.exception("P3-1: suppressed exception in market_intelligence_service.py:103 function=<module>")
        self._initialized = False
        logger.info("MarketIntelligenceService stopped")

    # ── Event handler — projection only, NO calculations ───────

    def _handle_event(self, payload: Any = None, **kwargs: Any) -> None:
        if payload is None and not kwargs:
            return

        normalized_payload: dict[str, Any] | None = None
        if isinstance(payload, dict):
            normalized_payload = dict(payload)
        elif payload is not None:
            normalized_payload = {"value": payload}

        if kwargs:
            if normalized_payload is None:
                normalized_payload = {}
            normalized_payload.update(kwargs)

        if normalized_payload is None or not isinstance(normalized_payload, dict):
            return

        self._events_seen += 1
        self._last_updated_at = datetime.now(timezone.utc).isoformat()

        # Composite strength snapshots from CompositeStrengthEngine
        if "composite_strength" in normalized_payload and "overall_market_strength" in normalized_payload:
            with self._lock:
                self._latest_composite = normalized_payload

        # Breadth snapshots from BreadthEngine
        if "advancers" in normalized_payload and "decliners" in normalized_payload:
            with self._lock:
                self._latest_breadth = normalized_payload

        # Sector rotation snapshots from SectorRotationEngine
        if "sectors" in normalized_payload and "sector_count" in normalized_payload:
            with self._lock:
                self._latest_sector_rotation = normalized_payload

        # Regime snapshots from MarketRegimeEngine
        if "regime" in normalized_payload and "confidence" in normalized_payload:
            with self._lock:
                self._latest_regime = normalized_payload

        # Money flow snapshots from MoneyFlowEngine
        if "sector_flow" in normalized_payload and "cash_flow" in normalized_payload:
            with self._lock:
                self._latest_money_flow = normalized_payload

        # Relative strength snapshots from RelativeStrengthEngine
        # (disambiguated from industry ranking via the benchmark key)
        if "items" in normalized_payload and "benchmark" in normalized_payload:
            with self._lock:
                self._latest_relative_strength = normalized_payload

        # Industry ranking snapshots from IndustryRankingEngine
        if "items" in normalized_payload and "item_count" in normalized_payload and "benchmark" not in normalized_payload:
            with self._lock:
                self._latest_industry_ranking = normalized_payload

        # Heatmap snapshots from HeatmapEngine
        if "cells" in normalized_payload and "cell_count" in normalized_payload:
            with self._lock:
                self._latest_heatmap = normalized_payload

        # Market leaders snapshots from MarketLeadersEngine
        if "highs_52w" in normalized_payload or "lows_52w" in normalized_payload:
            with self._lock:
                self._latest_leaders = normalized_payload

        # Market commentary snapshots from MarketCommentaryEngine
        if "summary" in normalized_payload and "outlook" in normalized_payload:
            with self._lock:
                self._latest_commentary = normalized_payload

    # ── Read API — projection only ─────────────────────────────

    def get_summary(self) -> dict[str, Any]:
        """Assemble the market summary KPI response.

        All values originate from authoritative backend engines.
        This method only reads and assembles — NO calculations.
        """
        # 1. NIFTY / BANKNIFTY — MarketStatusService (single owner)
        market_status = market_status_service.get_market_status()
        nifty = market_status.get("nifty")
        banknifty = market_status.get("banknifty")

        # 2. VIX — GLOBAL_STATE (owned by MarketState)
        vix = GLOBAL_STATE.get("vix")

        # 3. Advance/Decline — BreadthEngine (single owner)
        breadth = self._latest_breadth
        advance_decline = None
        if breadth:
            advance_decline = {
                "advancers": breadth.get("advancers", 0),
                "decliners": breadth.get("decliners", 0),
                "ratio": breadth.get("advance_decline_ratio", 0.0),
            }

        # 4. Market Regime — MarketRegimeEngine (single owner)
        regime = self._latest_regime
        market_regime = regime.get("regime", "Unknown") if regime else "Unknown"

        # 5. Overall Strength — CompositeStrengthEngine (single owner)
        composite = self._latest_composite
        overall_strength = composite.get("overall_market_strength") if composite else None

        # 6. Market Sentiment — CompositeStrengthEngine (or regime fallback)
        if composite and composite.get("sentiment_label"):
            market_sentiment = composite["sentiment_label"]
        else:
            sub_regime = regime.get("sub_regime", "Neutral") if regime else "Neutral"
            market_sentiment = sub_regime

        # 7. Money Flow — MoneyFlowEngine (single owner)
        money_flow = self._latest_money_flow
        money_flow_value = money_flow.get("overall_flow") if money_flow else None

        snapshot = MarketSummarySnapshot(
            nifty=nifty,
            banknifty=banknifty,
            vix=vix,
            advance_decline=advance_decline,
            market_regime=market_regime,
            money_flow=money_flow_value,
            overall_strength=overall_strength,
            market_sentiment=market_sentiment,
            timestamp=datetime.now(timezone.utc).isoformat(),
            data_source=market_status.get("data_source", "none"),
            feed_status=market_status.get("feed_status", "OFFLINE"),
        )

        with self._lock:
            self._latest_summary = snapshot

        return snapshot.to_dict()

    def get_breadth(self) -> dict[str, Any]:
        """Return the latest breadth snapshot from BreadthEngine."""
        with self._lock:
            if self._latest_breadth:
                return dict(self._latest_breadth)
        return {}

    def get_regime(self) -> dict[str, Any]:
        """Return the latest regime snapshot from MarketRegimeEngine."""
        with self._lock:
            if self._latest_regime:
                return dict(self._latest_regime)
        return {}

    def get_sector_rotation(self) -> dict[str, Any]:
        """Return the latest sector rotation snapshot from SectorRotationEngine."""
        with self._lock:
            if self._latest_sector_rotation:
                return dict(self._latest_sector_rotation)
        return {}

    def get_money_flow(self) -> dict[str, Any]:
        """Return the latest money flow snapshot from MoneyFlowEngine."""
        with self._lock:
            if self._latest_money_flow:
                return dict(self._latest_money_flow)
        return {}

    def get_relative_strength(self) -> dict[str, Any]:
        """Return the latest relative strength snapshot from RelativeStrengthEngine."""
        with self._lock:
            if self._latest_relative_strength:
                return dict(self._latest_relative_strength)
        return {}

    def get_industry_ranking(self) -> dict[str, Any]:
        """Return the latest industry ranking snapshot from IndustryRankingEngine."""
        with self._lock:
            if self._latest_industry_ranking:
                return dict(self._latest_industry_ranking)
        return {}

    def get_heatmap(self) -> dict[str, Any]:
        """Return the latest heatmap snapshot from HeatmapEngine."""
        with self._lock:
            if self._latest_heatmap:
                return dict(self._latest_heatmap)
        return {}

    def get_leaders(self) -> dict[str, Any]:
        """Return the latest market leaders snapshot from MarketLeadersEngine."""
        with self._lock:
            if self._latest_leaders:
                return dict(self._latest_leaders)
        return {}

    def get_commentary(self) -> dict[str, Any]:
        """Return the latest market commentary snapshot from MarketCommentaryEngine."""
        with self._lock:
            if self._latest_commentary:
                return dict(self._latest_commentary)
        return {}

    def get_runtime(self) -> dict[str, Any]:
        """Return runtime diagnostics."""
        with self._lock:
            return {
                "initialized": self._initialized,
                "events_seen": self._events_seen,
                "last_updated_at": self._last_updated_at,
                "has_breadth": self._latest_breadth is not None,
                "has_regime": self._latest_regime is not None,
                "has_composite": self._latest_composite is not None,
                "has_sector_rotation": self._latest_sector_rotation is not None,
                "has_money_flow": self._latest_money_flow is not None,
                "has_relative_strength": self._latest_relative_strength is not None,
                "has_industry_ranking": self._latest_industry_ranking is not None,
                "has_heatmap": self._latest_heatmap is not None,
                "has_leaders": self._latest_leaders is not None,
                "has_commentary": self._latest_commentary is not None,
                "has_summary": self._latest_summary is not None,
            }


# Global singleton
market_intelligence_service = MarketIntelligenceService()
