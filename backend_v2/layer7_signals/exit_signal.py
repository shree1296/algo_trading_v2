from __future__ import annotations

from typing import Any

from backend_v2.core.contracts import Signal


class ExitSignal:
    """Generate exit-side signal actions from weakening probability and risk context."""

    def __init__(self) -> None:
        self.exit_probability_threshold = 55.0
        self.exit_confidence_threshold = 55.0
        self.iv_collapse_threshold = -0.8
        self.oi_reversal_threshold = -0.2

    def evaluate(self, payload: dict[str, Any]) -> Signal:
        metadata = payload.get("metadata") or {}
        probability = float(payload.get("win_probability") or payload.get("probability") or 0.0)
        confidence = float(payload.get("confidence") or 0.0)
        iv_change = float(metadata.get("iv_change") or 0.0)
        oi_buildup = float(metadata.get("oi_buildup") or 0.0)

        if probability < self.exit_probability_threshold or confidence < self.exit_confidence_threshold:
            return Signal(symbol=payload.get("symbol") or "UNKNOWN", action="EXIT", strength=max(0.0, min(1.0, (100.0 - probability) / 100.0)))

        if iv_change <= self.iv_collapse_threshold or oi_buildup <= self.oi_reversal_threshold:
            return Signal(symbol=payload.get("symbol") or "UNKNOWN", action="ROLL", strength=max(0.0, min(1.0, (abs(iv_change) + abs(oi_buildup)) / 4.0)))

        return Signal(symbol=payload.get("symbol") or "UNKNOWN", action="HOLD", strength=max(0.0, min(1.0, (probability + confidence) / 200.0)))
