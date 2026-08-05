from __future__ import annotations

from statistics import mean, median
from typing import Any


class StatisticsEngine:
    """Compute descriptive statistics for analytics outputs."""

    def evaluate(self, values: list[float]) -> dict[str, Any]:
        if not values:
            return {"mean": 0.0, "median": 0.0, "variance": 0.0, "std_dev": 0.0, "percentiles": []}

        values = [float(v) for v in values]
        avg = mean(values)
        variance = sum((value - avg) ** 2 for value in values) / len(values)
        std_dev = variance ** 0.5
        if len(values) < 2:
            std_dev = 0.0
        percentiles = []
        if len(values) >= 2:
            percentiles = [sorted(values)[int((len(values) - 1) * ratio)] for ratio in [0.25, 0.5, 0.75]]
        return {
            "mean": avg,
            "median": median(values),
            "variance": variance,
            "std_dev": std_dev,
            "percentiles": percentiles,
        }
