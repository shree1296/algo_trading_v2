# PHASE 2 VALIDATOR PLAN — Phase 2A

**Purpose:** Define how the four new architecture validators
(`ev_ownership_validator`, `capital_ownership_validator`,
`decision_ownership_validator`, `decision_trace_validator`) integrate with the
existing governance validator framework — WITHOUT duplicating framework
capabilities.
**Status:** `PARTIAL` — the framework exists and is the correct integration point;
the four validators are not yet implemented.

---

## 1. EXISTING FRAMEWORK (code-backed)

| Component | File | Role |
|---|---|---|
| `Finding` | `governance/validators/models.py` | severity (INFO/WARNING/ERROR/CRITICAL), rule, message, registry, entry_id |
| `ValidationReport` | `governance/validators/models.py` | aggregates findings; `has_error()` = any ERROR/CRITICAL |
| `RegistryDoc` | `governance/validators/models.py` | parsed registry doc (name, path, data, entries) |
| `validate_*(docs, report)` | each validator module | the standard validator signature |
| `governance_runner.run()` | `governance/validators/governance_runner.py` | deterministic orchestrator; exit 0/1/2 |
| `registry_loader` | `governance/validators/registry_loader.py` | loads registries from `registry_index.json` |
| `ownership_validator` | `governance/validators/ownership_validator.py` | single-writer + writer-in-owners checks |
| `decision_validator` | `governance/validators/decision_validator.py` | decision-registry checks |
| `formula_validator` | `governance/validators/formula_validator.py` | formula-registry checks |
| `no_runtime_leak` | `governance/validators/no_runtime_leak.py` | static scan: no runtime imports in governance |

**Convention (must be followed):**
- Each validator is a module with `validate_<name>(docs: List[RegistryDoc], report: ValidationReport) -> None`.
- It adds `Finding` objects to the shared `report`.
- It is imported and invoked in `governance_runner.run()` in a deterministic order.
- It must be **stdlib-only** (no runtime wire) — enforced by `no_runtime_leak`.

---

## 2. THE FOUR NEW VALIDATORS — INTEGRATION DESIGN

### 2.1 `ev_ownership_validator.py`

| Aspect | Design |
|---|---|
| Base | stdlib-only module; `validate_ev_ownership(docs, report)` |
| Registry input | `state_ownership_matrix` (FIELD.OPPORTUNITY.EXPECTED.VALUE) + `engine_contract_registry` (ENG.CAPITAL) |
| Rule | `expectedValue` (and `ev`, `expected_value`) `write_owner` MUST be `ENG.CAPITAL`; `ENG.PROBABILITY` must NOT be the writer |
| Severity | ERROR if wrong owner; WARNING if `ENG.CAPITAL` not in read_owners |
| Also | static scan: assert no EV formula (`win_probability * average_win - loss_probability * average_loss`) appears outside `layer19_capital/ev_engine.py` |
| Registration | add to `governance_runner.run()` after `ownership_validator` |

### 2.2 `capital_ownership_validator.py`

| Aspect | Design |
|---|---|
| Base | stdlib-only; `validate_capital_ownership(docs, report)` |
| Registry input | `state_ownership_matrix` (FIELD.OPPORTUNITY.CAPITAL.REQUIRED, FIELD.OPPORTUNITY.QTY, FIELD.RISK.POSITION.SIZE) |
| Rule | `capitalRequired`, `qty`, `positionSize` `write_owner` MUST be `ENG.CAPITAL` (Layer 19), NOT `ENG.RISK` |
| Severity | ERROR on wrong owner |
| Also | static scan: assert `layer8_risk/position_sizer.py` has no `size()` (stub) and `layer8_risk/capital_manager.py` is not the active `capital_manager` (see RUNTIME_OWNERSHIP) |
| Registration | after `ownership_validator` |

### 2.3 `decision_ownership_validator.py`

