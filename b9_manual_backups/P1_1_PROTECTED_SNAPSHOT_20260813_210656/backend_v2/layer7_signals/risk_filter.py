"""Risk filter — confidence gate set to 75% aligned with entry signal."""

from __future__ import annotations

from typing import Any


class RiskFilter:
    """Filter weak or unsafe candidates before signal generation.

    Confidence gate set to 75% to align with EntrySignal/ConfirmationEngine.
    """

    def __init__(self) -> None:
        self.max_spread_pct = 2.0
        self.min_volume_threshold = 1000.0
        self.min_oi_threshold = 500.0
        self.max_slippage = 0.5
        self.min_confidence = 75.0
        self.min_brain_score = 45.0

    def evaluate(self, payload: dict[str, Any]) -> dict[str, Any]:
        metadata = payload.get("metadata") or {}
        confidence = float(payload.get("confidence") or 0.0)
        spread_pct = float(metadata.get("spread_pct") or 0.0)
        volume = float(metadata.get("volume") or 0.0)
        oi = float(metadata.get("oi") or 0.0)
        slippage = float(metadata.get("slippage") or 0.0)
        option_chain_complete = bool(metadata.get("option_chain_complete", True))

        reasons = []
        if confidence < self.min_confidence:
            reasons.append("confidence too low")
        if spread_pct > self.max_spread_pct:
            reasons.append("spread too high")
        if volume > 0 and volume < self.min_volume_threshold:
            reasons.append("liquidity poor")
        if oi > 0 and oi < self.min_oi_threshold:
            reasons.append("option interest too low")
        if slippage > self.max_slippage:
            reasons.append("slippage too high")
        if not option_chain_complete:
            reasons.append("option chain incomplete")
        if probability := float(payload.get("win_probability") or payload.get("probability") or 0.0):
            if probability < 65.0:
                reasons.append("probability below gate")

        # Brain Score gate — very low brain score = reject regardless
        brain_score = float(payload.get("brain_score") or metadata.get("brain_score") or 0.0)
        if brain_score < self.min_brain_score:
            reasons.append(f"brain_score too low ({brain_score:.1f} < {self.min_brain_score})")

        return {"passed": not reasons, "reasons": reasons}

