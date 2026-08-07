"""Unit tests for the generic engine adapter."""

from backend_v2.engines.adapters import GenericAdapter
from backend_v2.layer15_governance.engine_contract import EngineState


def test_default_metadata():
    a = GenericAdapter(engine_id="ENG.TEST", layer="layer4_features")
    assert a.engine_id == "ENG.TEST"
    assert a.layer == "layer4_features"
    assert a.runtime_class == "compute"


def test_initialize_sets_ready():
    a = GenericAdapter()
    a.initialize()
    assert a.state == EngineState.READY
    assert a.health()["status"] == "OK"


def test_health_warning_before_initialize():
    a = GenericAdapter()
    assert a.health()["status"] == "WARNING"


def test_process_without_handler_returns_none():
    a = GenericAdapter()
    assert a.process({"symbol": "NIFTY"}) is None


def test_process_with_handler():
    a = GenericAdapter(handler=lambda event: {"handled": event.get("symbol")})
    out = a.process({"symbol": "BANKNIFTY"})
    assert out == {"handled": "BANKNIFTY"}


def test_process_with_handler_and_context():
    ctx = {"offset": 5}
    a = GenericAdapter(handler=lambda context, event: {"sum": context["offset"] + event["n"]},
                       context=ctx)
    assert a.process({"n": 10}) == {"sum": 15}
