"""Unit tests for the Phase 2 engine contract state machine."""

import pytest

from backend_v2.layer15_governance.engine_contract import (
    EngineContract,
    EngineState,
    assert_valid_transition,
)


class _DummyEngine(EngineContract):
    """Minimal concrete engine for testing the contract."""

    def initialize(self):
        self._transition(EngineState.READY)

    def health(self):
        return {"status": "OK"}


def test_initial_state_is_created():
    eng = _DummyEngine()
    assert eng.state == EngineState.CREATED


def test_valid_transition_created_to_ready():
    assert_valid_transition(EngineState.CREATED, EngineState.READY)


def test_invalid_transition_raises():
    # CREATED -> RUNNING is not allowed.
    with pytest.raises(ValueError):
        assert_valid_transition(EngineState.CREATED, EngineState.RUNNING)


def test_initialize_moves_to_ready():
    eng = _DummyEngine()
    eng.initialize()
    assert eng.state == EngineState.READY


def test_start_moves_to_running():
    eng = _DummyEngine()
    eng.initialize()
    eng.start()
    assert eng.state == EngineState.RUNNING


def test_stop_moves_to_stopped():
    eng = _DummyEngine()
    eng.initialize()
    eng.start()
    eng.stop()
    assert eng.state == EngineState.STOPPED


def test_dispose_sets_stopped():
    eng = _DummyEngine()
    eng.initialize()
    eng.start()
    eng.dispose()
    assert eng.state == EngineState.STOPPED


def test_health_passthrough():
    eng = _DummyEngine()
    assert eng.health() == {"status": "OK"}


def test_process_default_noop():
    eng = _DummyEngine()
    assert eng.process({"symbol": "NIFTY"}) is None


def test_describe_shape():
    eng = _DummyEngine()
    info = eng.describe()
    assert info["engine_id"] == ""
    assert info["state"] == EngineState.CREATED.value


def test_engine_id_and_layer_attributes():
    eng = _DummyEngine()
    eng.engine_id = "ENG.FEATURE"
    eng.layer = "layer4_features"
    assert eng.engine_id == "ENG.FEATURE"
    assert eng.layer == "layer4_features"
