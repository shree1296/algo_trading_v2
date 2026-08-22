from __future__ import annotations
import logging

from threading import RLock
from typing import Any

from backend_v2.core.event_bus import EventBus


class PredictionTracker:
    """Track prediction lifecycle and assign identifiers."""

    def __init__(self, event_bus: EventBus | None = None) -> None:
        self._lock = RLock()
        self._predictions: dict[str, dict[str, Any]] = {}
        self.event_bus = event_bus

    def track(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            prediction_id = payload.get("prediction_id") or f"pred-{len(self._predictions) + 1}"
            record = dict(payload)
            record["prediction_id"] = prediction_id
            self._predictions[prediction_id] = record

            # Live Scanner counter update hook
            # (best-effort; PredictionTracker may be used without an event bus)
            try:
                bus = getattr(self, "event_bus", None)
                if bus is not None:
                    bus.publish_threadsafe("PREDICTION_CAPTURED_EVENT", record)
            except Exception:
                logger.exception("P3-1: exception suppressed in track")

            return record


    def get(self, prediction_id: str) -> dict[str, Any] | None:
        with self._lock:
            return self._predictions.get(prediction_id)

logger = logging.getLogger(__name__)
