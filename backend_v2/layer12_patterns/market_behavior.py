from __future__ import annotations

from typing import Any


class MarketBehavior:
    """Summarize market rhythm and behavior clusters without changing trading logic."""

    def evaluate(self, records: list[dict[str, Any]]) -> dict[str, Any]:
        if not records:
            return {
                "trend_behavior": 0.0,
                "range_behavior": 0.0,
                "volatility_clusters": [],
                "expiry_behavior": [],
                "opening_behavior": [],
                "closing_behavior": [],
                "lunch_behavior": [],
                "gap_statistics": {},
                "market_rhythm": {},
            }

        trend_count = sum(1 for record in records if record.get("regime") == "TREND")
        range_count = sum(1 for record in records if record.get("regime") == "RANGE")
        pnl_values = [float(record.get("pnl", 0.0)) for record in records]
        return {
            "trend_behavior": round(trend_count / len(records), 3),
            "range_behavior": round(range_count / len(records), 3),
            "volatility_clusters": ["TREND", "RANGE"],
            "expiry_behavior": [record.get("regime") for record in records if record.get("regime")],
            "opening_behavior": [record.get("scanner") for record in records if record.get("scanner")],
            "closing_behavior": [record.get("scanner") for record in records if record.get("scanner")],
            "lunch_behavior": [record.get("scanner") for record in records if record.get("scanner")],
            "gap_statistics": {"average_pnl": round(sum(pnl_values) / len(pnl_values), 3) if pnl_values else 0.0},
            "market_rhythm": {"observation_count": len(records)},
        }
