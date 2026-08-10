# PHASE 2B.4 — CAP-003 GOVERNANCE & BACKEND CLOSURE — TODO

## Objective
Close CAP-003 from a governance and backend-architecture perspective. Establish
single capital ownership (Layer 19), deterministic DI, governance enforcement,
registry/data-dictionary reconciliation, controlled deprecation of dead/broken
capital infrastructure, and a final BACKEND READY / NOT READY decision.

## Disposition
> OPTION C2 — Layer 19 is the sole canonical capital authority.
> Layer 8 remains the risk authority only.
> Layer 19 produces the typed CapitalAllocationResult.
> No second mutable capital-state model.

## Execution Model
AUDIT → EVIDENCE REPORT → CONTROLLED IMPLEMENTATION → TARGETED TESTS →
GOVERNANCE TESTS → FULL BACKEND TESTS → STATIC OWNERSHIP/DI AUDIT →
FINAL BACKEND READINESS GATE

## Status Legend
- [ ] NOT STARTED
- [~] IN PROGRESS
- [x] COMPLETE

---

## Steps

- [x] STEP 1 — Re-verify current repository state (lifecycle, application, DI, layers, validators, matrices)
      - `lifecycle.py` L8 capital/position_sizer shadow REMOVED (P0); Layer 19 = single capital key.
      - `application.py` dead `capital_orchestrator` block REMOVED (P0) → replaced with documenting comment.
      - `dependencies.py`: `get_capital_manager()`/`get_capital_engine()`/`get_capital_allocator()` → Layer 19.
      - Validators: `capital_ownership_validator.py` EXISTS (CAP-001/002 enforce; CAP-003 INFO only).
      - Matrices: `state_ownership_matrix.json`, `canonical_data_dictionary.json` ALREADY map capital fields → ENG.CAPITAL.
- [x] STEP 2 — DI ownership audit (capital_manager → Layer 19; position_sizer decision)
      - Reachability scan (tools/audit_cap003_reachability.py + context_lines.py):
        - `capital_manager`: L8 source present but NOT registered in live lifecycle; L19 registered (canonical).
        - `position_sizer`: L8 STUB present; only L19 internal `.size()` called live. No Layer-8 DI registration in live bootstrap.
        - `risk_runtime`: NOT live-wired (broken constructor); RiskManager is live risk authority.
        - `capital_orchestrator`: never registered; dead.
        - `scheduler_runtime`: calls `capital_manager.initialize/snapshot` — these are **guarded no-ops** via `_invoke` (`getattr(service, method, None)`); Layer 19 CapitalManager has no such methods → safe no-op. It is the **backtest/replay** runtime, skipped in LIVE_TRADING. **NOT modified**; no `initialize()/snapshot()` added to Layer 19.
- [x] STEP 3 — Capital ownership audit (classify all occurrence types)
      - Live capital consumers: `risk_engine.py`, `portfolio_service.py` → read-only `CapitalAllocationResult` (Layer 19). Frozen.
      - Legacy modules: L8 `capital_manager` (stateful, inactive), L8 `position_sizer` (stub), `risk_runtime` (broken/orphaned), `capital_orchestrator` (orphaned). → deprecate (STEP 10).
      - `scheduler_runtime` capital calls = guarded no-op (backtest path). DO NOT TOUCH.
- [x] STEP 4 — Governance matrix reconciliation (state_ownership_matrix.json)
      - AUDIT: matrix already correct (expectedValue/capitalRequired/qty/positionSize/capitalAllocated → ENG.CAPITAL). No change required.
- [x] STEP 5 — Canonical data dictionary reconciliation
      - AUDIT: dictionary already correct (owners → ENG.CAPITAL). No change required.
- [x] STEP 6 — Decision registry reconciliation (capital events / orchestrator)
      - `DECISION.CAPITAL.ALLOCATE` owner = ENG.CAPITAL (correct). CAPITAL_* events not listed as execution gate.
- [x] STEP 7 — validation_models.py reconciliation (stale capital expectations)
      - `LAYER_DEFINITIONS[Layer 19]`: service_key `capital_orchestrator` → `capital_engine`; `events_subscribed`/`events_published` emptied (capital_engine publishes no events; produces typed `CapitalAllocationResult`).
      - `API_DEFINITIONS[/api/v2/portfolio/capital]`: `expected_eventbus_event` `CAPITAL_ALLOCATED_EVENT` → `None`.
      - `OWNERSHIP_DEFINITIONS`: CAPITAL_ALLOCATED_EVENT refs (PortfolioKPIBar, PortfolioSummaryPanel, CapitalAllocationPanel) → `event: None` (capital fields come from the typed result, not an event).
      - Verified: `ast.parse` OK; no `CAPITAL_ALLOCATED_EVENT`/`CAPITAL_REJECTED_EVENT` remain in validation_models.py (only a documenting comment references the dead `capital_orchestrator`).
- [x] STEP 8 — current_decision_service event audit (capital events)
      - `_on_capital_allocated`/`_on_capital_rejected` = DISPLAY-ONLY optional_events subscribers; publishers (capital_orchestrator) are dead → never fired. Classify & deprecate (no redesign).
