from __future__ import annotations

from typing import Any


class DecisionSummary:
    """Produce a human-readable summary of why a decision was generated."""

    def summarize(self, payload: dict[str, Any], confidence_explanation: dict[str, Any]) -> dict[str, Any]:
        symbol = payload.get("symbol", "UNKNOWN")
        action_value = payload.get("action")
        action = "HOLD"
        if isinstance(action_value, str) and action_value.strip():
            action = action_value.strip().upper()
        probability = payload.get("probability")
        risk = payload.get("risk", "unknown")
        features = self._extract_feature_labels(payload)
        confidence = confidence_explanation.get("confidence", 0.0)

        summary_parts = [f"{action} {symbol}"]
        if features:
            summary_parts.extend(features)
        if probability is not None:
            summary_parts.append(f"Probability {int(probability)}%")
        summary_parts.append(f"Risk {risk}")
        summary_parts.append(f"Confidence {int(confidence)}%")

        return {
            "summary": " ".join(summary_parts),
            "symbol": symbol,
            "action": action,
            "probability": probability,
            "risk": risk,
        }

    def _extract_feature_labels(self, payload: dict[str, Any]) -> list[str]:
        metadata = payload.get("metadata", {})
        labels: list[str] = []
        if metadata.get("reason"):
            labels.append(metadata["reason"])
        if metadata.get("scanner_name"):
            labels.append(metadata["scanner_name"])
        if metadata.get("regime"):
            labels.append(f"Regime {metadata['regime']}")
        if metadata.get("momentum") is not None:
            labels.append("Momentum breakout")
        if metadata.get("oi_change") is not None:
            labels.append("OI increase")
        return labels
