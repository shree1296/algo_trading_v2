from __future__ import annotations

from threading import RLock
from typing import Any

RESEARCH_COMPLETED_EVENT = "RESEARCH_COMPLETED_EVENT"


class PromotionRuntime:
    """Subscribes only to research completed events and forwards to manager."""

    def __init__(self, event_bus, manager) -> None:
        self._lock = RLock()
        self._event_bus = event_bus
        self._manager = manager
        self._subscribed = False

    def start(self) -> None:
        with self._lock:
            if self._subscribed:
                return
            # subscribe in read-only manner
            try:
                self._event_bus.subscribe(RESEARCH_COMPLETED_EVENT, self._on_event)
                self._subscribed = True
            except Exception:
                pass

    def _on_event(self, payload: dict[str, Any]) -> None:
        # Forward to manager but do not mutate payload
        try:
            self._manager.handle_research_completed(payload)
        except Exception:
            pass
