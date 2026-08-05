from __future__ import annotations

from threading import RLock
from typing import Any


class PromotionEngine:
    """Makes final promotion decisions based on validator and canary results."""

    def __init__(self, validator, canary_evaluator) -> None:
        self._lock = RLock()
        self._validator = validator
        self._canary = canary_evaluator

    def decide(self, candidate: dict[str, Any], validation_report: dict[str, Any], canary_report: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            bench_score = float((candidate.get("benchmarks") or {}).get("score", 0.0) or 0.0)
            ok = validation_report.get("ok", False) and canary_report.get("ok", False) and bench_score >= 0.5
            return {"model_id": candidate.get("model_id"), "version_id": candidate.get("version_id"), "approved": ok, "benchmark_score": bench_score}
