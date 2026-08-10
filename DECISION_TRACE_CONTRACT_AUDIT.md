# DECISION_TRACE_CONTRACT_AUDIT — Phase 2B

**Scope:** Full audit of the canonical `DecisionTrace` artifact: fields,
constructor, producer, serialization, persistence, consumers, tests,
governance references, API exposure.
**Status:** `COMPLETE / VERIFIED` — the canonical `DecisionTrace` is a complete,
immutable, single-producer evidence artifact. Phase 2B additive fields are
present and sourced from existing authoritative runtime data.

---

## 1. EXISTING ARTIFACT (single source of truth)

| Item | Location |
|---|---|
| `DecisionTrace` (frozen dataclass) | `backend_v2/layer19_capital/decision_trace.py` |
| `DecisionState` (str Enum) | `backend_v2/layer19_capital/decision_trace.py` |
| Producer | `EVEngine.compute_ev` (`backend_v2/layer19_capital/ev_engine.py`) |
| Embedded in | `ExpectedValueResult.decision_trace` (`expected_value_models.py`) |
| Serialization | `DecisionTrace.to_dict()` (camelCase aliases) |
| Validator | `governance/validators/decision_trace_validator.py` (TRACE-001..004) |

**No duplicate DecisionTrace exists.** `PredictionTrace`
(`layer16_explainability`) is a separate feature-attribution artifact, not a
competing decision trace.

---

## 2. INVENTORY

### 2.1 Fields

| Field | Type | Classification | Producer sets it |
|---|---|---|---|
| `probability` | float | CANONICAL_DECISION_DATA | EVEngine (payload) |
| `expected_value` | float | CANONICAL_DECISION_DATA | EVEngine (`ev`) |
| `risk_score` | float | CANONICAL_DECISION_DATA | EVEngine (payload) |
| `capital_score` | float | CANONICAL_DECISION_DATA | EVEngine (payload) |
| `allocation_rank` | int | DERIVED_READ_MODEL | EVEngine (payload) |
| `rejection_reason` | str | OBSERVABILITY | EVEngine (REJECT only) |
| `selected_features` | tuple[str] | CANONICAL_DECISION_DATA | EVEngine (payload) |
| `model_version` | str | CANONICAL_DECISION_DATA | EVEngine (default `ev_f1`) |
| `timestamp` | float | PERSISTENCE | `time.time()` default |
| `trace_id` | str | CANONICAL_DECISION_DATA | EVEngine (identity) |
| `opportunity_id` | str | CANONICAL_DECISION_DATA | EVEngine (payload) |
| `symbol` | str | CANONICAL_DECISION_DATA | EVEngine (payload) |
| `strategy` | str | CANONICAL_DECISION_DATA | EVEngine (payload) |
| `confidence` | float | CANONICAL_DECISION_DATA | EVEngine (payload) |
| `reasoning` | dict | CANONICAL_DECISION_DATA | EVEngine (`_decide` output) |
| `decision_state` | str | CANONICAL_DECISION_DATA | EVEngine (`DecisionState.from_legacy`) |
| `decision_version` | str | CANONICAL_DECISION_DATA | EVEngine (reproducibility) |
| `portfolio_context` | dict | DERIVED_READ_MODEL | optional (nullable) |
| `outcome_reference` | str | OBSERVABILITY | optional (nullable) |

### 2.2 Classification summary

- **CANONICAL_DECISION_DATA** (preserve original decision evidence):
  `probability`, `expected_value`, `risk_score`, `capital_score`,
  `selected_features`, `model_version`, `trace_id`, `opportunity_id`,
  `symbol`, `strategy`, `confidence`, `reasoning`, `decision_state`,
  `decision_version`.
- **DERIVED_READ_MODEL** (contextual, not decision logic): `allocation_rank`,
  `portfolio_context`.
- **PERSISTENCE**: `timestamp`.
- **OBSERVABILITY**: `rejection_reason`, `outcome_reference`.
- **LEGACY**: none removed — all legacy EV fields preserved.
- **TEST_ONLY**: none.

### 2.3 Contract properties (verified)

| Property | Status | Evidence |
|---|---|---|
| Immutable / frozen | ✅ | `@dataclass(frozen=True)`; validator TRACE-002 |
| Typed | ✅ | typed dataclass fields |
| Deterministic | ✅ | no hidden mutable state; all inputs from authoritative sources |
| Serializable | ✅ | `to_dict()` → flat dict (camelCase aliases) |
| No mutable shared state | ✅ | frozen; no module globals |
| No EV/risk/capital/decision calc inside | ✅ | validator TRACE-001/TRACE-003 |

---

## 3. CONSTRUCTOR

`DecisionTrace(...)` — all fields optional / defaulted (backward compatible).
No `__post_init__` computation. It is a pure record.

## 4. PRODUCER

**Single producer:** `EVEngine.compute_ev` (line ~166). The trace is assembled
from values *already produced* by the pipeline:
- EV / components from `_decide`/`compute_ev`
- `decision_state` from `DecisionState.from_legacy(decision)`
- identity / symbol / strategy / confidence from payload

The EV Engine does NOT call capital engines, does not recompute EV, and does not
create a new decision for the trace. It *assembles evidence*.

## 5. SERIALIZATION / PERSISTENCE

- `to_dict()` serializes to camelCase for API/transport.
- `ExpectedValueResult.to_dict()` embeds `decision_trace.to_dict()`.
- `EVRepository.save(result.to_dict())` persists the record (append-only).
- `opportunity_mapper` reads `ev_detail.decision_trace` for display.

## 6. CONSUMERS (read-only)

| Consumer | Classification | Reads |
|---|---|---|
| `opportunity_mapper.py` | READ_MODEL / DASHBOARD | `decisionTrace` passthrough |
| `opportunities_service.py` | READ_MODEL / DASHBOARD | aggregates `decision_state` counts |
| `signal_manager.py` / `signal_engine.py` | OBSERVABILITY (label only) | `decision_trace` metadata key (NOT the artifact) |
| `risk_engine.py` | OBSERVABILITY | `trace_id` / `decision_trace` string id |

No consumer mutates `DecisionTrace`; no consumer reconstructs EV/decision from
raw inputs when the trace exists.

## 7. TESTS / GOVERNANCE

- `backend_v2/tests/test_phase2b_decision_trace.py` — 19 focused Phase 2B tests.
- `governance/validators/decision_trace_validator.py` — TRACE-001..004 guards.
- `governance/machine/canonical_data_dictionary.json` — `FIELD.DECISION.TRACE`
  owner `ENG.CAPITAL`.
- `governance/machine/state_ownership_matrix.json` — `FIELD.DECISION.TRACE`
  write_owner `ENG.CAPITAL`.

## 8. API EXPOSURE

`DecisionTrace` is exposed via `ExpectedValueResult.to_dict()` →
`decision_trace` dict (camelCase). It is a read-model projection; the trace
itself is never writable through the API.

---

## VERDICT

`DecisionTrace` is a **sufficiently complete canonical decision artifact** that
downstream systems (Learning / Research / Explainability / Backtesting /
Portfolio / Dashboard) can consume it without reconstructing decision logic.
All Phase 2B additive fields are present and populated from existing
authoritative runtime contracts. No fabrication of values.
