import json
import time
from pathlib import Path

from backend_v2.core.event_bus import event_bus
from backend_v2.core.lifecycle import LifecycleManager


def _load_vector(name: str = "bullish") -> dict:
    base = Path(__file__).resolve().parent / "replay_vectors"
    p = base / f"{name}.json"
    if not p.exists():
        # fallback to inline short vector
        return {
            "symbol": "NIFTY",
            "timestamp": "2026-07-10T12:00:00",
            "features": {
                "symbol": "NIFTY",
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
            },
            "market_data": {"volume": 120000, "oi": 250000, "iv": 15},
        }
    return json.loads(p.read_text())


def test_deterministic_replay_end_to_end(monkeypatch):
    """End-to-end deterministic replay test using real Probability/Signal engines.

    - Boots LifecycleManager (which selects MockMarketFeed via config)
    - Forces all scanners except `momentum_burst` to return None and sets
      `momentum_burst` to return a deterministic candidate.
    - Publishes fixed feature vector and asserts event progression.
    """

    # Bootstrap runtime with MOCK market mode
    monkeypatch.setenv("MARKET_MODE", "MOCK")

    lm = LifecycleManager()
    lm.bootstrap()

    scanner_manager = lm.service_registry.get("scanner_manager")
    assert scanner_manager is not None

    # Replace scanners: only 'momentum_burst' returns a candidate
    registry = getattr(scanner_manager, "registry", None)
    assert registry is not None
    scanners = getattr(registry, "_scanners", None)
    assert isinstance(scanners, dict)

    deterministic_candidate = {
        "symbol": "NIFTY",
        "scanner": "momentum_burst",
        "score": 92,
        "metadata": {},
    }

    def _make_scanner_return(value):
        def _scanner(_vector):
            return value

        return _scanner

    for name in list(scanners.keys()):
        if name == "momentum_burst":
            scanners[name] = _make_scanner_return(deterministic_candidate)
        else:
            scanners[name] = _make_scanner_return(None)

    received = {evt: [] for evt in [
        "SCANNER_CANDIDATE_EVENT",
        "PROBABILITY_UPDATED_EVENT",
        "SIGNAL_GENERATED_EVENT",
        "RISK_APPROVED_EVENT",
        "EXECUTION_CREATED_EVENT",
        "ORDER_EXECUTED_EVENT",
    ]}

    def _collector(evt):
        def _c(payload):
            received[evt].append(payload)

        return _c

    for evt in received.keys():
        event_bus.subscribe(evt, _collector(evt))

    payload = _load_vector("bullish")
    event_bus.publish_threadsafe("FEATURE_VECTOR_UPDATED_EVENT", payload)

    time.sleep(1)

    # Assertions
    assert received["SCANNER_CANDIDATE_EVENT"], "No SCANNER_CANDIDATE_EVENT captured"
    assert received["PROBABILITY_UPDATED_EVENT"], "No PROBABILITY_UPDATED_EVENT captured"
    assert received["SIGNAL_GENERATED_EVENT"], "No SIGNAL_GENERATED_EVENT captured"

    # Validate deterministic fields
    candidate = received["SCANNER_CANDIDATE_EVENT"][0]
    probability = received["PROBABILITY_UPDATED_EVENT"][0]
    signal = received["SIGNAL_GENERATED_EVENT"][0]

    assert candidate.get("symbol") == "NIFTY"
    assert probability.get("symbol") == "NIFTY"
    assert signal.get("symbol") == "NIFTY"

    # Probability should be numeric and stable (range 0-100)
    prob_val = float(probability.get("probability") or probability.get("win_probability") or 0.0)
    assert 0.0 <= prob_val <= 100.0

    # Signal should map to a known action
    sig_obj = signal.get("signal")
    action = None
    if isinstance(sig_obj, dict):
        action = sig_obj.get("action") or sig_obj.get("signal")
    else:
        action = getattr(sig_obj, "action", None) if sig_obj is not None else None

    assert action in {"BUY", "SELL", "NEUTRAL", "EXIT", "HOLD", "ROLL"}

    # If risk approved, ORDER_EXECUTED_EVENT should follow
    if received["RISK_APPROVED_EVENT"]:
        assert received["ORDER_EXECUTED_EVENT"], "Risk approved but no ORDER_EXECUTED_EVENT"
