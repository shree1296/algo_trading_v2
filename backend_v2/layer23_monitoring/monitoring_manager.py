from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.core.logger import get_logger

# Event names published by monitoring
SYSTEM_METRICS_UPDATED_EVENT = "SYSTEM_METRICS_UPDATED_EVENT"
AI_MONITORING_UPDATED_EVENT = "AI_MONITORING_UPDATED_EVENT"
DRIFT_DETECTED_EVENT = "DRIFT_DETECTED_EVENT"
MONITORING_SUMMARY_EVENT = "MONITORING_SUMMARY_EVENT"

logger = get_logger(__name__)


class MonitoringManager:
    """Orchestrates monitoring data collection, persistence and event publication."""

    def __init__(self, engine, repository, event_bus) -> None:
        self._lock = RLock()
        self._engine = engine
        self._repo = repository
        self._event_bus = event_bus

    def handle_event(self, event_type: str, payload: dict[str, Any]) -> None:
        """Process a read-only event: collect, persist and publish summaries.

        Args:
            event_type: Incoming event name.
            payload: Event payload.
        """
        with self._lock:
            # ── Step 1: Collect summary ──────────────────────────────
            try:
                summary = self._engine.collect(event_type, payload)
            except Exception:
                logger.exception("Failed to collect monitoring summary for %s", event_type)
                return  # Stop processing this event

            # ── Step 2: Persist aggregated metrics ──────────────────
            ns = self._namespace_for(event_type)
            try:
                self._repo.save(ns, summary)
            except Exception:
                logger.exception("Failed to persist monitoring summary for %s", event_type)

            # ── Step 3: Detect drift ─────────────────────────────────
            try:
                drift = self._engine.detect_drift()
            except Exception:
                logger.exception("Failed to detect drift")
                drift = {"drift": False}

            if drift.get("drift"):
                try:
                    self._repo.save("DRIFT_METRICS", {"event_type": event_type, "drift": drift})
                    self._event_bus.publish_threadsafe(
                        DRIFT_DETECTED_EVENT,
                        {"event_type": event_type, "drift": drift},
                    )
                except Exception:
                    logger.exception("Failed to publish drift metrics")

            # ── Step 4: Publish summary ──────────────────────────────
            try:
                summary_data = self._engine.summarize()
                self._event_bus.publish_threadsafe(
                    MONITORING_SUMMARY_EVENT,
                    {"summary": summary_data},
                )
            except Exception:
                logger.exception("Failed to publish monitoring summary")

    def _namespace_for(self, event_type: str) -> str:
        # map allowed events into namespaces
        if event_type.startswith("SYSTEM_"):
            return "SYSTEM_METRICS"
        if event_type.startswith("AI_") or event_type in ("MODEL_PROMOTED_EVENT", "MODEL_ROLLBACK_EVENT", "RESEARCH_COMPLETED_EVENT"):
            return "AI_METRICS"
        if event_type.startswith("MARKET_"):
            return "LAYER_METRICS"
        return "MONITORING_EVENTS"