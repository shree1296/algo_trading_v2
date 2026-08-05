from __future__ import annotations

from datetime import datetime
from typing import Any


class ModelRegistry:
    """Track model versions, approval state, and active model state."""

    def __init__(self) -> None:
        self._models: dict[str, dict[str, Any]] = {}
        self._active_version: str | None = None
        self._history: list[dict[str, Any]] = []

    def register_model(self, version: str, payload: dict[str, Any]) -> dict[str, Any]:
        model = {
            "version": version,
            "payload": payload,
            "state": "PENDING",
            "registered_at": datetime.utcnow().isoformat(),
        }
        self._models[version] = model
        self._history.append(model.copy())
        return model

    def approve_model(self, version: str) -> dict[str, Any] | None:
        model = self._models.get(version)
        if model is None:
            return None

        if self._active_version and self._active_version != version:
            current = self._models.get(self._active_version)
            if current is not None:
                current["state"] = "RETIRED"
                self._history.append(current.copy())

        model["state"] = "ACTIVE"
        self._active_version = version
        self._history.append(model.copy())
        return model

    def reject_model(self, version: str) -> dict[str, Any] | None:
        model = self._models.get(version)
        if model is None:
            return None
        model["state"] = "REJECTED"
        self._history.append(model.copy())
        return model

    def rollback_to_version(self, version: str) -> dict[str, Any] | None:
        if version not in self._models:
            return None

        current = self.get_active_model()
        if current is not None and current["version"] != version:
            current["state"] = "RETIRED"
            self._history.append(current.copy())

        target = self._models[version]
        target["state"] = "ACTIVE"
        self._active_version = version
        self._history.append(target.copy())
        return target

    def get_active_model(self) -> dict[str, Any] | None:
        if self._active_version is None:
            return None
        return self._models.get(self._active_version)

    def get_previous_approved_version(self) -> dict[str, Any] | None:
        if self._active_version is None:
            return None

        approved_versions = [
            model
            for model in self._models.values()
            if model["state"] in {"ACTIVE", "RETIRED"}
        ]
        approved_versions.sort(key=lambda item: item["registered_at"])

        current_index = next(
            (index for index, item in enumerate(approved_versions) if item["version"] == self._active_version),
            None,
        )
        if current_index is None or current_index == 0:
            return None
        return approved_versions[current_index - 1]

    def history(self) -> list[dict[str, Any]]:
        return [entry.copy() for entry in self._history]
