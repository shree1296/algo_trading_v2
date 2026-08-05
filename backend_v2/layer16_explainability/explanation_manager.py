from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.storage.explanation_repository import ExplanationRepository

from .explainability_engine import ExplainabilityEngine


class ExplanationManager:
    """Coordinate explainability service invocation and publish explanation events."""

    def __init__(
        self,
        engine: ExplainabilityEngine | None = None,
        repository: ExplanationRepository | None = None,
        bus: Any = None,
    ) -> None:
        self.bus = bus or event_bus
        self.engine = engine or ExplainabilityEngine()
        self.repository = repository or ExplanationRepository()
        self._lock = RLock()
        self._initialized = False

    def initialize(self) -> None:
        if self._initialized:
            return
        self._initialized = True

    def generate(self, payload: Any) -> dict[str, Any] | None:

        if payload is None:
            return None

        with self._lock:
            report = self.engine.create_report(payload)
            self.repository.save("AI_EXPLANATION", report)
            self.repository.save("FEATURE_IMPORTANCE", {"report_id": report["payload_id"], "feature_importance": report["feature_importance"]})
            self.repository.save("PREDICTION_TRACE", {"report_id": report["payload_id"], "prediction_trace": report["prediction_trace"]})
            self.repository.save("CONFIDENCE_EXPLANATION", {"report_id": report["payload_id"], "confidence_explanation": report["confidence_explanation"]})
            self.bus.publish_threadsafe("EXPLANATION_READY_EVENT", report)
            return report
