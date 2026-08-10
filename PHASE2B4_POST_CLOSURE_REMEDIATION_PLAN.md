# PHASE 2B.4 — POST-CLOSURE REMEDIATION PLAN

Approved approach: **OPTION 1** — Fix P0 production bug + P1 lifecycle gap,
and align the 5 stale tests to the canonical contract.

---

## REMEDIATION SUMMARY

| Severity | File | Change | Type |
|----------|------|--------|------|
| P0 | `backend_v2/layer8_risk/risk_engine.py` | Safely extract `trace_id` for both `Signal` and `dict` inputs | Production bugfix |
| P1 | `backend_v2/core/lifecycle.py` | Register `_layer8_initialized` at end of `_bootstrap_layer8` | Production lifecycle fix |
| Test | `backend_v2/tests/test_layer8_risk.py` | Update RiskManager construction + layer8 lifecycle assertions | Test alignment |
| Test | `backend_v2/tests/test_layer19_capital.py` | Fix `capital_runtime` assertion; fix capital persistence payloads to include `live_price` | Test alignment |
| Test | `backend_v2/tests/priority6_failure/test_capital_portfolio_failures.py` | Fix capital manager payloads to include `live_price` | Test alignment |

---

## PRIORITY 1 — P0 PRODUCTION BUG

**File:** `backend_v2/layer8_risk/risk_engine.py`
**Method:** `evaluate()`

### Root cause
`evaluate()` calls:
```python
trace_id=str(payload.get("trace_id") or payload.get("decision_trace") or ""),
```
The canonical input `Signal` (from `backend_v2/core/contracts/signal.py`) is a
`@dataclass(slots=True)` with a `trace_id` attribute but **no `.get()` method**.
When the live risk path passes a `Signal` object, this raises `AttributeError`.

### Fix (smallest contract-correct)
Add a private helper that safely reads `trace_id` from either a `Signal` object
(attribute access) or a mapping (`dict`). Preserve dict contract. No trace ID
fabrication. No change to approval semantics or Layer 19.

---

## PRIORITY 2 — P1 LIFECYCLE GAP

**File:** `backend_v2/core/lifecycle.py`
**Method:** `_bootstrap_layer8`

### Root cause
`_bootstrap_layer8` ends with `self.service_registry.register("_layer8_staged", True)`
but never sets `_layer8_initialized`. `_collect_bootstrap_result()` reads
`_{layer}_initialized` to derive status, so `result["layer8"]["status"]` is
always `NOT_STARTED`.

### Fix
Set `self.service_registry.register("_layer8_initialized", True)` at the end of
`_bootstrap_layer8` (after `risk_engine` is registered). This is where the layer
is actually bootstrapped.

`risk_manager` registration stays in `_wire_layer5_pipeline` — it is a shared
pipeline dependency (requires `risk_engine`, which is only guaranteed after
`_bootstrap_layer8` AND the wiring phase). Since `bootstrap()` runs wiring too,
the test's `has("risk_manager")` assertion remains satisfied by the pipeline.

---

## PRIORITY 3 — TEST ALIGNMENT

### Test Group A — `test_layer8_risk.py`

1. `test_risk_manager_subscribes_and_publishes`
   - OLD: `RiskManager(bus=bus)` (no engine)
   - CANONICAL: `RiskManager(bus=bus, risk_engine=RiskEngine())`
   - WHY STALE: `RiskManager.__init__` now requires an injected `RiskEngine`.

2. `test_dependency_container_providers`
   - OLD: `RiskManager()` standalone
   - CANONICAL: `RiskManager(risk_engine=RiskEngine())`
   - WHY STALE: same constructor contract change.

3. `test_runtime_initialization_registers_layer8_risk_services`
   - No change needed for logic (bootstrap + risk_manager via pipeline).
   - After the P1 lifecycle fix, `result["layer8"]["status"] == "READY"` holds.
   - This test currently also uses `risk_manager` presence which now passes.

### Test Group B — `test_layer19_capital.py`

`test_lifecycle_initializes_layer19_capital_services`
   - OLD: asserts `service_registry.has("capital_runtime")`
   - CANONICAL: layer19 registers `capital_registry`, `capital_manager`,
     `capital_engine`; it does NOT register `capital_runtime`.
   - WHY STALE: lifecycle registers `capital_registry` (canonical), not
     `capital_runtime` (a lazily-created runtime). Remove the
     `capital_runtime` assertion.

### Test Group C — capital persistence (both files)

`test_capital_optimization_and_repository_persistence`
`test_capital_manager_saves_plan_when_valid_payload`

   - OLD: payloads lacked `live_price`; allocator correctly returns
     `NO_LIVE_PRICE` -> `allocated_capital = None`; tests expected `> 0`.
   - CANONICAL: `CapitalAllocator.allocate()` requires a live price
     (`live_price` / `ltp` / `spot`) to size real capital; otherwise returns
     non-SUCCESS and never fabricates.
   - WHY STALE: tests must supply a `live_price` (and entry/stop/target) so the
     engine reaches the SUCCESS path.

---

## STRICT INVARIANTS (UNCHANGED)
1. Layer 19 = sole capital authority.
2. Layer 8 = risk authority only.
3. `capital_manager` DI -> Layer 19.
4. Layer 8 `capital_manager`/`position_sizer` NOT live-wired.
5. `RiskRuntime` NOT reintroduced.
6. `CapitalOrchestrator` NOT reintroduced.
7. `capital_engine` produces typed `CapitalAllocationResult`.
8. No capital event bridge.
9. Frozen Layer 19 capital math unchanged.
10. No DecisionTrace / API / frontend changes.

## VERIFICATION (AFTER EACH FIX)
1. Focused failing test.
2. Related test module.
3. CAP-003 governance tests (`test_phase2b4_cap003_enforcement.py`).
4. Governance suite.
5. Backend suites.
6. `governance_runner`.
7. Repository-wide scans (capital_manager, position_sizer, risk_runtime,
   capital_orchestrator, CAPITAL_ALLOCATED_EVENT, CAPITAL_REJECTED_EVENT).

