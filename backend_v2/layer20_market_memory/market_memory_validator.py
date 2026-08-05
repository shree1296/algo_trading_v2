from __future__ import annotations

from threading import RLock
from typing import Any


class MarketMemoryValidator:
    """Validate market memory event payloads before storage."""

    def __init__(self) -> None:
        self._lock = RLock()

    def validate(self, event_type: str, payload: dict[str, Any] | None) -> bool:
        with self._lock:
            if not event_type or not isinstance(event_type, str):
                return False
            if not payload or not isinstance(payload, dict):
                return False
            valid_events = {
                "MARKET_REGIME_EVENT",
                "PORTFOLIO_SUMMARY_EVENT",
                "STRATEGY_SELECTED_EVENT",
                "OPTION_CHAIN_UPDATED_EVENT",
                "ANALYTICS_UPDATED_EVENT",
                "PATTERN_DISCOVERED_EVENT",
                "SIGNAL_GENERATED_EVENT",
            }
            return event_type in valid_events
