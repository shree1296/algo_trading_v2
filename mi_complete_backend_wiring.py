"""Complete Market Intelligence backend/frontend wiring — WS1..WS10.

This script:
1. Rewrites backend_v2/services/market_intelligence_service.py to project WS5-WS10.
2. Rewrites backend_v2/api/market_intelligence_mapper.py (fixes dead code, adds mappers).
3. Rewrites backend_v2/api/market_intelligence_router.py (all 10 endpoints engine-backed).
4. Fixes backend_v2/core/application.py lifespan/finally indentation.
5. Fixes frontend MarketHeatmap.tsx (backend-supplied color, no RGB calc).
6. Fixes frontend MoneyFlow.tsx (null-safe runtime-limited fields).
7. Fixes frontend IndustryRanking.tsx (null-safe marketCap).
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"WROTE {path.relative_to(ROOT)} ({len(content)} bytes)")


def replace_in_file(path: Path, old: str, new: str, *, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count == 0:
        print(f"FAIL {label}: pattern not found in {path.relative_to(ROOT)}")
        sys.exit(1)
    if count > 1:
        print(f"WARN {label}: pattern found {count} times — replacing all")
    text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print(f"FIXED {label} in {path.relative_to(ROOT)}")


# ════════════════════════════════════════════════════════════════
# 1. MarketIntelligenceService — full rewrite (WS1-WS10 projection)
# ════════════════════════════════════════════════════════════════

SERVICE = r'''"""MarketIntelligenceService — projection-only read-model for Market Intelligence page.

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

from __future__ import annotations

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
                pass
        self._initialized = False
        logger.info("MarketIntelligenceService stopped")

    # ── Event handler — projection only, NO calculations ───────

    def _handle_event(self, payload: Any) -> None:
        if not isinstance(payload, dict):
            return
        self._events_seen += 1
        self._last_updated_at = datetime.now(timezone.utc).isoformat()

        # Composite strength snapshots from CompositeStrengthEngine
        if "composite_strength" in payload and "overall_market_strength" in payload:
            with self._lock:
                self._latest_composite = payload

        # Breadth snapshots from BreadthEngine
        if "advancers" in payload and "decliners" in payload:
            with self._lock:
                self._latest_breadth = payload

        # Sector rotation snapshots from SectorRotationEngine
        if "sectors" in payload and "sector_count" in payload:
            with self._lock:
                self._latest_sector_rotation = payload

        # Regime snapshots from MarketRegimeEngine
        if "regime" in payload and "confidence" in payload:
            with self._lock:
                self._latest_regime = payload

        # Money flow snapshots from MoneyFlowEngine
        if "sector_flow" in payload and "cash_flow" in payload:
            with self._lock:
                self._latest_money_flow = payload

        # Relative strength snapshots from RelativeStrengthEngine
        # (disambiguated from industry ranking via the benchmark key)
        if "items" in payload and "benchmark" in payload:
            with self._lock:
                self._latest_relative_strength = payload

        # Industry ranking snapshots from IndustryRankingEngine
        if "items" in payload and "item_count" in payload and "benchmark" not in payload:
            with self._lock:
                self._latest_industry_ranking = payload

        # Heatmap snapshots from HeatmapEngine
        if "cells" in payload and "cell_count" in payload:
            with self._lock:
                self._latest_heatmap = payload

        # Market leaders snapshots from MarketLeadersEngine
        if "highs_52w" in payload or "lows_52w" in payload:
            with self._lock:
                self._latest_leaders = payload

        # Market commentary snapshots from MarketCommentaryEngine
        if "summary" in payload and "outlook" in payload:
            with self._lock:
                self._latest_commentary = payload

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
'''

# ════════════════════════════════════════════════════════════════
# 2. Mapper — full rewrite (fixed + WS5-WS10 mappers)
# ════════════════════════════════════════════════════════════════

MAPPER = r'''"""Market Intelligence Mapper — snake_case runtime models → camelCase API responses.

ARCHITECTURE
------------
This mapper is the ONLY layer that converts between Python/runtime conventions
(snake_case) and frontend API contract conventions (camelCase).

It NEVER:
- Calculates business metrics
- Derives values
- Generates commentary
- Ranks or sorts data

It ONLY maps field names. Values pass through unchanged.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _snake_to_camel(name: str) -> str:
    """Convert snake_case to camelCase (e.g. advance_decline_ratio -> advanceDeclineRatio)."""
    parts = name.split("_")
    return parts[0] + "".join(p.capitalize() for p in parts[1:])


def map_dict(d: dict[str, Any]) -> dict[str, Any]:
    """Recursively map all keys in a dict from snake_case to camelCase."""
    result: dict[str, Any] = {}
    for k, v in d.items():
        camel_key = _snake_to_camel(k)
        if isinstance(v, dict):
            result[camel_key] = map_dict(v)
        elif isinstance(v, list):
            result[camel_key] = [
                map_dict(item) if isinstance(item, dict) else item
                for item in v
            ]
        else:
            result[camel_key] = v
    return result


def _map_array(snapshot: dict[str, Any], key: str) -> list[dict[str, Any]]:
    """Map a wrapper snapshot's inner list to a flat camelCase array."""
    items = snapshot.get(key, []) if isinstance(snapshot, dict) else []
    return map_dict({"items": items}).get("items", [])


