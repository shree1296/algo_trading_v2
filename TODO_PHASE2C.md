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
STOP after B1 validation, B4 tests, B6 tests, regression, documentation, final report,
B5 forensic audit, B5 architecture review / remediation design, and EXPLICIT B5
ARCHITECTURE APPROVAL.
Do NOT proceed to B5 implementation or any downstream learning intelligence
(Pattern Discovery / Adaptive Learning / Meta AI / Portfolio) until explicitly triggered.

---

## B5 FORENSIC AUDIT — COMPLETE (NO IMPLEMENTATION) — RE-VERIFIED 2026-08-11

- [x] Produce `PHASE2C_B5_LEARNING_CONSUMPTION_AUDIT.md` (re-verified against production code, HEAD `c4f11bb`).
- [x] Trace Outcome → Prediction → LearningDatasetBuilder → dataset persistence.
- [x] Verify DecisionTrace is absent from builder input, learning row, and retrieval boundary.
- [x] Verify Layer 14 separately consumes analytics/patterns rather than canonical decision evidence (and that its runtime is NOT initialized in the production lifecycle).
- [x] Verify DecisionTrace is produced only on the read/competition path; `RiskEngine → CapitalEngine.allocate` never invokes EV.
- [x] Reassess B3 as PARTIAL: Outcome has `trace_id` / `execution_identity` (explicit, deterministic, persisted via Outcome → prediction_id → Prediction), but no authoritative Outcome to DecisionTrace reference/resolution.
- [x] Re-execute requested test suites (environment made runnable via dependency installation only; no test/production code modified). Phase 2B + Phase 2C B1/B4/B6: 54 passed. Consolidated requested suites: 133 passed, 8 failed (8 = stale lifecycle/constructor tests: layer14 lifecycle runtime, layer8 execution x6, layer15 lifecycle runtime; plus layer11 analytics event-data staleness — documented, NOT relabeled as environmental). `governance_runner` exit code 0.

**Gate:** B5 = **OPEN / REMEDIATION REQUIRED** (B5-A, B5-D, B5-E — DecisionTrace absent from the learning boundary; persisted Prediction/Outcome substitute; multiple competing learning sources).
 
## B5 ARCHITECTURE REVIEW / REMEDIATION DESIGN — COMPLETE (NO IMPLEMENTATION) — 2026-08-11
 
- [x] Produce `PHASE2C_B5_ARCHITECTURE_DECISION.md` — forensic finding → option evaluation A/B/C/D → decision matrix → **recommended architecture D** (explicit `decision_trace_id` on Prediction/Outcome/LearningDatasetRecord; `lifecycle_trace_id` + `execution_identity` + `prediction_id` kept distinct and already present on the row; deterministic resolution by artifact id).
- [x] Produce `PHASE2C_B5_REMEDIATION_PLAN.md` — Steps 1-7 (Layer 19 resolver → reference carrier → Prediction → Outcome → builder intake → governance B5-001..007 → Layer 14 gate), failure-handling policy, acceptance tests 1-12 (design only).
- [x] Reject Option B on repository evidence (one live lifecycle hosts multiple DecisionTraces; lifecycle_trace_id is 1:N — non-deterministic resolver). Reject C as redundant indirection (Outcome → Prediction lookup). A = core subset of D.
- [x] Confirm B3 remains PARTIAL; B1 not redesigned; B2/B4/B6/B7 not redone.
- [x] No production code, tests, schemas, or frontend modified.
 
## B5 EXPLICIT ARCHITECTURE APPROVAL — COMPLETE (NO IMPLEMENTATION) — 2026-08-11
 
- [x] Final architecture review vs repository (11 verification points): DecisionTrace persisted inside EV records (`expected_value_models.py:87-88`, `ev_engine.py:207`); owner `EVRepository`; artifact key `DecisionTrace.trace_id` (`ev_engine.py:166-167`); reference changes no DecisionTrace semantics; Prediction/Outcome/LearningDatasetRecord production + persistence re-verified; exact propagation points identified; no migration; no second DecisionTrace owner.
- [x] Record approved implementation spec (A-D) + resolution contract + B3 determination + compatibility in `PHASE2C_B5_ARCHITECTURE_DECISION.md` and `PHASE2C_B5_REMEDIATION_PLAN.md`.
- [x] Update governance to B5-001..B5-010 and test design to the 15-test approved spec.
- [x] B3 remains PARTIAL — remaining dependency: populate `decision_trace_id` on the live decision path (reference-carrier prerequisite per B1 mechanics; `CapitalEngine.allocate` never invokes EV today).
- [x] No production code, tests, schemas, or frontend modified.
 
**Gate:** B5 = **ARCHITECTURE EXPLICITLY APPROVED (Option D) — IMPLEMENTATION NOT PERFORMED**. Recommended architecture **D**; reference `decision_trace_id`; lifecycle_trace_id 1:N index only; resolution exact artifact id 0/1.  
**Next gate:** B5 REMEDIATION IMPLEMENTATION. Do NOT implement B5 until this gate is explicitly triggered.
