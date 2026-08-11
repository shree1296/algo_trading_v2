from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from threading import RLock
from typing import Any

from backend_v2.core.event_bus import EventBus, event_bus
from backend_v2.core.logger import get_logger
from backend_v2.layer10_outcomes.outcome_evaluator import OutcomeEvaluator
from backend_v2.storage.prediction_repository import PredictionRepository

logger = get_logger(__name__)


class PredictionLifecycleManager:
    """Manage shadow prediction state transitions with recovery and event publication.

    Predictions are created only when a position is actually opened (via POSITION_OPENED_EVENT).
    All pipeline metadata (trace_id, execution_identity, candidate_id, brain_score, scanner,
    pattern, regime, instrument, underlying_metadata, feature_metadata) is preserved in the
    prediction record so outcomes can be correlated back to the originating decision + execution.
    """

    VALID_TRANSITIONS = {
        "CREATED": ["ACTIVE", "WAITING_FOR_EVALUATION"],
        "ACTIVE": ["WAITING_FOR_EVALUATION"],
        "WAITING_FOR_EVALUATION": ["EVALUATED"],
        "EVALUATED": ["LEARNED", "ARCHIVED"],
        "LEARNED": ["ARCHIVED"],
        "ARCHIVED": [],
    }

    def __init__(
        self,
        repository: PredictionRepository | None = None,
        event_bus: EventBus | None = None,
        outcome_evaluator: OutcomeEvaluator | None = None,
    ) -> None:
        self.repository = repository or PredictionRepository()
        self.event_bus = event_bus or event_bus
        if event_bus is None:
            from backend_v2.core.event_bus import event_bus as global_event_bus
            self.event_bus = global_event_bus

        self.outcome_evaluator = outcome_evaluator or OutcomeEvaluator(
            repository=self.repository,
            event_bus=self.event_bus,
        )

        self._lock = RLock()
        self._prediction_persisted_count = 0
        self._created_predictions = 0
        self._last_symbol = None
        self._last_timestamp = None

        # Subscribe to position opened events – only then we create a prediction
        if self.event_bus is not None:
            self.event_bus.subscribe("POSITION_OPENED_EVENT", self._handle_position_opened)

    # ── Event handler ──────────────────────────────────────────────

    def _handle_position_opened(self, payload: dict[str, Any]) -> None:
        """Create a prediction when a position is opened.

        The payload is expected to contain:
          - symbol, action (BUY/SELL), entry_price, quantity, order_id
          - pipeline metadata: trace_id, execution_identity, candidate_id, brain_score,
            confidence, scanner, pattern, regime, instrument, underlying_metadata,
            feature_metadata
        """
        if not isinstance(payload, dict):
            return

        # Build the prediction payload from the position event
        prediction_payload = self._build_prediction_payload(payload)
        if prediction_payload is None:
            return

        # Create and store the prediction
        prediction = self.create_prediction(prediction_payload)
        prediction_id = prediction.get("prediction_id")
        if prediction_id:
            # Transition immediately to WAITING_FOR_EVALUATION so the outcome evaluator
            # will pick it up after the prediction horizon.
            self.transition_state(
                prediction_id,
                "WAITING_FOR_EVALUATION",
                reason="Prediction created from opened position",
            )

    def _build_prediction_payload(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        """Extract and structure the prediction data from a POSITION_OPENED_EVENT."""
        symbol = payload.get("symbol")
        if not symbol:
            return None

        # Core trade data
        action = payload.get("action", "BUY")  # BUY or SELL from the position
        entry_price = float(payload.get("entry_price", 0.0))
        quantity = payload.get("quantity", 0)
        order_id = payload.get("order_id")

        # Pipeline metadata (preserve everything)
        trace_id = payload.get("trace_id")
        execution_identity = payload.get("execution_identity")
        candidate_id = payload.get("candidate_id")
        brain_score = payload.get("brain_score")
        confidence = payload.get("confidence")
        scanner = payload.get("scanner")
        pattern = payload.get("pattern")
        regime = payload.get("regime")
        instrument = payload.get("instrument")
        underlying_metadata = payload.get("underlying_metadata")
        feature_metadata = payload.get("feature_metadata")

        # B5 (Option D): explicit DecisionTrace reference. Exact
        # DecisionTrace.trace_id when a real DecisionTrace participated on the
        # live decision path; None otherwise. NEVER inferred from
        # lifecycle_trace_id / timestamps / names / matching values.
        decision_trace_id = payload.get("decision_trace_id")

        # Compute derived fields (optional)
        strategy = scanner or "unknown"
        market_regime = regime or "UNKNOWN"
        probability = payload.get("probability") or 0.5

        # Target and stop loss may be present; otherwise use defaults
        stop_loss = payload.get("stop_loss")
        target_price = payload.get("target")

        # Build the payload for the prediction record
        prediction_payload = {
            "symbol": symbol,
            "action": action,
            "entry_price": entry_price,
            "quantity": quantity,
            "order_id": order_id,
            "strategy": strategy,
            "market_regime": market_regime,
            "scanner_source": scanner,
            "probability": probability,
            "confidence": confidence,
            "brain_score": brain_score,
            "trace_id": trace_id,
            "execution_identity": execution_identity,
            "candidate_id": candidate_id,
            "decision_trace_id": decision_trace_id,
            "pattern": pattern,
            "regime": regime,
            "instrument": instrument,
            "underlying_metadata": underlying_metadata,
            "feature_metadata": feature_metadata,
            "stop_loss": stop_loss,
            "target_price": target_price,
            "prediction_horizon": payload.get("prediction_horizon", 15),
            "created_at": datetime.utcnow().isoformat(),
            "audit_metadata": {
                "source": "position_opened",
                "order_id": order_id,
            },
        }
        return prediction_payload

    # ── Prediction CRUD ─────────────────────────────────────────────

    def create_prediction(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Store a prediction record. Payload must contain all required fields."""
        with self._lock:
            created_at = payload.get("created_at") or datetime.utcnow().isoformat()
            prediction_id = payload.get("prediction_id") or f"pred-{uuid.uuid4().hex[:8]}"

            record = {
                "prediction_id": prediction_id,
                "state": "CREATED",
                "created_at": created_at,
                "evaluation_timestamp": None,
                "symbol": payload.get("symbol"),
                "strategy": payload.get("strategy"),
                "market_regime": payload.get("market_regime"),
                "scanner_source": payload.get("scanner_source"),
                "probability": payload.get("probability"),
                "confidence": payload.get("confidence"),
                "brain_score": payload.get("brain_score"),
                "entry_price": payload.get("entry_price"),
                "target_price": payload.get("target_price"),
                "stop_loss": payload.get("stop_loss"),
                "prediction_horizon": payload.get("prediction_horizon", 15),
                "action": payload.get("action"),
                "quantity": payload.get("quantity"),
                "order_id": payload.get("order_id"),
                "trace_id": payload.get("trace_id"),
                "execution_identity": payload.get("execution_identity"),
                "candidate_id": payload.get("candidate_id"),
                "pattern": payload.get("pattern"),
                "regime": payload.get("regime"),
                "instrument": payload.get("instrument"),
                "underlying_metadata": payload.get("underlying_metadata"),
                "feature_metadata": payload.get("feature_metadata"),
                "evaluation_result": None,
                "learning_status": "PENDING",
                "version": payload.get("version", "v1"),
                "audit_metadata": payload.get("audit_metadata", {}),
                "lifecycle_history": [
                    {
                        "state": "CREATED",
                        "timestamp": created_at,
                        "reason": payload.get("reason", "Prediction created"),
                    }
                ],
            }
            # Merge any extra fields
            record.update(payload)
            self.repository.create_prediction(record)
            self._prediction_persisted_count += 1
            self._created_predictions += 1
            self._last_symbol = record.get("symbol")
            self._last_timestamp = record.get("created_at") or record.get("timestamp")
            self._trace_pipeline_event(
                "layer10.prediction_persisted",
                self._prediction_persisted_count,
                self._last_symbol,
                self._last_timestamp,
            )
            self._publish("PREDICTION_CREATED_EVENT", record)

            return self.repository.get_prediction(prediction_id) or record

    def transition_state(self, prediction_id: str, new_state: str, reason: str = "") -> dict[str, Any] | None:
        """Transition a prediction to a new state."""
        with self._lock:
            current = self.repository.get_prediction(prediction_id)
            if current is None:
                return None

            current_state = current.get("state")
            if current_state == new_state:
                return current
            if new_state not in self.VALID_TRANSITIONS.get(current_state, []):
                return current

            updated = dict(current)
            updated["state"] = new_state
            updated["lifecycle_history"] = list(current.get("lifecycle_history", []))
            updated["lifecycle_history"].append(
                {
                    "state": new_state,
                    "timestamp": datetime.utcnow().isoformat(),
                    "reason": reason or f"Transition to {new_state}",
                }
            )

            # Build minimal changes dict
            changes = {
                "state": new_state,
                "lifecycle_history": updated["lifecycle_history"],
            }

            if new_state == "WAITING_FOR_EVALUATION":
                created_at = current.get("created_at")
                created_dt = self._parse_datetime(created_at)
                if created_dt is not None:
                    eval_ts = (created_dt + timedelta(minutes=int(current.get("prediction_horizon", 15)))).isoformat()
                else:
                    eval_ts = datetime.utcnow().isoformat()
                updated["evaluation_timestamp"] = eval_ts
                changes["evaluation_timestamp"] = eval_ts
            elif new_state == "EVALUATED":
                eval_ts = datetime.utcnow().isoformat()
                updated["evaluation_timestamp"] = eval_ts
                changes["evaluation_timestamp"] = eval_ts
            elif new_state == "LEARNED":
                updated["learning_status"] = "LEARNED"
                changes["learning_status"] = "LEARNED"
            elif new_state == "ARCHIVED":
                updated["learning_status"] = "ARCHIVED"
                changes["learning_status"] = "ARCHIVED"

            self.repository.update_prediction(prediction_id, changes)

            event_name = {
                "ACTIVE": "PREDICTION_ACTIVATED_EVENT",
                "WAITING_FOR_EVALUATION": "PREDICTION_WAITING_EVENT",
                "EVALUATED": "PREDICTION_EVALUATED_EVENT",
                "LEARNED": "PREDICTION_LEARNED_EVENT",
                "ARCHIVED": "PREDICTION_ARCHIVED_EVENT",
            }.get(new_state)
            if event_name:
                self._publish(event_name, updated)

            return self.repository.get_prediction(prediction_id)

    def get_prediction(self, prediction_id: str) -> dict[str, Any] | None:
        return self.repository.get_prediction(prediction_id)

    def get_predictions_by_state(self, state: str) -> list[dict[str, Any]]:
        if state == "ACTIVE":
            return self.repository.get_active_predictions()
        if state == "WAITING_FOR_EVALUATION":
            return self.repository.get_waiting_predictions()
        if state == "EVALUATED":
            return self.repository.get_evaluated_predictions()
        if state == "LEARNED":
            return self.repository.get_learned_predictions()
        if state == "ARCHIVED":
            return self.repository.get_archived_predictions()
        return []

    def recover(self) -> list[dict[str, Any]]:
        return self.repository.get_all()

    def replay(self, prediction_id: str) -> dict[str, Any] | None:
        prediction = self.get_prediction(prediction_id)
        if prediction is None:
            return None
        replay_metadata = dict(prediction.get("audit_metadata", {}))
        replay_metadata["replayed"] = True
        self.repository.update_prediction(prediction_id, {"audit_metadata": replay_metadata})
        return self.repository.get_prediction(prediction_id)

    # ── Runtime metrics ─────────────────────────────────────────────

    def get_runtime(self) -> dict[str, Any]:
        """Return runtime metrics for observability."""
        return {
            "created": self._created_predictions,
            "last_symbol": self._last_symbol,
            "last_timestamp": self._last_timestamp,
        }

    # ── Helpers ─────────────────────────────────────────────────────

    def _trace_pipeline_event(self, stage: str, count: int, symbol: Any = None, timestamp: Any = None) -> None:
        logger.debug(
            "stage=%s count=%d symbol=%s timestamp=%s",
            stage,
            count,
            symbol,
            timestamp,
        )

    def _publish(self, event_type: str, payload: dict[str, Any]) -> None:
        if self.event_bus is None:
            return
        self.event_bus.publish_threadsafe(event_type, payload)

    @staticmethod
    def _parse_datetime(value: Any) -> datetime | None:
        if not value:
            return None
        if isinstance(value, datetime):
            return value
        try:
            return datetime.fromisoformat(str(value))
        except ValueError:
            return None
