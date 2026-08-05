from __future__ import annotations

import logging
import time
from typing import Any, List

from fastapi import APIRouter, Depends, HTTPException

from backend_v2.core.dependencies import (
    get_event_bus,
    get_option_chain_manager,
    get_scanner_manager,
    get_signal_manager,
    get_market_feed,
    get_execution_manager,
    get_governance_manager,
)
from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK
from backend_v2.layer1_market.option_chain_service import OptionChainService

from . import mappers, models


def _safe_quality_score(value: Any) -> int:
    """Safely convert quality value to score (0-100) without exceptions.

    Handles string status names, numeric scores, None, and missing values.
    Returns 0 on any error (safe default).
    """
    if value is None:
        return 0

    # If already numeric, clamp to 0-100
    if isinstance(value, (int, float)):
        return max(0, min(100, int(value)))

    # If string status name, map to score
    if isinstance(value, str):
        status_map = {
            "HEALTHY": 100,
            "DEGRADED": 50,
            "GOOD": 80,
            "WARNING": 50,
            "FAIL": 0,
            "BAD": 0,
            "UNKNOWN": 0,
        }
        return status_map.get(value.upper(), 0)

    # Unknown type - safe default
    return 0


def _safe_float_value(value: Any, default: float = 0.0) -> float:
    """Safely convert value to float without exceptions.

    Handles None, strings, numeric values, and missing values.
    Returns default on any error.
    """
    if value is None:
        return default

    if isinstance(value, (int, float)):
        return float(value)

    if isinstance(value, str):
        try:
            return float(value)
        except (ValueError, TypeError):
            return default

    return default


def _build_market_entry(symbol: str, quote: dict[str, Any] | None, option_snapshot: dict[str, Any] | None = None, feed_status: str | None = None) -> dict[str, Any]:
    if quote is None:
        quote = {}
    spot = _safe_float_value(quote.get("ltp"), None)
    pcr = _safe_float_value(option_snapshot.get("pcr"), None) if option_snapshot else None
    max_pain = _safe_float_value(option_snapshot.get("max_pain"), None) if option_snapshot else None
    sentiment = "DATA"
    regime = "STABLE"
    regime_confidence = 0

    if option_snapshot:
        sentiment = option_snapshot.get("pcr_sentiment") or option_snapshot.get("flow_bias") or "NEUTRAL"
        regime = option_snapshot.get("expiry_state") or "STABLE"
        # NEW: Use safe quality score extraction with new data contract
        # Layer 3 now returns chain_quality with both 'status' and 'score' fields
        chain_quality = option_snapshot.get("chain_quality", {})
        if chain_quality:
            # Try new contract first (score field): preferred
            if "score" in chain_quality:
                regime_confidence = _safe_quality_score(chain_quality.get("score"))
            else:
                # Fallback to old contract (quality string field): for backward compatibility
                regime_confidence = _safe_quality_score(chain_quality.get("quality"))
        else:
            regime_confidence = 0

    has_data = spot is not None
    # Determine source from feed_status (passed from dashboard_payload's market_status_service)
    # or fall back to heuristic based on quote availability
    if feed_status and feed_status in ("LIVE", "REST", "SNAPSHOT"):
        source = feed_status
    elif quote and quote.get("ltp"):
        source = "LIVE"
    elif has_data:
        source = "SNAPSHOT"
    else:
        source = "DATA"

    meta = {
        "is_live": bool(has_data and quote),
        "status_label": source,
        "timestamp": time.strftime("%H:%M:%S") if has_data else "--:--",
    }

    # Calculate change and change_percent if we have spot and a previous reference
    previous_close = _safe_float_value(quote.get("prev_close") or quote.get("previous_price") or quote.get("close"), None)
    change = None
    change_percent = None
    if spot is not None and previous_close is not None and previous_close > 0:
        change = round(spot - previous_close, 2)
        change_percent = round(((spot - previous_close) / previous_close) * 100, 2)

    return {
        "symbol": symbol,
        "spot": spot if spot is not None else 0,
        "change": change,
        "change_percent": change_percent,
        "pcr": pcr if pcr is not None else 0,
        "max_pain": max_pain if max_pain is not None else 0,
        "sentiment": sentiment,
        "regime": regime,
        "regime_confidence": regime_confidence,
        "market_status": source,
        "source": source,
        "meta": meta,
        "_has_data": has_data,
    }


