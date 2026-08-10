# PHASE 2A FINAL REMEDIATION PLAN

**Status:** Audit complete. This is a *plan* — no code was changed during the audit.
Organized into P0..P5. Every remediation is backed by an audit finding
(see EV_OWNERSHIP_AUDIT, CAPITAL_OWNERSHIP_AUDIT, DECISION_OWNERSHIP_AUDIT,
DECISION_TRACE_AUDIT, RUNTIME_OWNERSHIP_AUDIT, DECISION_STATE_AUDIT,
DUPLICATE_INTELLIGENCE_INVENTORY, DATAFLOW_AUDIT, VALIDATOR_PLAN, TEST_COVERAGE_AUDIT).

---

## P0 — Architectural correctness blockers

| # | Problem | Current owner | Desired owner | Affected files | Affected layers | Risk | Dependency | Impl order |
|---|---|---|---|---|---|---|---|---|
| P0-1 | Governance `state_ownership_matrix.json` attributes `expectedValue` → `ENG.PROBABILITY`; code owner is Layer 19 EVEngine (`ENG.CAPITAL`) | ENG.PROBABILITY (registry) | ENG.CAPITAL (code) | `governance/machine/state_ownership_matrix.json`, `canonical_data_dictionary.json` | 19 / GOV | HIGH — registry would enforce wrong architecture | Governance reconciliation decision (code is authoritative) | 1 |
| P0-2 | Registry attrs `capitalRequired`, `qty`, `positionSize` → `ENG.RISK`; code owner is Layer 19 (`ENG.CAPITAL`) | ENG.RISK (registry) | ENG.CAPITAL (code) | `state_ownership_matrix.json` | 19 / GOV | HIGH | Same as P0-1 | 1 |

**Defines:** the two P0 items are the SAME underlying defect: the registry is stale
vs the implemented Layer 19 single-owner architecture. Fix requires a governance
reconciliation (Phase 2A.1) that records "Layer 19 code is authoritative."

---

## P1 — Required ownership fixes

| # | Problem | Current | Desired | Affected files | Risk | Dependency | Impl order |
|---|---|---|---|---|---|---|---|
| P1-1 | Two `CapitalManager` (Layer 8 stateful + Layer 19) under same DI key; Layer 19 wins by bootstrap order | Layer 8 + Layer 19 | single Layer 19 | `core/lifecycle.py` (646-660, 1187-1221), `core/dependencies.py:1279` | HIGH | Decide Layer 8 `CapitalManager` fate (deprecate vs promote) | 2 |
| P1-2 | Layer 8 `PositionSizer` stub registered under `position_sizer`; no-op before layer19 overwrite | Layer 8 stub | remove/alias to Layer 19 | `core/lifecycle.py` `_bootstrap_layer8`, `layer8_risk/position_sizer.py` | MED | Layer 8 import audit | 2 |
| P1-3 | Layer 8 `CapitalManager` orphaned (runtime-not-active) but carries stateful risk-accounting — maintenance hazard | orphaned | deprecate/remove or document as live position-accounting owner | `layer8_risk/capital_manager.py`, `_bootstrap_layer8` | MED | Call-chain trace complete (done) | 2 |
| P1-4 | No regression guarding single `capital_manager`/`position_sizer` registration | none | test + validator | new `test_runtime_di_singleton.py`, `capital_ownership_validator.py` | MED | after P1-1/2 | 3 |

---

## P2 — DecisionTrace implementation prerequisites

| # | Problem | Current | Desired | Affected files | Risk | Dependency | Impl order |
|---|---|---|---|---|---|---|---|
| P2-1 | `DecisionTrace` missing `opportunity_id`, `symbol`, `confidence`, `reasoning`, `decision_state`, `decision_version`, `outcome_reference` | thin trace | complete canonical trace | `layer19_capital/decision_trace.py` | MED | Phase 2A approval to extend (additive) | 4 |
| P2-2 | `PredictionTrace` (Layer 16) scoped separately; no boundary ADR | separate | document boundary | `layer16_explainability/prediction_trace.py` (docs only) | LOW | ADR | 4 |
| P2-3 | `reasoning` + `decision_state` live on result, not trace | result carries | trace is canonical decision artifact | `layer19_capital/expected_value_models.py` | LOW | P2-1 | 4 |
| P2-4 | No validator for single immutable DecisionTrace | none | `decision_trace_validator.py` | governance validators | LOW | P2-1 | 5 |
| P2-5 | SignalEngine BUY/SELL RAW_SIGNAL vs EVEngine FINAL — no ADR | ambiguous | document + validator | `layer7_signals/signal_engine.py` (docs), ADR, `decision_ownership_validator.py` | MED | ADR on decision authority | 4/5 |

---

## P3 — Validator additions

| # | Validator | Protects | Severity | Files |
|---|---|---|---|---|
| P3-1 | `ev_ownership_validator.py` | EV owner = ENG.CAPITAL; no 2nd EV formula | P0 | governance/validators + runner |
| P3-2 | `capital_ownership_validator.py` | capital/qty/positionSize = ENG.CAPITAL | P0/P1 | governance/validators + runner |
| P3-3 | `decision_ownership_validator.py` | only EVEngine writes `decision_state` | P2 | governance/validators + runner |
| P3-4 | `decision_trace_validator.py` | single immutable DecisionTrace | P2 | governance/validators + runner |
| P3-5 | register all four in `governance_runner.run()` | CI gate | all | `governance_runner.py` |

---

## P4 — Test improvements

