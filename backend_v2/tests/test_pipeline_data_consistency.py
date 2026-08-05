from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Any

# ----------------------------------------------------------------------
# Ensure project root is on sys.path
# Allows:
#   python backend_v2/tests/test_pipeline_data_consistency.py
# ----------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend_v2.core.event_bus import event_bus
from backend_v2.core.lifecycle import LifecycleManager


def _build_feature_vector_payload(symbol: str = "NIFTY") -> dict[str, Any]:
    return {
        "symbol": symbol,
        "timestamp": "2026-07-10T12:00:00",
        "features": {
            "symbol": symbol,
            "price_acceleration": 1.2,
            "volume_acceleration": 1.1,
            "oi_acceleration": 1.3,
            "pcr": 0.92,
            "gamma_proxy": 1.1,
            "market_regime": "TRENDING",
        },
        "normalized_features": {
            "PRICE_ACCELERATION": 1.2,
            "VOLUME_ACCELERATION": 1.1,
            "OI_ACCELERATION": 1.3,
            "PCR": 0.92,
            "GAMMA_PROXY": 1.1,
            # Extra keys to help downstream scanners/filters if present.
            "MAX_PAIN_DISTANCE": 1.0,
            "SPREAD_PCT": 0.5,
            "LIQUIDITY_SCORE": 1.0,
            "CONFIDENCE": 1.0,
        },
        "market_data": {
            "volume": 120000,
            "oi": 250000,
            "iv": 15,
        },
    }


def _subscribe_collect(event_type: str, received: list[dict[str, Any]]):
    def _collector(payload: Any) -> None:
        if isinstance(payload, dict):
            received.append(payload)

    event_bus.subscribe(event_type, _collector)
    return _collector


def _get_single_or_any(received: list[dict[str, Any]], symbol: str) -> dict[str, Any]:
    matches = [p for p in received if p.get("symbol") == symbol]
    assert matches, f"No received payloads contain symbol={symbol}. Received={received}"
    # Deterministic tests: if more than one exists, we still validate equality across fields
    # for at least one instance.
    return matches[0]


