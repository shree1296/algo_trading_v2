from __future__ import annotations

from threading import RLock
from typing import Any

from .memory_summary import MarketMemorySummary
from .market_memory_validator import MarketMemoryValidator


class MarketMemoryEngine:
    """Aggregate historical context into market memory artifacts."""

    def __init__(
        self,
        validator: MarketMemoryValidator | None = None,
        summary: MarketMemorySummary | None = None,
    ) -> None:
        self._lock = RLock()
        self.validator = validator or MarketMemoryValidator()
        self.summary = summary or MarketMemorySummary()

    def process_event(self, event_type: str, payload: dict[str, Any] | None) -> dict[str, Any] | None:
        with self._lock:
            if payload is None or not isinstance(payload, dict):
                return None
            if not self.validator.validate(event_type, payload):
                return None

            memory_payload = {
                "event_type": event_type,
                "payload": payload,
            }
            summary = self.summary.summarize(event_type, payload)
            if summary is not None:
                memory_payload["summary"] = summary
            return memory_payload
