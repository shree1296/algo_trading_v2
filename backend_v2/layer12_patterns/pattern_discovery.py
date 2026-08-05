from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any


class PatternDiscovery:
    """Discover repeating structures from outcomes and analytics without modifying models."""

    def discover(self, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        patterns: list[dict[str, Any]] = []
        grouped: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
        for record in records:
            # OutcomeEvaluator nests outcome metrics under evaluation_result
            evaluation = record.get("evaluation_result", {})

            outcome = record.get("outcome") or evaluation.get("outcome")
            expected_direction = record.get("expected_direction")

            key = (
                record.get("scanner"),
                record.get("regime"),
                outcome,
                expected_direction,
            )
            grouped[key].append(record)


        for (scanner, regime, outcome, expected_direction), items in grouped.items():
            if not items:
                continue
            pnl_values: list[float] = []
            probability_values: list[float] = []
            holding_times = [float(item.get("holding_time", 0.0)) for item in items if item.get("holding_time") is not None]

            for item in items:
                evaluation = item.get("evaluation_result", {})

                # OutcomeEvaluator stores pnl under evaluation_result.pnl_pct
                pnl = item.get("pnl")
                if pnl is None:
                    pnl = evaluation.get("pnl_pct")
                pnl_values.append(float(pnl or 0.0))

                # Probability can be under predicted_probability or probability
                prob = item.get("predicted_probability")
                if prob is None:
                    prob = item.get("probability")
                probability_values.append(float(prob or 0.0))

            patterns.append(
                {
                    "scanner": scanner,
                    "regime": regime,
                    "outcome": outcome,
                    "expected_direction": expected_direction,
                    "support_count": len(items),
                    "confidence": round(
                        sum(
                            1
                            for item in items
                            if (item.get("outcome") or item.get("evaluation_result", {}).get("outcome"))
                            == expected_direction
                        )
                        / len(items),
                        3,
                    ),
                    "frequency": len(items),
                    "last_occurrence": items[-1].get("prediction_id", "unknown"),
                    "average_pnl": round(sum(pnl_values) / len(pnl_values), 3) if pnl_values else 0.0,
                    "average_probability": round(sum(probability_values) / len(probability_values), 3) if probability_values else 0.0,
                    "average_holding_time": round(sum(holding_times) / len(holding_times), 3) if holding_times else 0.0,
                }
            )


        return sorted(patterns, key=lambda item: item["support_count"], reverse=True)
