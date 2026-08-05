from __future__ import annotations

from typing import Any


def _chain_has_data(chain: list[dict[str, Any]]) -> bool:
    """Check if the option chain has any non-zero LTP data (meaning live data exists)."""
    for row in chain:
        if isinstance(row, dict):
            ce_ltp = row.get("ce_ltp", 0) or 0
            pe_ltp = row.get("pe_ltp", 0) or 0
            try:
                if float(ce_ltp) > 0 or float(pe_ltp) > 0:
                    return True
            except (TypeError, ValueError):
                pass
    return False


def map_snapshot_to_current_response(snapshot: dict[str, Any] | None, symbol: str, expiry: str | None = None) -> dict[str, Any]:
    """Map Layer 3 snapshot payloads into the legacy-compatible current-option-chain shape.

    The snapshot_source field is passed through if present, allowing the frontend
    to distinguish between LIVE, CACHE, or DISK sources.
    """
    if snapshot is None:
        return {
            "symbol": symbol,
            "expiry": expiry,
            "spot": 0,
            "atm": 0,
            "chain": [],
            "pcr": None,
            "pcr_sentiment": None,
            "max_pain": None,
            "flow_bias": None,
            "gamma_zones": [],
            "strike_interval": None,
            "n_strikes": 0,
            "chain_quality": {},
            "_has_data": False,
            "snapshot_source": None,
        }

    chain = snapshot.get("chain", [])
    has_data = _chain_has_data(chain)

    return {
        "symbol": snapshot.get("symbol") or symbol,
        "expiry": snapshot.get("expiry") or expiry,
        "spot": snapshot.get("spot", 0),
        "atm": snapshot.get("atm", 0),
        "chain": chain,
        "pcr": snapshot.get("pcr"),
        "pcr_sentiment": snapshot.get("pcr_sentiment"),
        "max_pain": snapshot.get("max_pain"),
        "flow_bias": snapshot.get("flow_bias"),
        "gamma_zones": snapshot.get("gamma_zones", []),
        "strike_interval": snapshot.get("strike_interval"),
        "n_strikes": snapshot.get("n_strikes", len(chain)),
        "chain_quality": snapshot.get("chain_quality", {}),
        "_has_data": has_data,
        # ── Optional source indicator ──────────────────────────────
        "snapshot_source": snapshot.get("snapshot_source"),
    }


def map_snapshot_to_analytics_response(snapshot: dict[str, Any] | None, symbol: str, expiry: str | None = None) -> dict[str, Any]:
    """Map Layer 3 snapshot payloads into the legacy-compatible analytics response."""
    current = map_snapshot_to_current_response(snapshot, symbol=symbol, expiry=expiry)
    return {
        "symbol": current["symbol"],
        "expiry": current["expiry"],
        "analytics": {
            "pcr": current["pcr"],
            "pcr_sentiment": current["pcr_sentiment"],
            "max_pain": current["max_pain"],
            "flow_bias": current["flow_bias"],
            "gamma_zones": current["gamma_zones"],
            "chain_quality": current["chain_quality"],
            "n_strikes": current["n_strikes"],
        },
        "_has_data": current["_has_data"],
        "snapshot_source": current["snapshot_source"],
    }


def map_snapshot_to_summary_response(snapshot: dict[str, Any] | None, symbol: str, expiry: str | None = None) -> dict[str, Any]:
    """Map Layer 3 snapshot payloads into the legacy-compatible summary response."""
    current = map_snapshot_to_current_response(snapshot, symbol=symbol, expiry=expiry)
    return {
        "symbol": current["symbol"],
        "expiry": current["expiry"],
        "spot": current["spot"],
        "atm": current["atm"],
        "pcr": current["pcr"],
        "pcr_sentiment": current["pcr_sentiment"],
        "max_pain": current["max_pain"],
        "flow_bias": current["flow_bias"],
        "n_strikes": current["n_strikes"],
        "chain_quality": current["chain_quality"],
        "_has_data": current["_has_data"],
        "snapshot_source": current["snapshot_source"],
    }


def map_snapshot_to_oi_response(snapshot: dict[str, Any] | None, symbol: str, expiry: str | None = None) -> dict[str, Any]:
    """Expose OI-related fields from the existing Layer 3 snapshot without recomputing analytics."""
    current = map_snapshot_to_current_response(snapshot, symbol=symbol, expiry=expiry)
    return {
        "symbol": current["symbol"],
        "expiry": current["expiry"],
        "chain": current["chain"],
        "_has_data": current["_has_data"],
        "snapshot_source": current["snapshot_source"],
    }


def map_snapshot_to_greeks_response(snapshot: dict[str, Any] | None, symbol: str, expiry: str | None = None) -> dict[str, Any]:
    """Expose Greeks from the existing Layer 3 snapshot payload."""
    current = map_snapshot_to_current_response(snapshot, symbol=symbol, expiry=expiry)
    rows = current["chain"]
    greeks = []
    for row in rows:
        if isinstance(row, dict):
            greeks.append({
                "strike": row.get("strike"),
                "ce_greeks": row.get("ce_greeks"),
                "pe_greeks": row.get("pe_greeks"),
            })
    return {
        "symbol": current["symbol"],
        "expiry": current["expiry"],
        "greeks": greeks,
        "_has_data": current["_has_data"],
        "snapshot_source": current["snapshot_source"],
    }


def map_snapshot_to_iv_response(snapshot: dict[str, Any] | None, symbol: str, expiry: str | None = None) -> dict[str, Any]:
    """Expose IV from the existing Layer 3 snapshot payload."""
    current = map_snapshot_to_current_response(snapshot, symbol=symbol, expiry=expiry)
    rows = current["chain"]
    iv = []
    for row in rows:
        if isinstance(row, dict):
            iv.append({
                "strike": row.get("strike"),
                "ce_iv": row.get("ce_iv"),
                "pe_iv": row.get("pe_iv"),
            })
    return {
        "symbol": current["symbol"],
        "expiry": current["expiry"],
        "iv": iv,
        "_has_data": current["_has_data"],
        "snapshot_source": current["snapshot_source"],
    }


def map_snapshot_to_support_resistance_response(snapshot: dict[str, Any] | None, symbol: str, expiry: str | None = None) -> dict[str, Any]:
    """Provide a legacy-compatible empty support/resistance response when Layer 3 has no explicit support/resistance data."""
    current = map_snapshot_to_current_response(snapshot, symbol=symbol, expiry=expiry)
    return {
        "symbol": current["symbol"],
        "expiry": current["expiry"],
        "support": None,
        "resistance": None,
        "atm": current["atm"],
        "_has_data": current["_has_data"],
        "snapshot_source": current["snapshot_source"],
    }


def map_snapshot_to_gamma_response(snapshot: dict[str, Any] | None, symbol: str, expiry: str | None = None) -> dict[str, Any]:
    """Expose gamma zones from the existing Layer 3 snapshot payload."""
    current = map_snapshot_to_current_response(snapshot, symbol=symbol, expiry=expiry)
    return {
        "symbol": current["symbol"],
        "expiry": current["expiry"],
        "gamma": current["gamma_zones"],
        "_has_data": current["_has_data"],
        "snapshot_source": current["snapshot_source"],
    }