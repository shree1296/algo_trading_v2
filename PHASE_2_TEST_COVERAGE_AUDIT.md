# PHASE 2 TEST COVERAGE AUDIT — Phase 2A

**Scope:** Identify existing tests for EV / capital / allocation / decision /
signals / prediction / portfolio / learning / repositories / validators, and
determine gaps against critical architectural rules.
**Status:** `PARTIAL` — Layer-level unit tests exist (including Layer 19), but
there are **NO cross-layer architecture validators** enforcing the Phase 2A
ownership rules, and several ownership invariants have no test.

---

## 1. EXISTING TEST INVENTORY (backend_v2/tests)

| Area | Test file(s) | Coverage |
|---|---|---|
| EV | `test_layer19_capital.py`, `priority6_failure/test_capital_portfolio_failures.py` | EVEngine compute paths, insufficient-data guards |
| Capital | `test_layer19_capital.py`, `priority6_failure/test_capital_portfolio_failures.py` | CapitalAllocator guards, portfolio failures |
| Allocation | `test_layer19_capital.py` | CapitalCompetition / OpportunityAllocator behavior |
| Decision | `test_layer7_signals.py`, `test_signal_compat.py`, `test_current_decision_market_sync.py` | SignalEngine, signal lifecycle, current-decision sync |
| Signals | `test_layer7_signals.py`, `test_signal_compat.py`, `test_shadow_prediction_validation.py` | Signal generation, shadow validation |
| Prediction | `test_layer10_outcomes.py`, `test_shadow_prediction_validation.py`, `test_shadow_trading.py` | prediction_lifecycle, outcome |
| Portfolio | `test_layer18_portfolio.py`, `test_layer8_risk.py` | portfolio engine, risk |
| Learning | `test_layer14_learning.py`, `test_learning_contract.py`, `test_learning_replay_and_resilience.py`, `test_learning_runtime_e2e.py`, `test_learning_runtime_validation.py` | learning manager, adaptive learning, e2e |
| Repositories | `test_repository_dependency_integrity.py`, `test_layer19_capital.py` | repository dependency integrity, EV repo |
| Validators | `governance/tests/test_phase0_*.py` | registry integrity, references, id uniqueness, version, headers, fingerprint, no-runtime-leak, validator selfcheck |

---

## 2. EXISTING COVERAGE OF LAYER 19 (canonical owner)

`test_layer19_capital.py` and `priority6_failure/test_capital_portfolio_failures.py`
cover: EVEngine compute + decision, CapitalAllocator guards (market closed,
no-live-price, no-option-chain, insufficient-history, capital-not-available),
CapitalCompetition allocation, and portfolio failure isolation. These are good
**unit** tests of the canonical owner.

---

## 3. GAPS — CRITICAL ARCHITECTURAL RULES vs PROTECTION

For each Phase 2A critical rule, is there UNIT_TEST / INTEGRATION_TEST /
ARCHITECTURE_VALIDATOR / NO_PROTECTION?

| Rule | Unit | Integration | Architecture Validator | Protection status |
|---|---|---|---|---|
| EV has ONE owner (EVEngine) | ✅ EVEngine unit | ❌ | ❌ | **PARTIAL** (no validator prevents a 2nd EV calc) |
| Capital has ONE owner (Layer 19) | ✅ Layer 19 unit | ✅ partial | ❌ | **PARTIAL** (Layer 8 orphan not guarded) |
| Only EVEngine produces `decision_state` | ❌ | ❌ | ❌ | **NO_PROTECTION** |
| DecisionTrace is single + immutable | ❌ | ✅ partial (via EV result) | ❌ | **PARTIAL** |
| OpportunityAllocator is orchestration-only | ❌ | ❌ | ❌ | **NO_PROTECTION** |
| CapitalCompetition is stateless | ✅ (in tests) | ❌ | ❌ | **PARTIAL** |
| EVRepository is persistence-only | ❌ no explicit test | ❌ | ❌ | **NO_PROTECTION** |
| SignalEngine = RAW_SIGNAL not FINAL | ❌ | ❌ | ❌ | **NO_PROTECTION** |
| Single `capital_manager`/`position_sizer` registration | ❌ | ❌ | ❌ | **NO_PROTECTION** |
| No duplicate EV formula outside EVEngine | ❌ | ❌ | ❌ | **NO_PROTECTION** |

---

## 4. KEY GAP SUMMARY

1. **No architecture validators** enforce EV/capital/decision ownership
   (the four planned validators are missing).
2. **No regression test** asserts "Layer 19 resolves as the only `capital_manager`
   and `position_sizer` at runtime" — the orphaned Layer 8 duplicate is unprotected.
3. **No test** asserts `EVEngine` is the sole releaser of `decision_state` and the
   sole constructor of `DecisionTrace`.
4. **No test** proves the governance `state_ownership_matrix.json` matches the code
   ownership (i.e. that `expectedValue`/`qty`/`positionSize`/`capitalRequired` are
   `ENG.CAPITAL`). In fact the registry is currently WRONG — a validator would
   (rightly) fail until reconciled.

---

## 5. RECOMMENDED TEST ADDITIONS (Phase 2A / 2B)

| # | New test | Protects rule | Severity |
|---|---|---|---|
| T1 | `governance/tests/test_phase2_ev_ownership.py` | EV single owner + registry matches code | P0 |
| T2 | `governance/tests/test_phase2_capital_ownership.py` | capital/qty/positionSize owner = ENG.CAPITAL | P0 |
| T3 | `governance/tests/test_phase2_decision_ownership.py` | only EVEngine writes `decision_state` | P2 |
| T4 | `governance/tests/test_phase2_decision_trace.py` | single immutable DecisionTrace | P2 |
| T5 | `backend_v2/tests/test_runtime_di_singleton.py` | single `capital_manager`/`position_sizer` = Layer 19 | P1 |
| T6 | `backend_v2/tests/test_ev_repository_persistence_only.py` | EVRepository has no EV formula | P3 |

---

## 6. DO NOT MODIFY YET

New tests are additive and safe, but per Phase 2A "audit first", they are planned
for Phase 2A.3 (validator implementation) / Phase 2B, not created during the audit.
Existing test files are not to be modified during the audit.

