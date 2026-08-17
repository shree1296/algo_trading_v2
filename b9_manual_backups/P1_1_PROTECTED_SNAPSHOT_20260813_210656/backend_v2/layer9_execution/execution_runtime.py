from __future__ import annotations

from .execution_manager import ExecutionManager


class ExecutionRuntime:
    """Initialize the Layer 8 execution runtime."""

    def __init__(self, manager: ExecutionManager | None = None) -> None:
        self.manager = manager or ExecutionManager()

    def initialize(self) -> None:
        self.manager.initialize()
