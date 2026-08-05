from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.core.event_bus import event_bus

from .feature_importance import FeatureImportance
from .market_behavior import MarketBehavior
from .pattern_discovery import PatternDiscovery


class PatternManager:
    """Receive outcome and analytics events and publish discovered patterns without modifying models."""

    def __init__(self, bus: Any = None, repository: Any = None) -> None:
        self.bus = bus or event_bus
        self.repository = repository
        self._lock = RLock()
        self._cache: list[dict[str, Any]] = []
        self.pattern_discovery = PatternDiscovery()
        self.feature_importance = FeatureImportance()
        self.market_behavior = MarketBehavior()
        self._initialized = False

    def initialize(self) -> None:
        if self._initialized:
            return
        # Pattern discovery is triggered by prediction evaluation events emitted by OutcomeEvaluator.
        self.bus.subscribe("PREDICTION_EVALUATED_EVENT", self.handle_outcome)
        self.bus.subscribe("PredictionEvaluatedEvent", self.handle_outcome)
        # Backward-compatible: keep listening to the unified fallback event.
        self.bus.subscribe("OUTCOME_RECORDED_EVENT", self.handle_outcome)
        self.bus.subscribe("ANALYTICS_UPDATED_EVENT", self.handle_analytics)

        self._initialized = True

    def handle_outcome(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            return
        with self._lock:
            prediction_id = payload.get("prediction_id") if isinstance(payload, dict) else None
            if prediction_id:
                # Prevent unbounded growth when the same prediction is evaluated multiple times.
                self._cache = [
                    p for p in self._cache
                    if isinstance(p, dict) and p.get("prediction_id") != prediction_id
                ]

            self._cache.append(payload)
            if self.repository is not None:
                self.repository.save("DISCOVERED_PATTERNS", payload)
            self._publish_discovered_patterns()


    def handle_analytics(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            return
        with self._lock:
            if self.repository is not None:
                self.repository.save("PATTERN_HISTORY", payload)
            self._publish_discovered_patterns()

    def _publish_discovered_patterns(self) -> None:
        with self._lock:
            pattern_payload = {
                "discovered_patterns": self.pattern_discovery.discover(list(self._cache)),
                "feature_importance": self.feature_importance.evaluate(list(self._cache)),
                "market_behavior": self.market_behavior.evaluate(list(self._cache)),
                "cache_size": len(self._cache),
            }
            if self.repository is not None:
                # Canonical namespace: PATTERN_LIBRARY (contains patterns + metadata)
                self.repository.save("PATTERN_LIBRARY", pattern_payload)

            # Layer14 expects payload shape: {"patterns": [...]}.
            # pattern_only is what LearningManager should consume.
            legacy_payload = pattern_payload
            pattern_only = legacy_payload.get("discovered_patterns", [])
            learning_payload = {
                "patterns": pattern_only,
                "feature_importance": legacy_payload.get("feature_importance"),
            }
            # Emit the event LearningManager waits for.
            self.bus.publish_threadsafe("PATTERN_LIBRARY_UPDATED_EVENT", learning_payload)




            # Also publish the full payload for other consumers/debugging.
            self.bus.publish_threadsafe("PATTERN_DISCOVERED_EVENT", legacy_payload)

    def get_cache(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._cache)

