"""Auto-trading gate — final check before automatic order placement.

Only passes when ALL conditions are true:
  1. Probability >= 72%
  2. Confidence >= 75%
  3. Risk PASS (from risk evaluation metadata)
  4. Liquidity PASS (from risk evaluation metadata)
  5. Regime != SIDEWAYS
  6. No existing open position (PositionManager check)
"""

from __future__ import annotations

from typing import Any

from .position_manager import PositionManager, extract_instrument_from_payload


class AutoTradingGate:
    """Gate that guards automatic order placement.

    The gate evaluates a RISK_APPROVED payload against all 6 conditions.
    If any condition fails, the order is blocked with a specific reason.
    """

    def __init__(self, position_manager: PositionManager | None = None) -> None:
        self.position_manager = position_manager or PositionManager()
        self._blocked_count = 0
        self._approved_count = 0

    @property
    def blocked_count(self) -> int:
        return self._blocked_count

    @property
    def approved_count(self) -> int:
        return self._approved_count

    def evaluate(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Evaluate all 6 auto-trading conditions.

        Args:
            payload: The risk-approved signal payload containing symbol,
                     probability, confidence, metadata (regime, risk, liquidity).

        Returns:
            dict with:
              - approved: True if all 6 conditions pass
              - reasons: list of failed condition descriptions
        """
        reasons: list[str] = []

        # Extract fields
        symbol = payload.get("symbol", "UNKNOWN")
        probability = float(payload.get("probability") or payload.get("win_probability") or 0.0)
        confidence = float(payload.get("confidence") or 0.0)
        metadata = payload.get("metadata") or {}
        if not isinstance(metadata, dict):
            metadata = {}

        regime = str(metadata.get("regime") or "NORMAL").upper()
        risk_checks = payload.get("reasons") or metadata.get("risk_reasons") or []
        liquidity_checks = payload.get("liquidity_checks") or metadata.get("liquidity_checks") or {}

        # Condition 1: Probability >= 72%
        if probability < 72.0:
            reasons.append(f"probability {probability:.1f}% < 72%")

        # Condition 2: Confidence >= 75%
        if confidence < 75.0:
            reasons.append(f"confidence {confidence:.1f}% < 75%")

        # Condition 3: Risk PASS — no risk reasons blocking
        if isinstance(risk_checks, list) and len(risk_checks) > 0:
            # If there are any risk reasons, the trade was already blocked upstream.
            # But if risk approved with warnings, check if any are blocking.
            blocking_risk = [r for r in risk_checks if "fail" in str(r).lower() or "block" in str(r).lower()]
            if blocking_risk:
                reasons.append(f"risk issues: {', '.join(blocking_risk)}")

        # Condition 4: Liquidity PASS
        if isinstance(liquidity_checks, dict):
            spread = float(liquidity_checks.get("spread_pct", 0))
            volume = float(liquidity_checks.get("volume", 0))
            oi = float(liquidity_checks.get("oi", 0))
            slippage = float(liquidity_checks.get("slippage", 0))
            if spread > 2.0:
                reasons.append(f"spread {spread:.1f}% exceeds 2% max")
            if volume > 0 and volume < 1000:
                reasons.append(f"volume {volume:.0f} below 1000 min")
            if oi > 0 and oi < 500:
                reasons.append(f"OI {oi:.0f} below 500 min")
            if slippage > 0.5:
                reasons.append(f"slippage {slippage:.1f}% exceeds 0.5% max")

        # Condition 5: Regime != SIDEWAYS
        if regime == "SIDEWAYS":
            reasons.append("regime is SIDEWAYS")

        # Condition 6: No existing open position (composite instrument key)
        instrument_key = extract_instrument_from_payload(payload)
        if self.position_manager.has_open_position(instrument_key):
            reasons.append(f"position already open for {instrument_key}")

        approved = len(reasons) == 0

        if approved:
            self._approved_count += 1
        else:
            self._blocked_count += 1

        return {
            "approved": approved,
            "symbol": symbol,
            "action": payload.get("action", "NEUTRAL"),
            "reasons": reasons,
        }

