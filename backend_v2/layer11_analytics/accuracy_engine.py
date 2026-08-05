from __future__ import annotations

from typing import Any


class AccuracyEngine:
    """Compute prediction accuracy and related classification metrics."""

    def evaluate(self, outcomes: list[dict[str, Any]]) -> dict[str, Any]:
        if not outcomes:
            return {
                "accuracy": 0.0,
                "directional_accuracy": 0.0,
                "win_rate": 0.0,
                "loss_rate": 0.0,
                "precision": 0.0,
                "recall": 0.0,
                "f1": 0.0,
                "confusion_matrix": {"tp": 0, "tn": 0, "fp": 0, "fn": 0},
                "false_positive_rate": 0.0,
                "false_negative_rate": 0.0,
            }

        tp = tn = fp = fn = 0
        for outcome in outcomes:
            predicted = str(outcome.get("expected_direction") or "").upper()
            actual = str(outcome.get("outcome") or "").upper()
            if predicted == "UP" and actual == "UP":
                tp += 1
            elif predicted == "DOWN" and actual == "DOWN":
                tn += 1
            elif predicted == "UP" and actual == "DOWN":
                fp += 1
            elif predicted == "DOWN" and actual == "UP":
                fn += 1

        total = len(outcomes)
        accuracy = (tp + tn) / total if total else 0.0
        directional_accuracy = accuracy
        win_rate = tp / total if total else 0.0
        loss_rate = fn / total if total else 0.0
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        fpr = fp / (fp + tn) if (fp + tn) else 0.0
        fnr = fn / (fn + tp) if (fn + tp) else 0.0

        return {
            "accuracy": accuracy,
            "directional_accuracy": directional_accuracy,
            "win_rate": win_rate,
            "loss_rate": loss_rate,
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "confusion_matrix": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
            "false_positive_rate": fpr,
            "false_negative_rate": fnr,
        }
