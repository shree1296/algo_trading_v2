from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from backend_v2.core.dependencies import get_market_memory_repository, get_signal_manager
from . import signal_mapper

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/signals/live")
def signals_live(signal_manager: Any = Depends(get_signal_manager)) -> dict[str, Any]:
    try:
        latest = signal_manager.get_latest("NIFTY")
        signals = [latest] if latest is not None else []
        return {"signals": signal_mapper.map_signal_list(signals)}
    except Exception as exc:
        logger.exception("Error fetching live signals")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/signals/history")
def signals_history(limit: int = Query(default=50, ge=1), repository=Depends(get_market_memory_repository)) -> dict[str, Any]:
    try:
        rows = repository.list("SIGNAL_HISTORY")
        # Extract payloads and map each item
        history = [row.get("payload", row) for row in rows[-limit:]]
        return {
            "history": signal_mapper.map_signal_list(history),
            "total": len(rows),
        }
    except Exception as exc:
        logger.exception("Error fetching signal history")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/signals/latest")
def signals_latest(signal_manager: Any = Depends(get_signal_manager)) -> dict[str, Any]:
    try:
        latest = signal_manager.get_latest("NIFTY")
        return signal_mapper.map_latest_signal(latest)
    except Exception as exc:
        logger.exception("Error fetching latest signal")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/signals/archive")
def signals_archive(repository=Depends(get_market_memory_repository)) -> dict[str, Any]:
    try:
        rows = repository.list("SIGNAL_HISTORY")
        archive = [row.get("payload", row) for row in rows]
        return {"archive": signal_mapper.map_signal_list(archive)}
    except Exception as exc:
        logger.exception("Error fetching signal archive")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/signals/active")
def signals_active(signal_manager: Any = Depends(get_signal_manager)) -> dict[str, Any]:
    try:
        latest = signal_manager.get_latest("NIFTY")
        signals = [latest] if latest is not None else []
        return {"active": signal_mapper.map_signal_list(signals)}
    except Exception as exc:
        logger.exception("Error fetching active signals")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/signals/performance")
def signals_performance(repository=Depends(get_market_memory_repository)) -> dict[str, Any]:
    try:
        rows = repository.list("SIGNAL_HISTORY")
        return {"performance": {"total": len(rows)}}
    except Exception as exc:
        logger.exception("Error fetching signal performance")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/signals/explain")
def signals_explain(signal_manager: Any = Depends(get_signal_manager)) -> dict[str, Any]:
    try:
        latest = signal_manager.get_latest("NIFTY")
        payload = latest if latest is not None else {"symbol": "NIFTY", "action": "HOLD", "strength": 0.0}
        return signal_mapper.map_signal_explain(payload)
    except Exception as exc:
        logger.exception("Error fetching signal explanation")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/signals/{symbol}")
def signals_by_symbol(symbol: str, signal_manager: Any = Depends(get_signal_manager)) -> dict[str, Any]:
    try:
        latest = signal_manager.get_latest(symbol)
        return {
            "symbol": symbol,
            "signal": signal_mapper.map_signal(latest),
        }
    except Exception as exc:
        logger.exception("Error fetching signal for symbol %s", symbol)
        raise HTTPException(status_code=500, detail=str(exc)) from exc