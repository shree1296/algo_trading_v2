from __future__ import annotations

from datetime import datetime
from typing import Any


class PatternLibrary:
    """Maintain active, promoted, retired, and archived patterns."""

    def __init__(self) -> None:
        self.active_patterns: dict[str, dict[str, Any]] = {}
        self.promoted_patterns: dict[str, dict[str, Any]] = {}
        self.retired_patterns: dict[str, dict[str, Any]] = {}
        self.archived_patterns: dict[str, dict[str, Any]] = {}
        self.version_metadata: dict[str, dict[str, Any]] = {}

    def add_candidate(self, pattern_id: str, pattern_data: dict[str, Any]) -> None:
        self.active_patterns[pattern_id] = {
            **pattern_data,
            "status": "CANDIDATE",
            "created_at": datetime.utcnow().isoformat(),
        }

    def promote(self, pattern_id: str, version: str, reason: str, performance: dict[str, Any]) -> None:
        pattern = self.active_patterns.pop(pattern_id, None)
        if pattern is None:
            return
        pattern["status"] = "PROMOTED"
        pattern["promoted_at"] = datetime.utcnow().isoformat()
        pattern["reason"] = reason
        pattern["performance"] = performance
        self.promoted_patterns[pattern_id] = pattern
        self.version_metadata[version] = {
            "pattern_id": pattern_id,
            "created_at": pattern.get("created_at"),
            "promoted_at": pattern["promoted_at"],
            "reason": reason,
            "performance": performance,
            "version": version,
        }

    def retire(self, pattern_id: str, version: str, reason: str) -> None:
        pattern = self.promoted_patterns.pop(pattern_id, None)
        if pattern is None:
            return
        pattern["status"] = "RETIRED"
        pattern["retired_at"] = datetime.utcnow().isoformat()
        pattern["reason"] = reason
        self.retired_patterns[pattern_id] = pattern
        self.version_metadata[version] = {
            "pattern_id": pattern_id,
            "created_at": pattern.get("created_at"),
            "promoted_at": pattern.get("promoted_at"),
            "retired_at": pattern["retired_at"],
            "reason": reason,
            "performance": pattern.get("performance", {}),
            "version": version,
        }

    def archive(self, pattern_id: str, version: str, reason: str) -> None:
        pattern = self.retired_patterns.pop(pattern_id, None)
        if pattern is None:
            return
        pattern["status"] = "ARCHIVED"
        pattern["archived_at"] = datetime.utcnow().isoformat()
        pattern["reason"] = reason
        self.archived_patterns[pattern_id] = pattern
        self.version_metadata[version] = {
            "pattern_id": pattern_id,
            "created_at": pattern.get("created_at"),
            "promoted_at": pattern.get("promoted_at"),
            "retired_at": pattern.get("retired_at"),
            "archived_at": pattern["archived_at"],
            "reason": reason,
            "performance": pattern.get("performance", {}),
            "version": version,
        }

    def get(self, pattern_id: str) -> dict[str, Any] | None:
        return self.active_patterns.get(pattern_id) or self.promoted_patterns.get(pattern_id) or self.retired_patterns.get(pattern_id) or self.archived_patterns.get(pattern_id)

    def list_active(self) -> list[dict[str, Any]]:
        return list(self.active_patterns.values())

    def list_promoted(self) -> list[dict[str, Any]]:
        return list(self.promoted_patterns.values())

    def list_retired(self) -> list[dict[str, Any]]:
        return list(self.retired_patterns.values())

    def list_archived(self) -> list[dict[str, Any]]:
        return list(self.archived_patterns.values())

    def list_versions(self) -> dict[str, dict[str, Any]]:
        return dict(self.version_metadata)
