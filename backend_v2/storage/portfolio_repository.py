from __future__ import annotations

from threading import RLock
from typing import Any


class PortfolioRepository:
    """Repository for storing portfolio analysis snapshots and risk artifacts."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._storage: dict[str, list[dict[str, Any]]] = {
            "PORTFOLIO_SNAPSHOTS": [],
            "PORTFOLIO_SUMMARY": [],
            "PORTFOLIO_PROBABILITIES": [],
            "CORRELATION_MATRICES": [],
            "SECTOR_EXPOSURE": [],
            "INDEX_EXPOSURE": [],
            "HEDGE_HISTORY": [],
            "RISK_HISTORY": [],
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
