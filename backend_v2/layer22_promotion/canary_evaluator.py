from __future__ import annotations

from threading import RLock
from typing import Any


class CanaryEvaluator:
    """Performs local historical replay and lightweight comparison."""

    def __init__(self, repository) -> None:
        self._lock = RLock()
        self._repo = repository

    def run_replay(self, candidate: dict[str, Any], historical_dataset: list[dict[str, Any]]) -> dict[str, Any]:
        results = []
        model_blob = candidate.get("model_blob", "")
        benchmark_score = float((candidate.get("benchmarks") or {}).get("score", 0.0) or 0.0)
        for record in historical_dataset:
            input_sig = str(sorted(record.items()))
            pred_sig = hash((input_sig, model_blob))
            results.append({"input": record, "pred_sig": pred_sig})
        summary = {"candidate_id": candidate.get("model_id"), "samples": len(results), "benchmark_score": benchmark_score}
        return {"ok": benchmark_score >= 0.5, "summary": summary, "results": results}

    def compare_to_active(self, candidate_results: dict[str, Any], active_results: dict[str, Any]) -> dict[str, Any]:
        candidate_samples = int(candidate_results.get("summary", {}).get("samples", 0) or 0)
        active_samples = int(active_results.get("summary", {}).get("samples", 0) or 0)
        benchmark_score = float(candidate_results.get("summary", {}).get("benchmark_score", 0.0) or 0.0)
        ok = candidate_samples >= max(1, active_samples) // 2 and benchmark_score >= 0.5
        return {"ok": ok, "reason": "sample_count_mismatch" if candidate_samples < max(1, active_samples) // 2 else "benchmark_insufficient" if benchmark_score < 0.5 else "ok"}
