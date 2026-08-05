from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from backend_v2.core.dependencies import get_event_bus
from backend_v2.core.event_bus import event_bus as default_event_bus

router = APIRouter(tags=["Debug"])


class InjectCandidateRequest(BaseModel):
    symbol: str


def _build_feature_vector_payload(symbol: str) -> dict[str, Any]:
    return {
        "symbol": symbol,
        "timestamp": "2026-07-12T12:00:00",
        "features": {
            "symbol": symbol,
            "price_acceleration": 2.4,
            "volume_acceleration": 3.4,
            "oi_acceleration": 2.8,
            "pcr": 1.6,
            "gamma_proxy": 1_500_000.0,
            "market_regime": "TRENDING",
            "feature_strength": 3.0,
            "sentiment_score": 3.0,
            "max_pain_distance": 150.0,
            "spread_pct": 0.8,
            "liquidity_score": 2.0,
            "completeness_score": 1.0,
            "flow_bias": "BULLISH",
            "volatility_regime": "HIGH",
        },
        "normalized_features": {
            "PRICE_ACCELERATION": 2.4,
            "VOLUME_ACCELERATION": 3.4,
            "OI_ACCELERATION": 2.8,
            "PCR": 1.6,
            "GAMMA_PROXY": 1_500_000.0,
            "MAX_PAIN_DISTANCE": 150.0,
            "SPREAD_PCT": 0.8,
            "LIQUIDITY_SCORE": 2.0,
            "CONFIDENCE": 1.0,
            "FEATURE_STRENGTH": 3.0,
            "SENTIMENT_SCORE": 3.0,
            "FLOW_BIAS": "BULLISH",
            "VOLATILITY_REGIME": "HIGH",
        },
        "market_data": {
            "volume": 500000,
            "oi": 500000,
            "iv": 25,
            "pcr": 1.6,
            "gamma": 1_500_000,
        },
    }


import os

from fastapi import HTTPException


def _is_debug_enabled() -> bool:
    environment = os.getenv("ENVIRONMENT", "PROD").upper()
    return environment == "DEV" or os.getenv("ENABLE_DEBUG_ENDPOINTS", "false").lower() == "true"


@router.post("/debug/inject_candidate")
def inject_candidate(request: InjectCandidateRequest):
    print(f"DEBUG_INJECT: ENVIRONMENT={os.getenv('ENVIRONMENT')}")
    print(f"DEBUG_INJECT: ENABLE_DEBUG_ENDPOINTS={os.getenv('ENABLE_DEBUG_ENDPOINTS')}")
    print(f"DEBUG_INJECT: _is_debug_enabled()={_is_debug_enabled()}")
    if not _is_debug_enabled():
        raise HTTPException(status_code=404, detail="Debug endpoint disabled")

    payload = _build_feature_vector_payload(request.symbol)

    event_bus = get_event_bus() or default_event_bus
    print(f"DEBUG_INJECT_EVENT_BUS id={id(event_bus)}")
    event_bus.publish_threadsafe(
        "FEATURE_VECTOR_UPDATED_EVENT",
        payload,
    )

    return {
        "status": "published",
        "event": "FEATURE_VECTOR_UPDATED_EVENT",
        "symbol": request.symbol,
    }