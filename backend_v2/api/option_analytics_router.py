"""Option Analytics Router — Phase E dedicated endpoints.

Each endpoint serves a specific widget on the Option Analytics page.
All analytics are computed server-side using existing engines;
the frontend only renders, filters, and visualises.

Architecture:
  - Every endpoint takes `instrument` + `expiry` query params
  - Resolves data from AnalyticsService.option_chain_cache
  - No analytical calculations in the router — delegates to chain/engine mappers
  - Progressive loading: each widget requests only what it needs
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query

from backend_v2.core.dependencies import get_option_chain_manager
from backend_v2.services.option_analytics_projection_service import OptionAnalyticsProjectionService

logger = logging.getLogger(__name__)

router = APIRouter()


def _build_projection_service(option_chain: Any) -> OptionAnalyticsProjectionService:
    return OptionAnalyticsProjectionService(option_chain)


def _normalise_symbol(instrument: str) -> str:
    """Normalise instrument name to internal symbol."""
    m = {
        "NIFTY": "NIFTY",
        "BANKNIFTY": "BANKNIFTY",
        "FINNIFTY": "FINNIFTY",
        "MIDCPNIFTY": "MIDCPNIFTY",
    }
    return m.get(instrument.upper(), instrument.upper())


# ── Endpoints ───────────────────────────────────────────────────


@router.get("/option-analytics/summary")
def get_chain_summary(
    instrument: str = Query("NIFTY"),
    expiry: str | None = Query(None),
    option_chain: Any = Depends(get_option_chain_manager),
) -> dict[str, Any]:
    """Return quick chain summary for the KPI strip widget.

    Response shape matches ChainSummaryResponse on the frontend.
    """
    projection_service = _build_projection_service(option_chain)
    return projection_service.get_summary(instrument, expiry)


@router.get("/option-analytics/chain")
def get_option_chain(
    instrument: str = Query("NIFTY"),
    expiry: str | None = Query(None),
    option_chain: Any = Depends(get_option_chain_manager),
) -> dict[str, Any]:
    """Return the full option chain with Greeks, IV, OI, Volume.

    Response shape matches OptionChainResponse on the frontend.
    Each ChainRow has both CE and PE fields so the frontend renders
    a single-row-per-strike table.
    """
    projection_service = _build_projection_service(option_chain)
    return projection_service.get_chain(instrument, expiry)


@router.get("/option-analytics/greeks")
def get_greeks(
    instrument: str = Query("NIFTY"),
    expiry: str | None = Query(None),
    option_chain: Any = Depends(get_option_chain_manager),
) -> dict[str, Any]:
    """Return Greeks across strikes for the Greeks Panel widget.

    Response shape matches GreeksResponse on the frontend.
    """
    projection_service = _build_projection_service(option_chain)
    return projection_service.get_greeks(instrument, expiry)


@router.get("/option-analytics/iv-smile")
def get_iv_smile(
    instrument: str = Query("NIFTY"),
    expiry: str | None = Query(None),
    option_chain: Any = Depends(get_option_chain_manager),
) -> dict[str, Any]:
    """Return IV curve data for the IV Smile widget.

    Response shape matches IVSmileResponse on the frontend.
    """
    projection_service = _build_projection_service(option_chain)
    return projection_service.get_iv_smile(instrument, expiry)


@router.get("/option-analytics/pcr-maxpain")
def get_pcr_max_pain(
    instrument: str = Query("NIFTY"),
    expiry: str | None = Query(None),
    option_chain: Any = Depends(get_option_chain_manager),
) -> dict[str, Any]:
    """Return PCR and Max Pain data for the PCR/Max Pain widget.

    Response shape matches PCRMaxPainResponse on the frontend.
    """
    projection_service = _build_projection_service(option_chain)
    return projection_service.get_pcr_max_pain(instrument, expiry)


@router.get("/option-analytics/oi")
def get_oi_analytics(
    instrument: str = Query("NIFTY"),
    expiry: str | None = Query(None),
    option_chain: Any = Depends(get_option_chain_manager),
) -> dict[str, Any]:
    """Return OI analytics for the OI Analytics widget.

    Response shape matches OIAnalyticsResponse on the frontend.
    """
    projection_service = _build_projection_service(option_chain)
    return projection_service.get_oi(instrument, expiry)


@router.get("/option-analytics/intraday")
def get_intraday_analytics(
    instrument: str = Query("NIFTY"),
    expiry: str | None = Query(None),
    option_chain: Any = Depends(get_option_chain_manager),
) -> dict[str, Any]:
    """Return intraday analytics timelines.

    Response shape matches IntradayAnalyticsResponse on the frontend.

    NOTE: Intraday timelines require historical tracking. For Phase E
    initial delivery, this returns empty timelines. A future phase
    will wire in a time-series store (e.g. MarketMemoryRepository).
    """
    projection_service = _build_projection_service(option_chain)
    return projection_service.get_intraday(instrument, expiry)


@router.get("/option-analytics/insights")
def get_option_insights(
    instrument: str = Query("NIFTY"),
    expiry: str | None = Query(None),
    option_chain: Any = Depends(get_option_chain_manager),
) -> dict[str, Any]:
    """Return AI-generated insights for the Option Analytics page.

    Response shape matches OptionInsightsResponse on the frontend.

    The backend generates structured explanations from the analytics
    data — the frontend simply renders them.
    """
    projection_service = _build_projection_service(option_chain)
    return projection_service.get_insights(instrument, expiry)

