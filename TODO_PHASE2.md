# TODO_PHASE2.md

Phase 2 tracking. Phase 2A, CAP-003, Phase 2B, and Phase 2B.5 are CLOSED/PASS.
Phase 2C = Decision Lifecycle / Outcome Architecture **audit** (audit-only) +
**Architecture Review** (decision + remediation design only, no implementation).

---

## PHASE 2A — CONSOLIDATED ARCHITECTURE AUDIT — CLOSED
- `PHASE_2A_CONSOLIDATED_ARCHITECTURE_AUDIT.md` — COMPLETE
- `PHASE_2A_REMEDIATION_PLAN.md` — COMPLETE
- `PHASE_2A_STATUS.md` — CLOSED/PASS

## CAP-003 — DECISION TRACE BOUNTY — CLOSED
- `PHASE2B1_CAP003_RESOLUTION_DESIGN.md` — COMPLETE
- `PHASE2B2_CAP003_DISPOSITION_AND_IMPLEMENTATION_SPEC.md` — COMPLETE
- `PHASE2B3_CAP003_P0_IMPLEMENTATION_REPORT.md` — COMPLETE
- `PHASE2B4_CAP003_ENFORCEMENT_REPORT.md` — COMPLETE
- `PHASE2B4_CAP003_GOVERNANCE_CLOSURE_REPORT.md` — COMPLETE

## PHASE 2B — DECISIONTRACE REMEDIATION — CLOSED
- `PHASE2B_DECISIONTRACE_REMEDIATION_REPORT.md` — COMPLETE
- `PHASE2B_DECISIONTRACE_TEST_REPORT.md` — COMPLETE
- `PHASE2B_STATUS.md` — CLOSED/PASS

## PHASE 2B.5 — FRONTEND READ-MODEL AUDIT — CLOSED
- `PHASE2B5_FRONTEND_READ_MODEL_CLOSURE_REPORT.md` — COMPLETE

---

## PHASE 2C — DECISION LIFECYCLE / OUTCOME ARCHITECTURE AUDIT + ARCHITECTURE REVIEW (CURRENT)

**Scope:** Repository-wide audit of the remaining DecisionTrace lifecycle + architecture
review of findings. Audit + architecture decision COMPLETE. B2/B3/B4/B7 remediation (execution
identity) IMPLEMENTED. B6 lifecycle registration IMPLEMENTED (OutcomeRuntime wired in
`_bootstrap_layer10`). A genuine production defect in `_bootstrap_layer9` (execution_manager
indentation) was also found and fixed during runtime-path verification.
**Status:** `REMEDIATION IMPLEMENTED (B2/B3/B4/B6/B7) — B1 join + B4 wiring pending`

### Deliverables
- [x] `PHASE2C_DECISION_LIFECYCLE_AUDIT.md`
- [x] `PHASE2C_EXECUTION_IDENTITY_AUDIT.md`
- [x] `PHASE2C_OUTCOME_ARCHITECTURE_AUDIT.md`
- [x] `PHASE2C_LEARNING_INPUT_AUDIT.md`
- [x] `PHASE2C_TRACE_PROPAGATION_AUDIT.md`
- [x] `PHASE2C_REMEDIATION_PLAN.md` (updated: EXPLICIT ARCHITECTURE APPROVED)
- [x] `PHASE2C_ARCHITECTURE_DECISION.md` (architecture review deliverable; APPROVED)
- [x] `PHASE2C_STATUS.md` (updated: architecture approval + final status block)
- [x] `backend_v2/tests/test_phase2c_decisiontrace_live_join.py` **(ADDED — B1 gate validation)**
- [x] `backend_v2/tests/test_phase2c_b1_full_chain.py` **(ADDED — end-to-end B1 lineage proof, 15 tests)**

### B1 GATE — DECISIONTRACE ↔ LIVE TRACE JOIN (VALIDATED)
- **A. LIVE PATH JOIN: PASS** — proven `trace_id_service.current_id ==
  DecisionTrace.lifecycle_trace_id == CapitalAllocationResult.trace_id` through
  the actual producers (EVEngine reads current_id; CapitalEngine receives the
  live signal trace via RiskEngine). No duplicate lifecycle identity.
- **B. READ-PATH ROBUSTNESS: GAP / NOT VERIFIED (documented)** — outside a live
  trace context, `lifecycle_trace_id` is `None` (no fallback fabricated).
- **B2 separation preserved:** `lifecycle_trace_id != execution_identity`; repeated
  executions share the same lifecycle trace but distinct execution identities.
- **B1 tests:** 11 PASSED (live join) + **15 PASSED** (full-chain lineage, added);
  Phase 2B DecisionTrace tests: 19 PASSED (not weakened).
- **Full-chain proof** (`test_phase2c_b1_full_chain.py`): proves the SAME live
  lifecycle trace survives **Decision → Allocation → Execution → Prediction →
  Outcome** through the actual producers, with `lifecycle_trace_id` and
  `execution_identity` kept distinct (never conflated). Correlation is explicit
  (singleton reference), deterministic, and NOT dependent on timestamps, names,
  or string matching. Missing correlation returns `None` (no silent inference).
