from __future__ import annotations

from typing import Any


class ScannerMetrics:
    """Compute scanner-specific performance metrics."""

    def evaluate(self, outcomes: list[dict[str, Any]]) -> dict[str, Any]:
        if not outcomes:
            return {"scanner_count": 0, "scanner_accuracy": {}, "avg_scanner_confidence": 0.0}

        grouped: dict[str, list[dict[str, Any]]] = {}
        for outcome in outcomes:
            scanner = str(outcome.get("scanner") or "UNKNOWN")
            grouped.setdefault(scanner, []).append(outcome)

        scanner_accuracy: dict[str, float] = {}
        for scanner, items in grouped.items():
            accuracy = sum(1 for item in items if str(item.get("outcome") or "").upper() == "UP") / len(items)
            scanner_accuracy[scanner] = accuracy

        avg_confidence = sum(float(item.get("predicted_probability", 0.0)) for item in outcomes) / len(outcomes)
        return {
            "scanner_count": len(grouped),
            "scanner_accuracy": scanner_accuracy,
            "avg_scanner_confidence": avg_confidence,
        }
