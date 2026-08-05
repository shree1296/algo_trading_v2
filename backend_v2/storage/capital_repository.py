from __future__ import annotations

from threading import RLock
from typing import Any


class CapitalRepository:
    """Repository for saving capital optimization and scanner budget plans."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._storage: dict[str, list[dict[str, Any]]] = {
            "CAPITAL_PLANS": [],
            "SCANNER_BUDGETS": [],
        }

    def save(self, namespace: str, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._storage.setdefault(namespace, []).append(payload)
            return payload

    def save_capital_plan(self, plan: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._storage.setdefault("CAPITAL_PLANS", []).append(plan)
            return plan

    def list(self, namespace: str) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._storage.get(namespace, []))

    def get_latest(self, namespace: str) -> dict[str, Any] | None:
        with self._lock:
            items = self._storage.get(namespace, [])
            return items[-1] if items else None
