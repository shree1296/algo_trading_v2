from __future__ import annotations

from datetime import datetime
from typing import Any


class PredictionTrace:
    """Create a trace of the prediction decision path."""

    def trace(self, payload: dict[str, Any]) -> dict[str, Any]:
        timestamp = self._extract_timestamp(payload)
        stages = [
            {"stage": "Tick", "timestamp": timestamp, "description": "Market tick received."},
            {"stage": "Scanner", "timestamp": timestamp, "description": "Scanner evaluated opportunity."},
            {"stage": "Probability", "timestamp": timestamp, "description": "Probability model produced a score."},
            {"stage": "Signal", "timestamp": timestamp, "description": "Signal generator created the trade signal."},
            {"stage": "Risk", "timestamp": timestamp, "description": "Risk evaluation reviewed the signal."},
            {"stage": "Execution Candidate", "timestamp": timestamp, "description": "Execution candidate prepared."},
        ]
        return {
            "path": "↓".join(stage["stage"] for stage in stages),
            "timestamps": [stage["timestamp"] for stage in stages],
            "stages": stages,
        }

    def _extract_timestamp(self, payload: dict[str, Any]) -> str:
        raw_timestamp = payload.get("timestamp")
        if isinstance(raw_timestamp, str) and raw_timestamp:
            return raw_timestamp
        return datetime.utcnow().isoformat() + "Z"
