from __future__ import annotations

import time
import threading
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.logger import get_logger
from .outcome_manager import OutcomeManager

logger = get_logger(__name__)


class OutcomeRuntime:
    """
    Layer 10 Runtime

    Final persistence layer.

    Consumes ONLY completed lifecycle events.

    Responsibilities
    ----------------
    • store evaluated prediction outcomes
    • update lifecycle cache
    • persist trade outcomes

    Does NOT consume:

    • probability updates
    • signal generation
    • scanner events
    • feature events
    • risk events
    """

    def __init__(
        self,
        manager: OutcomeManager | None = None,
        bus: Any = None,
        prediction_lifecycle_manager: Any | None = None,
        poll_interval_seconds: int = 60,
    ) -> None:

        self.manager = manager or OutcomeManager()
        self.bus = bus or event_bus

        self.prediction_lifecycle_manager = prediction_lifecycle_manager
        self.poll_interval_seconds = poll_interval_seconds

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

        self.manager.update_lifecycle(
            prediction_id,
            {
                "last_event": payload,
            },
        )

        # ── Preserve full pipeline metadata ────────────────────────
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
            # ── Forward upstream metadata ──────────────────────────
            "trace_id": payload.get("trace_id"),
            "candidate_id": payload.get("candidate_id"),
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

    # ------------------------------------------------------------------

    def get_runtime(self) -> dict[str, Any]:
        """Return runtime metrics for observability."""
        return {
            "initialized": self._initialized,
            "processed": self._events_processed,
            "poll_interval": self.poll_interval_seconds,
        }