from __future__ import annotations

import json
import statistics
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend_v2.layer5_scanners.candidate_ranker import CandidateRanker
from backend_v2.layer5_scanners.scanner_enhancer import ScannerEnhancer
from backend_v2.layer5_scanners.scanner_registry import ScannerRegistry
from backend_v2.layer6_probability.confidence_engine import ConfidenceEngine
from backend_v2.layer6_probability.probability_engine import ProbabilityEngine
from backend_v2.layer6_probability.probability_registry import ProbabilityRegistry
from backend_v2.layer6_probability.scoring_engine import ScoringEngine
from backend_v2.layer7_signals.signal_engine import SignalEngine
from backend_v2.layer8_risk.risk_engine import RiskEngine
from backend_v2.layer9_execution.execution_engine import ExecutionEngine


PERFORMANCE_BUDGETS = {
    "Layer5": 20.0,
    "Layer6": 10.0,
    "Layer7": 5.0,
    "Layer8": 5.0,
    "Layer9": 10.0,
    "Pipeline": 50.0,
}


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    index = (len(ordered) - 1) * percentile
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    weight = index - lower
    return float(ordered[lower] + (ordered[upper] - ordered[lower]) * weight)


def _build_feature_vector(payload: dict[str, Any]) -> dict[str, Any]:
    features = payload.get("features") if isinstance(payload.get("features"), dict) else {}
    normalized = payload.get("normalized_features") if isinstance(payload.get("normalized_features"), dict) else {}

    vector: dict[str, Any] = dict(features)
    vector.setdefault("symbol", payload.get("symbol") or "NIFTY")
    vector.setdefault("price_acceleration", 3.2)
    vector.setdefault("volume_acceleration", 2.7)
    vector.setdefault("oi_acceleration", 1.8)
    vector.setdefault("feature_strength", 0.82)
    vector.setdefault("sentiment_score", 0.78)
    vector.setdefault("gamma_proxy", 2_500_000.0)
    vector.setdefault("spread_pct", 0.6)
    vector.setdefault("max_pain_distance", 120.0)
    vector.setdefault("pcr", 1.4)
    vector.setdefault("regime", "MOMENTUM_BULL")
    vector.setdefault("market_regime", "TRENDING")
    vector.setdefault("volatility_regime", "HIGH")
    vector.setdefault("timestamp", payload.get("timestamp") or "2026-01-01T00:00:00Z")

    mapping = {
        "PRICE_ACCELERATION": "price_acceleration",
        "VOLUME_ACCELERATION": "volume_acceleration",
        "OI_ACCELERATION": "oi_acceleration",
        "PCR": "pcr",
        "GAMMA_PROXY": "gamma_proxy",
        "MAX_PAIN_DISTANCE": "max_pain_distance",
        "SPREAD_PCT": "spread_pct",
        "LIQUIDITY_SCORE": "liquidity_score",
        "CONFIDENCE": "completeness_score",
    }
    for src_key, dst_key in mapping.items():
        if src_key in normalized:
            vector[dst_key] = normalized.get(src_key)
    return vector


def _summarize_layer_durations(trace: dict[str, Any], layer_name: str) -> list[float]:
    values: list[float] = []
    for layer in trace.get("layers", []):
        name = str(layer.get("name") or "")
        if name.startswith(layer_name):
            values.append(float(layer.get("duration_ms", 0.0) or 0.0))
    return values


