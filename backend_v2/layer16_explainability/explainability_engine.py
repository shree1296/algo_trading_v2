from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import datetime
from typing import Any

from .confidence_explainer import ConfidenceExplainer
from .decision_summary import DecisionSummary
from .feature_attribution import FeatureAttribution
from .prediction_trace import PredictionTrace


class ExplainabilityEngine:
    """Generate a full explainability report for a signal or model update event."""

    _NOT_AVAILABLE = "Not Available"

    def __init__(
        self,
        feature_attribution: FeatureAttribution | None = None,
        confidence_explainer: ConfidenceExplainer | None = None,
        prediction_trace: PredictionTrace | None = None,
        decision_summary: DecisionSummary | None = None,
    ) -> None:
        self.feature_attribution = feature_attribution or FeatureAttribution()
        self.confidence_explainer = confidence_explainer or ConfidenceExplainer()
        self.prediction_trace = prediction_trace or PredictionTrace()
        self.decision_summary = decision_summary or DecisionSummary()

    def create_report(self, payload: Any) -> dict[str, Any]:
        normalized_payload = self._normalize_payload(payload)
        feature_importance = self.feature_attribution.evaluate(normalized_payload)
        confidence_explanation = self.confidence_explainer.explain(normalized_payload)
        prediction_trace = self.prediction_trace.trace(normalized_payload)
        decision_summary = self.decision_summary.summarize(normalized_payload, confidence_explanation)

        report: dict[str, Any] = {
            "event_type": "EXPLANATION_READY_EVENT",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "payload_id": self._payload_id(normalized_payload),
            "source_event": normalized_payload.get("event_type", "UNKNOWN_EVENT"),
            "feature_importance": feature_importance,
            "confidence_explanation": confidence_explanation,
            "prediction_trace": prediction_trace,
            "decision_summary": decision_summary,
            "context": {
                "symbol": normalized_payload.get("symbol"),
                "action": normalized_payload.get("action"),
                "probability": normalized_payload.get("probability"),
                "confidence": normalized_payload.get("confidence"),
                "risk": normalized_payload.get("risk"),
                "metadata": normalized_payload.get("metadata", {}),
            },
        }
        return report

    def get_current_reasoning(self, decision: dict[str, Any]) -> dict[str, Any]:
        """Generate a complete reasoning object for the current decision.

        This is the thin endpoint handler called by the AI Reasoning router.
        It assembles all explanation components from the decision state,
        enriched with Strategy (L17), Pattern (L12), Learning (L14),
        Confidence (L6), Signal (L7), and Risk (L8) engine inputs.

        WORKSTREAM 2 — BACKEND-OWNED REASONING:
          - strategy: from Layer 17 StrategyEngine.get_current_strategy()
          - pattern: from Layer 12 PatternDiscovery.detect()
          - regime: from Layer 17 MarketContext.get_regime()
          - recommendation: from Layer 17 StrategyEngine.get_recommendation()
          - scanner_agreement: from Layer 5/7 agreement calculation
          - confidence_drivers: from Layer 6 ConfidenceEngine breakdown
          - historical_accuracy: from Layer 14 LearningManager
          - strategy_statistics: from Layer 14 LearningManager
          - model_version: from Layer 14 ModelVersionManager

        Args:
            decision: The current decision dict from CurrentDecisionService.

        Returns:
            dict with all reasoning fields backend-owned.
        """
        normalized = self._normalize_payload(decision)

        # Generate individual explanations
        feature_importance = self.feature_attribution.evaluate(normalized)
        confidence_explanation = self.confidence_explainer.explain(normalized)
        prediction_trace = self.prediction_trace.trace(normalized)
        decision_summary = self.decision_summary.summarize(normalized, confidence_explanation)

        # Build structured reasoning
        action = decision.get("action", "WAITING")
        probability = decision.get("probability")
        confidence = decision.get("confidence")
        risk_status = decision.get("risk", "--")
        institutional_reasons = decision.get("institutionalReasons", [])
        rejection_reason = decision.get("rejectionReason")
        rejected_by = decision.get("rejectedBy")
        brain_score = decision.get("brainScore")
        scanner_score = decision.get("scannerScore")

        # ── Enriched reasoning from downstream engines (L6, L7, L8, L12, L14, L17) ──
        strategy_name = self._NOT_AVAILABLE
        pattern = self._NOT_AVAILABLE
        regime = self._NOT_AVAILABLE
        recommendation = self._NOT_AVAILABLE
        scanner_agreement = None
        confidence_drivers = [self._NOT_AVAILABLE]
        historical_accuracy = self._NOT_AVAILABLE
        strategy_statistics = self._NOT_AVAILABLE
        model_version = decision.get("modelVersion") or decision.get("model_version")

        # Try to resolve downstream engines for enriched reasoning
        try:
            from backend_v2.core.dependencies import get_strategy_engine, get_pattern_discovery, get_market_context
            strategy_engine = get_strategy_engine()
            pattern_discovery = get_pattern_discovery()
            market_context = get_market_context()

            # Strategy (L17)
            try:
                current_strategy = strategy_engine.get_current_strategy()
                if isinstance(current_strategy, dict):
                    strategy_name = current_strategy.get("name") or self._NOT_AVAILABLE
                    stats = current_strategy.get("statistics")
                    if isinstance(stats, dict) and stats:
                        strategy_statistics = stats
                    else:
                        strategy_statistics = self._NOT_AVAILABLE
            except Exception:
                strategy_name = self._NOT_AVAILABLE
                strategy_statistics = self._NOT_AVAILABLE

            # Pattern (L12)
            try:
                pattern_result = pattern_discovery.detect(normalized)
                if isinstance(pattern_result, dict):
                    pattern = pattern_result.get("pattern") or self._NOT_AVAILABLE
            except Exception:
                pattern = self._NOT_AVAILABLE

            # Market regime (L17)
            try:
                regime_data = market_context.get_regime()
                if isinstance(regime_data, dict):
                    regime = regime_data.get("regime") or self._NOT_AVAILABLE
            except Exception:
                regime = self._NOT_AVAILABLE

            # Recommendation (L17)
            try:
                recommendation_data = strategy_engine.get_recommendation(decision)
                if isinstance(recommendation_data, dict):
                    recommendation = recommendation_data.get("recommendation") or self._NOT_AVAILABLE
            except Exception:
                recommendation = self._NOT_AVAILABLE
        except Exception:
            strategy_name = self._NOT_AVAILABLE
            pattern = self._NOT_AVAILABLE
            regime = self._NOT_AVAILABLE
            recommendation = self._NOT_AVAILABLE
            strategy_statistics = self._NOT_AVAILABLE
            confidence_drivers = [self._NOT_AVAILABLE]
            historical_accuracy = self._NOT_AVAILABLE

        # Scanner agreement (backend-computed from scanner_score and brain_score)
        if scanner_score is not None and brain_score is not None:
            diff = abs(scanner_score - brain_score)
            if diff <= 10:
                scanner_agreement = "HIGH"
            elif diff <= 25:
                scanner_agreement = "MEDIUM"
            else:
                scanner_agreement = "LOW"

        # Confidence drivers from explanation components
        if isinstance(confidence_explanation, dict):
            drivers = confidence_explanation.get("drivers", [])
            if isinstance(drivers, list) and drivers:
                confidence_drivers = drivers
            else:
                confidence_drivers = [self._NOT_AVAILABLE]
        elif isinstance(confidence_explanation, str) and confidence_explanation:
            confidence_drivers = [{"factor": "Overall", "contribution": confidence, "detail": confidence_explanation}]
        else:
            confidence_drivers = [self._NOT_AVAILABLE]

        # Historical accuracy from Learning (L14)
        try:
            from backend_v2.core.dependencies import get_learning_manager
            learning_manager = get_learning_manager()
            accuracy_data = learning_manager.get_accuracy_metrics()
            if isinstance(accuracy_data, dict):
                historical_accuracy = accuracy_data.get("overall_accuracy")
                if historical_accuracy is None:
                    historical_accuracy = accuracy_data.get("accuracy")
                if historical_accuracy is None:
                    historical_accuracy = self._NOT_AVAILABLE
            else:
                historical_accuracy = self._NOT_AVAILABLE
        except Exception:
            historical_accuracy = self._NOT_AVAILABLE

        # Probability explanation
        prob_explanation = None
        if probability is not None:
            factors = []
            if scanner_score is not None:
                factors.append(f"Scanner score: {scanner_score:.1f}")
            if brain_score is not None:
                factors.append(f"Brain score: {brain_score:.1f}")
            if len(institutional_reasons) > 0:
                factors.append(f"{len(institutional_reasons)} institutional factors")
            factor_str = ", ".join(factors) if factors else "No additional factors"
            prob_explanation = f"Probability of {probability:.1f}% based on {factor_str}"

        # Confidence explanation
        conf_explanation = None
        if confidence is not None:
            if isinstance(confidence_explanation, str) and confidence_explanation:
                conf_explanation = confidence_explanation
            else:
                driver_strs = []
                for d in confidence_drivers[:3]:
                    if isinstance(d, dict):
                        driver_strs.append(d.get("detail", str(d)))
                    else:
                        driver_strs.append(str(d))
                conf_explanation = f"Confidence level {confidence:.1f}% | Drivers: {'; '.join(driver_strs) if driver_strs else 'Standard evaluation'}"

        # Scanner explanation
        scanner_explanation = None
        scanner_labels = {"pcr", "oi_buildup", "gamma", "max_pain", "vwap", "volume", "breakout", "trend", "momentum"}
        scanner_reasons = [r for r in institutional_reasons if isinstance(r, dict) and r.get("label", "").lower() in scanner_labels]
        if scanner_reasons:
            passed = sum(1 for r in scanner_reasons if r.get("passed"))
            scanner_explanation = f"{passed}/{len(scanner_reasons)} scanner conditions met (agreement: {scanner_agreement or 'N/A'})"
        elif scanner_score is not None:
            scanner_explanation = f"Scanner score: {scanner_score:.1f} (agreement: {scanner_agreement or 'N/A'})"

        # Risk explanation
        risk_explanation = None
        if risk_status == "PASS":
            risk_explanation = "All risk checks passed"
        elif risk_status == "FAIL":
            risk_explanation = rejection_reason or "Risk check failed"

        # Liquidity explanation (WORKSTREAM 2 — backend-owned, never frontend-derived)
        liquidity_explanation = None
        liquidity_status = decision.get("liquidity", "--")
        adaptive_status = decision.get("adaptive", "--")
        if str(liquidity_status).upper() == "PASS":
            liquidity_explanation = "Liquidity check passed — adequate depth and spreads"
        elif str(liquidity_status).upper() == "FAIL":
            liquidity_explanation = (
                decision.get("rejectionReason")
                or "Liquidity check failed — insufficient depth or wide spreads"
            )
        elif str(adaptive_status).upper() == "PASS":
            liquidity_explanation = "Liquidity validated by adaptive filter"
        elif str(adaptive_status).upper() == "FAIL":
            liquidity_explanation = "Liquidity rejected by adaptive filter"
        else:
            liquidity_explanation = None

        # Execution explanation
        execution_explanation = None
        exec_status = decision.get("executionStatus", "--")
        if exec_status in ("ORDER SUBMITTED", "POSITION OPEN"):
            execution_explanation = f"Execution: {exec_status}"
        elif rejected_by:
            execution_explanation = f"Blocked by {rejected_by}"

        return {
            "explanation": decision_summary if isinstance(decision_summary, str) else str(decision_summary),
            "probability_explanation": prob_explanation,
            "confidence_explanation": conf_explanation,
            "scanner_explanation": scanner_explanation,
            "risk_explanation": risk_explanation,
            "liquidity_explanation": liquidity_explanation,
            "execution_explanation": execution_explanation,
            "feature_importance": feature_importance if isinstance(feature_importance, dict) else None,
            "prediction_trace": prediction_trace if isinstance(prediction_trace, dict) else None,
            "reasons": [r.get("label") if isinstance(r, dict) else str(r) for r in institutional_reasons],
            "model_version": model_version,
            "timestamp": decision.get("lastUpdated") or decision.get("signalTimestamp"),
            "state": decision.get("state"),
            "action": action,
            "probability": probability,
            "confidence": confidence,
            "risk": risk_status,
            "rejected_by": rejected_by,
            "rejection_reason": rejection_reason,
            # ── WS2 — Enriched backend-owned reasoning ──
            "strategy": strategy_name,
            "pattern": pattern,
            "regime": regime,
            "recommendation": recommendation,
            "scanner_agreement": scanner_agreement,
            "confidence_drivers": confidence_drivers,
            "historical_accuracy": historical_accuracy,
            "strategy_statistics": strategy_statistics,
        }

    def _normalize_payload(self, payload: Any) -> dict[str, Any]:
        if isinstance(payload, dict):
            return payload
        if is_dataclass(payload):
            return asdict(payload)
        if hasattr(payload, "__dict__"):
            return dict(payload.__dict__)
        return {k: getattr(payload, k) for k in dir(payload) if not k.startswith("_") and not callable(getattr(payload, k))}

    def _payload_id(self, payload: dict[str, Any]) -> str:
        return (
            payload.get("prediction_id")
            or payload.get("model_id")
            or payload.get("symbol")
            or payload.get("id")
            or "unknown"
        )
