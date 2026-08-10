# PHASE 2B.4 — CAP-003 GOVERNANCE & BACKEND CLOSURE REPORT

Date: Phase 2B.4 handoff

## 1. Disposition (OPTION C2 — CONFIRMED)

- **Layer 19 is the SOLE canonical capital authority.**
- Layer 8 remains the **risk authority only**.
- Layer 19 produces the typed `CapitalAllocationResult`.
- **No second mutable capital-state model.**

## 2. P0 / P1 Fixes (verified from code)

### P0 — RiskEngine Signal AttributeError (RESOLVED)
- `backend_v2/layer8_risk/risk_engine.py` **no longer references `capital_manager`**
  anywhere (rg scan returned zero matches).
- `_extract_trace_id()` static helper branches on `isinstance(payload, dict)`:
  uses `.get("trace_id")` for dicts and `getattr(payload, "trace_id", None)`
  for `Signal` objects. The `Signal` contract defines `trace_id: str | None`.
- `evaluate()` branches on `isinstance(payload, dict)` throughout, so a
  `Signal` object is never `.get()`-ed as a dict.

### P1 — Layer 8 lifecycle status gap (RESOLVED)
- `risk_engine.py`/lifecycle: `_bootstrap_layer8` registers
  `_layer8_initialized = True` and `_layer8_staged = True`, so
  `result["layer8"]["status"]` reports `READY`.
- `risk_manager` registration is intentionally in `_wire_layer5_pipeline`
  (a `layer5_wire` step that runs after layer8/layer9 bootstrap) because
  `RiskManager` requires `position_manager` (Layer 9) — a consumer-wiring
  concern, not a Layer 8 bootstrap concern.

## 3. Single Capital Ownership (DI + runtime)

| Concern | Owner | Evidence |
|---|---|---|
| `capital_manager` DI key | **Layer 19** `CapitalManager` | `dependencies.py` lines resolving from `layer19_capital.capital_manager`; `lifecycle.py` bootstraps L19 `CapitalManager`; `lifecycle.py:647` documents L8 capital/position_sizer keys are guarded |
| `position_size` / qty | **Layer 19** `PositionSizer.size` | canonical quantity owner (notional clamped to exposure ceiling in `capital_engine.allocate`) |
| `capital_required` / exposure | **Layer 19** `CapitalAllocator` + `CapitalEngine` | typed `CapitalAllocationResult`; never fabricates (`None` + non-SUCCESS when inputs unavailable) |
| capital competition | **Layer 19** `CapitalCompetition` | EV-first greedy allocation |
| portfolio constraints / risk budget | **Layer 19** | `max_exposure_pct`, `max_per_sector_pct`, `max_per_trade_pct` |

## 4. Deprecated Legacy Capital Modules (4, retention-only)

All carry `[DEPRECATED] NON-LIVE / ORPHANED` module headers. **No live DI
registration.** No live consumer in the producer lifecycle.

- `backend_v2/layer8_risk/capital_manager.py` — orphaned L8 capital accounting stub
- `backend_v2/layer8_risk/position_sizer.py` — orphaned empty L8 stub (no sizing math)
- `backend_v2/layer8_risk/risk_runtime.py` — orphaned runtime wrapper (broken constructor)
- `backend_v2/layer19_capital/capital_orchestrator.py` — orphaned orchestrator (CAP-003 shadow-capital hazard)

Retained in-tree temporarily for compatibility/audit/history. Deletion deferred.

## 5. Capital Event Contract Reconciliation

- `validation_models.py`: `LAYER_DEFINITIONS[Layer 19]` service_key →
  `capital_engine`; `API_DEFINITIONS[/api/v2/portfolio/capital]` →
  `expected_eventbus_event: None`; `OWNERSHIP_DEFINITIONS` capital refs →
  `event: None`. No `CAPITAL_ALLOCATED_EVENT`/`CAPITAL_REJECTED_EVENT` remain (except a documenting comment).
