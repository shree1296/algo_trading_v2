from __future__ import annotations

from backend_v2.core.registry import ServiceRegistry


class LibraryRegistry:
    """Register Layer 13 library services in the shared service registry."""

    def __init__(self, registry: ServiceRegistry | None = None) -> None:
        self.registry = registry or ServiceRegistry()

    def register_all(self, library_manager, pattern_library, pattern_versioning, library_runtime) -> None:
        self.registry.register("library_manager", library_manager)
        self.registry.register("pattern_library", pattern_library)
        self.registry.register("pattern_versioning", pattern_versioning)
        self.registry.register("library_runtime", library_runtime)