- **No production code changed** for B1 (the join already existed; test-only contribution).

### Key findings
1. **Two independent identity systems** — `DecisionTrace.trace_id`
   (opportunity_id / `ev_<ts>`, read path) vs `trace_id_service`
   (`YYYYMMDD-HHMMSS-XXXXXX`, live path). **NO JOIN.**
2. **NO CANONICAL EXECUTION IDENTITY** — `Execution`/`ExecutionResult` have no trace/decision field.
3. **No outcome → DecisionTrace reference**; outcomes keyed by `prediction_id`.
4. **`LearningDatasetBuilder` DEAD** — registered but never invoked.
5. **OutcomeRuntime not wired** in lifecycle (test failures corroborate).

### First broken link
`B1 — DecisionTrace → live trace_id` (DecisionTrace → Signal boundary).

### Severity
P0: B1 (DecisionTrace↔live trace NO_JOIN), B2 (no canonical execution identity)
P1: B3 (outcome no DecisionTrace ref), B4 (builder dead), B5 (learning reconstructs)
P2: B6 (OutcomeRuntime unregistered), B7 (execution contract order-only ids)

### Testing
- Governance suite: `43 passed`; governance_runner exit `0`.
- Relevant backend (Phase 2B + L8 + L19 + L10 + learning): `39 passed, 2 failed`
  (2 OutcomeRuntime registration gaps).
- Execution/integrity/production: `19 passed, 1 failed` (live broker/market env dependency).

### Architecture Decision — EXPLICITLY APPROVED (see `PHASE2C_ARCHITECTURE_DECISION.md`)
- **Canonical lifecycle identity:** `trace_id_service.trace_id` (Option D — lifecycle anchor).
- **DecisionTrace role:** immutable decision artifact + decision-side correlation point
  (NOT the lifecycle anchor).
- **Execution identity:** no new execution identity; existing lifecycle trace surfaced additively
  on `Execution`/`ExecutionResult`.
- **Outcome identity:** `prediction_id` (outcome-lifecycle key) + explicit upstream
  lifecycle/DecisionTrace reference.
- **Remediation design:** Option D + Strategy C + Strategy D (wire LearningDatasetBuilder only
  after the DecisionTrace ↔ live trace join exists). **AUTHORIZED — NOT IMPLEMENTED.**

### Blocks (confirmed)
- Learning integration: BLOCKED · Pattern discovery: BLOCKED · Adaptive learning: BLOCKED
- Meta AI: BLOCKED · Portfolio optimizer backend: BLOCKED · Portfolio read-model contract: BLOCKED
- Portfolio frontend: WAIT · Full Autonomous Lifecycle: NOT VERIFIED · Implementation: NOT PERFORMED

### Phase 2C gates
- [x] Architecture review of findings (decision recorded)
- [x] Decision on canonical lifecycle identity (= `trace_id_service.trace_id`)
- [x] **Explicit architecture approval** (granted)
- [ ] Remediation of B1/B2 (implementation — NEXT GATE, NOT in this phase)

**Architecture approved for future remediation only. Implementation must NOT begin in this turn.**

### B5 learning-consumption forensic gate (re-verified 2026-08-11)

- [x] Audit report: `PHASE2C_B5_LEARNING_CONSUMPTION_AUDIT.md` (re-verified against production code on HEAD `c4f11bb`).
- **Result:** B5 = **OPEN / REMEDIATION REQUIRED**. Learning rows consume persisted Prediction + Outcome/evaluation data; no canonical DecisionTrace artifact/reference is passed, persisted, resolved, or validated. Classification: **B5-A / B5-D / B5-E**.
- **B3:** PARTIAL. `Outcome → prediction_id → Prediction → trace_id/execution_identity` is present and persisted, but not `Outcome → DecisionTrace`.
- **Additional verified findings:** DecisionTrace is produced only on the read/competition path (EV never invoked by `RiskEngine → CapitalEngine.allocate`); Layer 11/12/14 runtime event intake is not initialized in the production lifecycle; Layer 14 learning consumes analytics/patterns and never reads the Layer 10 dataset.
- **Test evidence:** Phase 2B + Phase 2C B1/B4/B6 = 54 passed; consolidated requested suites = 133 passed, 8 failed (8 stale lifecycle/constructor tests — documented, not B5 regressions, not relabeled as environmental); `governance_runner` exit code 0.
- **Boundary:** No B5 production remediation, Pattern Discovery, Adaptive Learning implementation, schema work, or frontend work was performed.
- **Next gate:** B5 architecture review / remediation design.

Next gate: `PHASE 2C REMEDIATION IMPLEMENTATION`. No Portfolio frontend work. No
Learning/Pattern/Adaptive/Outcome Engine work.

---

## PHASE 2D+ (FUTURE — NOT STARTED)
Reserved for remediation / implementation after the Phase 2C architecture is explicitly
approved (approval granted; implementation pending).