def test_pipeline_data_consistency_event_chain() -> None:
    """Validate field consistency across the pipeline stages.

    Stages (published/captured):
      FEATURE_VECTOR_UPDATED_EVENT (trigger)
      SCANNER_CANDIDATE_EVENT
      PROBABILITY_UPDATED_EVENT
      SIGNAL_GENERATED_EVENT
      RISK_APPROVED_EVENT
      EXECUTION_CREATED_EVENT
      ORDER_EXECUTED_EVENT

    Assertions:
      - Symbol should not unexpectedly change across candidate/probability/signal/risk/execution.
      - Score propagation is validated only when the downstream payloads expose a compatible field.
      - Probability propagation is validated only when the downstream payloads expose compatible fields.

    Architectural note:
      Current implementation has two execution legs:
        - ScannerManager publishes EXECUTION_CREATED_EVENT inline.
        - ExecutionManager publishes ORDER_EXECUTED_EVENT after RISK_APPROVED_EVENT.

      This test captures BOTH execution-related events and validates symbol consistency
      without masking the architectural split.
    """

    symbol = "NIFTY"

    received_candidate: list[dict[str, Any]] = []
    received_probability: list[dict[str, Any]] = []
    received_signal: list[dict[str, Any]] = []
    received_risk: list[dict[str, Any]] = []
    received_exec_created: list[dict[str, Any]] = []
    received_order_executed: list[dict[str, Any]] = []

    c_cb = _subscribe_collect("SCANNER_CANDIDATE_EVENT", received_candidate)
    p_cb = _subscribe_collect("PROBABILITY_UPDATED_EVENT", received_probability)
    s_cb = _subscribe_collect("SIGNAL_GENERATED_EVENT", received_signal)
    r_cb = _subscribe_collect("RISK_APPROVED_EVENT", received_risk)
    e_cb = _subscribe_collect("EXECUTION_CREATED_EVENT", received_exec_created)
    o_cb = _subscribe_collect("ORDER_EXECUTED_EVENT", received_order_executed)

    try:
        lm = LifecycleManager()
        lm.bootstrap()

        # Force a deterministic single candidate so the cross-event checks are stable.
        scanner_manager = lm.service_registry.get("scanner_manager")
        assert scanner_manager is not None, "scanner_manager not registered"

        registry = getattr(scanner_manager, "registry", None)
        assert registry is not None, "ScannerManager.registry missing"
        scanners = getattr(registry, "_scanners", None)
        assert isinstance(scanners, dict), "ScannerRegistry._scanners must be a dict"

        forced_candidate = {
            "symbol": symbol,
            "scanner": "momentum_burst",
            "score": 95,
            "metadata": {},
        }

        def _make_scanner_return(value: dict | None):
            def _scanner(_vector: dict[str, Any]):
                return value

            return _scanner

        for name in list(scanners.keys()):
            if name == "momentum_burst":
                scanners[name] = _make_scanner_return(forced_candidate)
            else:
                scanners[name] = _make_scanner_return(None)

        event_bus.publish_threadsafe(
            "FEATURE_VECTOR_UPDATED_EVENT",
            _build_feature_vector_payload(symbol=symbol),
        )

        # Allow async/scheduled handlers to run.
        time.sleep(1)

        # --- Existence checks (ensures we are testing the intended chain) ---
        assert received_candidate, "No SCANNER_CANDIDATE_EVENT captured"
        assert received_probability, "No PROBABILITY_UPDATED_EVENT captured"
        assert received_signal, "No SIGNAL_GENERATED_EVENT captured"

        # Risk may be conditional on signal payload/action.
        # If risk is not emitted, execution legs should be empty as well.
        risk_present = bool(received_risk)

        # Execution event(s) are expected to exist at least on the scanner inline path.
        # ORDER_EXECUTED_EVENT depends on RISK_APPROVED_EVENT.
        exec_created_present = bool(received_exec_created)
        order_executed_present = bool(received_order_executed)

        # Symbol consistency across the chain where events exist.
        candidate = _get_single_or_any(received_candidate, symbol)
        probability = _get_single_or_any(received_probability, symbol)
        signal = _get_single_or_any(received_signal, symbol)

        assert candidate.get("symbol") == symbol
        assert probability.get("symbol") == symbol
        assert signal.get("symbol") == symbol

        if risk_present:
            risk = _get_single_or_any(received_risk, symbol)
            assert risk.get("symbol") == symbol
        else:
            # If no risk was approved, ORDER_EXECUTED_EVENT must not exist.
            assert not order_executed_present, (
                "ORDER_EXECUTED_EVENT was published even though no RISK_APPROVED_EVENT was captured; "
                "this violates the expected Layer 8 → Layer 9 dependency."
            )

        # --- Validate score propagation ---
        # Candidate score exists by design.
        candidate_score = candidate.get("score")
        assert candidate_score is not None, "SCANNER_CANDIDATE_EVENT payload missing 'score'"

        # Downstream payloads may or may not carry score. Validate only if present.
        # SIGNAL_GENERATED_EVENT payload structure is Signal contract; EXECUTION_CREATED_EVENT is inline.
        signal_score = signal.get("score")
        if signal_score is not None:
            assert signal_score == candidate_score, (
                "Signal score changed across pipeline: "
                f"candidate.score={candidate_score} signal.score={signal_score}"
            )

        # --- Validate probability propagation ---
        probability_value = probability.get("probability")
        if probability_value is not None:
            signal_probability = signal.get("probability")
            if signal_probability is not None:
                assert float(signal_probability) == float(probability_value), (
                    "Signal probability changed across pipeline: "
                    f"probability.probability={probability_value} signal.probability={signal_probability}"
                )

        # Also validate against EXECUTION_CREATED_EVENT / ORDER_EXECUTED_EVENT payload if probability is exposed.
        for exec_payload, label in (
            (received_exec_created, "EXECUTION_CREATED_EVENT"),
            (received_order_executed, "ORDER_EXECUTED_EVENT"),
        ):
            if not exec_payload:
                continue
            for p in exec_payload:
                if p.get("symbol") != symbol:
                    continue
                # Ensure symbol is consistent.
                assert p.get("symbol") == symbol
                if p.get("probability") is not None and probability_value is not None:
                    assert float(p.get("probability")) == float(probability_value), (
                        f"{label} probability changed across pipeline: "
                        f"probability.probability={probability_value} {label}.probability={p.get('probability')}"
                    )

        # --- Execution correlation ---
        # EXECUTION_CREATED_EVENT is produced inline by ScannerManager (separate path from ExecutionManager).
        if exec_created_present:
            exec_created = _get_single_or_any(received_exec_created, symbol)
            assert exec_created.get("symbol") == symbol

        # ORDER_EXECUTED_EVENT is produced by ExecutionManager after risk approval.
        if order_executed_present:
            assert risk_present, "ORDER_EXECUTED_EVENT present but RISK_APPROVED_EVENT missing"
            order_executed = _get_single_or_any(received_order_executed, symbol)
            assert order_executed.get("symbol") == symbol

        # Final: ensure we at least surfaced which leg(s) executed.
        # This is informative but still deterministic.
        assert exec_created_present or order_executed_present, (
            "No execution-related events captured (neither EXECUTION_CREATED_EVENT nor ORDER_EXECUTED_EVENT)."
        )

    finally:
        event_bus.unsubscribe("SCANNER_CANDIDATE_EVENT", c_cb)
        event_bus.unsubscribe("PROBABILITY_UPDATED_EVENT", p_cb)
        event_bus.unsubscribe("SIGNAL_GENERATED_EVENT", s_cb)
        event_bus.unsubscribe("RISK_APPROVED_EVENT", r_cb)
        event_bus.unsubscribe("EXECUTION_CREATED_EVENT", e_cb)
        event_bus.unsubscribe("ORDER_EXECUTED_EVENT", o_cb)

