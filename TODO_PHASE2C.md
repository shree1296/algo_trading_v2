# TODO_PHASE2C.md — Decision Lifecycle / Outcome Architecture Remediation Validation

Status tracking for the Phase 2C remediation gate (B1 → B4 → B6).

## Scope
- B1 = DecisionTrace ↔ live lifecycle trace JOIN (FREEZE — already PASS)
- B4 = Learning Dataset Runtime Wiring (add REQUIRED test coverage)
- B6 = OutcomeRuntime Lifecycle/Event Registration (correct stale test; add production-wiring verification)
- B5 = Learning expansion / Pattern Discovery / Adaptive Learning / Meta AI / Portfolio / frontend learning = **BLOCKED**

## Strict Change Boundary
- NO production changes authorized except the already-applied lifecycle indentation fix.
- Allowed: test files + corrective stale-test edits + documentation.

---

## Tasks

### PHASE A — Remediation Gate
- [x] Record B1 baseline (26 existing tests) — `test_phase2c_b1_full_chain.py`, `test_phase2c_decisiontrace_live_join.py`
- [x] Create `backend_v2/tests/test_phase2c_b4_learning_dataset_runtime.py`
  - [x] T1 Runtime reachability (event path → builder → persistence)
  - [x] T2 Authoritative persisted prediction used (no reconstruction)
  - [x] T3 Lineage preservation (trace_id / execution_identity / prediction_id distinct)
  - [x] T4 Duplicate event → no duplicate row
  - [x] T5 Restart / replay idempotency (persisted LEARNED is authoritative)
  - [x] T6 No duplicate artifacts across all deliveries
  - [x] T7 No fabricated reconstruction (guard test)
- [x] Correct stale B6 test `test_runtime_subscribes_to_events` in `test_layer10_outcomes.py` (assert actual OutcomeRuntime contract)
- [x] Add B6 production-wiring verification test (`test_phase2c_b6_outcome_runtime_wiring.py`) — lifecycle instantiates+initializes+registers; final-lifecycle subs active; PROBABILITY_UPDATED_EVENT handled by CurrentDecisionService/SignalManager

### PHASE A — Execute
- [x] Run B1 tests (26 baseline) — PASS
- [x] Run new B4 tests — PASS (7 tests)
- [x] Run corrected B6 tests + lifecycle verification — PASS (2 wiring tests + corrected `test_layer10_outcomes.py`)

### PHASE B — Regression
- [x] Phase 2B DecisionTrace tests — PASS
- [x] Phase 2C B1/full-chain tests — PASS
- [x] Layer 8 tests — PASS
- [x] Layer 10 tests — PASS
- [x] Layer 19 capital tests — PASS
- [x] Learning tests — PASS
- [x] Execution tests — 1 env-dependent failure (live broker/market), not a logic regression
- [x] Governance suite — PASS (43 passed)
- [x] governance_runner — exit code 0

### Documentation
- [x] Update `PHASE2C_STATUS.md` (evidence-based B1/B4/B6 = PASS, B5 = BLOCKED)
- [x] Update `TODO_PHASE2C.md` with completed status
- [x] Produce Phase 2C Remediation Validation Report

## Final Gate
- B1 = PASS (DecisionTrace ↔ live trace join, live path)
- B4 = PASS (LearningDatasetBuilder runtime path wired + tested)
- B6 = PASS (OutcomeRuntime registered + initialized in lifecycle; correct event subscriptions)
- B5 = BLOCKED (Learning expansion / Pattern Discovery / Adaptive Learning)

## STOP CONDITION
STOP after B1 validation, B4 tests, B6 tests, regression, documentation, final report.
Do NOT proceed to B5 or any downstream learning intelligence.

---

## B5 FORENSIC AUDIT — COMPLETE (NO IMPLEMENTATION)

- [x] Produce `PHASE2C_B5_LEARNING_CONSUMPTION_AUDIT.md`.
- [x] Trace Outcome → Prediction → LearningDatasetBuilder → dataset persistence.
- [x] Verify DecisionTrace is absent from builder input, learning row, and retrieval boundary.
- [x] Verify Layer 14 separately consumes analytics/patterns rather than canonical decision evidence.
- [x] Reassess B3 as PARTIAL: Outcome has `trace_id` / `execution_identity`, but no authoritative Outcome to DecisionTrace reference/resolution.
- [x] Attempt specified test suites without changing tests; record broken Python/pytest environment.

**Gate:** B5 = **OPEN / REMEDIATION REQUIRED** (B5-A, B5-D, B5-E).  
**Next gate:** B5 architecture review / remediation design. Do not implement until explicitly approved.
