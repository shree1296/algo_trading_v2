from __future__ import annotations

from typing import Any, Callable


class LearningDatasetBuilder:
    """Build a single training row per prediction without introducing learning logic.

    The dataset row includes all pipeline lineage fields so that downstream
    learning systems can correlate outcomes with scanner, pattern, brain score,
    and instrument context.

    B5 (Option D): the row additionally carries the explicit DecisionTrace
    reference (``decision_trace_id``) plus its resolution status. The builder
    consumes the authoritative reference from the persisted prediction and, when
    a resolver is supplied, resolves it against the EV persistence owner (the
    sole DecisionTrace owner). It NEVER reconstructs or infers a DecisionTrace
    and NEVER selects by ``lifecycle_trace_id``.
    """

    def __init__(self, resolver: Callable[[str], dict[str, Any] | None] | None = None) -> None:
        """Optionally accept a deterministic resolver (e.g. EVRepository.get_decision_trace).
 
        ``resolver(decision_trace_id)`` must return the single DecisionTrace
        artifact dict, ``None`` for zero matches, and raise for ambiguous
        (multiple) matches. ``None`` disables resolution (reference only).
        """
        self._resolver = resolver

    def build(self, prediction: dict[str, Any], evaluation: dict[str, Any]) -> dict[str, Any]:
        decision_trace_id = prediction.get("decision_trace_id")
        decision_reference = "INCOMPLETE"
        resolved_decision_trace = None
        if decision_trace_id:
            if self._resolver is not None:
                artifact = self._resolver(decision_trace_id)
                if artifact is not None:
                    decision_reference = "OK"
                    resolved_decision_trace = artifact
                else:
                    decision_reference = "UNRESOLVED"
            else:
                decision_reference = "UNRESOLVED"
        return {
            # ── Core prediction fields ──────────────────────────────
            "prediction_id": prediction.get("prediction_id"),
            "market_regime": prediction.get("market_regime"),
            "option_chain": prediction.get("option_chain"),
            "feature_vector": prediction.get("feature_vector"),
            "scanner_outputs": prediction.get("scanner_outputs"),
            "probability_outputs": prediction.get("probability_outputs"),
            "signal": prediction.get("signal"),
            "risk_values": prediction.get("risk_values"),
            "execution_status": prediction.get("execution_status"),

            # ── Evaluation outcome ───────────────────────────────────
            "outcome": evaluation.get("outcome"),
            "pnl": evaluation.get("pnl"),
            "correct": evaluation.get("correct"),
            "prediction_correct": evaluation.get("prediction_correct"),
            "direction_accuracy": evaluation.get("direction_accuracy"),

            # ── Pipeline lineage (for scanner/pattern effectiveness) ──
            "trace_id": prediction.get("trace_id"),
            "execution_identity": prediction.get("execution_identity"),
            "candidate_id": prediction.get("candidate_id"),
            "decision_trace_id": decision_trace_id,
            "decision_reference": decision_reference,
            "resolved_decision_trace": resolved_decision_trace,
            "scanner": prediction.get("scanner"),
            "scanner_score": prediction.get("scanner_score"),
            "pattern": prediction.get("pattern"),
            "brain_score": prediction.get("brain_score"),
            "probability": prediction.get("probability"),
            "confidence": prediction.get("confidence"),
            "strategy": prediction.get("strategy"),
            "instrument": prediction.get("instrument"),

            # ── Intelligence model lineage ───────────────────────────
            "specialist_model": prediction.get("specialist_model"),
            "scoring_models": prediction.get("scoring_models"),

            # ── Risk / approval context ──────────────────────────────
            "risk_reasons": prediction.get("risk_reasons"),
            "approval_reason": prediction.get("approval_reason"),

            # ── Execution details (for ML feature engineering) ───────
            "execution_latency": prediction.get("latency_ms"),
            "slippage": prediction.get("slippage"),
            "spread": prediction.get("spread"),
            "entry": prediction.get("entry_price"),
            "exit": prediction.get("exit_price"),
            "stoploss": prediction.get("stop_loss"),
            "target": prediction.get("target"),
        }
