from __future__ import annotations

from threading import RLock
from typing import Any


class ProductionRepository:
    """Repository to store production promotion artifacts and history."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._storage: dict[str, list[dict[str, Any]]] = {
            "PRODUCTION_MODELS": [],
            "ACTIVE_MODEL": [],
            "MODEL_HISTORY": [],
            "PROMOTION_HISTORY": [],
            "ROLLBACK_HISTORY": [],
            "CANARY_RESULTS": [],
            "VALIDATION_RESULTS": [],
            "PRODUCTION_EVENTS": [],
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

    def activate_model(self, model_id: str) -> dict[str, Any] | None:
        with self._lock:
            latest = self.get_latest("PRODUCTION_MODELS")
            if not latest or latest.get("model_id") != model_id:
                # find model in stored models
                for m in reversed(self._storage.get("PRODUCTION_MODELS", [])):
                    if m.get("model_id") == model_id:
                        self._storage.setdefault("ACTIVE_MODEL", []).append(m)
                        self._storage.setdefault("MODEL_HISTORY", []).append({"action": "activate", "model": m})
                        return m
            else:
                self._storage.setdefault("ACTIVE_MODEL", []).append(latest)
                self._storage.setdefault("MODEL_HISTORY", []).append({"action": "activate", "model": latest})
                return latest
            return None

    def rollback(self, version_id: str) -> dict[str, Any] | None:
        with self._lock:
            history = self._storage.get("MODEL_HISTORY", [])
            for entry in reversed(history):
                m = entry.get("model")
                if m and m.get("version_id") == version_id:
                    self._storage.setdefault("ACTIVE_MODEL", []).append(m)
                    self._storage.setdefault("ROLLBACK_HISTORY", []).append({"action": "rollback", "version": version_id})
                    return m
            return None
