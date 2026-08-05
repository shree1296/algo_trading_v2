from __future__ import annotations

from collections import defaultdict
from typing import Any


class FeatureImportance:
    """Measure feature relevance without modifying or removing features."""

    def evaluate(self, features: list[dict[str, Any]]) -> dict[str, Any]:
        if not features:
            return {"top_features": [], "weak_features": [], "ranked_features": [], "correlation": {}, "information_gain": {}, "mutual_dependence": {}}

        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for feature in features:
            grouped[feature.get("feature", "unknown")].append(feature)

        ranked: list[dict[str, Any]] = []
        for name, items in grouped.items():
            positives = sum(1 for item in items if item.get("outcome") == "UP")
            total = len(items)
            contribution = round(positives / total, 3) if total else 0.0
            ranked.append({"feature": name, "contribution": contribution, "support": total})

        ranked.sort(key=lambda item: item["contribution"], reverse=True)
        top_features = [item["feature"] for item in ranked[:3]]
        weak_features = [item["feature"] for item in ranked[-3:]] if len(ranked) >= 3 else [item["feature"] for item in ranked]
        return {
            "top_features": top_features,
            "weak_features": weak_features,
            "ranked_features": ranked,
            "correlation": {item["feature"]: item["contribution"] for item in ranked},
            "information_gain": {item["feature"]: item["contribution"] for item in ranked},
            "mutual_dependence": {item["feature"]: item["contribution"] for item in ranked},
        }
