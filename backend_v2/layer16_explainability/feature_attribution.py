from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class FeatureAttribution:
    """Generate feature importance explanations for Layer 16 reports."""

    DEFAULT_WEIGHTS = {
        "Momentum Score": 34,
        "OI Change": 22,
        "IV Expansion": 17,
        "PCR": 12,
        "Regime": 9,
        "Other": 6,
    }

    def evaluate(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        features = self._extract_features(payload)
        if not features:
            return [
                {"feature": name, "weight": weight, "reason": "estimated"}
                for name, weight in self.DEFAULT_WEIGHTS.items()
            ]

        contributions = self._normalize_feature_weights(features)
        output = [
            {"feature": self._format_feature(name), "weight": weight, "value": value}
            for name, weight, value in contributions
        ]
        if sum(item["weight"] for item in output) < 100:
            output.append({"feature": "Other", "weight": 100 - sum(item["weight"] for item in output), "value": None})
        return output

    def _extract_features(self, payload: dict[str, Any]) -> dict[str, float]:
        metadata = payload.get("metadata", {})
        raw_features = metadata.get("features") or payload.get("features") or {}
        if isinstance(raw_features, Mapping):
            return {str(key): float(value) for key, value in raw_features.items() if value is not None}
        return {}

    def _normalize_feature_weights(self, features: dict[str, float]) -> list[tuple[str, int, float]]:
        total = sum(abs(value) for value in features.values())
        if total <= 0:
            return [(key, int(weight), value) for key, value, weight in zip(features.keys(), features.values(), [20] * len(features))]
        return [
            (name, int(round(abs(value) / total * 100)), value)
            for name, value in features.items()
        ]

    def _format_feature(self, feature_name: str) -> str:
        if feature_name.lower() == "momentum":
            return "Momentum Score"
        if feature_name.lower() in {"oi_change", "oi"}:
            return "OI Change"
        if feature_name.lower() in {"iv_expansion", "iv"}:
            return "IV Expansion"
        if feature_name.lower() == "pcr":
            return "PCR"
        if feature_name.lower() == "regime":
            return "Regime"
        return feature_name.replace("_", " ").title()
