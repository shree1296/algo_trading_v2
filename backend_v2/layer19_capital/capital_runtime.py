from __future__ import annotations

from typing import Any

from backend_v2.core.event_bus import event_bus


class CapitalRuntime:
    """Layer 19 runtime orchestrates event-driven capital decisions."""

    def __init__(self, manager: Any | None = None, bus: Any | None = None) -> None:
        self.manager = manager
        self.bus = bus or event_bus

    def start(self) -> None:
        self.bus.subscribe("PORTFOLIO_SUMMARY_EVENT", self._handle_portfolio_summary)

    def _handle_portfolio_summary(self, payload: dict[str, Any] | None) -> None:
        if payload is None or self.manager is None:
            return
        self.manager.optimize(payload)
