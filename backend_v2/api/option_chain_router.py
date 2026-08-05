from __future__ import annotations

import logging
import time
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from backend_v2.core.dependencies import get_market_memory_repository, get_option_chain_manager
from backend_v2.layer3_optionchain.option_chain_snapshot_service import option_chain_snapshot_service
from . import option_chain_mapper

logger = logging.getLogger(__name__)

router = APIRouter()


def _resolve_option_chain_manager(option_chain=Depends(get_option_chain_manager)) -> Any:
    return option_chain


@router.get("/option-chain/analytics")
def option_chain_analytics(option_chain: Any = Depends(get_option_chain_manager)) -> dict[str, Any]:
    try:
        analytics = option_chain.analytics_service
        nifty_snapshot = analytics.option_chain_cache.get("NIFTY")
        banknifty_snapshot = analytics.option_chain_cache.get("BANKNIFTY")
        return {
            "nifty": option_chain_mapper.map_snapshot_to_current_response(nifty_snapshot, "NIFTY"),
            "banknifty": option_chain_mapper.map_snapshot_to_current_response(banknifty_snapshot, "BANKNIFTY"),
            "layer": 3,
        }
    except Exception as exc:
        logger.exception("Option chain analytics failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/option-chain/history")
def option_chain_history(
    limit: int = Query(default=50, ge=1),
    repository=Depends(get_market_memory_repository),
) -> dict[str, Any]:
    try:
        rows = repository.list("OPTION_CHAIN_HISTORY")
        normalized_rows: list[dict[str, Any]] = []
        for row in rows[-limit:]:
            payload = row.get("payload") if isinstance(row, dict) else None
            if isinstance(payload, dict):
                normalized_rows.append(payload)
            elif isinstance(row, dict):
                normalized_rows.append(row)

        # Map each snapshot to a summary response using the mapper
        history = [
            option_chain_mapper.map_snapshot_to_current_response(
                row,
                row.get("symbol", "UNKNOWN"),
            )
            for row in normalized_rows
        ]
        return {
            "history": history,
            "total": len(rows),
        }
    except Exception as exc:
        logger.exception("Option chain history failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def _has_non_zero_ltp(chain: list[dict[str, Any]]) -> bool:
    """Check if any row in the chain has non‑zero CE or PE LTP."""
    for row in chain:
        try:
            if float(row.get("ce_ltp", 0) or 0) > 0 or float(row.get("pe_ltp", 0) or 0) > 0:
                return True
        except (TypeError, ValueError):
            continue
    return False


def _load_disk_snapshot_fallback(symbol: str, expiry: str | None) -> dict[str, Any] | None:
    """Load option chain from disk snapshot as last‑resort fallback."""
    try:
        disk_snapshot = option_chain_snapshot_service.load(symbol)
        if disk_snapshot is None:
            return None

        chain = disk_snapshot.get("chain", [])
        if expiry is None:
            expiry = disk_snapshot.get("expiry")

        disk_snapshot["symbol"] = symbol
        disk_snapshot["expiry"] = expiry or disk_snapshot.get("expiry")

        has_ltp = _has_non_zero_ltp(chain)
        logger.info("Disk snapshot fallback for %s (%d strikes, has_ltp=%s)", symbol, len(chain), has_ltp)
        return disk_snapshot
    except Exception as exc:
        logger.exception("Disk snapshot fallback failed for %s: %s", symbol, exc)
        return None


def _build_chain_from_live_quotes(analytics: Any, symbol: str, expiry: str | None) -> list[dict[str, Any]]:
    """Build or retrieve a chain list for compatibility with both real and stubbed analytics services."""
    builder = getattr(analytics, "_build_chain_from_live_quotes", None)
    if callable(builder):
        try:
            chain = builder(symbol, expiry)
            if isinstance(chain, list):
                return chain
        except Exception:
            logger.debug("Live quote chain builder failed for %s", symbol, exc_info=True)

    cache = getattr(analytics, "option_chain_cache", None) or {}
    snapshot = cache.get(symbol) if isinstance(cache, dict) else None
    if isinstance(snapshot, dict):
        chain = snapshot.get("chain", [])
        if isinstance(chain, list):
            return chain
    return []


def _build_snapshot_from_chain(analytics: Any, symbol: str, chain: list[dict[str, Any]], spot: Any, expiry: str | None) -> dict[str, Any] | None:
    """Build a fresh snapshot when possible, otherwise return the cached snapshot."""
    chain_builder = getattr(analytics, "chain_builder", None)
    build_snapshot = getattr(chain_builder, "build_snapshot", None)
    if callable(build_snapshot):
        try:
            return build_snapshot(symbol, chain, spot, expiry)
        except Exception:
            logger.debug("Chain builder failed for %s", symbol, exc_info=True)

    cache = getattr(analytics, "option_chain_cache", None) or {}
    snapshot = cache.get(symbol) if isinstance(cache, dict) else None
    if isinstance(snapshot, dict):
        return snapshot
    return None


# ── Helper functions for index_cards ──────────────────────────────

def _resolve_quote(symbol: str) -> dict[str, Any]:
    """Resolve current index quote from LIVE_QUOTES, LAST_KNOWN_QUOTES, or REST fallback."""
    from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK, LAST_KNOWN_QUOTES

    if symbol == "NIFTY":
        lookup_keys = ["NIFTY", "NIFTY 50", 256265, "256265"]
    elif symbol == "BANKNIFTY":
        lookup_keys = ["BANKNIFTY", "NIFTY BANK", 260105, "260105"]
    else:
        lookup_keys = [symbol]

    with MARKET_STATE_LOCK:
        q = None
        for key in lookup_keys:
            q = LIVE_QUOTES.get(key)
            if q and isinstance(q, dict) and (q.get("ltp") or q.get("last_price")):
                break
        if not q or not isinstance(q, dict):
            for key in lookup_keys:
                q = LAST_KNOWN_QUOTES.get(key)
                if q and isinstance(q, dict) and (q.get("ltp") or q.get("last_price")):
                    break
        if not q:
            q = {}

    ltp = q.get("ltp") or q.get("last_price")
    if ltp is not None:
        try:
            ltp_f = float(ltp)
            if ltp_f > 0:
                return {
                    "ltp": ltp_f,
                    "volume": float(q.get("volume", 0)),
                    "oi": float(q.get("oi", 0)),
                    "timestamp": q.get("timestamp") or q.get("received_timestamp") or time.time(),
                }
        except (TypeError, ValueError):
            pass

    # Fallback: REST API (log failure at debug level)
    try:
        from backend_v2.api.websocket_compat import _resolve_market_status_quote
        quotes = _resolve_market_status_quote()
        q = quotes.get(symbol, {})
        ltp = q.get("ltp")
        if ltp is not None and float(ltp) > 0:
            return {
                "ltp": float(ltp),
                "volume": float(q.get("volume", 0)),
                "oi": float(q.get("oi", 0)),
                "timestamp": q.get("timestamp") or time.time(),
            }
    except Exception:
        logger.debug("REST quote fallback failed for %s", symbol)

    return {}


def _get_analytics(option_chain: Any, symbol: str) -> dict[str, Any]:
    """Get analytics from cache or disk fallback."""
    try:
        cache = {}
        if option_chain and hasattr(option_chain, "analytics_service"):
            cache = option_chain.analytics_service.option_chain_cache
        snapshot = cache.get(symbol) if cache else None
        if snapshot and isinstance(snapshot, dict):
            return {
                "pcr": snapshot.get("pcr"),
                "max_pain": snapshot.get("max_pain"),
                "sentiment": snapshot.get("pcr_sentiment") or snapshot.get("flow_bias") or "NEUTRAL",
                "regime": snapshot.get("expiry_state") or "STABLE",
                "chain_quality": snapshot.get("chain_quality", {}),
                "atm": snapshot.get("atm", 0),
                "spot": snapshot.get("spot", 0),
                "expiry": snapshot.get("expiry"),
            }
        # Fallback: disk snapshot
        disk = _load_disk_snapshot_fallback(symbol, None)
        if disk and isinstance(disk, dict):
            return {
                "pcr": disk.get("pcr"),
                "max_pain": disk.get("max_pain"),
                "sentiment": disk.get("pcr_sentiment") or disk.get("flow_bias") or "NEUTRAL",
                "regime": disk.get("expiry_state") or "STABLE",
                "chain_quality": disk.get("chain_quality", {}),
                "atm": disk.get("atm", 0),
                "spot": disk.get("spot", 0),
                "expiry": disk.get("expiry"),
            }
    except Exception:
        logger.debug("Analytics fallback failed for %s", symbol)

    # Always return placeholder analytics
    spot = _resolve_quote(symbol).get("ltp", 0)
    atm = round(spot / 50) * 50 if symbol == "NIFTY" else round(spot / 100) * 100
    return {
        "pcr": None,
        "max_pain": None,
        "sentiment": "NEUTRAL",
        "regime": "STABLE",
        "chain_quality": {},
        "atm": atm,
        "spot": spot,
        "expiry": None,
    }


def _get_option_chain(option_chain: Any, symbol: str) -> dict[str, Any]:
    """Get option chain data from cache or disk fallback."""
    try:
        cache = {}
        if option_chain and hasattr(option_chain, "analytics_service"):
            cache = option_chain.analytics_service.option_chain_cache
        snapshot = cache.get(symbol) if cache else None
        if snapshot and isinstance(snapshot, dict):
            return {
                "atm": snapshot.get("atm", 0),
                "spot": snapshot.get("spot", 0),
                "pcr": snapshot.get("pcr"),
                "max_pain": snapshot.get("max_pain"),
                "expiry": snapshot.get("expiry"),
                "chain": snapshot.get("chain", []),
            }
        # Fallback: disk snapshot
        disk = _load_disk_snapshot_fallback(symbol, None)
        if disk and isinstance(disk, dict):
            return {
                "atm": disk.get("atm", 0),
                "spot": disk.get("spot", 0),
                "pcr": disk.get("pcr"),
                "max_pain": disk.get("max_pain"),
                "expiry": disk.get("expiry"),
                "chain": disk.get("chain", []),
            }
    except Exception:
        logger.debug("Option chain fallback failed for %s", symbol)

    # Always return placeholder
    spot = _resolve_quote(symbol).get("ltp", 0)
    atm = round(spot / 50) * 50 if symbol == "NIFTY" else round(spot / 100) * 100
    return {
        "atm": atm,
        "spot": spot,
        "pcr": None,
        "max_pain": None,
        "expiry": None,
        "chain": [],
    }


@router.get("/market/index-cards")
def index_cards(option_chain: Any = Depends(get_option_chain_manager)) -> dict[str, Any]:
    """Lightweight endpoint for 500ms HTTP polling.

    Returns NIFTY/BANKNIFTY tick data, analytics, and option chain.
    """
    return {
        "NIFTY": _resolve_quote("NIFTY"),
        "BANKNIFTY": _resolve_quote("BANKNIFTY"),
        "niftyAnalytics": _get_analytics(option_chain, "NIFTY"),
        "bankniftyAnalytics": _get_analytics(option_chain, "BANKNIFTY"),
        "niftyOptionChain": _get_option_chain(option_chain, "NIFTY"),
        "bankniftyOptionChain": _get_option_chain(option_chain, "BANKNIFTY"),
        "timestamp": time.time(),
    }


@router.get("/market/nifty-option-chain")
def nifty_option_chain(
    expiry: str | None = Query(None),
    option_chain: Any = Depends(get_option_chain_manager),
) -> dict[str, Any]:
    try:
        analytics = option_chain.analytics_service
        chain = _build_chain_from_live_quotes(analytics, "NIFTY", expiry)

        from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK, LAST_KNOWN_QUOTES
        with MARKET_STATE_LOCK:
            spot_quote = LIVE_QUOTES.get("NIFTY 50", {}) or LIVE_QUOTES.get("NIFTY", {}) or LAST_KNOWN_QUOTES.get("NIFTY", {})
        spot = spot_quote.get("ltp")

        cache = getattr(analytics, "option_chain_cache", None) or {}
        cached = cache.get("NIFTY") if isinstance(cache, dict) else None
        if not _has_non_zero_ltp(chain) and isinstance(cached, dict):
            if cached.get("chain") and spot is not None:
                logger.warning("NIFTY option chain: no live LTP, falling back to in-memory cache")
                return option_chain_mapper.map_snapshot_to_current_response(cached, "NIFTY", expiry)

        if not _has_non_zero_ltp(chain):
            disk_snapshot = _load_disk_snapshot_fallback("NIFTY", expiry)
            if disk_snapshot is not None:
                return option_chain_mapper.map_snapshot_to_current_response(disk_snapshot, "NIFTY", expiry)

        snapshot = _build_snapshot_from_chain(analytics, "NIFTY", chain, spot, expiry)
        if snapshot is not None:
            return option_chain_mapper.map_snapshot_to_current_response(snapshot, "NIFTY", expiry)

        return option_chain_mapper.map_snapshot_to_current_response(cached or {}, "NIFTY", expiry)
    except Exception as exc:
        logger.exception("NIFTY option chain request failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/market/banknifty-option-chain")
def banknifty_option_chain(
    expiry: str | None = Query(None),
    option_chain: Any = Depends(get_option_chain_manager),
) -> dict[str, Any]:
    try:
        analytics = option_chain.analytics_service
        chain = _build_chain_from_live_quotes(analytics, "BANKNIFTY", expiry)

        from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK, LAST_KNOWN_QUOTES
        with MARKET_STATE_LOCK:
            spot_quote = LIVE_QUOTES.get("NIFTY BANK", {}) or LIVE_QUOTES.get("BANKNIFTY", {}) or LAST_KNOWN_QUOTES.get("BANKNIFTY", {})
        spot = spot_quote.get("ltp")

        cache = getattr(analytics, "option_chain_cache", None) or {}
        cached = cache.get("BANKNIFTY") if isinstance(cache, dict) else None
        if not _has_non_zero_ltp(chain) and isinstance(cached, dict):
            if cached.get("chain") and spot is not None:
                logger.warning("BANKNIFTY option chain: no live LTP, falling back to in-memory cache")
                return option_chain_mapper.map_snapshot_to_current_response(cached, "BANKNIFTY", expiry)

        if not _has_non_zero_ltp(chain):
            disk_snapshot = _load_disk_snapshot_fallback("BANKNIFTY", expiry)
            if disk_snapshot is not None:
                return option_chain_mapper.map_snapshot_to_current_response(disk_snapshot, "BANKNIFTY", expiry)

        snapshot = _build_snapshot_from_chain(analytics, "BANKNIFTY", chain, spot, expiry)
        if snapshot is not None:
            return option_chain_mapper.map_snapshot_to_current_response(snapshot, "BANKNIFTY", expiry)

        return option_chain_mapper.map_snapshot_to_current_response(cached or {}, "BANKNIFTY", expiry)
    except Exception as exc:
        logger.exception("BANKNIFTY option chain request failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc