"""Unit tests for the Phase 2 execution coordinator."""

from backend_v2.layer15_governance.engine_contract import EngineContract
from backend_v2.layer15_governance.engine_registry import EngineRegistry
from backend_v2.layer2_runtime.execution_coordinator import ExecutionCoordinator, PIPELINE_STAGES


class _FeatureAdapter(EngineContract):
    def initialize(self):
        pass

    def health(self):
        return {"status": "OK"}

    def process(self, event):
        return {"feature": "value"}


class _ScannerAdapter(EngineContract):
    def initialize(self):
        pass

    def health(self):
        return {"status": "OK"}

    def process(self, event):
        return {"candidates": []}


def test_pipeline_stages_present():
    assert "ENG.MARKET.DATA" in PIPELINE_STAGES
    assert "ENG.EXECUTION" in PIPELINE_STAGES
    assert PIPELINE_STAGES.index("ENG.FEATURE") < PIPELINE_STAGES.index("ENG.SCANNER")


def test_coordinator_default_stages():
    c = ExecutionCoordinator()
    assert c.stages() == PIPELINE_STAGES


def test_execute_with_no_registry_fails_first_stage():
    c = ExecutionCoordinator()
    result = c.execute({"symbol": "NIFTY"})
    assert result["failed"] == 1


def test_skip_stage():
    c = ExecutionCoordinator(stages=["ENG.FEATURE", "ENG.SCANNER"])
    c.skip_stage("ENG.FEATURE")

    reg = EngineRegistry()
    reg.register("ENG.FEATURE", _FeatureAdapter)
    reg.register("ENG.SCANNER", _ScannerAdapter)
    c.set_registry(reg)

    result = c.execute({"symbol": "NIFTY"})
    assert result["skipped"] == 1
    assert result["stages"][0]["skipped"] is True


def test_execute_passes_context_between_stages():
    class _Marker(EngineContract):
        def initialize(self):
            pass

        def health(self):
            return {"status": "OK"}

        def process(self, event):
            # Consumes the feature produced earlier.
            assert event.get("feature") == "value"
            return {}

    reg = EngineRegistry()
    reg.register("ENG.FEATURE", _FeatureAdapter)
    reg.register("ENG.SCANNER", _Marker)

    c = ExecutionCoordinator(stages=["ENG.FEATURE", "ENG.SCANNER"])
    c.set_registry(reg)
    result = c.execute({"symbol": "NIFTY"})
    assert result["failed"] == 0
    assert result["completed"] == 2


def test_summary_returns_stages_and_skip():
    c = ExecutionCoordinator(stages=["ENG.FEATURE"])
    c.skip_stage("ENG.FEATURE")
    s = c.summary()
    assert s["stages"] == ["ENG.FEATURE"]
    assert s["skipped_stages"] == ["ENG.FEATURE"]
