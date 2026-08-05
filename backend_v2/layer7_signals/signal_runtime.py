from __future__ import annotations

from typing import Any

from .signal_engine import SignalEngine
from .signal_manager import SignalManager


class SignalRuntime:
    """Initialize the Layer 7 signal runtime.

    Requires an injected SignalEngine — SignalManager raises RuntimeError
    if constructed without one, so this runtime wires it in rather than
    calling SignalManager() with no arguments.
    """

    def __init__(
        self,
        signal_engine: SignalEngine | None = None,
        manager: SignalManager | None = None,
    ) -> None:
        if signal_engine is None:
            raise RuntimeError(
                "SignalRuntime(signal_engine=...) must be injected by LifecycleManager"
            )

        self.signal_engine = signal_engine
        self.manager = manager or SignalManager(signal_engine=self.signal_engine)

    def initialize(self) -> None:
        self.manager.initialize()
