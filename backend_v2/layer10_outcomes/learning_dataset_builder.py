from __future__ import annotations

from typing import Any


class LearningDatasetBuilder:
    """Build a single training row per prediction without introducing learning logic.

    The dataset row includes all pipeline lineage fields so that downstream
    learning systems can correlate outcomes with scanner, pattern, brain score,
    and instrument context.
    """

    def build(self, prediction: dict[str, Any], evaluation: dict[str, Any]) -> dict[str, Any]:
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