- `current_decision_service.py`: `_on_capital_allocated` / `_on_capital_rejected`
  are **DISPLAY-ONLY optional-event subscribers**. Their publishers
  (capital_orchestrator) are dead → never fired. Classified, no redesign.

## 6. Validator Enforcement (strengthened)

- `governance/validators/capital_ownership_validator.py` (CAP-001/002, CAP-003):
  1. Layer 8 cannot be a live capital DI owner.
  2. Layer 8 cannot register `capital_manager` or `position_sizer` as a live key.
  3. `capital_orchestrator` cannot be a registered authority.
  4. `RiskRuntime` cannot be live-wired.
  5. `RiskEngine` cannot be constructed with `capital_manager=`.
  6. `CAPITAL_ALLOCATED_EVENT`/`CAPITAL_REJECTED_EVENT` cannot become an execution gate.
  7. No `overwrite=True` forcing of legacy capital keys.

## 7. Test Status

| Suite | Result |
|---|---|
| `test_phase2b4_cap003_enforcement.py` | PASS (9) |
| `test_layer19_capital.py` + `test_layer8_risk.py` + `priority6_failure/test_capital_portfolio_failures.py` | PASS (13) |
| Governance suite (`governance/tests`) | PASS (43) |
| `scripts/run_governance_gate.py` | exit code 0 |

- Fixed stale `test_capital_manager_saves_plan_when_valid_payload` in
  `priority6_failure/test_capital_portfolio_failures.py`: added
  `market_session`, `live_price`, `entry`, `stop_loss`, `target` so the Layer 19
  allocator reaches the SUCCESS path (never fabricating `None`).

## 8. Change Boundary

- **FROZEN (untouched):** `capital_engine`, `capital_allocator`,
  `position_sizer` (L19), `capital_competition`, `kelly_optimizer`, `ev_engine`,
  `expected_value_models`, `ev_repository`, `decision_trace`,
  `opportunity_allocator`, `capital_result`. No live capital math changed.
- **Changed (in-scope):** `risk_engine` (P0 trace_id), `lifecycle`
  (P1 `_layer8_initialized`), `risk_manager` (logger fix), two test modules +
  one priority6 test payload alignment.
- **NO frontend / API / DecisionTrace changes.**

## 9. Pre-existing / Out-of-Scope Issues (documented, NOT in this phase's boundary)

- `test_application_lifecycle.py` + `test_shutdown_lifecycle.py` fail at
  collection (ImportError for a removed legacy `archive` package). Not related
  to CAP-003.
- Full backend suite contains other pre-existing legacy failures / a hang and
  is not a clean run; does not block the CAP-003 ownership/DI closure which is
  proven via targeted + governance suites and static DI/runtime scans.

## 10. Backend Readiness Gate (Gates A–G)

- **A Capital DI ownership:** PASS — Layer 19 sole authority; no live L8/L19-orchestrator registration.
- **B Position sizing ownership:** PASS — L19 `PositionSizer.size` only live path.
- **C Typed result purity:** PASS — immutable `CapitalAllocationResult`; never fabricates.
- **D Events:** PASS — capital events are DISPLAY-ONLY; not execution gates.
- **E Validator enforcement:** PASS — CAP-003 ERROR rules + enforcement tests.
- **F Governance gate:** PASS — governance_runner exit 0.
- **G Change boundary:** PASS — live capital math frozen; deprecated modules not live-wired.

**GATE VERDICT on CAP-003 scope: PASS (backend ownership closure).**
The full-stack readiness gate is **CONDITIONAL/NOT READY** only because of
pre-existing legacy issues (removed `archive` package imports in two lifecycle
tests and unrelated full-suite breakage).

## 11. Recommended Next Step

**FRONTEND ARCHITECTURE AUDIT / CONTRACT VERIFICATION** (Phase 2B.5).
Backend ownership closure for CAP-003 is complete; the frontend must be
verified to consume the typed `CapitalAllocationResult` / canonical
`decision_state` fields rather than reconstructing capital or decision math.

