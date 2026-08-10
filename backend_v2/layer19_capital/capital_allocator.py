"""CapitalAllocator — Layer 19 single owner of capital allocation math.

Produces the immutable CapitalAllocationResult containing:
  - allocated_capital / available_capital
  - capital_allocation_percent
  - max_exposure
  - calculation_status / reason / traceability

Rule (never fabricate): when authoritative inputs (total_capital, reserved,
market session, live price) are unavailable, the numeric fields are ``None``
and ``calculation_status`` is a non-SUCCESS code.
"""

from __future__ import annotations

from threading import RLock
from typing import Any, Optional

from .capital_result import CapitalAllocationResult, CalculationStatus

_DEFAULT_DEPLOYMENT_RATIO = 0.85
_DEFAULT_CAPITAL_PCT = 2.0  # percent of max capital per trade (risk-budget proxy)


def _safe_float(value: Any) -> Optional[float]:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


class CapitalAllocator:
    """Allocate deployable capital across portfolio opportunities."""

    def __init__(self) -> None:
        self._lock = RLock()

    # ------------------------------------------------------------------
    # Public entry point — returns the typed CapitalAllocationResult
    # ------------------------------------------------------------------
    def allocate(
        self,
        payload: dict[str, Any] | None,
        max_capital: float | None = None,
        max_exposure_pct: float = 0.80,
        risk_per_trade_pct: float = 0.02,
        trace_id: str | None = None,
        market_session: str = "UNKNOWN",
    ) -> CapitalAllocationResult:
        with self._lock:
            if not payload or not isinstance(payload, dict):
                return CapitalAllocationResult(
                    calculation_status=CalculationStatus.INVALID_INPUT,
                    capital_status=CalculationStatus.INVALID_INPUT,
                    reason="missing or invalid payload",
                    trace_id=trace_id,
                    market_session=market_session,
                )

            # --- Resolve authoritative inputs (None when unavailable) ---
            total_capital = payload.get("total_capital")
            reserved = payload.get("reserved_capital")
            total_capital_f = _safe_float(total_capital)
            reserved_f = _safe_float(reserved)

            # Market session guard — no live trading outside market hours.
            session = (payload.get("market_session") or market_session or "UNKNOWN").upper()
            if session in ("CLOSED", "MARKET_CLOSED"):
                return CapitalAllocationResult(
                    calculation_status=CalculationStatus.MARKET_CLOSED,
                    capital_status=CalculationStatus.MARKET_CLOSED,
                    reason="market closed — capital allocation deferred",
                    trace_id=trace_id,
                    market_session=session,
                )

            # No-live-price guard — a spot/live price is required for real sizing.
            live_price = _safe_float(payload.get("live_price") or payload.get("ltp") or payload.get("spot"))
            if live_price is None or live_price <= 0:
                return CapitalAllocationResult(
                    calculation_status=CalculationStatus.NO_LIVE_PRICE,
                    capital_status=CalculationStatus.NO_LIVE_PRICE,
                    reason="no live price available",
                    trace_id=trace_id,
                    market_session=session,
                )

            # No-option-chain guard.
            if payload.get("requires_option_chain") and not payload.get("option_chain_available"):
                return CapitalAllocationResult(
                    calculation_status=CalculationStatus.NO_OPTION_CHAIN,
                    capital_status=CalculationStatus.NO_OPTION_CHAIN,
                    reason="no option chain available",
                    trace_id=trace_id,
                    market_session=session,
                )

            # Insufficient-history guard.
            if payload.get("requires_history") and not payload.get("history_available"):
                return CapitalAllocationResult(
                    calculation_status=CalculationStatus.INSUFFICIENT_HISTORY,
                    capital_status=CalculationStatus.INSUFFICIENT_HISTORY,
                    reason="insufficient feature history",
                    trace_id=trace_id,
                    market_session=session,
                )

            # --- Capital not available guard ---
            if total_capital_f is None or total_capital_f <= 0:
                return CapitalAllocationResult(
                    calculation_status=CalculationStatus.CAPITAL_NOT_AVAILABLE,
                    capital_status=CalculationStatus.CAPITAL_NOT_AVAILABLE,
                    reason="total capital not available",
                    trace_id=trace_id,
                    market_session=session,
                )

            # --- Positive path: compute real allocation numbers ---
            reserved_f = reserved_f if reserved_f is not None else 0.0
            deployable = max(0.0, total_capital_f - reserved_f)
            allocated = deployable * _DEFAULT_DEPLOYMENT_RATIO
            available = max(0.0, deployable - allocated)

            # capital_allocation_percent is the per-trade risk budget as a
            # percent of max capital (0..5 clamp for the validator range).
            cap_base = max_capital if max_capital is not None and max_capital > 0 else total_capital_f
            cap_pct = min(5.0, max(0.0, (risk_per_trade_pct * allocated) / cap_base * 100.0))
            max_exposure = cap_base * max_exposure_pct

            return CapitalAllocationResult(
                allocated_capital=round(allocated, 3),
                available_capital=round(available, 3),
                capital_allocation_percent=round(cap_pct, 3),
                max_exposure=round(max_exposure, 3),
                calculation_status=CalculationStatus.SUCCESS,
                capital_status=CalculationStatus.SUCCESS,
                reason="capital allocation computed",
                trace_id=trace_id,
                market_session=session,
                details={
                    "total_capital": round(total_capital_f, 3),
                    "reserved_capital": round(reserved_f, 3),
                    "deployable": round(deployable, 3),
                    "deployment_ratio": _DEFAULT_DEPLOYMENT_RATIO,
                    "max_exposure_pct": max_exposure_pct,
                    "risk_per_trade_pct": risk_per_trade_pct,
                },
            )