def map_summary_response(summary: dict[str, Any]) -> dict[str, Any]:
    """Map the /market/summary response to camelCase API contract."""
    return map_dict(summary)


def map_breadth_response(breadth: dict[str, Any]) -> dict[str, Any]:
    """Map the /market/breadth response to camelCase API contract."""
    return map_dict(breadth)


def map_regime_response(regime: dict[str, Any]) -> dict[str, Any]:
    """Map the /market/regime response to camelCase API contract."""
    return map_dict(regime)


def map_sector_rotation_response(sector_rotation: dict[str, Any]) -> list[dict[str, Any]]:
    """Map the /market/sector-rotation response to camelCase API contract.

    SectorRotationEngine produces a wrapper snapshot with a ``sectors`` list.
    The frontend expects a flat ARRAY of sector items (camelCase).
    """
    return _map_array(sector_rotation, "sectors")


def map_money_flow_response(money_flow: dict[str, Any]) -> dict[str, Any]:
    """Map the /market/money-flow response to camelCase API contract.

    The frontend expects an OBJECT contract.
    """
    return map_dict(money_flow)


def map_relative_strength_response(relative_strength: dict[str, Any]) -> list[dict[str, Any]]:
    """Map the /market/relative-strength response to camelCase API contract.

    The frontend expects a flat ARRAY of relative-strength items.
    """
    return _map_array(relative_strength, "items")


def map_industry_ranking_response(industry_ranking: dict[str, Any]) -> list[dict[str, Any]]:
    """Map the /market/industry-ranking response to camelCase API contract.

    The frontend expects a flat ARRAY of industry ranking items.
    """
    return _map_array(industry_ranking, "items")


def map_heatmap_response(heatmap: dict[str, Any]) -> list[dict[str, Any]]:
    """Map the /market/heatmap response to camelCase API contract.

    The frontend expects a flat ARRAY of heatmap cells. Each cell carries
    backend-supplied rendering values (color, weight, strength, intensity).
    """
    return _map_array(heatmap, "cells")


def map_leaders_response(leaders: dict[str, Any]) -> dict[str, Any]:
    """Map the /market/leaders response to camelCase API contract.

    The frontend expects an OBJECT contract.
    """
    return map_dict(leaders)


def map_commentary_response(commentary: dict[str, Any]) -> dict[str, Any]:
    """Map the /market/commentary response to camelCase API contract.

    The frontend expects an OBJECT contract.
    """
    return map_dict(commentary)