| Aspect | Design |
|---|---|
| Base | stdlib-only; `validate_decision_ownership(docs, report)` |
| Registry input | `decision_registry` + `state_ownership_matrix` |
| Rule | Only `ENG.CAPITAL` (EVEngine) may produce `decision_state`; `SignalEngine` (ENG.SIGNAL) may produce only `signal.action` (BUY/SELL/NEUTRAL), never `decision_state` |
| Severity | ERROR if a non-owner writes `decision_state`; WARNING if `SignalEngine` sets a decision-like flag |
| Also | static scan: assert `decision_state` is only assigned in `layer19_capital/ev_engine.py` |
| Registration | after `decision_validator` |

### 2.4 `decision_trace_validator.py`

| Aspect | Design |
|---|---|
| Base | stdlib-only; `validate_decision_trace(docs, report)` |
| Registry input | `decision_registry` (or a new `decision_trace_registry` if added) |
| Rule | Exactly one `DecisionTrace` type exists; only `ENG.CAPITAL` writes it; it is immutable (frozen) |
| Severity | ERROR if a second trace model is introduced; WARNING if `PredictionTrace` (Layer 16) is used as a decision trace |
| Also | static scan: assert `DecisionTrace` is frozen and only constructed in `ev_engine.py` |
| Registration | after `decision_ownership_validator` |

---

## 3. RESULT CONTRACT / SEVERITY MODEL

- All four use the existing `Finding`/`ValidationReport` contract.
- Severity: `ERROR` for architectural violations (wrong owner, duplicate EV, second trace); `WARNING` for drift/ambiguity; `INFO` for "valid".
- `governance_runner.run()` returns exit 1 if any ERROR/CRITICAL — CI gate
  (`.github/workflows/governance-gate.yml`) fails on non-zero.

---

## 4. REGISTRATION MECHANISM

Add to `governance_runner.py` imports + call order:

```python
from . import (..., ev_ownership_validator, capital_ownership_validator,
               decision_ownership_validator, decision_trace_validator)

# in run(), after ownership_validator.validate_ownership(...):
ev_ownership_validator.validate_ev_ownership(docs, report)
capital_ownership_validator.validate_capital_ownership(docs, report)
decision_ownership_validator.validate_decision_ownership(docs, report)
decision_trace_validator.validate_decision_trace(docs, report)
```

---

## 5. EXECUTION MECHANISM

- Run via `python -m governance.validators.governance_runner` (or `scripts/run_governance_gate.py`).
- Deterministic order: no_runtime_leak → version → id_uniqueness → references →
  ownership → **ev_ownership → capital_ownership → decision_ownership →
  decision_trace** → formula → event_schema → decision → projection → api_contract
  → engine_contract → dependency → drift → dashboard_immutability.

---

## 6. ARCHITECTURE VALIDATOR INTEGRATION

- These are **registry + static-scan** validators, consistent with the existing
  `ownership_validator` / `formula_validator` pattern.
- They do NOT import runtime modules (stdlib-only) — `no_runtime_leak` enforces this.
- They complement (not duplicate) `ownership_validator` (single-writer) and
  `decision_validator` (decision-registry) by adding **code-vs-registry** checks.

---

## 7. REGRESSION TEST INTEGRATION

- Add unit tests under `governance/tests/` following `test_phase0_*` pattern:
  - `test_phase2_ev_ownership.py`
  - `test_phase2_capital_ownership.py`
  - `test_phase2_decision_ownership.py`
  - `test_phase2_decision_trace.py`
- Each constructs a synthetic `RegistryDoc` + `ValidationReport`, calls the
  validator, asserts expected findings.
- Add a `test_phase2_validator_selfcheck.py` verifying the four validators are
  registered in `governance_runner`.

---

## 8. DO NOT MODIFY YET

| File | Reason | Dependency / Preceding Decision |
|---|---|---|
| `governance/validators/governance_runner.py` | Will be edited to register new validators | Requires Phase 2A.3 (validator implementation) |
| `governance/validators/models.py` | Reused as-is | None |
| `governance/machine/state_ownership_matrix.json` | Must be corrected FIRST (P0) before validators can pass | Requires governance reconciliation |
| `governance/validators/ownership_validator.py` | Existing; do not duplicate | None |

