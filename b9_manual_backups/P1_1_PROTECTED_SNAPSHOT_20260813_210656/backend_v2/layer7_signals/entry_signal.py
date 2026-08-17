"""Entry signal generation — probability >= 72%, confidence >= 75% thresholds with SIDEWAYS regime guard."""

from __future__ import annotations

from typing import Any

from backend_v2.core.contracts import Signal
from backend_v2.core.rejection_rules import SignalRule


class EntrySignal:
    """Generate entry-side signal actions from probability and context.

    Thresholds: probability >= 72%, confidence >= 75% for institutional-grade trade quality.
    Returns NEUTRAL during SIDEWAYS regime regardless of other factors.

    Successful signals (BUY / SELL) carry structured reason metadata
    so the dashboard can display *why* the trade was generated:
        ``probability_reason`` — probability vs threshold
        ``confidence_reason``  — confidence vs threshold
        ``brain_reason``      — brain score vs threshold
        ``directional_reason`` — regime / PCR / feature alignment
    """

    def __init__(self) -> None:
        self.entry_probability_threshold = 72.0
        self.entry_confidence_threshold = 75.0
        self.entry_brain_score_threshold = 45.0
        self.bull_threshold = 0.7
        self.bear_threshold = 0.3
        self.min_rr_threshold = 1.5
        self.min_rr_for_medium_probability = 2.0
        self.min_rr_for_low_probability = 2.5

    def _build_success_metadata(self, payload: dict[str, Any], action: str, reason: str) -> dict[str, Any]:
        """Build explanation-rich metadata for a successful signal."""
        metadata = payload.get("metadata") or {}
        probability = float(payload.get("win_probability") or payload.get("probability") or 0.0)
        confidence = float(payload.get("confidence") or 0.0)
        brain_score = float(payload.get("brain_score") or metadata.get("brain_score") or 0.0)
        regime = str(metadata.get("regime") or "NORMAL").upper()
        pcr = float(metadata.get("pcr") or 0.0)
        feature_strength = float(metadata.get("feature_strength") or 0.0)
        scanner_strength = float(metadata.get("scanner_strength") or 0.0)

        return {
            "probability_reason": (
                f"Probability {probability:.1f}% >= {self.entry_probability_threshold}% threshold"
            ),
            "confidence_reason": (
                f"Confidence {confidence:.1f}% >= {self.entry_confidence_threshold}% threshold"
            ),
            "brain_reason": (
                f"Brain score {brain_score:.1f} >= {self.entry_brain_score_threshold} minimum"
            ),
            "directional_reason": reason,
            "action": action,
            "regime": regime,
            "pcr": round(pcr, 2),
            "feature_strength": round(feature_strength, 2),
            "scanner_strength": round(scanner_strength, 2),
            "brain_score": round(brain_score, 1),
            "probability": round(probability, 1),
            "confidence": round(confidence, 1),
        }

    def _reject(self, symbol: str, rule: str, reason: str, strength: float = 0.0) -> Signal:
        """Build a NEUTRAL signal with structured rejection metadata."""
        return Signal(
            symbol=symbol,
            action="NEUTRAL",
            strength=strength,
            metadata={
                "rejection": {
                    "stage": "Probability Engine",
                    "rule": rule,
                    "reason": reason,
                }
            },
        )

    def evaluate(self, payload: dict[str, Any]) -> Signal:
        metadata = payload.get("metadata") or {}
        probability = float(payload.get("win_probability") or payload.get("probability") or 0.0)
        confidence = float(payload.get("confidence") or 0.0)
        brain_score = float(payload.get("brain_score") or metadata.get("brain_score") or 0.0)
        pcr = float(metadata.get("pcr") or 0.0)
        feature_strength = float(metadata.get("feature_strength") or 0.0)
        scanner_strength = float(metadata.get("scanner_strength") or 0.0)
        regime = str(metadata.get("regime") or "NORMAL").upper()
        expected_rr = float(metadata.get("expected_rr") or metadata.get("rr") or 0.0)
        symbol = payload.get("symbol") or "UNKNOWN"

        # --- SIDEWAYS regime: no trade ---
        if regime == "SIDEWAYS":
            return self._reject(
                symbol,
                SignalRule.SIDEWAYS_REGIME,
                "Market regime is SIDEWAYS — no directional bias",
            )

        # --- Probability >= 72%, confidence >= 75% gates ---
        if probability < self.entry_probability_threshold:
            return self._reject(
                symbol,
                SignalRule.PROBABILITY_THRESHOLD,
                f"Probability {probability:.1f}% below {self.entry_probability_threshold}% threshold",
            )

        if confidence < self.entry_confidence_threshold:
            return self._reject(
                symbol,
                SignalRule.CONFIDENCE_THRESHOLD,
                f"Confidence {confidence:.1f}% below {self.entry_confidence_threshold}% threshold",
            )

        # --- Brain Score gate (market intelligence check) ---
        if brain_score < self.entry_brain_score_threshold:
            return self._reject(
                symbol,
                SignalRule.BRAIN_SCORE_TOO_LOW,
                f"Brain score {brain_score:.1f} below {self.entry_brain_score_threshold} minimum — market intelligence insufficient",
            )

        # --- Risk-reward gate ---
        min_rr = self.min_rr_threshold
        if probability < 70.0:
            min_rr = self.min_rr_for_low_probability
        elif probability < 80.0:
            min_rr = self.min_rr_for_medium_probability

        if expected_rr > 0.0 and expected_rr < min_rr:
            return self._reject(
                symbol,
                SignalRule.RISK_REWARD_RATIO,
                f"Expected RR {expected_rr:.1f} below {min_rr:.1f} minimum for probability {probability:.1f}%",
                strength=max(0.0, min(1.0, (probability + confidence) / 200.0)),
            )

        # --- Directional decisions ---
        if regime.startswith("MOMENTUM_BEAR") or pcr < self.bear_threshold:
            return Signal(
                symbol=symbol,
                action="SELL",
                strength=max(0.0, min(1.0, ((confidence + scanner_strength * 100.0) / 200.0))),
                metadata=self._build_success_metadata(
                    payload,
                    "SELL",
                    f"Bearish alignment — regime={regime}, PCR={pcr:.2f} < {self.bear_threshold}",
                ),
            )

        if regime.startswith("MOMENTUM_BULL") or pcr >= self.bull_threshold or (
            feature_strength >= 0.75 and scanner_strength >= 0.75
        ):
            return Signal(
                symbol=symbol,
                action="BUY",
                strength=max(
                    0.0,
                    min(
                        1.0,
                        ((probability + confidence + feature_strength * 100.0 + scanner_strength * 100.0) / 400.0),
                    ),
                ),
                metadata=self._build_success_metadata(
                    payload,
                    "BUY",
                    f"Bullish alignment — regime={regime}, PCR={pcr:.2f} >= {self.bull_threshold}, "
                    f"features={feature_strength:.2f}, scanner={scanner_strength:.2f}",
                ),
            )

        return self._reject(
            symbol,
            SignalRule.SCANNER_SCORE,
            "No directional bias detected — insufficient bull/bear signals",
            strength=max(0.0, min(1.0, (probability + confidence) / 200.0)),
        )