def run_pipeline_trace(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = payload or {}
    symbol = str(payload.get("symbol") or "NIFTY")
    vector = _build_feature_vector(payload)
    market_data = payload.get("market_data") if isinstance(payload.get("market_data"), dict) else {}

    registry = ScannerRegistry()
    registry.initialize()
    ranker = CandidateRanker(min_score=50.0, max_candidates=5)
    enhancer = ScannerEnhancer()
    probability_engine = ProbabilityEngine(
        registry=ProbabilityRegistry(),
        scoring_engine=ScoringEngine(registry=ProbabilityRegistry(), confidence_engine=ConfidenceEngine()),
        confidence_engine=ConfidenceEngine(),
    )
    signal_engine = SignalEngine()
    risk_engine = RiskEngine()
    execution_engine = ExecutionEngine()

    layer_timings: list[dict[str, Any]] = []

    start = time.perf_counter()
    candidates: list[dict[str, Any]] = []
    for scanner_name, scanner in registry._scanners.items():
        result = scanner(vector)
        if not result:
            continue
        enhanced = enhancer.enhance_candidate(result, vector, market_data)
        candidates.append(enhanced)

    ranked = ranker.rank(candidates)
    layer5_ms = round((time.perf_counter() - start) * 1000.0, 3)
    layer_timings.append({
        "name": "Layer5",
        "status": "ok",
        "duration_ms": layer5_ms,
        "candidate_count": len(ranked),
    })

    for index, candidate in enumerate(ranked, start=1):
        probability_payload = {
            **candidate,
            "symbol": candidate.get("symbol") or vector.get("symbol") or symbol,
        }

        start = time.perf_counter()
        probability_result = probability_engine.score_candidate(probability_payload)
        layer_timings.append({
            "name": f"Layer6[{index}]",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - start) * 1000.0, 3),
            "symbol": probability_payload.get("symbol"),
        })

        start = time.perf_counter()
        signal = signal_engine.generate_signal(probability_result)
        layer_timings.append({
            "name": f"Layer7[{index}]",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - start) * 1000.0, 3),
            "symbol": getattr(signal, "symbol", None),
            "action": getattr(signal, "action", None),
        })

        start = time.perf_counter()
        risk_result = risk_engine.evaluate(signal)
        layer_timings.append({
            "name": f"Layer8[{index}]",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - start) * 1000.0, 3),
            "approved": risk_result.get("approved"),
        })

        start = time.perf_counter()
        execution_result = execution_engine.execute(signal)
        layer_timings.append({
            "name": f"Layer9[{index}]",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - start) * 1000.0, 3),
            "symbol": getattr(execution_result, "symbol", None),
            "status": getattr(execution_result, "status", None),
        })

    return {
        "status": "ok",
        "symbol": symbol,
        "layers": layer_timings,
        "candidate_count": len(ranked),
        "pipeline_total_ms": round(sum(float(layer.get("duration_ms", 0.0) or 0.0) for layer in layer_timings), 3),
        "ranked_candidates": [
            {
                "symbol": candidate.get("symbol") or symbol,
                "score": candidate.get("score"),
                "scanner_name": candidate.get("metadata", {}).get("scanner_name"),
                "pattern_boost": candidate.get("pattern_boost"),
            }
            for candidate in ranked
        ],
    }


