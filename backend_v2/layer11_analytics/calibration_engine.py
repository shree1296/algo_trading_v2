from __future__ import annotations

from typing import Any


class CalibrationEngine:
    """Compute calibration metrics from predicted probability and realized outcomes."""

    def evaluate(self, outcomes: list[dict[str, Any]]) -> dict[str, Any]:
        if not outcomes:
            return {"bucket_count": 0, "ece": 0.0, "buckets": []}

        buckets: list[dict[str, Any]] = []
        for lower, upper in [(0.0, 0.1), (0.1, 0.2), (0.2, 0.3), (0.3, 0.4), (0.4, 0.5), (0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.0)]:
            members = [item for item in outcomes if lower <= float(item.get("predicted_probability", 0.0)) < upper]
            if members:
                accuracy = sum(1 for item in members if str(item.get("outcome") or "").upper() == "UP") / len(members)
                buckets.append({
                    "bucket": f"{lower:.0%}-{upper:.0%}",
                    "count": len(members),
                    "avg_probability": sum(float(item.get("predicted_probability", 0.0)) for item in members) / len(members),
                    "accuracy": accuracy,
                })

        ece = 0.0
        if outcomes:
            total = len(outcomes)
            for bucket in buckets:
                ece += abs(bucket["avg_probability"] - bucket["accuracy"]) * (bucket["count"] / total)

        return {"bucket_count": len(buckets), "ece": ece, "buckets": buckets}
