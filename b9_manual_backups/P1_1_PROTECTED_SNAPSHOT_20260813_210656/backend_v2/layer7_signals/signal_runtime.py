from __future__ import annotations

from typing import Any

from .signal_engine import SignalEngine
from .signal_manager import SignalManager
from backend_v2.layer19_capital.ev_engine import EVEngine


class SignalRuntime:
    """Initialize the Layer 7 signal runtime.

    Requires an injected SignalEngine — SignalManager raises RuntimeError
    if constructed without one, so this runtime wires it in rather than
    calling SignalManager() with no arguments.

    B5: Accepts an optional EVEngine and passes it to SignalManager.
    """

    def __init__(
        self,
        signal_engine: SignalEngine | None = None,
        manager: SignalManager | None = None,
        ev_engine: EVEngine | None = None,
    ) -> None:
        if signal_engine is None:
            raise RuntimeError(
                "SignalRuntime(signal_engine=...) must be injected by LifecycleManager"
            )

        self.signal_engine = signal_engine
        self.ev_engine = ev_engine
        self.manager = manager or SignalManager(
            signal_engine=self.signal_engine,
            ev_engine=self.ev_engine,
        )

    def initialize(self) -> None:
        self.manager.initialize()