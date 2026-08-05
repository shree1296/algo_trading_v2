from __future__ import annotations

import logging
import time
from datetime import datetime
from threading import RLock
from typing import Any

logger = logging.getLogger(__name__)


class LearningManager:
    """Coordinate adaptive learning updates and publish model updates."""

    def __init__(
        self,
        adaptive_learning: Any,
        repository: Any,
        version_manager: Any,
        event_bus: Any,
    ) -> None:
        self.adaptive_learning = adaptive_learning
        self.repository = repository
        self.version_manager = version_manager
        self.event_bus = event_bus
        self._lock = RLock()
        self._started_at: float | None = None
        self._last_activity: float | None = None
        self._last_error: str | None = None

    def handle_analytics_updated(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            return

        with self._lock:
            analytics = payload.get("metrics", {})
            self.adaptive_learning.consume_analytics(analytics)
            self._update_state()

    def handle_pattern_library_updated(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            return

        with self._lock:
            patterns = payload.get("discovered_patterns", [])
            # Backward/forward compatibility: if upstream uses canonical key `patterns`
            if not patterns:
                patterns = payload.get("patterns", [])
            self.adaptive_learning.consume_patterns(patterns)

            # Persist lifecycle progression + learning versioning semantics.
            # AdaptiveLearning.coordinate_optimizers() calls version_manager.create_version(...)
            # which already clones/records the previous state via ModelVersionManager history.
            # Here we just advance prediction state once pattern analysis is complete.
            try:
                for p in self.repository.get_learning_pending_predictions():
                    pid = p.get("prediction_id")
                    if pid:
                        self.repository.update_prediction(
                            pid,
                            {
                                "state": "PATTERN_ANALYZED",
                                "pattern_analyzed_at": datetime.utcnow().isoformat(),
                            },
                        )
            except Exception:
                logger.exception(
                    "Failed updating prediction learning state."
                )

            self._update_state()

    def _update_state(self) -> None:
        dataset_payload = self.adaptive_learning.update_learning_dataset()
        optimizer_payload = self.adaptive_learning.coordinate_optimizers()
        model_version = optimizer_payload.get("version")
        active_model = self.version_manager.get_active_version()

        self.repository.save("AI_MODEL_HISTORY", {"active_model": active_model})

        self.event_bus.publish_threadsafe(
            "MODEL_UPDATED_EVENT",
            {
                "version": model_version,
                "active_model": active_model,
                "dataset_payload": dataset_payload,
                "timestamp": dataset_payload.get("timestamp"),
            },
        )

        # Downstream dashboards can consume these events instead of polling REST endpoints.
        self.event_bus.publish_threadsafe(
            "LEARNING_PROGRESS_EVENT",
            {
                "progress": dataset_payload,
                "timestamp": dataset_payload.get("timestamp"),
            },
        )

# Publish learning quality updates (if available)
        self.event_bus.publish_threadsafe(
            "LEARNING_QUALITY_EVENT",
            {
                "quality": optimizer_payload,
            },
        )

    # ── Health check for service registry observability ──────────────

    @property
    def is_running(self) -> bool:
        return self._started_at is not None

    @property
    def _running(self) -> bool:
        return self._started_at is not None

    def health_check(self) -> dict[str, Any]:
        """Return learning subsystem health for monitoring."""
        now = time.time()
        active_model = self.version_manager.get_active_version() if self.version_manager else None
        last_activity_seconds = int(now - self._last_activity) if self._last_activity else None
        return {
            "status": "HEALTHY" if self._started_at else "INITIALIZING",
            "started_at": self._started_at,
            "last_activity": self._last_activity,
            "last_activity_seconds_ago": last_activity_seconds,
            "active_model": active_model,
            "last_error": self._last_error,
            "uptime": round(now - self._started_at, 2) if self._started_at else None,
        }