def _dashboard_payload(option_chain_manager: Any | None = None) -> dict:
    from backend_v2.layer1_market.market_state import LAST_KNOWN_QUOTES

    # Use market_status_service for 4-tier fallback chain:
    # LIVE_QUOTES → REST Quote → Snapshot → None
    try:
        from backend_v2.layer1_market.market_status_service import market_status_service
        market_status = market_status_service.get_market_status()
        nifty_spot = market_status.get("nifty")
        banknifty_spot = market_status.get("banknifty")
        feed_status = market_status.get("feed_status", "OFFLINE")

        # Build quote-like dicts from market_status for _build_market_entry
        nifty_quote = None
        banknifty_quote = None
        if nifty_spot is not None:
            nifty_quote = {"ltp": nifty_spot, "timestamp": market_status.get("quote_timestamp")}
        if banknifty_spot is not None:
            banknifty_quote = {"ltp": banknifty_spot, "timestamp": market_status.get("quote_timestamp")}
    except Exception:
        logger.exception("market_status_service unavailable, falling back to LIVE_QUOTES")
        with MARKET_STATE_LOCK:
            nifty_quote = LIVE_QUOTES.get("NIFTY") or LIVE_QUOTES.get("256265") or LAST_KNOWN_QUOTES.get("NIFTY")
            banknifty_quote = LIVE_QUOTES.get("BANKNIFTY") or LIVE_QUOTES.get("260105") or LAST_KNOWN_QUOTES.get("BANKNIFTY")

    analytics_service = None
    if option_chain_manager is not None:
        analytics_service = getattr(option_chain_manager, "analytics_service", None)

    if analytics_service is not None:
        nifty_snapshot = analytics_service.option_chain_cache.get("NIFTY")
        banknifty_snapshot = analytics_service.option_chain_cache.get("BANKNIFTY")
    else:
        nifty_snapshot = None
        banknifty_snapshot = None

    return {
        "nifty": _build_market_entry("NIFTY", nifty_quote, nifty_snapshot, feed_status=feed_status),
        "banknifty": _build_market_entry("BANKNIFTY", banknifty_quote, banknifty_snapshot, feed_status=feed_status),
        "stats": {"algo_locked": False, "lock_reason": "ready"},
    }

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/system/health", response_model=models.HealthResponse)
def system_health(event_bus=Depends(get_event_bus)):
    try:
        # delegate to event bus or lifecycle health checks
        components = {"event_bus": True}
        return mappers.map_health(status="ok", components=components)
    except Exception as e:
        logger.exception("health check failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/market/feed-health", response_model=models.GenericResponse)
def feed_health(market_feed=Depends(get_market_feed)):
    try:
        healthy = getattr(market_feed, "is_healthy", lambda: True)()
        return models.GenericResponse(ok=bool(healthy), data={})
    except Exception as e:
        logger.exception("feed health failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/market/dashboard")
def market_dashboard():
    try:
        try:
            option_chain = get_option_chain_manager()
        except Exception:
            logger.exception("option chain manager unavailable for market dashboard")
            option_chain = None
        return _dashboard_payload(option_chain)
    except Exception as e:
        logger.exception("market dashboard failed")
        return _dashboard_payload(None)


@router.get("/market/nifty-expiries")
def nifty_expiries():
    try:
        expiries = OptionChainService.get_available_expiries("NIFTY")
        return {"symbol": "NIFTY", "expiries": expiries}
    except Exception as e:
        # Fallback to default if error
        return {"symbol": "NIFTY", "expiries": []}


@router.get("/market/banknifty-expiries")
def banknifty_expiries():
    try:
        expiries = OptionChainService.get_available_expiries("BANKNIFTY")
        return {"symbol": "BANKNIFTY", "expiries": expiries}
    except Exception as e:
        # Fallback to default if error
        return {"symbol": "BANKNIFTY", "expiries": []}


@router.get("/optionchain/{symbol}/analytics", response_model=models.OptionChainAnalyticsResponse)
def optionchain_analytics(symbol: str, option_chain=Depends(get_option_chain_manager)):
    try:
        analytics = option_chain.compute_analytics(symbol)
        return mappers.map_option_chain(symbol=symbol, analytics=analytics)
    except Exception as e:
        logger.exception("optionchain analytics failed for %s", symbol)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/signals/{symbol}", response_model=models.SignalsResponse)
def signals_for_symbol(symbol: str, signal_manager=Depends(get_signal_manager)):
    try:
        raw = signal_manager.get_signals_for_symbol(symbol)
        return mappers.map_signals(raw)
    except Exception as e:
        logger.exception("signals fetch failed for %s", symbol)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/scanner/{scanner_id}/start", response_model=models.ScannerControlResponse)
def scanner_start(scanner_id: str, scanner_manager=Depends(get_scanner_manager)):
    try:
        scanner_manager.start(scanner_id)
        return mappers.map_scanner_status(status="started")
    except Exception as e:
        logger.exception("scanner start failed %s", scanner_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/scanner/{scanner_id}/stop", response_model=models.ScannerControlResponse)
def scanner_stop(scanner_id: str, scanner_manager=Depends(get_scanner_manager)):
    try:
        scanner_manager.stop(scanner_id)
        return mappers.map_scanner_status(status="stopped")
    except Exception as e:
        logger.exception("scanner stop failed %s", scanner_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ai/patterns", response_model=models.AiPatternsResponse)
def ai_patterns(governance=Depends(get_governance_manager)):
    try:
        patterns = governance.list_patterns()
        return mappers.map_ai_patterns(patterns)
    except Exception as e:
        logger.exception("ai patterns failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/broker/profile", response_model=models.BrokerProfileResponse)
def broker_profile(execution=Depends(get_execution_manager)):
    try:
        profile = execution.get_broker_profile()
        return mappers.map_broker_profile(profile)
    except Exception as e:
        logger.exception("broker profile failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/positions", response_model=models.PositionsResponse)
def positions(execution=Depends(get_execution_manager)):
    try:
        pos = execution.get_positions()
        return mappers.map_positions(pos)
    except Exception as e:
        logger.exception("positions fetch failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/holdings", response_model=models.HoldingsResponse)
def holdings(execution=Depends(get_execution_manager)):
    try:
        holdings = execution.get_holdings()
        return mappers.map_holdings(holdings)
    except Exception as e:
        logger.exception("holdings fetch failed")
        raise HTTPException(status_code=500, detail=str(e))
