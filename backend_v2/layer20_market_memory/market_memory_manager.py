from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.storage.market_memory_repository import MarketMemoryRepository

from .market_memory_engine import MarketMemoryEngine


class MarketMemoryManager:
    """Coordinate historical market memory ingestion and storage."""

    def __init__(
        self,
        repository: MarketMemoryRepository | None = None,
        engine: MarketMemoryEngine | None = None,
        bus: Any | None = None,
    ) -> None:
        self.repository = repository or MarketMemoryRepository()
        self.engine = engine or MarketMemoryEngine()
        self.bus = bus
        self._lock = RLock()

    def record_event(self, event_type: str, payload: dict[str, Any] | None) -> dict[str, Any] | None:
        with self._lock:
            memory_payload = self.engine.process_event(event_type, payload)
            if memory_payload is None:
                return None

            namespace = self._namespace_for_event(event_type)
            self.repository.save(namespace, {"event_type": event_type, "payload": payload})
            self.repository.save("MARKET_MEMORY_EVENTS", {"event_type": event_type, "payload": payload})

            if "summary" in memory_payload:
                self.repository.save(
                    "MARKET_MEMORY_SUMMARIES",
                    {"event_type": event_type, "summary": memory_payload["summary"]},
                )
            return memory_payload

    def _namespace_for_event(self, event_type: str) -> str:
        mapping = {
            "MARKET_REGIME_EVENT": "MARKET_REGIME_HISTORY",
            "PORTFOLIO_SUMMARY_EVENT": "PORTFOLIO_SUMMARY_HISTORY",
            "STRATEGY_SELECTED_EVENT": "STRATEGY_HISTORY",
            "OPTION_CHAIN_UPDATED_EVENT": "OPTION_CHAIN_HISTORY",
            "ANALYTICS_UPDATED_EVENT": "ANALYTICS_HISTORY",
            "PATTERN_DISCOVERED_EVENT": "PATTERN_HISTORY",
            "SIGNAL_GENERATED_EVENT": "SIGNAL_HISTORY",
        }
        return mapping.get(event_type, "MARKET_MEMORY_EVENTS")

    def register(self, registry: Any) -> None:
        registry.register("Layer20 MarketMemoryManager", self)
