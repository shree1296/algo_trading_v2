"""Smoke test the Phase 2 engine framework modules."""
import sys
sys.path.insert(0, ".")

from backend_v2.layer15_governance.engine_contract import EngineContract, EngineState, assert_valid_transition
from backend_v2.engines.engine_context import EngineContext
from backend_v2.layer15_governance.engine_registry import EngineRegistry
from backend_v2.layer15_governance.dependency_graph import DependencyGraph, DependencyCycleError
from backend_v2.engines.metrics import Metrics
from backend_v2.engines.health import HealthManager
from backend_v2.engines.circuit_breaker import CircuitBreaker, CircuitOpenError
from backend_v2.engines.scheduler import Scheduler
from backend_v2.engines.execution_coordinator import ExecutionCoordinator, PIPELINE_STAGES
from backend_v2.engines.adapters import (
    GenericAdapter, MarketAdapter, ProbabilityAdapter, RiskAdapter, ExecutionAdapter,
)

# 1. EngineContract state machine
assert_valid_transition(EngineState.CREATED, EngineState.READY)
try:
    assert_valid_transition(EngineState.CREATED, EngineState.RUNNING)
    raise SystemExit("FAIL: invalid transition allowed")
except ValueError:
    pass
print("1. engine_contract OK")

# 2. EngineContext
ctx = EngineContext(config={"a": 1}, session={"open": True})
ctx.cache_set("k", "v")
assert ctx.cache_get("k") == "v"
assert ctx.is_session_open()
print("2. engine_context OK")

# 3. EngineRegistry (reads governance engine_contract_registry.json)
reg = EngineRegistry()
print("3. engine_registry canonical ids:", len(reg.canonical_ids()))
# register a generic adapter
reg.register("ENG.FEATURE", GenericAdapter)
assert reg.has("ENG.FEATURE")
inst = reg.instantiate("ENG.FEATURE")
assert inst is not None and inst.engine_id == "ENG.FEATURE"
print("   engine_registry instantiate OK")

# 4. DependencyGraph (reads governance dependency_graph.json)
dg = DependencyGraph()
order = dg.startup_order()
print("4. dependency_graph startup order nodes:", len(order))

# 5. Metrics
m = Metrics()
m.record_latency(0.001); m.record_processing_time(0.002)
m.record_trade_result(10.0); m.record_trade_result(-5.0)
m.record_prediction(True, 0.8); m.record_prediction(False, 0.6)
s = m.summary()
assert s["trading"]["win_rate_pct"] == 50.0
print("5. metrics OK", s["trading"]["total_trades"], "trades")

# 6. Health
hm = HealthManager()
print("6. health OK (no registry -> OK)")

# 7. CircuitBreaker
cb = CircuitBreaker(name="test", failure_threshold=3, recovery_timeout=30.0)
for i in range(3):
    cb.on_failure(ValueError(f"e{i}"))
assert cb.state == "OPEN"
assert not cb.allow()
# OPEN -> (timeout) -> HALF_OPEN -> 1 success -> CLOSED
cb2 = CircuitBreaker(name="test2", failure_threshold=1, recovery_timeout=0.0)
cb2.on_failure(ValueError("boom"))
assert cb2.allow()  # triggers auto-recover to HALF_OPEN (timeout=0)
cb2.on_success()    # 1 success in HALF_OPEN -> CLOSED
assert cb2.state == "CLOSED"
cb.reset()
assert cb.state == "CLOSED"
print("7. circuit_breaker OK")

# 8. Scheduler
sch = Scheduler()
sch.add_engine("ENG.X", lambda: None, "NORMAL")
assert sch.scheduled_ids() == ["ENG.X"]
print("8. scheduler OK", sch.snapshot())

# 9. ExecutionCoordinator
coord = ExecutionCoordinator(engine_registry=reg)
res = coord.execute({"symbol": "NIFTY"})
print("9. execution_coordinator stages:", res["completed"], "completed /", res["failed"], "failed")

# 10. Adapters
ga = GenericAdapter(engine_id="ENG.X")
ga.initialize()
assert ga.health()["status"] == "OK"
ma = MarketAdapter()
out = ma.process({"symbol": "NIFTY", "ltp": 100})
assert out["tick_count"] == 1
pa = ProbabilityAdapter()
ra = RiskAdapter()
ea = ExecutionAdapter()
print("10. adapters OK")

print("\nALL PHASE 2 ENGINE SMOKE TESTS PASSED")
