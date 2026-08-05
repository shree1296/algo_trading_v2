from __future__ import annotations

from threading import RLock
from typing import Any, Dict, List


class MonitoringEngine:
    """Collects, aggregates and detects drift on incoming monitoring payloads.

    Methods are thread-safe and return dict summaries suitable for persistence.
    """

    def __init__(self) -> None:
        self._lock = RLock()
        self._history: List[Dict[str, Any]] = []

    def collect(self, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Collect a single event and return an aggregated summary.

        Args:
            event_type: The incoming event identifier.
            payload: The event payload (read-only).

        Returns:
            A summary dict containing namespace, aggregated metrics and a timestamp placeholder.
        """
        with self._lock:
            summary = self._aggregate(event_type, payload)
            self._history.append(summary)
            return summary

    def _aggregate(self, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        numeric_vals = [v for v in payload.values() if isinstance(v, (int, float))]
        count = len(numeric_vals)
        mean = sum(numeric_vals) / count if count else 0.0
        max_val = max(numeric_vals) if numeric_vals else 0.0
        min_val = min(numeric_vals) if numeric_vals else 0.0
        variance = sum((value - mean) ** 2 for value in numeric_vals) / count if count else 0.0
        agg = {
            "event_type": event_type,
            "count": count,
            "mean": mean,
            "max": max_val,
            "min": min_val,
            "variance": variance,
            "raw": payload,
        }
        return agg

    def detect_drift(self, window: int = 2, threshold: float = 0.25) -> dict[str, Any]:
        with self._lock:
            if len(self._history) < 2:
                return {"drift": False, "delta": 0.0}
            window_history = self._history[-window:]
            if len(window_history) < 2:
                return {"drift": False, "delta": 0.0}
            means = [item.get("mean", 0.0) for item in window_history]
            delta = abs(means[-1] - means[0])
            return {"drift": delta > threshold, "delta": delta}

    def summarize(self) -> dict[str, Any]:
        with self._lock:
            total = len(self._history)
            avg_mean = sum(s.get("mean", 0.0) for s in self._history) / total if total else 0.0
            variance = sum(s.get("variance", 0.0) for s in self._history) / total if total else 0.0
            return {"total_samples": total, "avg_mean": avg_mean, "avg_variance": variance}
