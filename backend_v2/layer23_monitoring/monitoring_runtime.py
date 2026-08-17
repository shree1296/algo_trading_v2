from __future__ import annotations
import logging

from threading import RLock
from typing import Any

# Events we subscribe to
logger = logging.getLogger(__name__)
SUBSCRIBE_EVENTS = [
    "SYSTEM_HEARTBEAT_EVENT",
    "ANALYTICS_UPDATED_EVENT",
    "MODEL_PROMOTED_EVENT",
    "MODEL_ROLLBACK_EVENT",
    "PORTFOLIO_SUMMARY_EVENT",
    "CAPITAL_SUMMARY_EVENT",
    "MARKET_MEMORY_SUMMARY_EVENT",
    "RESEARCH_COMPLETED_EVENT",
]


class MonitoringRuntime:
    """Runtime subscriber for monitoring - subscribes to read-only events only."""

    def __init__(self, event_bus, manager) -> None:
        self._lock = RLock()
        self._event_bus = event_bus
        self._manager = manager

    def start(self) -> None:
        """Subscribe to monitoring events on the event bus."""
        with self._lock:
            for ev in SUBSCRIBE_EVENTS:
                try:
                    self._event_bus.subscribe(ev, lambda payload, e=ev: self._on_event(e, payload))
                except Exception:
                    # best-effort subscribe
                    logger.exception("P3-1: suppressed exception in monitoring_runtime.py:35 function=<module>")

    def _on_event(self, event_type: str, payload: dict[str, Any]) -> None:
        self._manager.handle_event(event_type, payload)
