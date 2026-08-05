from __future__ import annotations

from datetime import datetime
from typing import Any


class ModelVersionManager:
    """Track model versions, promotions, rollbacks, and active model state."""

    def __init__(self) -> None:
        self._versions: dict[str, dict[str, Any]] = {}
        self._active_version: str | None = None
        self._history: list[dict[str, Any]] = []

    def create_version(self, metadata: dict[str, Any]) -> str:
        version = f"v{len(self._versions) + 1}"
        payload = {
            "version": version,
            "created_at": datetime.utcnow().isoformat(),
            "metadata": metadata,
            "status": "CREATED",
        }
        self._versions[version] = payload
        self._history.append(payload.copy())
        # Creation does NOT auto-promote to ACTIVE.
        # Active version should only change via promote()/rollback().
        if self._active_version is None:
            self._active_version = version
        return version


    def promote(self, version: str) -> None:
        if version not in self._versions:
            return
        self._versions[version]["status"] = "PROMOTED"
        self._versions[version]["promoted_at"] = datetime.utcnow().isoformat()
        self._active_version = version
        self._history.append(self._versions[version].copy())

    def rollback(self, version: str) -> dict[str, Any] | None:
        if version not in self._versions:
            return None
        self._versions[version]["status"] = "ROLLED_BACK"
        self._versions[version]["rolled_back_at"] = datetime.utcnow().isoformat()
        self._history.append(self._versions[version].copy())

        # Restore the previously promoted active model (do not clear ACTIVE to None).
        previous: str | None = None
        for entry in reversed(self._history):
            if entry.get("version") == version:
                continue
            if entry.get("status") == "PROMOTED":
                previous = entry.get("version")
                break

        self._active_version = previous
        return self._versions[version]


    def get_active_version(self) -> dict[str, Any] | None:
        if self._active_version is None:
            return None
        return self._versions.get(self._active_version)

    def history(self) -> list[dict[str, Any]]:
        return [entry.copy() for entry in self._history]
