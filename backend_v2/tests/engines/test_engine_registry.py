"""Unit tests for the Phase 2 engine registry."""

from backend_v2.layer15_governance.engine_contract import EngineContract
from backend_v2.layer15_governance.engine_registry import EngineRegistry


class _DemoAdapter(EngineContract):
    def initialize(self):
        self._transition(EngineState.READY)

    def health(self):
        return {"status": "OK"}


def test_register_has_get():
    reg = EngineRegistry()
    reg.register("ENG.TEST", _DemoAdapter)
    assert reg.has("ENG.TEST")
    assert reg.get("ENG.TEST") is _DemoAdapter


def test_unregistered_get_returns_none():
    reg = EngineRegistry()
    assert reg.get("ENG.MISSING") is None
    assert reg.has("ENG.MISSING") is False


def test_ids_sorted():
    reg = EngineRegistry()
    reg.register("ENG.B", _DemoAdapter)
    reg.register("ENG.A", _DemoAdapter)
    assert reg.ids() == ["ENG.A", "ENG.B"]


def test_instantiate_wires_metadata():
    reg = EngineRegistry()
    reg.register("ENG.TEST", _DemoAdapter)
    obj = reg.instantiate("ENG.TEST")
    assert obj is not None
    assert obj.engine_id == "ENG.TEST"


def test_instantiate_missing_returns_none():
    reg = EngineRegistry()
    assert reg.instantiate("ENG.MISSING") is None


def test_canonical_ids_from_governance():
    # The governance ENGINE_CONTRACT_REGISTRY should list ENG.* canonical ids.
    reg = EngineRegistry()
    assert len(reg.canonical_ids()) > 0
    assert all(i.startswith("ENG.") for i in reg.canonical_ids())


def test_missing_adapters_reports_unregistered_canonical_ids():
    reg = EngineRegistry()
    missing = reg.missing_adapters()
    assert isinstance(missing, list)
    assert all(i.startswith("ENG.") for i in missing)
