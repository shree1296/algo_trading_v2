# PHASE_2B_DECISIONTRACE_REMEDIATION_REPORT

**Scope:** Phase 2B — make `DecisionTrace` a sufficiently complete canonical
decision artifact that downstream systems consume it without reconstructing
decision logic. Verify the `DecisionState` lifecycle.
**Status:** `COMPLETE / VERIFIED`.

---

## 1. STARTING STATE (from Phase 2A audit)

Phase 2A confirmed:
- `DecisionTrace` (frozen) existed but was **thin** — missing
  `opportunity_id`, `symbol`, `confidence`, `reasoning`, `decision_state`,
  `decision_version`, `outcome_reference`, `portfolio_context`,
  `capital_required`, `strategy`, `identity`.
- `ExpectedValueResult.reasoning` / `decision_state` lived on the result, not
  the trace (partial duplication).
- No `outcome_reference` — Learning/Layer 10 loop could not link a decision to
  its outcome via the trace alone.
- `DecisionState` had 8 declared states but only 4 produced.

## 2. REMEDIATION PERFORMED

### 2.1 DecisionTrace contract enrichment (additive, backward compatible)

Extended the **existing** frozen `DecisionTrace` (not a new model) with the
canonical Phase 2B fields, all sourced from existing authoritative runtime data:

| Field | Population source (authoritative) |
|---|---|
| `trace_id` | EV Engine (opportunity id or ms timestamp) |
| `opportunity_id` | EV Engine (payload `opportunity_id`/`candidate_id`/`id`) |
| `symbol` | EV Engine (payload `symbol`) |
| `strategy` | EV Engine (payload `strategy`/`strategy_name`) |
| `confidence` | EV Engine (payload `confidence`) |
| `reasoning` | EV Engine (`_decide` output dict) |
| `decision_state` | EV Engine (`DecisionState.from_legacy(decision)`) |
| `decision_version` | EV Engine (`ev_f1`) |
| `portfolio_context` | optional / nullable (contextual reference) |
| `outcome_reference` | optional / nullable (no canonical outcome ID exists) |

All pre-existing fields preserved: `probability`, `expected_value`,
`risk_score`, `capital_score`, `allocation_rank`, `rejection_reason`,
`selected_features`, `model_version`, `timestamp`.

### 2.2 Producer (EVEngine sole producer)

`EVEngine.compute_ev` assembles the trace from values **already produced** by
the pipeline. It does NOT recalcule EV / probability / risk / capital, does NOT
create another decision, and does NOT move ownership into the trace. The trace
remains an evidence artifact.

### 2.3 No fabricated lifecycle producers

`EXIT / PARTIAL / SCALE_IN / SCALE_OUT` remain `DEFINED / NOT YET PRODUCED`.
They are **not** given fabricated producers (would come from a future
position-lifecycle manager, out of scope).

### 2.4 Allocation linkage

Confirmed `CapitalAllocationResult` (Layer 19) is the canonical capital
contract. `DecisionTrace` does **NOT** embed it and does **NOT** become a
capital owner. The relationship is established at runtime via
`CapitalEngine.allocate()`.

### 2.5 Outcome reference

No canonical execution/outcome identifier exists in the runtime. Therefore:
- `outcome_reference` is nullable / optional.
- No synthetic/fabricated outcome data is stored.
- The absence of an outcome producer remains an explicit **OPEN** item.

### 2.6 Governance reconciliation

- `decision_registry.json` → `DECISION.FINAL.DECISION` owner `ENG.CAPITAL`.
- `canonical_data_dictionary.json` → `FIELD.DECISION.STATE` /
  `FIELD.DECISION.TRACE` owner `ENG.CAPITAL`.
- `state_ownership_matrix.json` → `FIELD.DECISION.STATE` / `FIELD.DECISION.TRACE`
  write_owner `ENG.CAPITAL`.
- `decision_trace_validator.py` TRACE-003 regex refined to avoid false positives
  on the field declaration while still catching real mutation.

## 3. STOP-CONDITION CHECK (no violations)

| Stop condition | Result |
|---|---|
| Another final decision producer | NONE — only `EVEngine._decide` |
| Duplicate DecisionTrace implementation | NONE |
| Mutable DecisionTrace | NO — frozen |
| Layer 8 capital ownership reintroduced | NO — capital stays Layer 19 (CAP-003 closed) |
| Duplicate EV calculation | NONE — only `EVEngine.compute_ev` |
| Capital calc outside Layer 19 | NONE |
| Consumer mutation of DecisionTrace | NONE |
| Fabricated outcome data | NONE — `outcome_reference` nullable |
| Insufficient authoritative source for a required field | NONE — all fields sourced |

## 4. FILES CHANGED BY THIS PHASE

| File | Change |
|---|---|
| `backend_v2/layer19_capital/decision_trace.py` | Additive canonical fields (Phase 2B extension, pre-existing) |
| `backend_v2/layer19_capital/ev_engine.py` | Wire new fields into the trace (single producer, pre-existing) |
| `governance/validators/decision_trace_validator.py` | TRACE-003 regex refinement (pre-existing) |
| `governance/machine/decision_registry.json` | FINAL_DECISION owner (pre-existing) |
| `governance/machine/canonical_data_dictionary.json` | FIELD owners (pre-existing) |
| `governance/machine/state_ownership_matrix.json` | FIELD owners (pre-existing) |
| `backend_v2/tests/test_phase2b_decision_trace.py` | **NEW** — 19 focused Phase 2B regression tests |

## 5. FILES INTENTIONALLY UNTOUCHED

- `backend_v2/layer19_capital/expected_value_models.py` (canonical EV result)
- `backend_v2/layer19_capital/capital_engine.py` / `capital_allocator.py` /
  `position_sizer.py` / `capital_result.py` / `capital_competition.py`
- `backend_v2/layer8_risk/*` (risk authority only)
- `backend_v2/layer7_signals/signal_engine.py` (RAW_SIGNAL only)
- `backend_v2/core/current_decision_service.py` (observer/display only)
- `backend_v2/services/opportunities_service.py` / `api/opportunity_mapper.py`
- `frontend/**` (no frontend changes by mandate)

## VERDICT

Phase 2B remediation is complete. `DecisionTrace` is now a sufficiently
complete canonical decision artifact. No stop-condition violation was found.