| # | Test | Protects | Severity | Files |
|---|---|---|---|---|
| P4-1 | `test_phase2_ev_ownership.py` | registry EV owner + code sanity | P0 | governance/tests |
| P4-2 | `test_phase2_capital_ownership.py` | capital/qty/positionSize owner | P0/P1 | governance/tests |
| P4-3 | `test_phase2_decision_ownership.py` | decision_state writer | P2 | governance/tests |
| P4-4 | `test_phase2_decision_trace.py` | single immutable trace | P2 | governance/tests |
| P4-5 | `test_runtime_di_singleton.py` | single capital_manager/position_sizer | P1 | backend_v2/tests |
| P4-6 | `test_ev_repository_persistence_only.py` | EVRepository no EV math | P3 | backend_v2/tests |

---

## P5 — Optional cleanup

| # | Item | Severity |
|---|---|---|
| P5-1 | Require `total_capital` in `CapitalCompetition.compete` (no magic default) | P3 |
| P5-2 | `enrich` returns the computed `ExpectedValueResult` to avoid double EV computation in `CapitalCompetition.compete` | P3 |
| P5-3 | Document `OpportunityAllocator.prioritize` top-5 default | P3 |
| P5-4 | Document `WATCH` vs `WAIT` semantics | P3 |
| P5-5 | Document `CapitalAllocator` vs `CapitalCompetition` responsibility (ADR) | P3 |

---

## 1. P0 BLOCKERS

1. Governance `state_ownership_matrix.json` misattributes EV/capital/qty/positionSize
   owners (must be `ENG.CAPITAL`), directly contradicting the implemented Layer 19
   single-owner architecture.

## 2. P1 REMEDIATION

1. Resolve Layer 8 `CapitalManager` + `PositionSizer` stub coexistence (deprecate or
   document); guard with DI-singleton test.

## 3. P2 IMPLEMENTATION PREREQUISITES (for Phase 2B)

1. Extend `DecisionTrace` (add `opportunity_id`, `symbol`, `confidence`,
   `reasoning`, `decision_state`, `decision_version`, `outcome_reference`).
2. ADR for RAW_SIGNAL (SignalEngine) vs FINAL_DECISION (EVEngine).
3. Add ownership/trace validators to the governance runner.

## 4. EXACT FILES REQUIRING CHANGES

- `governance/machine/state_ownership_matrix.json` (P0-1/P0-2)
- `governance/machine/canonical_data_dictionary.json` (if field owner metadata present)
- `backend_v2/core/lifecycle.py` (P1-1/P1-2)
- `backend_v2/layer8_risk/capital_manager.py` (P1-3 — deprecate/document)
- `backend_v2/layer8_risk/position_sizer.py` (P1-2 — remove/alias)
- `backend_v2/layer19_capital/decision_trace.py` (P2-1)
- `backend_v2/layer19_capital/expected_value_models.py` (P2-3)
- `governance/validators/governance_runner.py` (P3-5)
- new: `governance/validators/ev_ownership_validator.py`,
  `capital_ownership_validator.py`, `decision_ownership_validator.py`,
  `decision_trace_validator.py`
- new: governance/tests + backend_v2/tests (P4)

## 5. EXACT FILES THAT MUST NOT BE CHANGED (canonical owners)

- `backend_v2/layer19_capital/ev_engine.py` (EV owner)
- `backend_v2/layer19_capital/ev_repository.py` (persistence-only)
- `backend_v2/layer19_capital/opportunity_allocator.py` (orchestrator, correct)
- `backend_v2/layer19_capital/capital_competition.py` (stateless, correct)
- `backend_v2/layer19_capital/capital_allocator.py`, `position_sizer.py`,
  `capital_result.py`, `capital_engine.py`, `capital_manager.py` (Layer 19 owner)
- `backend_v2/services/opportunities_service.py`, `api/opportunity_mapper.py`,
  `api/opportunities_router.py` (consumers)
- `frontend/**` (no frontend changes by mandate)

## 6. RECOMMENDED NEXT CODING TASK

**Phase 2A.1 — Governance reconciliation (P0).** Correct
`governance/machine/state_ownership_matrix.json` so `expectedValue`, `qty`,
`positionSize`, `capitalRequired` list `ENG.CAPITAL` as `write_owner`, then add the
`ev_ownership_validator` and `capital_ownership_validator` so the governance gate
enforces the corrected ownership and fails if it regresses.

**Do NOT start Phase 2B until this audit and the P0 reconciliation are reviewed.**

---

## PHASE 2A STATUS

| Item | Status |
|---|---|
| EV ownership | **PARTIAL** (code owner correct; registry wrong P0) |
| Capital ownership | **PARTIAL** (Layer 19 owner correct; Layer 8 orphan + registry wrong) |
| Decision ownership | **PARTIAL** (EVEngine FINAL owner; SignalEngine RAW_SIGNAL; no ADR/validator) |
| DecisionState | **PARTIAL** (formal enum EXISTS; only 4/8 used; lifecycle states unproduced) |
| DecisionTrace | **PARTIAL** (exists but thin; outcome_reference missing) |
| OpportunityAllocator | **PASS** |
| CapitalCompetition | **PASS** (stateless) |
| EVRepository | **PASS** (persistence-only) |
| Duplicate intelligence | **VIOLATIONS FOUND** (registry P0 + Layer 8 P1; no EV formula duplicate) |
| Validator coverage | **PARTIAL** (framework exists; 4 new validators to add) |
| Test coverage | **PARTIAL** (Layer 19 unit tests exist; no architecture/ownership validators) |

