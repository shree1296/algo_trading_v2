from __future__ import annotations

from typing import Any

from .confirmation_engine import ConfirmationEngine
from .entry_signal import EntrySignal
from .exit_signal import ExitSignal
from .risk_filter import RiskFilter
from .signal_engine import SignalEngine


class SignalRegistry:
    """Register signal generation components.

    Provides dependency injection for SignalEngine — all four sub-components
    (EntrySignal, ExitSignal, RiskFilter, ConfirmationEngine) are constructed
    first, then wired into SignalEngine to satisfy its required-injection contract.
    """

    def __init__(self) -> None:
        self._components: dict[str, Any] = {}

    def initialize(self) -> None:
        # 1. Construct sub-components first
        entry = EntrySignal()
        exit_sig = ExitSignal()
        risk = RiskFilter()
        confirm = ConfirmationEngine()

        # 2. Register for external retrieval
        self.register("entry_signal", entry)
        self.register("exit_signal", exit_sig)
        self.register("confirmation_engine", confirm)
        self.register("risk_filter", risk)

        # 3. Wire SignalEngine with injected dependencies
        #    This satisfies SignalEngine.__init__'s required-injection contract;
        #    calling SignalEngine() with no args would raise RuntimeError.
        engine = SignalEngine(
            entry_signal=entry,
            exit_signal=exit_sig,
            risk_filter=risk,
            confirmation_engine=confirm,
        )
        self.register("signal_engine", engine)

    def register(self, name: str, component: Any) -> None:
        self._components[name] = component

    def get(self, name: str, default: Any = None) -> Any:
        return self._components.get(name, default)
