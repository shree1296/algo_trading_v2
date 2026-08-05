from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.layer12_patterns.pattern_discovery import PatternDiscovery


class LibraryManager:
    """Coordinate pattern library state, versioning, and persistence."""

    def __init__(self, library: Any = None, repository: Any = None, versioning: Any = None) -> None:
        self.library = library
        self.repository = repository
        self.versioning = versioning
        self._lock = RLock()

    def add_candidate(self, pattern_id: str, pattern_data: dict[str, Any]) -> None:
        with self._lock:
            self.library.add_candidate(pattern_id, pattern_data)
            self.repository.save("PATTERN_LIBRARY", {"action": "candidate", "pattern_id": pattern_id, "data": pattern_data})

    def promote(self, pattern_id: str, reason: str, performance: dict[str, Any]) -> None:
        with self._lock:
            version = self.versioning.create_version(pattern_id, reason, performance)
            self.library.promote(pattern_id, version, reason, performance)
            self.repository.save("PATTERN_VERSIONS", {"version": version, "pattern_id": pattern_id, "reason": reason, "performance": performance})
            self.repository.save("PATTERN_HISTORY", {"action": "promote", "version": version, "pattern_id": pattern_id, "reason": reason, "performance": performance})
            self.repository.save("PATTERN_LIBRARY", {"action": "promote", "pattern_id": pattern_id, "version": version})
            return version

    def retire(self, pattern_id: str, version: str, reason: str) -> None:
        with self._lock:
            self.library.retire(pattern_id, version, reason)
            self.versioning.retire(version, reason)
            self.repository.save("PATTERN_HISTORY", {"action": "retire", "version": version, "pattern_id": pattern_id, "reason": reason})
            self.repository.save("ARCHIVED_PATTERNS", {"version": version, "pattern_id": pattern_id, "reason": reason})

    def rollback(self, version: str) -> dict[str, Any] | None:
        with self._lock:
            result = self.versioning.rollback(version)
            if result is not None:
                self.repository.save("PATTERN_HISTORY", {"action": "rollback", "version": version, "pattern_id": result.get("pattern_id"), "reason": result.get("reason")})
            return result

    def list_active(self) -> list[dict[str, Any]]:
        with self._lock:
            return self.library.list_active()

    def list_promoted(self) -> list[dict[str, Any]]:
        with self._lock:
            return self.library.list_promoted()

    def list_retired(self) -> list[dict[str, Any]]:
        with self._lock:
            return self.library.list_retired()

    def list_archived(self) -> list[dict[str, Any]]:
        with self._lock:
            return self.library.list_archived()

    def list_versions(self) -> dict[str, dict[str, Any]]:
        with self._lock:
            return self.versioning.history()
