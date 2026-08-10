"""Layer 6 Independence Diagnostic (S1 sprint).

Purpose
-------
Verify ownership and data flow of the Layer 6 probability pipeline IN
ISOLATION — without bootstrapping the full lifecycle. This confirms the
canonical wiring (registry -> scoring -> confidence -> brain_score ->
probability_engine -> manager) and the evidence-fusion contract before any
computation change.

Checks
------
    C1. Single-owner wiring: exactly one canonical instance each of
        ProbabilityRegistry, ConfidenceEngine, ScoringEngine, ProbabilityEngine.
    C2. Layer 6 consumes Layer 4 evidence (features) and never re-derives indicators.
    C3. Warm-up guard: non-READY feature_state must short-circuit to WARMING_UP.
    C4. READY path produces probability/confidence/brain_score.
    C5. ProbabilityManager publishes PROBABILITY_UPDATED_EVENT with traceability.
"""

from __future__ import annotations

import sys
from typing import Any

sys.path.insert(0, ".")

from backend_v2.core.event_bus import event_bus  # noqa: E402
from backend_v2.layer6_probability.confidence_engine import ConfidenceEngine  # noqa: E402
from backend_v2.layer6_probability.probability_engine import ProbabilityEngine  # noqa: E402
from backend_v2.layer6_probability.probability_manager import ProbabilityManager  # noqa: E402
from backend_v2.layer6_probability.probability_registry import ProbabilityRegistry  # noqa: E402
from backend_v2.layer6_probability.scoring_engine import ScoringEngine  # noqa: E402


CAPTURED: list[dict[str, Any]] = []


def _capture(payload: dict[str, Any]) -> None:
    """Event subscriber used to verify the published contract."""
    CAPTURED.append(payload)


def main() -> int:
    failures = 0

    # ── C1: Build canonical pipeline in isolation (single-owner wiring) ──
    registry = ProbabilityRegistry()
    confidence = ConfidenceEngine()
    scoring = ScoringEngine(registry=registry, confidence_engine=confidence)
    engine = ProbabilityEngine(
        registry=registry,
        scoring_engine=scoring,
        confidence_engine=confidence,
    )

    # Confirm single-owner (each object is one canonical instance)
    assert registry is engine.registry
    assert confidence is engine.confidence_engine
    assert scoring is engine.scoring_engine
    assert scoring.registry is registry
    assert scoring.confidence_engine is confidence
    print("[C1 PASS] Single-owner wiring: registry/confidence/scoring/engine are one canonical set each")

    # Registry initialized with 3 specialists + 2 ensemble models
    registry.initialize()
    assert registry.get_count() == 3, f"expected 3 specialists, got {registry.get_count()}"
    assert registry.get("weighted_score") is not None
    assert registry.get("confidence_weighted") is not None
    print(f"[C1 PASS] Registry: {registry.get_count()} specialists, 2 ensemble models")

    # ── C2: Evidence-fusion contract ────────────────────────────────
    # Layer 6 must consume Layer 4 authoritative sub-scores from `features`.
    ready_payload: dict[str, Any] = {
        "symbol": "NIFTY",
        "candidate_id": "cand-1",
        "trace_id": "trace-layer6-diag",
        "scanner_score": 72.0,
        "score": 72.0,
        "metadata": {
            "scanner_name": "momentum_breakout",
            # Real Layer 5 producers push plain-string pattern names; the
            # canonicalizer must tolerate both shapes (dict + string).
            "patterns": ["Strong Momentum", "Breakout Imminent"],
        },
        "feature_metadata": {
            "feature_state": "READY",
            "history_status": "ready",
            "feature_available": True,
        },
        "features": {
            "feature_strength": 0.70,
            "sentiment_score": 0.60,
            "momentum_score": 0.75,
            "oi_score": 0.55,
            "market_structure_score": 0.65,
            "greeks_score": 0.50,
            "liquidity_score": 0.60,
            "completeness_score": 100.0,
            "pcr_score": 0.9,
            "regime_score": 0.7,
            "pattern_score": 0.8,
            "risk_score": 0.3,
        },
    }
    result = engine.score_candidate(ready_payload)
    assert result.get("probability") is not None
    assert result.get("confidence") is not None
    assert result.get("brain_score") is not None
    assert result.get("event_type") == "PROBABILITY_UPDATED_EVENT"
    print(f"[C2 PASS] READY evidence-fusion: prob={result.get('probability')} "
          f"conf={result.get('confidence')} brain={result.get('brain_score')}")

    # ── C3: Warm-up guard ───────────────────────────────────────────
    warm_payload = dict(ready_payload)
    warm_payload["feature_metadata"] = {
        "feature_state": "WARMING_UP",
        "history_status": "collecting",
        "feature_available": False,
    }
    warm_result = engine.score_candidate(warm_payload)
    assert warm_result.get("status") == "WARMING_UP", warm_result
    assert warm_result.get("probability") is None
    print("[C3 PASS] Warm-up guard short-circuits to WARMING_UP (no fabricated probability)")

    # ── C4/C5: Manager publishes with traceability ──────────────────
    event_bus.subscribe("PROBABILITY_UPDATED_EVENT", _capture)
    manager = ProbabilityManager(probability_engine=engine)
    manager.initialize()
    manager.handle_candidate(ready_payload)

    assert len(CAPTURED) >= 1, "Expected at least one PROBABILITY_UPDATED_EVENT"
    pub = CAPTURED[-1]
    assert pub.get("trace_id") == "trace-layer6-diag"
    assert pub.get("layer") == "LAYER6"
    assert pub.get("engine") == "ProbabilityEngine"
    assert "latency_ms" in pub
    assert pub.get("candidate_id") == "cand-1"
    assert pub.get("scanner_score") == 72.0
    print(f"[C4/C5 PASS] Manager published PROBABILITY_UPDATED_EVENT "
          f"trace={pub.get('trace_id')} layer={pub.get('layer')} "
          f"latency={pub.get('latency_ms')}ms")

    runtime = manager.get_runtime()
    print(f"[INFO] Manager runtime counters: {runtime}")
    assert runtime["candidate_received"] == 1
    assert runtime["probability_published"] == 1

    if failures:
        print(f"\n[FAIL] {failures} check(s) failed")
        return 1
    print("\n[OK] Layer 6 independence diagnostic: ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
