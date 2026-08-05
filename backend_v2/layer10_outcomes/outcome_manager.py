from __future__ import annotations

from datetime import datetime, timezone
from threading import RLock
from typing import Any

from backend_v2.core.event_bus import EventBus
from backend_v2.core.logger import get_logger
from backend_v2.storage.prediction_repository import PredictionRepository
from backend_v2.storage.outcome_repository import OutcomeRepository

logger = get_logger(__name__)


class OutcomeManager:
    """
    Layer 10 Outcome Manager

    Responsibilities
    ----------------
    1. Cache latest outcomes
    2. Persist outcome into PredictionRepository
    3. Persist outcome into OutcomeRepository
    4. Publish OUTCOME_RESOLVED_EVENT
    """

    def __init__(
        self,
        event_bus: EventBus | None = None,
        repository: PredictionRepository | None = None,
        outcome_repository: OutcomeRepository | None = None,
    ) -> None:
        self._lock = RLock()

        self.event_bus = event_bus
        self.repository = repository
        self.outcome_repository = outcome_repository

        self.latest_outcomes: dict[str, dict[str, Any]] = {}
        self.prediction_lifecycle_cache: dict[str, dict[str, Any]] = {}

        self._outcomes_persisted = 0
        self._events_published = 0
        self._last_prediction: str | None = None

        logger.info(
            "OutcomeManager initialized (prediction_repo=%s outcome_repo=%s)",
            id(self.repository),
            id(self.outcome_repository),
        )

    # ------------------------------------------------------------------

    def update_latest(
        self,
        prediction_id: str,
        outcome: dict[str, Any],
    ) -> None:
        with self._lock:
            logger.debug(
                "Updating outcome for prediction %s",
                prediction_id,
            )

            # ── Cache ────────────────────────────────────────────────
            self.latest_outcomes[prediction_id] = outcome
            self._outcomes_persisted += 1
            self._last_prediction = prediction_id

            # ── Prediction Repository ──────────────────────────────
            if self.repository is not None:
                logger.debug(
                    "Updating PredictionRepository for prediction %s",
                    prediction_id,
                )
                self.repository.update_prediction(
                    prediction_id,
                    {
                        "latest_outcome": outcome,
                        "last_updated": datetime.now(timezone.utc).isoformat(),
                    },
                )
                logger.debug("PredictionRepository updated.")
            else:
                logger.warning("PredictionRepository unavailable.")

            # ── Outcome Repository ─────────────────────────────────
            if self.outcome_repository is not None:
                logger.debug(
                    "Persisting outcome for prediction %s",
                    prediction_id,
                )
                try:
                    self.outcome_repository.save_outcome(outcome)
                    logger.debug("Outcome persisted.")
                except Exception:
                    logger.exception(
                        "Failed to persist outcome for prediction %s",
                        prediction_id,
                    )
                    raise
            else:
                logger.warning("OutcomeRepository unavailable.")

            # ── Publish Event ──────────────────────────────────────
            if self.event_bus is not None:
                timestamp = outcome.get("timestamp")
                if not timestamp:
                    timestamp = datetime.now(timezone.utc).isoformat()

                # Preserve full pipeline metadata in the published event
                payload = {
                    **outcome,
                    "prediction_id": prediction_id,
                    "timestamp": timestamp,
                    # ── Forward upstream metadata ──────────────────
                    "trace_id": outcome.get("trace_id"),
                    "candidate_id": outcome.get("candidate_id"),
                    "brain_score": outcome.get("brain_score"),
                    "scanner_score": outcome.get("scanner_score"),
                    "scanner": outcome.get("scanner"),
                    "pattern": outcome.get("pattern"),
                    "market_regime": outcome.get("market_regime"),
                    "strategy": outcome.get("strategy"),
                    "specialist_model": outcome.get("specialist_model"),
                    "scoring_models": outcome.get("scoring_models"),
                    "instrument": outcome.get("instrument"),
                    "approval_reason": outcome.get("approval_reason"),
                    "risk_reasons": outcome.get("risk_reasons"),
                }

                logger.debug(
                    "Publishing OUTCOME_RESOLVED_EVENT for prediction %s",
                    prediction_id,
                )
                self.event_bus.publish_threadsafe(
                    "OUTCOME_RESOLVED_EVENT",
                    payload,
                )
                self._events_published += 1
                logger.debug("Outcome event published.")
            else:
                logger.warning("EventBus unavailable – outcome event not published.")

    # ------------------------------------------------------------------

    def update_lifecycle(
        self,
        prediction_id: str,
        lifecycle: dict[str, Any],
    ) -> None:
        with self._lock:
            self.prediction_lifecycle_cache[prediction_id] = lifecycle
            self._last_prediction = prediction_id

    # ------------------------------------------------------------------

    def get_runtime(self) -> dict[str, Any]:
        """Return runtime metrics for observability."""
        with self._lock:
            return {
                "cached": len(self.latest_outcomes),
                "persisted": self._outcomes_persisted,
                "published": self._events_published,
                "last_prediction": self._last_prediction,
            }