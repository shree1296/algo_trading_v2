from __future__ import annotations

from typing import Any


class ConfidenceExplainer:
    """Explain the confidence associated with a prediction."""

    def explain(self, payload: dict[str, Any]) -> dict[str, Any]:
        confidence = self._extract_confidence(payload)
        reasons = self._build_reason_list(payload, confidence)
        explanation = "Confidence = {score}%".format(score=int(confidence))
        if reasons:
            explanation = f"{explanation} Reason:{' '.join(reasons)}"
        return {
            "confidence": confidence,
            "explanation": explanation,
            "reasons": reasons,
        }

    def _extract_confidence(self, payload: dict[str, Any]) -> float:
        metadata = payload.get("metadata", {})
        raw_confidence = payload.get("confidence") or metadata.get("confidence") or 0.0
        try:
            return round(float(raw_confidence), 2)
        except (TypeError, ValueError):
            return 0.0

    def _build_reason_list(self, payload: dict[str, Any], confidence: float) -> list[str]:
        reasons: list[str] = []
        if confidence >= 80:
            reasons.append("Strong momentum")
        elif confidence >= 60:
            reasons.append("Moderate momentum")
        else:
            reasons.append("Low momentum")

        metadata = payload.get("metadata", {})
        if metadata.get("scanner_name"):
            reasons.append(metadata["scanner_name"])
        if metadata.get("volatility"):
            reasons.append(f"{metadata['volatility'].title()} volatility")
        if metadata.get("historical_win_rate"):
            reasons.append("Historical win rate")
        if payload.get("risk"):
            reasons.append(f"Risk {payload['risk']}")
        return reasons
