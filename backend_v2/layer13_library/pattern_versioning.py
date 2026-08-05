from __future__ import annotations

from datetime import datetime
from typing import Any


class PatternVersioning:
    """Maintain version metadata for promoted and retired patterns."""

    def __init__(self) -> None:
        self._versions: dict[str, dict[str, Any]] = {}
        self._history: list[dict[str, Any]] = []

    def create_version(self, pattern_id: str, reason: str, performance: dict[str, Any]) -> str:
        version = f"v{len(self._versions) + 1}"
        metadata = {
            "version": version,
            "pattern_id": pattern_id,
            "created_at": datetime.utcnow().isoformat(),
            "promoted_at": None,
            "retired_at": None,
            "reason": reason,
            "performance": performance,
            "origin_pattern_id": pattern_id,
        }
        self._versions[version] = metadata
        self._history.append({**metadata})
        return version

    def promote(self, version: str, reason: str, performance: dict[str, Any]) -> None:
        metadata = self._versions.get(version)
        if metadata is None:
            return
        metadata["promoted_at"] = datetime.utcnow().isoformat()
        metadata["reason"] = reason
        metadata["performance"] = performance
        self._history.append({**metadata})

    def retire(self, version: str, reason: str) -> None:
        metadata = self._versions.get(version)
        if metadata is None:
            return
        metadata["retired_at"] = datetime.utcnow().isoformat()
        metadata["reason"] = reason
        self._history.append({**metadata})

    def rollback(self, version: str) -> dict[str, Any] | None:
        return self._versions.get(version)

    def latest_version(self) -> str | None:
        if not self._versions:
            return None
        return sorted(self._versions.keys(), key=lambda v: int(v.lstrip("v")))[-1]

    def history(self) -> list[dict[str, Any]]:
        return list(self._history)
