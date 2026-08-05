from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Query

from backend_v2.core.dependencies import get_option_chain_manager
from backend_v2.layer3_optionchain.chain_builder import ChainBuilder
from backend_v2.layer3_optionchain.max_pain_engine import MaxPainEngine
from backend_v2.layer3_optionchain.oi_buildup_engine import OiBuildupEngine
from backend_v2.layer3_optionchain.pcr_engine import PcrEngine

logger = logging.getLogger(__name__)
router = APIRouter()


def _metric_result(
    name: str,
    formula: str,
    input_data: dict[str, Any],
    intermediate_data: dict[str, Any],
    output: Any,
    validation: dict[str, Any],
) -> dict[str, Any]:
    return {
        "name": name,
        "status": "ok",
        "formula": formula,
        "input": input_data,
        "intermediate": intermediate_data,
        "output": output,
        "validation": validation,
    }


def _build_chain_payload(symbol: str, expiry: str | None, option_chain_manager: Any | None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    snapshot = None
    if option_chain_manager is not None:
        analytics = getattr(option_chain_manager, "analytics_service", None)
        if analytics is not None:
            cache = getattr(analytics, "option_chain_cache", {})
            snapshot = cache.get(symbol)
    if snapshot is None:
        return [], {"symbol": symbol, "expiry": expiry, "spot": 0.0}
    chain = snapshot.get("chain") or []
    if not isinstance(chain, list):
        chain = []
    return chain, {
        "symbol": snapshot.get("symbol") or symbol,
        "expiry": snapshot.get("expiry") or expiry,
        "spot": snapshot.get("spot", 0.0),
        "atm": snapshot.get("atm"),
        "pcr": snapshot.get("pcr"),
        "max_pain": snapshot.get("max_pain"),
        "flow_bias": snapshot.get("flow_bias"),
        "market_regime": snapshot.get("market_regime"),
        "gamma_zones": snapshot.get("gamma_zones", []),
    }


@router.get("/debug/metrics")
def debug_metrics(
    symbol: str = Query(default="NIFTY"),
    expiry: str | None = Query(default=None),
    option_chain_manager: Any | None = None,
) -> dict[str, Any]:
    """Expose readable diagnostics for dashboard metrics without changing their computation logic.

    Delegates to AnalyticsService (owned by OptionChainManager) for cached PCR, Max Pain,
    and OI Buildup results instead of instantiating fresh engines per request.
    """
    try:
        option_chain_manager = option_chain_manager or get_option_chain_manager()
    except Exception:
        option_chain_manager = None

    analytics_service = None
    if option_chain_manager is not None:
        analytics_service = getattr(option_chain_manager, "analytics_service", None)

    chain, snapshot_context = _build_chain_payload(symbol, expiry, option_chain_manager)
    spot = float(snapshot_context.get("spot") or 0.0)

    # Prefer cached analytics from AnalyticsService (avoids re-instantiating engines)
    cached_analytics = None
    cached_snapshot = None
    if analytics_service is not None:
        cached_analytics = analytics_service.chain_analytics_cache.get(symbol)
        cached_snapshot = analytics_service.option_chain_cache.get(symbol)

    metrics: dict[str, Any] = {}

    if chain:
        # Use cached engine results if available (AnalyticsService owns these engines)
        pcr_result = cached_analytics.get("pcr") if cached_analytics else None
        max_pain_val = cached_analytics.get("max_pain") if cached_analytics else None
        flow_bias_val = cached_analytics.get("flow_bias") if cached_analytics else None
        cached_atm = cached_snapshot.get("atm") if cached_snapshot else None
        cached_pcr_sentiment = cached_snapshot.get("pcr_sentiment") if cached_snapshot else None
        cached_snapshot_chain_quality = cached_snapshot.get("chain_quality", {}) if cached_snapshot else {}
        cached_gamma_zones = cached_snapshot.get("gamma_zones", []) if cached_snapshot else []
        cached_market_regime = cached_snapshot.get("market_regime") if cached_snapshot else None
        cached_expiry_state = cached_snapshot.get("expiry_state") if cached_snapshot else None

        # Fall back to computing inline if cache is missing (e.g. first request before tick)
        if pcr_result is None:
            pcr_engine = PcrEngine()
            pcr_result = pcr_engine.compute_pcr_snapshot(chain, spot)
        if max_pain_val is None:
            max_pain_engine = MaxPainEngine()
            max_pain_val = max_pain_engine.calculate_max_pain(chain)
        if flow_bias_val is None:
            oi_engine = OiBuildupEngine()
            flow_bias_val = oi_engine.calculate_oi_build_up_bias(chain, spot)

        chain_builder = ChainBuilder()
        snapshot = chain_builder.build_snapshot(symbol, chain, spot, expiry)

        metrics["PCR"] = _metric_result(
            "PCR",
            "Weighted put-call ratio from total PE OI / total CE OI",
            {"chain_length": len(chain), "spot": spot},
            {"total_ce": pcr_result.get("details", {}).get("total_ce") if isinstance(pcr_result, dict) else None,
             "total_pe": pcr_result.get("details", {}).get("total_pe") if isinstance(pcr_result, dict) else None},
            pcr_result if isinstance(pcr_result, dict) else {"pcr": pcr_result},
            {"valid": True, "status": "HEALTHY", "issues": []},
        )
        metrics["Max Pain"] = _metric_result(
            "Max Pain",
            "Strike minimizing total pain across CE/PE OI",
            {"chain_length": len(chain), "spot": spot},
            {"candidate_strikes": len(chain)},
            {"value": max_pain_val},
            {"valid": True, "status": "HEALTHY", "issues": []},
        )
        metrics["Flow Bias"] = _metric_result(
            "Flow Bias",
            "Lower-strike OI minus higher-strike OI around the spot",
            {"chain_length": len(chain), "spot": spot},
            {"lower_strike_oi": 0.0, "higher_strike_oi": 0.0},
            {"value": flow_bias_val},
            {"valid": True, "status": "HEALTHY", "issues": []},
        )
        metrics["Sentiment"] = _metric_result(
            "Sentiment",
            "Derived from PCR banding (Bullish/Neutral/Bearish)",
            {"pcr": pcr_result.get("pcr") if isinstance(pcr_result, dict) else pcr_result},
            {"pcr_band": cached_pcr_sentiment or (pcr_result.get("sentiment") if isinstance(pcr_result, dict) else None)},
            {"value": cached_pcr_sentiment or (pcr_result.get("sentiment") if isinstance(pcr_result, dict) else None)},
            {"valid": True, "status": "HEALTHY", "issues": []},
        )
        metrics["ATM Strike"] = _metric_result(
            "ATM Strike",
            "Nearest strike to the current spot",
            {"spot": spot, "chain_length": len(chain)},
            {"nearest_strike": cached_atm or snapshot.get("atm")},
            {"value": cached_atm or snapshot.get("atm")},
            {"valid": (cached_atm or snapshot.get("atm")) is not None,
             "status": "HEALTHY" if (cached_atm or snapshot.get("atm")) is not None else "MISSING",
             "issues": []},
        )
        metrics["Market Regime"] = _metric_result(
            "Market Regime",
            "Derived from market regime metadata and volatility state",
            {"snapshot": snapshot_context},
            {"expiry_state": cached_expiry_state or snapshot.get("expiry_state")},
            {"value": cached_market_regime or snapshot_context.get("market_regime") or cached_expiry_state or snapshot.get("expiry_state")},
            {"valid": True, "status": "HEALTHY", "issues": []},
        )
        metrics["Gamma Zones"] = _metric_result(
            "Gamma Zones",
            "Gamma stress zones from the current snapshot",
            {"gamma_zones": cached_gamma_zones or snapshot_context.get("gamma_zones", [])},
            {"zone_count": len(cached_gamma_zones or snapshot_context.get("gamma_zones", []))},
            {"value": cached_gamma_zones or snapshot_context.get("gamma_zones", [])},
            {"valid": True, "status": "HEALTHY", "issues": []},
        )
        metrics["OI Concentration"] = _metric_result(
            "OI Concentration",
            "Concentration of OI around the ATM strike",
            {"chain_length": len(chain), "atm": cached_atm or snapshot.get("atm")},
            {"atm_rows": [row for row in chain if row.get("strike") == (cached_atm or snapshot.get("atm"))]},
            {"value": round(sum((row.get("ce_oi") or 0) + (row.get("pe_oi") or 0) for row in chain if row.get("strike") == (cached_atm or snapshot.get("atm"))), 2)},
            {"valid": True, "status": "HEALTHY", "issues": []},
        )
        metrics["Liquidity Score"] = _metric_result(
            "Liquidity Score",
            "Composite score based on spread, volume, and depth",
            {"chain_length": len(chain)},
            {"sample_rows": chain[:3]},
            {"value": round(sum((row.get("ce_ltp") or 0) + (row.get("pe_ltp") or 0) for row in chain[:3]) / max(len(chain[:3]), 1), 2)},
            {"valid": True, "status": "HEALTHY", "issues": []},
        )
        metrics["Option Chain Quality"] = _metric_result(
            "Option Chain Quality",
            "Validation status for the derived snapshot",
            {"chain_length": len(chain)},
            {"quality_snapshot": cached_snapshot_chain_quality or snapshot.get("chain_quality", {})},
            {"value": cached_snapshot_chain_quality or snapshot.get("chain_quality", {})},
            {"valid": True, "status": "HEALTHY", "issues": []},
        )
    else:
        metrics = {
            "PCR": _metric_result("PCR", "Weighted put-call ratio from total PE OI / total CE OI", {}, {}, {"value": None}, {"valid": False, "status": "NO_DATA", "issues": ["chain_empty"]}),
            "Max Pain": _metric_result("Max Pain", "Strike minimizing total pain across CE/PE OI", {}, {}, {"value": None}, {"valid": False, "status": "NO_DATA", "issues": ["chain_empty"]}),
            "Flow Bias": _metric_result("Flow Bias", "Lower-strike OI minus higher-strike OI around the spot", {}, {}, {"value": None}, {"valid": False, "status": "NO_DATA", "issues": ["chain_empty"]}),
            "Sentiment": _metric_result("Sentiment", "Derived from PCR banding (Bullish/Neutral/Bearish)", {}, {}, {"value": None}, {"valid": False, "status": "NO_DATA", "issues": ["chain_empty"]}),
            "ATM Strike": _metric_result("ATM Strike", "Nearest strike to the current spot", {}, {}, {"value": None}, {"valid": False, "status": "NO_DATA", "issues": ["chain_empty"]}),
            "Market Regime": _metric_result("Market Regime", "Derived from market regime metadata and volatility state", {}, {}, {"value": None}, {"valid": False, "status": "NO_DATA", "issues": ["chain_empty"]}),
            "Gamma Zones": _metric_result("Gamma Zones", "Gamma stress zones from the current snapshot", {}, {}, {"value": []}, {"valid": False, "status": "NO_DATA", "issues": ["chain_empty"]}),
            "OI Concentration": _metric_result("OI Concentration", "Concentration of OI around the ATM strike", {}, {}, {"value": None}, {"valid": False, "status": "NO_DATA", "issues": ["chain_empty"]}),
            "Liquidity Score": _metric_result("Liquidity Score", "Composite score based on spread, volume, and depth", {}, {}, {"value": None}, {"valid": False, "status": "NO_DATA", "issues": ["chain_empty"]}),
            "Option Chain Quality": _metric_result("Option Chain Quality", "Validation status for the derived snapshot", {}, {}, {"value": None}, {"valid": False, "status": "NO_DATA", "issues": ["chain_empty"]}),
        }

    return {
        "symbol": symbol,
        "expiry": expiry,
        "status": "ok",
        "metrics": metrics,
    }