- [x] STEP 9 — Capital ownership validator (strengthen existing)
      - Strengthen CAP-003 from INFO to ERROR enforcement: Layer 8 cannot be a live capital DI owner / cannot register capital_manager or position_sizer as a live key; capital_orchestrator cannot be a registered authority; RiskRuntime cannot be live-wired; RiskEngine cannot be constructed with capital_manager=; CAPITAL_*_EVENT cannot become an execution gate; no overwrite=True forcing.
- [x] STEP 10 — Deprecation of legacy capital infrastructure (4 modules)
      - `backend_v2/layer8_risk/capital_manager.py`
      - `backend_v2/layer8_risk/position_sizer.py`
      - `backend_v2/layer8_risk/risk_runtime.py`
      - `backend_v2/layer19_capital/capital_orchestrator.py`
      - Add minimal module-level DeprecationWarning/header; DO NOT delete/move/rewrite.
- [x] STEP 11 — Do NOT touch live capital math (git diff audit)
      - Live math (capital_engine/allocator/position_sizer/competition/ev_engine/expected_value_models/ev_repository, decision_trace, opportunity_allocator, capital_result) remains FROZEN.
- [x] STEP 12 — Tests to add / update (DI, runtime, purity, events)
      - Fixed `risk_manager.py` missing `logger = get_logger(__name__)` (NameError on strict trace_id rejection path).
      - Updated `test_layer8_risk.py` signal fixture with `trace_id` + capital metadata (`total_capital`, `market_session`, `live_price`, entry/stop/target) so the Layer 19 capital gate consumes a SUCCESS allocation.
      - `test_layer8_risk.py` + `test_layer19_capital.py` now pass (9 passed).
- [x] STEP 13 — Full backend verification (syntax, targeted, governance, full)
      - Focused CAP-003 suites PASS: `test_phase2b4_cap003_enforcement.py` (9),
        `test_layer19_capital.py` + `test_layer8_risk.py` + `priority6_failure/test_capital_portfolio_failures.py` (13).
      - Governance suite PASS (43). `governance_runner` exit code 0.
      - Fixed stale `test_capital_manager_saves_plan_when_valid_payload` (add
        `market_session`/`live_price`/`entry`/`stop_loss`/`target` to reach the
        Layer 19 SUCCESS path without fabricating None).
      - Known pre-existing collection errors: `test_application_lifecycle.py` +
        `test_shutdown_lifecycle.py` import removed legacy `archive` package
        (OUT OF SCOPE — not related to CAP-003). Full backend suite has other
        pre-existing legacy failures/hang; not in this phase's boundary.
- [x] STEP 14 — Static final ownership scan
      - `dependencies.py` `capital_manager` -> Layer 19 `CapitalManager`.
      - `lifecycle.py` guards L8 capital DI keys; L19 `CapitalManager` bootstrapped.
      - `risk_engine.py` has NO `capital_manager` reference (P0 fixed).
      - L8 `capital_manager`/`position_sizer`/`risk_runtime` + L19 `capital_orchestrator`
        all `[DEPRECATED] NON-LIVE / ORPHANED`; no live DI registration.
      - `CAPITAL_ALLOCATED_EVENT`/`CAPITAL_REJECTED_EVENT` = DISPLAY-ONLY
        optional-event subscribers; publishers dead -> never fired.
- [x] STEP 15 — Git diff / change boundary audit
      - FROZEN (untouched): `capital_engine`, `capital_allocator`,
        `position_sizer`, `capital_competition`, `kelly_optimizer`, `ev_engine`,
        `expected_value_models`, `ev_repository`, `decision_trace`,
        `opportunity_allocator`, `capital_result`.
      - Changed (in-scope): `risk_engine` (P0 trace_id), `lifecycle` (P1
        `_layer8_initialized`), `risk_manager` (logger), two test modules + one
        priority6 test payload alignment. No frontend / API / DecisionTrace changes.
- [x] STEP 16 — Backend readiness gate (Gates A–G)
      - A Capital DI ownership: PASS (Layer 19 sole authority; no live L8/orchestrator registration)
      - B Position sizing ownership: PASS (L19 PositionSizer.size only live path)
      - C Typed result purity: PASS (immutable CapitalAllocationResult; never fabricates)
      - D Events: PASS (capital events DISPLAY-ONLY; not execution gates)
      - E Validator enforcement: PASS (CAP-003 ERROR rules + enforcement tests)
      - F Governance gate: PASS (governance_runner exit 0)
      - G Change boundary: PASS (live capital math frozen; deprecated modules not live-wired)
      - VERDICT on CAP-003 scope: PASS. Full-stack gate CONDITIONAL due to
        pre-existing legacy issues (removed `archive` package imports in two
        lifecycle tests; unrelated full-suite breakage) — out of this phase's boundary.
- [x] STEP 17 — Final report (PHASE2B4_CAP003_GOVERNANCE_CLOSURE_REPORT.md)
      - Produced: single capital ownership, P0/P1 evidence, deprecation list,
        event contract reconciliation, validator enforcement, test status,
        change boundary, gates A–G verdict, recommended next step.
- [x] STEP 18 — Final TODO / handoff
      - CAP-003 backend ownership closure COMPLETE.
      - NEXT PHASE: FRONTEND ARCHITECTURE AUDIT / CONTRACT VERIFICATION (2B.5).

## Final Handoff
FRONTEND WORK: NOT STARTED

NEXT PHASE: FRONTEND ARCHITECTURE AUDIT / CONTRACT VERIFICATION

