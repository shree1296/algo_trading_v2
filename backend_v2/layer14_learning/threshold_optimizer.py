from __future__ import annotations
import logging

from typing import Any


logger = logging.getLogger(__name__)
class ThresholdOptimizer:
    """Recommend new thresholds without applying them directly."""

    def recommend(self, analytics: dict[str, Any], patterns: list[dict[str, Any]]) -> dict[str, Any]:
        base_probability = analytics.get("probability_threshold", 0.5) if isinstance(analytics, dict) else 0.5
        base_confidence = analytics.get("confidence_threshold", 0.7) if isinstance(analytics, dict) else 0.7
        base_scanner = analytics.get("scanner_threshold", 0.5) if isinstance(analytics, dict) else 0.5
        base_risk = analytics.get("risk_threshold", 0.2) if isinstance(analytics, dict) else 0.2

        # Incorporate discovered pattern confidence into threshold adjustment.
        # patterns items are expected to contain optional `confidence` (float-like).
        pattern_list = patterns if isinstance(patterns, list) else []
        pattern_count = len(pattern_list)

        avg_confidence = (
            sum((p.get("confidence", 0) or 0) for p in pattern_list) / pattern_count
            if pattern_count
            else 0
        )

        # Incorporate support count + average PnL (if provided) to avoid
        # treating a high-confidence/low-evidence pattern the same as
        # a high-confidence/high-support one.
        #
        # Expected optional fields on each pattern:
        # - confidence: float-like
        # - support_count / support: int-like
        # - average_pnl / avg_pnl: float-like (economic quality)
        support_values = []
        pnl_values = []
        for p in pattern_list:
            support = p.get("support_count", p.get("support"))
            if support is not None:
                try:
                    support_values.append(float(support))
                except Exception:
                    logger.exception("P3-1: suppressed exception in threshold_optimizer.py:43 function=<module>")

            pnl = p.get("average_pnl", p.get("avg_pnl"))
            if pnl is not None:
                try:
                    pnl_values.append(float(pnl))
                except Exception:
                    logger.exception("P3-1: suppressed exception in threshold_optimizer.py:50 function=<module>")

        avg_support = (
            sum(support_values) / len(support_values)
            if support_values
            else 0
        )

        avg_pnl = (
            sum(pnl_values) / len(pnl_values)
            if pnl_values
            else 0
        )

        # Normalize to a small 0..1-ish range to keep adjustments stable.
        # - support: logistic-like saturation around moderate counts
        # - pnl: sigmoid-like based on sign/magnitude
        support_factor = 1.0 / (1.0 + (1.0 / (1.0 + avg_support)) if avg_support > 0 else 1.0)
        # safer: map pnl through tanh to [-1,1]
        pnl_factor = (float(avg_pnl) / (1.0 + abs(float(avg_pnl)))) if pnl_values else 0.0

        # Confidence is the primary driver; support/economic quality add small
        # improvements only when available.
        adjustment_components = [
            avg_confidence * 0.10,
            support_factor * 0.03,
            (max(0.0, pnl_factor) * 0.03),
        ]
        adjustment = min(0.1, sum(adjustment_components))

        return {
            "probability_threshold": min(1.0, max(0.0, float(base_probability) + adjustment)),
            "confidence_threshold": min(1.0, max(0.0, float(base_confidence) + adjustment)),
            "scanner_threshold": min(1.0, max(0.0, float(base_scanner) + adjustment)),
            "risk_threshold": min(1.0, max(0.0, float(base_risk) + adjustment)),
        }

