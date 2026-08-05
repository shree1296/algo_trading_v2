from __future__ import annotations

from threading import RLock
from typing import Any


class AnalyticsRepository:
    """Repository for analytics-layer persistence. No business logic."""

    # Phase-3 requires PERFORMANCE_METRICS persistence for the dashboard.
    PERFORMANCE_METRICS = "PERFORMANCE_METRICS"

    def __init__(self) -> None:
        self._lock = RLock()
        self._storage: dict[str, list[dict[str, Any]]] = {
            "AI_ANALYTICS": [],
            "SCANNER_ANALYTICS": [],
            "REGIME_ANALYTICS": [],
            "MODEL_ANALYTICS": [],
            "FEATURE_ANALYTICS": [],
            "CALIBRATION_HISTORY": [],
            self.PERFORMANCE_METRICS: [],
        }

    def save(self, namespace: str, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._storage.setdefault(namespace, []).append(payload)
            return payload

    def list(self, namespace: str) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._storage.get(namespace, []))

    def get_latest(self, namespace: str) -> dict[str, Any] | None:
        with self._lock:
            items = self._storage.get(namespace, [])
            return items[-1] if items else None

    def get_latest_dashboard(self) -> dict[str, Any]:
        """Return latest dashboard analytics payload.

        Contract: must always return the full analytics contract with
        numeric fields and equityCurve.
        """
        latest = self.get_latest(self.PERFORMANCE_METRICS)
        if latest is None:
            return {
                "netPnL": 0.0,
                "winRate": 0.0,
                "avgWin": 0.0,
                "avgLoss": 0.0,
                "sharpe": 0.0,
                "drawdown": 0.0,
                "equityCurve": [],
            }
        return latest

