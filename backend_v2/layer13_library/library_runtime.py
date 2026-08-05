from __future__ import annotations

from typing import Any

from backend_v2.core.event_bus import event_bus

from .library_manager import LibraryManager
from .library_registry import LibraryRegistry
from .pattern_library import PatternLibrary
from .pattern_repository import PatternRepository
from .pattern_versioning import PatternVersioning


class LibraryRuntime:
    """Initialize Layer 13 runtime and subscribe to pattern discovery events."""

    def __init__(self, bus: Any = None, repository: Any = None, registry: Any = None) -> None:
        self.bus = bus or event_bus
        self.repository = repository or PatternRepository()
        self.registry = registry or LibraryRegistry()
        self.pattern_library = PatternLibrary()
        self.pattern_versioning = PatternVersioning()
        self.library_manager = LibraryManager(
            library=self.pattern_library,
            repository=self.repository,
            versioning=self.pattern_versioning,
        )

    def initialize(self) -> None:
        self.bus.subscribe("PATTERN_DISCOVERED_EVENT", self.handle_pattern_discovered)
        self.registry.register_all(
            self.library_manager,
            self.pattern_library,
            self.pattern_versioning,
            self,
        )

    def handle_pattern_discovered(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            return

        patterns = payload.get("discovered_patterns", [])
        for pattern_data in patterns:
            if not isinstance(pattern_data, dict):
                continue
            scanner = str(pattern_data.get("scanner") or "unknown")
            regime = str(pattern_data.get("regime") or "unknown")
            support_count = str(pattern_data.get("support_count") or 0)
            pattern_id = f"{scanner}-{regime}-{support_count}"
            self.library_manager.add_candidate(pattern_id, pattern_data)

        self.bus.publish_threadsafe("PATTERN_LIBRARY_UPDATED_EVENT", {"patterns": self.library_manager.list_active()})