def run_pipeline_benchmark(iterations: int = 25, artifact_dir: str | Path | None = None, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    iterations = max(1, int(iterations))
    repo_root = Path(__file__).resolve().parents[2]
    if artifact_dir is None:
        artifact_dir = repo_root / "reports" / "performance"
    else:
        artifact_dir = Path(artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)

    traces: list[dict[str, Any]] = []
    for index in range(iterations):
        trace = run_pipeline_trace(payload=payload)
        trace["iteration"] = index + 1
        traces.append(trace)

    layer_metrics = {}
    for layer_name in ("Layer5", "Layer6", "Layer7", "Layer8", "Layer9"):
        values = []
        for trace in traces:
            values.extend(_summarize_layer_durations(trace, layer_name))
        layer_metrics[layer_name] = values

    layer5_values = layer_metrics["Layer5"]
    layer6_values = layer_metrics["Layer6"]
    layer7_values = layer_metrics["Layer7"]
    layer8_values = layer_metrics["Layer8"]
    layer9_values = layer_metrics["Layer9"]
    pipeline_values = [float(trace.get("pipeline_total_ms", 0.0) or 0.0) for trace in traces]

    def _build_summary(values: list[float]) -> dict[str, float]:
        if not values:
            return {"avg": 0.0, "median": 0.0, "p95": 0.0, "max": 0.0}
        return {
            "avg": round(statistics.mean(values), 3),
            "median": round(statistics.median(values), 3),
            "p95": round(_percentile(values, 0.95), 3),
            "max": round(max(values), 3),
        }

    summary = {
        "layer5_avg": round(statistics.mean(layer5_values), 3),
        "layer6_avg": round(statistics.mean(layer6_values), 3),
        "layer7_avg": round(statistics.mean(layer7_values), 3),
        "layer8_avg": round(statistics.mean(layer8_values), 3),
        "layer9_avg": round(statistics.mean(layer9_values), 3),
        "pipeline_avg": round(statistics.mean(pipeline_values), 3),
        "pipeline_p95": round(_percentile(pipeline_values, 0.95), 3),
        "pipeline_median": round(statistics.median(pipeline_values), 3),
        "pipeline_max": round(max(pipeline_values), 3),
    }

    if summary["layer5_avg"] > PERFORMANCE_BUDGETS["Layer5"]:
        raise RuntimeError(f"Layer5 benchmark exceeded budget: {summary['layer5_avg']} > {PERFORMANCE_BUDGETS['Layer5']}")
    if summary["layer6_avg"] > PERFORMANCE_BUDGETS["Layer6"]:
        raise RuntimeError(f"Layer6 benchmark exceeded budget: {summary['layer6_avg']} > {PERFORMANCE_BUDGETS['Layer6']}")
    if summary["layer7_avg"] > PERFORMANCE_BUDGETS["Layer7"]:
        raise RuntimeError(f"Layer7 benchmark exceeded budget: {summary['layer7_avg']} > {PERFORMANCE_BUDGETS['Layer7']}")
    if summary["layer8_avg"] > PERFORMANCE_BUDGETS["Layer8"]:
        raise RuntimeError(f"Layer8 benchmark exceeded budget: {summary['layer8_avg']} > {PERFORMANCE_BUDGETS['Layer8']}")
    if summary["layer9_avg"] > PERFORMANCE_BUDGETS["Layer9"]:
        raise RuntimeError(f"Layer9 benchmark exceeded budget: {summary['layer9_avg']} > {PERFORMANCE_BUDGETS['Layer9']}")
    if summary["pipeline_avg"] > PERFORMANCE_BUDGETS["Pipeline"]:
        raise RuntimeError(f"Pipeline benchmark exceeded budget: {summary['pipeline_avg']} > {PERFORMANCE_BUDGETS['Pipeline']}")

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")
    try:
        git_commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=repo_root, text=True).strip()
    except Exception:
        git_commit = None

    artifact_payload = {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "git_commit": git_commit,
        "iterations": iterations,
        "summary": summary,
        "runs": [
            {
                "iteration": trace.get("iteration"),
                "symbol": trace.get("symbol"),
                "candidate_count": trace.get("candidate_count"),
                "pipeline_total_ms": trace.get("pipeline_total_ms"),
                "layer5_ms": next((float(layer.get("duration_ms", 0.0) or 0.0) for layer in trace.get("layers", []) if str(layer.get("name") or "") == "Layer5"), 0.0),
                "layer6_ms": sum(float(layer.get("duration_ms", 0.0) or 0.0) for layer in trace.get("layers", []) if str(layer.get("name") or "").startswith("Layer6")),
                "layer7_ms": sum(float(layer.get("duration_ms", 0.0) or 0.0) for layer in trace.get("layers", []) if str(layer.get("name") or "").startswith("Layer7")),
                "layer8_ms": sum(float(layer.get("duration_ms", 0.0) or 0.0) for layer in trace.get("layers", []) if str(layer.get("name") or "").startswith("Layer8")),
                "layer9_ms": sum(float(layer.get("duration_ms", 0.0) or 0.0) for layer in trace.get("layers", []) if str(layer.get("name") or "").startswith("Layer9")),
            }
            for trace in traces
        ],
    }

    artifact_path = artifact_dir / f"{timestamp}.json"
    artifact_path.write_text(json.dumps(artifact_payload, indent=2), encoding="utf-8")
    latest_path = artifact_dir / "latest.json"
    latest_path.write_text(json.dumps(artifact_payload, indent=2), encoding="utf-8")

    return {
        "status": "ok",
        "summary": summary,
        "artifact_path": str(artifact_path),
        "latest_artifact_path": str(latest_path),
    }
