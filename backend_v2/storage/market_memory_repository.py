from __future__ import annotations

from threading import RLock
from typing import Any


class MarketMemoryRepository:
    """Repository for storing read-only market memory artifacts."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._storage: dict[str, list[dict[str, Any]]] = {
            "MARKET_REGIME_HISTORY": [],
            "PORTFOLIO_SUMMARY_HISTORY": [],
            "STRATEGY_HISTORY": [],
            "OPTION_CHAIN_HISTORY": [],
            "ANALYTICS_HISTORY": [],
            "PATTERN_HISTORY": [],
            "SIGNAL_HISTORY": [],
            "MARKET_MEMORY_SUMMARIES": [],
            "MARKET_MEMORY_EVENTS": [],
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
