from __future__ import annotations

import time
import threading
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.logger import get_logger
from .learning_dataset_builder import LearningDatasetBuilder
from .outcome_manager import OutcomeManager

logger = get_logger(__name__)


class OutcomeRuntime:
    """
    Layer 10 Runtime

    Final persistence layer.

    Consumes ONLY completed lifecycle events.

    Responsibilities
    ----------------
    - store evaluated prediction outcomes
    - update lifecycle cache
    - persist trade outcomes

    Does NOT consume:

    - probability updates
    - signal generation
    - scanner events
    - feature events
    - risk events
    """

    def __init__(
        self,
        manager: OutcomeManager | None = None,
        bus: Any = None,
        prediction_lifecycle_manager: Any | None = None,
        poll_interval_seconds: int = 60,
        learning_dataset_builder: LearningDatasetBuilder | None = None,
        dataset_repository: Any | None = None,
        ev_repository: Any | None = None,
    ) -> None:

        self.manager = manager or OutcomeManager()
        self.bus = bus or event_bus

        self.prediction_lifecycle_manager = prediction_lifecycle_manager
        self.poll_interval_seconds = poll_interval_seconds

        # -- B4: LearningDatasetBuilder runtime wiring (additive, optional) --
        # Reuses the EXISTING builder + EXISTING dataset persistence contract.
        # No new engine/model.
        # -- B5 (Option D): the builder resolves the explicit decision_trace_id
        # against the EV persistence owner (sole DecisionTrace owner). The
        # resolver is deterministic: exact artifact id, 0/1, raises on >1.
        self._ev_repository = ev_repository
        if learning_dataset_builder is None:
            resolver = None
            if self._ev_repository is not None:
                resolver = self._ev_repository.get_decision_trace
            learning_dataset_builder = LearningDatasetBuilder(resolver=resolver)
        self.learning_dataset_builder = learning_dataset_builder
        if dataset_repository is not None:
            self.dataset_repository = dataset_repository
        else:
            from backend_v2.storage.outcome_repository import OutcomeRepository
            self.dataset_repository = OutcomeRepository()

        # Fast-path in-process idempotency. The AUTHORITATIVE persistent guard
        # is the prediction's persisted learning_status (LEARNED) in
        # PredictionRepository, which survives restart / duplicate delivery /
        # replayed events. This set only avoids repeat work within one process.
        self._built_prediction_ids: set[str] = set()
        self._dataset_rows_persisted = 0

        self._initialized = False
        self._events_processed = 0

    # ------------------------------------------------------------------

    def initialize(self) -> None:
        if self._initialized:
            return

        logger.info("Initializing OutcomeRuntime.")

        # Layer10 listens ONLY to final lifecycle events
        self.bus.subscribe(
            "TRADE_EXECUTED_EVENT",
            self._handle_trade_executed,
        )

        self.bus.subscribe(
            "POSITION_CLOSED_EVENT",
            self._handle_event,
        )

        self.bus.subscribe(
            "PREDICTION_EVALUATED_EVENT",
            self._handle_event,
        )

        self.bus.subscribe(
            "PredictionEvaluatedEvent",
            self._handle_event,
        )

        if self.poll_interval_seconds > 0:
            threading.Thread(
                target=self._evaluator_poll_loop,
                daemon=True,
                name="OutcomeEvaluatorPoll",
            ).start()

        self._initialized = True
        logger.info("OutcomeRuntime ready.")

    # ------------------------------------------------------------------

    def _handle_trade_executed(self, payload: Any) -> None:
        """
        Trade execution lifecycle.

        No console spam.
        """
        if not isinstance(payload, dict):
            return

        prediction_id = payload.get("prediction_id")
        if prediction_id:
            self.manager.update_lifecycle(
                prediction_id,
                {
                    "trade_execution": payload,
                },
            )

    # ------------------------------------------------------------------

    def _evaluator_poll_loop(self) -> None:
        lifecycle = self.prediction_lifecycle_manager

        while True:
            try:
                if (
                    lifecycle is not None
                    and getattr(lifecycle, "outcome_evaluator", None)
                ):
                    lifecycle.outcome_evaluator.evaluate_pending_predictions()
            except Exception:
                logger.exception("Outcome evaluation poll failed.")

            time.sleep(max(5, int(self.poll_interval_seconds)))

    # ------------------------------------------------------------------

    def _handle_event(self, payload: Any) -> None:
        if payload is None or not isinstance(payload, dict):
            return

        # Ignore every intermediate pipeline event.
        if payload.get("state") != "EVALUATED":
            return

        evaluation = payload.get("evaluation_result")
        if not isinstance(evaluation, dict):
            return

        prediction_id = payload.get("prediction_id")
        if not prediction_id:
            logger.debug(
                "OutcomeRuntime SKIP -> missing prediction_id for symbol=%s",
                payload.get("symbol"),
            )
            return

        logger.debug(
            "Outcome evaluated prediction=%s pnl=%s result=%s",
            prediction_id,
            evaluation.get("pnl"),
            evaluation.get("outcome"),
        )

        # -- B5 (Option D): preserve the EXACT persisted Prediction.decision_trace_id.
        # The persisted prediction is authoritative; the event payload normally
        # carries the same value (PREDICTION_EVALUATED_EVENT is built from the
        # full prediction record), but never derive it from lifecycle_trace_id,
        # timestamps, names, or value matching.
        decision_trace_id = payload.get("decision_trace_id")
        if self.prediction_lifecycle_manager is not None:
            stored_prediction = self.prediction_lifecycle_manager.get_prediction(prediction_id)
            if (
                stored_prediction is not None
                and stored_prediction.get("decision_trace_id") is not None
            ):
                decision_trace_id = stored_prediction.get("decision_trace_id")

        self.manager.update_lifecycle(
            prediction_id,
            {
                "last_event": payload,
            },
        )

        # -- Preserve full pipeline metadata ------------------------
        outcome = {
            "prediction_id": prediction_id,
            "symbol": payload.get("symbol"),
            "strategy": payload.get("strategy"),
            "market_regime": payload.get("market_regime"),
            "entry_price": payload.get("entry_price"),
            "exit_price": evaluation.get("exit_price"),
            "entry_timestamp": payload.get("created_at"),
            "exit_timestamp": payload.get("evaluation_timestamp"),
            "pnl": (
                evaluation.get("pnl")
                if evaluation.get("pnl") is not None
                else evaluation.get("pnl_pct")
            ),
            "result": evaluation.get("outcome"),
            "confidence": payload.get("confidence"),
            "probability": payload.get("probability"),
            # -- Forward upstream metadata --------------------------
            "trace_id": payload.get("trace_id"),
            "execution_identity": payload.get("execution_identity"),
            "candidate_id": payload.get("candidate_id"),
            "decision_trace_id": decision_trace_id,
            "brain_score": payload.get("brain_score"),
            "scanner": payload.get("scanner_source"),
            "pattern": payload.get("pattern"),
        }

        self.manager.update_latest(prediction_id, outcome)
        self._events_processed += 1

        logger.debug(
            "Outcome persisted prediction=%s",
            prediction_id,
        )

        # -- B4: Make the EXISTING LearningDatasetBuilder reachable from the
        # outcome completion path. Build + persist the learning row from the
        # AUTHORITATIVE stored prediction record (never reconstructed).
        self._build_and_persist_dataset_row(prediction_id, evaluation)

    # ------------------------------------------------------------------

    def _build_and_persist_dataset_row(
        self,
        prediction_id: str,
        evaluation: dict[str, Any],
    ) -> None:
        """Build + persist one learning-dataset row exactly once per prediction.

        Idempotency model:
          - Fast-path: in-process ``_built_prediction_ids`` set (avoids repeat
            work within this process instance).
          - AUTHORITATIVE persistent guard: the prediction's persisted
            ``learning_status`` (LEARNED) in PredictionRepository, which
            survives process restart, duplicate event delivery, multiple
            OutcomeRuntime instances, and replayed events.

        The row is built from the canonical stored prediction record + the
        authoritative evaluation_result. No DecisionTrace reconstruction, no
        timestamp/symbol/name matching, no latest-trace lookup.
        """
        if prediction_id in self._built_prediction_ids:
            return

        # Persistent guard: if the prediction is already marked LEARNED, skip.
        lifecycle = self.prediction_lifecycle_manager
        if lifecycle is not None:
            record = lifecycle.get_prediction(prediction_id)
            if record is None or str(record.get("learning_status", "")).upper() == "LEARNED":
                # Seed the fast-path set so repeat calls short-circuit.
                self._built_prediction_ids.add(prediction_id)
                return

        # Build the row from the authoritative stored prediction record.
        prediction = lifecycle.get_prediction(prediction_id) if lifecycle is not None else None
        if prediction is None:
            # Fall back to the event payload fields already present (still
            # canonical lineage, no reconstruction).
            prediction = {
                "prediction_id": prediction_id,
                "trace_id": None,
                "execution_identity": None,
                "candidate_id": None,
                "decision_trace_id": None,
                "entry_price": evaluation.get("entry_price"),
                "exit_price": evaluation.get("exit_price"),
                "target": evaluation.get("target"),
                "stop_loss": evaluation.get("stop_loss"),
                "outcome": evaluation.get("outcome"),
            }

        try:
            row = self.learning_dataset_builder.build(prediction, evaluation)
        except Exception:  # noqa: BLE001
            logger.exception("LearningDatasetBuilder.build failed for %s", prediction_id)
            return

        # Persist via the EXISTING dataset persistence contract.
        self.dataset_repository.save_dataset_row(row)
        self._built_prediction_ids.add(prediction_id)
        self._dataset_rows_persisted += 1

        # Mark the prediction LEARNED (authoritative persistent idempotency).
        if lifecycle is not None:
            try:
                lifecycle.transition_state(prediction_id, "LEARNED", reason="B4 learning dataset row built")
            except Exception:  # noqa: BLE001
                logger.exception("Failed to mark prediction learned for %s", prediction_id)

    # ------------------------------------------------------------------

    def get_runtime(self) -> dict[str, Any]:
        """Return runtime metrics for observability."""
        return {
            "initialized": self._initialized,
            "processed": self._events_processed,
            "dataset_rows_persisted": self._dataset_rows_persisted,
            "poll_interval": self.poll_interval_seconds,
        }
