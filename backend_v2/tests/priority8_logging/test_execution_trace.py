import time

from backend_v2.core.pipeline_logger import PipelineLogger
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.tests.test_deterministic_replay import _load_vector
from backend_v2.core.event_bus import event_bus

from .log_capture import capture_pipeline_logs, get_captured
from .log_assertions import extract_event_names


def test_execution_trace_order(monkeypatch):
    monkeypatch.setenv("MARKET_MODE", "MOCK")
    PipelineLogger.clear()
    lm = LifecycleManager()
    lm.bootstrap()

    scanner_manager = lm.service_registry.get("scanner_manager")
    registry = getattr(scanner_manager, "registry", None)
    scanners = getattr(registry, "_scanners", None)

    def _one(_v):
        return {"symbol": "NIFTY", "scanner": "momentum_burst", "score": 10}

    for k in list(scanners.keys()):
        scanners[k] = (lambda _val: (lambda _v: _val))(_one(None))

    # ensure ranker passes through candidates so downstream engines run
    scanner_manager.ranker.rank = lambda candidates: candidates

    payload = _load_vector("bullish")
    with capture_pipeline_logs() as logs:
        event_bus.publish_threadsafe("FEATURE_VECTOR_UPDATED_EVENT", payload)
        time.sleep(1)

    recs = get_captured()
    names = extract_event_names(recs)
    # ensure core ordering
    assert names.index("SCANNER_EXECUTED") < names.index("PROBABILITY_ENGINE_INVOKED")
    assert names.index("PROBABILITY_ENGINE_INVOKED") < names.index("SIGNAL_ENGINE_INVOKED")
    assert names.index("SIGNAL_ENGINE_INVOKED") < names.index("EXECUTION_COMPLETED")