'''

# ════════════════════════════════════════════════════════════════
# 3. Router — full rewrite (all 10 endpoints engine-backed)
# ════════════════════════════════════════════════════════════════

ROUTER = r'''"""Market Intelligence Router — 10 REST endpoints for the Market Intelligence page.

ARCHITECTURE
------------
This router is a PURE PRESENTATION layer. It reads from the authoritative
MarketIntelligenceService (projection). It NEVER:
- Calculates business metrics
- Derives values
- Generates commentary
- Ranks or sorts data

Contract conventions:
- ARRAY endpoints: /sector-rotation, /relative-strength, /industry-ranking, /heatmap
- OBJECT endpoints: /summary, /breadth, /regime, /money-flow, /leaders, /commentary
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends

from backend_v2.core.dependencies import get_event_bus
from backend_v2.services.market_intelligence_service import market_intelligence_service
from backend_v2.api.market_intelligence_mapper import (
    map_summary_response,
    map_breadth_response,
    map_regime_response,
    map_sector_rotation_response,
    map_money_flow_response,
    map_relative_strength_response,
    map_industry_ranking_response,
    map_heatmap_response,
    map_leaders_response,
    map_commentary_response,
)

logger = logging.getLogger(__name__)

router = APIRouter()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _empty_breadth(*, warnings: list[str] | None = None, errors: list[str] | None = None) -> dict[str, Any]:
    return {
        "advancers": 0, "decliners": 0, "advanceDeclineRatio": 0.0,
        "newHighs52w": 0, "newLows52w": 0,
        "above20Ema": 0, "above50Ema": 0, "above200Ema": 0,
        "gapUp": 0, "gapDown": 0, "breadthScore": 0.0, "averageVolume": 0.0,
        "timestamp": _now(), "warnings": warnings or [], "errors": errors or [],
    }


def _empty_regime(*, warnings: list[str] | None = None, errors: list[str] | None = None) -> dict[str, Any]:
    return {
        "regime": "Unknown", "confidence": 0.0, "duration": "--",
        "supportingEvidence": [], "trendStrength": 0.0, "trendDirection": "Neutral",
        "volatility": 0.0, "volatilityRegime": "Normal", "momentum": 0.0,
        "momentumRegime": "Neutral", "regimeHistory": [],
        "timestamp": _now(), "warnings": warnings or [], "errors": errors or [],
    }


def _empty_money_flow(*, warnings: list[str] | None = None, errors: list[str] | None = None) -> dict[str, Any]:
    return {
        "institutionalFlow": None, "retailFlow": None, "fii": None, "dii": None,
        "netBuyers": None, "netSellers": None,
        "cashFlow": 0.0, "derivativesFlow": 0.0, "sectorFlow": [],
        "indexFlow": 0.0, "overallFlow": 0.0,
        "volumeSurge": 0.0, "capitalRotation": 0.0,
        "timestamp": _now(), "warnings": warnings or [], "errors": errors or [],
    }


def _empty_leaders(*, warnings: list[str] | None = None, errors: list[str] | None = None) -> dict[str, Any]:
    return {
        "highs52w": [], "lows52w": [], "intradayHighs": [], "intradayLows": [],
        "strongBreakouts": [], "weakBreakdowns": [],
        "timestamp": _now(), "warnings": warnings or [], "errors": errors or [],
    }


def _empty_commentary(*, warnings: list[str] | None = None, errors: list[str] | None = None) -> dict[str, Any]:
    return {
        "regime": "Unknown", "summary": "", "sectorHighlights": [],
        "moneyFlowNote": "", "breadthNote": "", "outlook": "",
        "timestamp": _now(), "warnings": warnings or [], "errors": errors or [],
    }


# ════════════════════════════════════════════════════════════════
# Endpoints
# ════════════════════════════════════════════════════════════════


@router.get("/market/summary")
async def market_summary(event_bus=Depends(get_event_bus)) -> dict[str, Any]:
    """Market Summary KPI — single owner: MarketIntelligenceService (projection).

    Every value originates from an authoritative backend engine:
    NIFTY/BANKNIFTY (MarketStatusService), VIX (MarketState),
    A/D (BreadthEngine), Regime (MarketRegimeEngine),
    Money Flow (MoneyFlowEngine), Strength (CompositeStrengthEngine).
    """
    try:
        return map_summary_response(market_intelligence_service.get_summary())
    except Exception as exc:
        logger.exception("Market summary failed")
        return {
            "nifty": None, "banknifty": None, "vix": None,
            "advanceDecline": None, "marketRegime": "Unknown", "moneyFlow": None,
            "overallStrength": None, "marketSentiment": "Neutral",
            "timestamp": _now(), "dataSource": "none", "feedStatus": "ERROR",
            "errors": [str(exc)],
        }


@router.get("/market/breadth")
async def market_breadth(event_bus=Depends(get_event_bus)) -> dict[str, Any]:
    """Market Breadth — single owner: BreadthEngine. Object contract."""
    try:
        result = market_intelligence_service.get_breadth()
        if result:
            return map_breadth_response(result)
        return _empty_breadth(warnings=["BreadthEngine has not completed its first computation cycle"])
    except Exception as exc:
        logger.exception("Market breadth failed")
        return _empty_breadth(errors=[str(exc)])


@router.get("/market/regime")
async def market_regime(event_bus=Depends(get_event_bus)) -> dict[str, Any]:
    """Market Regime — single owner: MarketRegimeEngine. Object contract."""
    try:
        result = market_intelligence_service.get_regime()
        if result:
            return map_regime_response(result)
        return _empty_regime(warnings=["RegimeEngine has not completed its first computation cycle"])
    except Exception as exc:
        logger.exception("Market regime failed")
        return _empty_regime(errors=[str(exc)])


@router.get("/market/sector-rotation")
async def market_sector_rotation(event_bus=Depends(get_event_bus)) -> list[dict[str, Any]]:
    """Sector Rotation — single owner: SectorRotationEngine. ARRAY contract.

    Ranks are assigned by the backend engine. Frontend must NOT re-rank.
    """
    try:
        return map_sector_rotation_response(market_intelligence_service.get_sector_rotation())
    except Exception as exc:
        logger.exception("Sector rotation failed")
        return []


@router.get("/market/money-flow")
async def market_money_flow(event_bus=Depends(get_event_bus)) -> dict[str, Any]:
    """Money Flow — single owner: MoneyFlowEngine. OBJECT contract.

    FII/DII/institutional/retail/net-buyers/net-sellers are runtime limitations
    (no authoritative data source) and are emitted as null — never fabricated.
    """
    try:
        result = market_intelligence_service.get_money_flow()
        if result:
            return map_money_flow_response(result)
        return _empty_money_flow(warnings=["MoneyFlowEngine has not completed its first computation cycle"])
    except Exception as exc:
        logger.exception("Money flow failed")
        return _empty_money_flow(errors=[str(exc)])


@router.get("/market/relative-strength")
async def market_relative_strength(event_bus=Depends(get_event_bus)) -> list[dict[str, Any]]:
    """Relative Strength — single owner: RelativeStrengthEngine. ARRAY contract.

    Ranking is assigned by the backend engine. Frontend must NOT re-rank.
    """
    try:
        return map_relative_strength_response(market_intelligence_service.get_relative_strength())
    except Exception as exc:
        logger.exception("Relative strength failed")
        return []


@router.get("/market/industry-ranking")
async def market_industry_ranking(event_bus=Depends(get_event_bus)) -> list[dict[str, Any]]:
    """Industry Ranking — single owner: IndustryRankingEngine. ARRAY contract.

    Ranking is assigned by the backend engine. Frontend must NOT re-rank.
    """
    try:
        return map_industry_ranking_response(market_intelligence_service.get_industry_ranking())
    except Exception as exc:
        logger.exception("Industry ranking failed")
        return []


@router.get("/market/heatmap")
async def market_heatmap(event_bus=Depends(get_event_bus)) -> list[dict[str, Any]]:
    """Market Heatmap — single owner: HeatmapEngine. ARRAY contract.

    Each cell carries backend-supplied rendering values (color, weight,
    strength, intensity). The frontend renders them verbatim.
    """
    try:
        return map_heatmap_response(market_intelligence_service.get_heatmap())
    except Exception as exc:
        logger.exception("Market heatmap failed")
        return []


@router.get("/market/leaders")
async def market_leaders(event_bus=Depends(get_event_bus)) -> dict[str, Any]:
    """Market Leaders — single owner: MarketLeadersEngine. OBJECT contract.

    Every ranking is computed by MarketLeadersEngine. Frontend must NOT re-rank.
    """
    try:
        result = market_intelligence_service.get_leaders()
        if result:
            return map_leaders_response(result)
        return _empty_leaders(warnings=["MarketLeadersEngine has not completed its first projection cycle"])
    except Exception as exc:
        logger.exception("Market leaders failed")
        return _empty_leaders(errors=[str(exc)])


@router.get("/market/commentary")
async def market_commentary(event_bus=Depends(get_event_bus)) -> dict[str, Any]:
    """Market Commentary — single owner: MarketCommentaryEngine. OBJECT contract.

    All narrative is generated by MarketCommentaryEngine from authoritative
    engine outputs. The frontend is a renderer only — it never generates text.
    """
    try:
        result = market_intelligence_service.get_commentary()
        if result:
            return map_commentary_response(result)
        return _empty_commentary(warnings=["MarketCommentaryEngine has not completed its first synthesis cycle"])
    except Exception as exc:
        logger.exception("Market commentary failed")
        return _empty_commentary(errors=[str(exc)])
'''

# ════════════════════════════════════════════════════════════════
# Execute writes / edits
# ════════════════════════════════════════════════════════════════

write(ROOT / "backend_v2/services/market_intelligence_service.py", SERVICE)
write(ROOT / "backend_v2/api/market_intelligence_mapper.py", MAPPER)
write(ROOT / "backend_v2/api/market_intelligence_router.py", ROUTER)

# ── application.py indentation fixes ─────────────────────────────
APP = ROOT / "backend_v2/core/application.py"

OLD_START_BLOCK = """        # Start BreadthRuntime — breadth computation lifecycle
        breadth_runtime.start()
                # Start RegimeRuntime — regime computation lifecycle
        regime_runtime.start()
                # Start CompositeRuntime — composite strength lifecycle
        composite_runtime.start()
                # Start SectorRotationRuntime — sector rotation lifecycle
        sector_rotation_runtime.start()
                # Start RelativeStrengthRuntime — relative strength lifecycle
        relative_strength_runtime.start()
                # Start MoneyFlowRuntime — money flow lifecycle
        money_flow_runtime.start()
                # Start IndustryRankingRuntime — industry ranking lifecycle
        industry_ranking_runtime.start()
                # Start HeatmapRuntime — heatmap projection lifecycle
        heatmap_runtime.start()
                # Start MarketLeadersRuntime — market leaders lifecycle
        market_leaders_runtime.start()
                # Start MarketCommentaryRuntime — commentary synthesis lifecycle
        market_commentary_runtime.start()"""

NEW_START_BLOCK = """        # Start BreadthRuntime — breadth computation lifecycle
        breadth_runtime.start()
        # Start RegimeRuntime — regime computation lifecycle
        regime_runtime.start()
        # Start CompositeRuntime — composite strength lifecycle
        composite_runtime.start()
        # Start SectorRotationRuntime — sector rotation lifecycle
        sector_rotation_runtime.start()
        # Start RelativeStrengthRuntime — relative strength lifecycle
        relative_strength_runtime.start()
        # Start MoneyFlowRuntime — money flow lifecycle
        money_flow_runtime.start()
        # Start IndustryRankingRuntime — industry ranking lifecycle
        industry_ranking_runtime.start()
        # Start HeatmapRuntime — heatmap projection lifecycle
        heatmap_runtime.start()
        # Start MarketLeadersRuntime — market leaders lifecycle
        market_leaders_runtime.start()
        # Start MarketCommentaryRuntime — commentary synthesis lifecycle
        market_commentary_runtime.start()"""

replace_in_file(APP, OLD_START_BLOCK, NEW_START_BLOCK, label="application.py start-block indentation")

OLD_FINALLY_BLOCK = """    finally:
                market_commentary_runtime.stop()
                market_leaders_runtime.stop()
                heatmap_runtime.stop()
                industry_ranking_runtime.stop()
                money_flow_runtime.stop()
                relative_strength_runtime.stop()
                composite_runtime.stop()
                sector_rotation_runtime.stop()
                breadth_runtime.stop()
                regime_runtime.stop()
                market_intelligence_service.stop()
                portfolio_service.stop()
                opportunities_service.stop()
                dashboard_header_service.stop()
                current_decision_service.stop()
                engine_trace_recorder.stop()
                bot_log_service.stop()
                app_lifecycle.shutdown()
                await lifecycle_manager.shutdown()
                logger.info("Shutting down backend_v2 application")"""

NEW_FINALLY_BLOCK = """    finally:
        market_commentary_runtime.stop()
        market_leaders_runtime.stop()
        heatmap_runtime.stop()
        industry_ranking_runtime.stop()
        money_flow_runtime.stop()
        relative_strength_runtime.stop()
        composite_runtime.stop()
        sector_rotation_runtime.stop()
        breadth_runtime.stop()
        regime_runtime.stop()
        market_intelligence_service.stop()
        portfolio_service.stop()
        opportunities_service.stop()
        dashboard_header_service.stop()
        current_decision_service.stop()
        engine_trace_recorder.stop()
        bot_log_service.stop()
        app_lifecycle.shutdown()
        await lifecycle_manager.shutdown()
        logger.info("Shutting down backend_v2 application")"""

replace_in_file(APP, OLD_FINALLY_BLOCK, NEW_FINALLY_BLOCK, label="application.py finally-block indentation")

# ── Frontend fixes ───────────────────────────────────────────────

# MarketHeatmap.tsx — backend-supplied color (remove RGB calculation)
HEATMAP = ROOT / "frontend/src/market_intelligence/components/Heatmap/MarketHeatmap.tsx"
OLD_HEATMAP = """          top100.map((item) => {
            const intensity = Math.min(Math.abs(item.dailyChange) / 5, 1);
            const r = item.dailyChange >= 0 ? Math.round(34 + (22 * (1 - intensity))) : Math.round(239);
            const g = item.dailyChange >= 0 ? Math.round(197 + (88 * (1 - intensity))) : Math.round(68);
            const b = item.dailyChange >= 0 ? Math.round(94) : Math.round(68);
            const bg = `rgb(${r}, ${g}, ${b})`;
"""
NEW_HEATMAP = """          top100.map((item) => {
            // Backend-supplied rendering value — HeatmapEngine owns color.
            // The frontend NEVER computes heatmap colors.
            const bg = item.color;
"""
replace_in_file(HEATMAP, OLD_HEATMAP, NEW_HEATMAP, label="MarketHeatmap.tsx backend color")

# MoneyFlow.tsx — null-safe runtime-limited fields
MONEYFLOW = ROOT / "frontend/src/market_intelligence/components/MoneyFlow/MoneyFlow.tsx"

OLD_MF_IMPORTS = """import React, { memo } from "react";
import { useMoneyFlow } from "../../hooks/useMoneyFlow";
"""
NEW_MF_IMPORTS = """import React, { memo } from "react";
import { useMoneyFlow } from "../../hooks/useMoneyFlow";

// Runtime-limited fields (FII/DII/institutional/retail/net buyers/sellers) are
// emitted as null when no authoritative data source exists. The frontend only
// renders — it NEVER fabricates values.
const fmtFlow = (v: number | null | undefined): string =>
  v == null ? "--" : v.toLocaleString();

const flowColor = (v: number | null | undefined, negativeColor = "#EF4444"): string => {
  if (v == null) return "#64748B";
  return v >= 0 ? "#22C55E" : negativeColor;
};
"""
replace_in_file(MONEYFLOW, OLD_MF_IMPORTS, NEW_MF_IMPORTS, label="MoneyFlow.tsx helpers")

OLD_MF_METRICS = """      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4, marginBottom: 8, flexShrink: 0 }}>
        <Metric label="Institutional Flow" value={moneyFlow.institutionalFlow.toLocaleString()} color={moneyFlow.institutionalFlow >= 0 ? "#22C55E" : "#EF4444"} />
        <Metric label="Retail Flow" value={moneyFlow.retailFlow.toLocaleString()} color={moneyFlow.retailFlow >= 0 ? "#22C55E" : "#EF4444"} />
        <Metric label="FII" value={moneyFlow.fii.toLocaleString()} color={moneyFlow.fii >= 0 ? "#22C55E" : "#EF4444"} />
        <Metric label="DII" value={moneyFlow.dii.toLocaleString()} color={moneyFlow.dii >= 0 ? "#3B82F6" : "#EF4444"} />
        <Metric label="Net Buyers" value={moneyFlow.netBuyers.toLocaleString()} color="#22C55E" />
        <Metric label="Net Sellers" value={moneyFlow.netSellers.toLocaleString()} color="#EF4444" />
      </div>"""
NEW_MF_METRICS = """      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4, marginBottom: 8, flexShrink: 0 }}>
        <Metric label="Institutional Flow" value={fmtFlow(moneyFlow.institutionalFlow)} color={flowColor(moneyFlow.institutionalFlow)} />
        <Metric label="Retail Flow" value={fmtFlow(moneyFlow.retailFlow)} color={flowColor(moneyFlow.retailFlow)} />
        <Metric label="FII" value={fmtFlow(moneyFlow.fii)} color={flowColor(moneyFlow.fii)} />
        <Metric label="DII" value={fmtFlow(moneyFlow.dii)} color={flowColor(moneyFlow.dii)} />
        <Metric label="Net Buyers" value={fmtFlow(moneyFlow.netBuyers)} color="#22C55E" />
        <Metric label="Net Sellers" value={fmtFlow(moneyFlow.netSellers)} color="#EF4444" />
      </div>"""
replace_in_file(MONEYFLOW, OLD_MF_METRICS, NEW_MF_METRICS, label="MoneyFlow.tsx null-safe metrics")

# IndustryRanking.tsx — null-safe marketCap
INDUSTRY = ROOT / "frontend/src/market_intelligence/components/IndustryRanking/IndustryRanking.tsx"
OLD_INDUSTRY_MC = """                  <td style={{ padding: "4px", textAlign: "right", fontWeight: 700 }}>{(ind.marketCap / 1e7).toFixed(1)}Cr</td>"""
NEW_INDUSTRY_MC = """                  <td style={{ padding: "4px", textAlign: "right", fontWeight: 700 }}>{ind.marketCap != null ? `${(ind.marketCap / 1e7).toFixed(1)}Cr` : "--"}</td>"""
replace_in_file(INDUSTRY, OLD_INDUSTRY_MC, NEW_INDUSTRY_MC, label="IndustryRanking.tsx null-safe marketCap")

print()
print("ALL BACKEND + FRONTEND WIRING EDITS COMPLETED")

