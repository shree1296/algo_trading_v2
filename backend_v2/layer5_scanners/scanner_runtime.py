from __future__ import annotations

from typing import Any

from backend_v2.core.event_bus import event_bus

from .scanner_manager import ScannerManager


class ScannerRuntime:
    """High-level runtime wrapper for the scanner layer."""

    def __init__(self, bus: Any = None, manager: ScannerManager | None = None) -> None:
        if manager is None:
            raise RuntimeError("ScannerRuntime requires the lifecycle-managed ScannerManager")
        self.bus = bus or event_bus
        self.manager = manager

    def initialize(self) -> None:
        self.manager.initialize()
