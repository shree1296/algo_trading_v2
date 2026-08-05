"""Market Intelligence Router — 10 REST endpoints for the Market Intelligence page.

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
