# Phase 2C B5 — Learning Consumption Forensic Audit

**Audit date:** 2026-08-10  
**Scope:** Production learning boundary only. No production logic, schema, or test was changed.

## Executive finding

**B5 = OPEN / REMEDIATION REQUIRED.** The persisted learning-dataset record is built from a persisted `Prediction` dictionary and an `evaluation_result` dictionary. It neither receives nor resolves the immutable canonical `DecisionTrace` artifact. Separately, Layer 14 learning consumes analytics and patterns, not a decision artifact or learning-dataset record.

Failure classification: **B5-A (DecisionTrace completely absent)**, **B5-D (Prediction/Outcome substitute)**, and **B5-E (multiple competing learning sources)**. The evidence does not support a direct artifact reference that is merely unresolved or non-authoritative: no such reference reaches the boundary.

## Authoritative DecisionTrace contract

`backend_v2/layer19_capital/decision_trace.py:68` defines frozen `DecisionTrace`. `EVEngine.compute_ev()` is its sole production creator (`ev_engine.py:162-206`) and attaches it to `ExpectedValueResult.decision_trace` (`expected_value_models.py:56`). Its decision-artifact identity is `DecisionTrace.trace_id`; its distinct explicit lifecycle relation is `DecisionTrace.lifecycle_trace_id`, captured from `trace_id_service.current_id` at `ev_engine.py:171`.

The audit found no DecisionTrace persistence or retrieval service consumed by Execution, Prediction, Outcome, LearningDatasetBuilder, LearningManager, or AdaptiveLearning.

## Learning runtime path

```text
PREDICTION_EVALUATED_EVENT
  -> OutcomeRuntime._handle_event(payload)
  -> _build_and_persist_dataset_row(prediction_id, evaluation)
  -> PredictionLifecycleManager.get_prediction(prediction_id)
  -> LearningDatasetBuilder.build(prediction, evaluation)
  -> OutcomeRepository.save_dataset_row(row)
```

`OutcomeRuntime` invokes the builder at `backend_v2/layer10_outcomes/outcome_runtime.py:277`; this is the sole production invocation. The builder signature is exactly `build(prediction: dict, evaluation: dict)` (`learning_dataset_builder.py:14`). `OutcomeRuntime` creates the row and `OutcomeRepository.save_dataset_row()` persists it; the Prediction's `LEARNED` state is only an idempotency guard.

### Input provenance

| Row group | Actual source | Canonical DecisionTrace consumed? |
|---|---|---|
| prediction id, market regime, option chain, features, scanner/probability outputs, signal, risk, execution status | persisted Prediction | No |
| lifecycle `trace_id`, `execution_identity`, candidate, pattern, score, probability, confidence, strategy, instrument | copied persisted Prediction fields | No |
| models, risk/approval reasons, latency/slippage/spread, entry/exit/stop/target | copied persisted Prediction fields | No |
| outcome, PnL, correctness, directional accuracy | evaluation result / Outcome | No |

The builder has no DecisionTrace parameter, import, lookup, validation, or output reference. It carries no artifact identity, `lifecycle_trace_id`, serialized immutable artifact, or resolvable authoritative foreign key.

### Fallback

If the persisted Prediction cannot be retrieved, `OutcomeRuntime` builds a minimal Prediction-shaped dictionary from evaluation fields (`outcome_runtime.py:261-274`). This does not reconstruct a DecisionTrace, but it permits a learning row without any persisted Prediction or DecisionTrace evidence.

## Identity lineage analysis

| Identity | Current role | Why insufficient for B5 |
|---|---|---|
| `DecisionTrace.trace_id` | Decision-artifact identity | absent below Layer 19 |
| `DecisionTrace.lifecycle_trace_id` | explicit reference to live lifecycle at EV creation | not persisted/resolved as a DecisionTrace relation below Layer 19 |
| `trace_id` | live lifecycle identity copied through Execution → Prediction → Outcome → row | id equality is not artifact consumption |
| `execution_identity` | per-attempt identity | distinct from DecisionTrace |
| `prediction_id` | prediction/outcome key and row idempotency key | not decision evidence |
| candidate/copied context | projection metadata | not decision evidence |

`ExecutionManager` propagates only `trace_id` and `execution_identity` into position/event context (`execution_manager.py:273-302`, `:404-440`). `PredictionLifecycleManager` copies those values into Prediction (`prediction_lifecycle_manager.py:104-206`). Neither propagates a DecisionTrace object/reference.

## Reconstruction analysis

The audited Layer 10/14 learning code does not literally recompute EV, probability, capital, risk, or decision state. But `LearningDatasetBuilder` creates a derived decision representation from copied option-chain/features, scanner/probability outputs, signal, risk, pattern, confidence, reasons, and execution fields (`learning_dataset_builder.py:17-62`). These may be valid supplemental features; because the canonical artifact is absent, they currently substitute for authoritative decision evidence.

Upstream `PredictionLifecycleManager._build_prediction_payload()` also derives defaults (`strategy`, `market_regime`, `probability`; `prediction_lifecycle_manager.py:117-155`), confirming Prediction is an assembled lifecycle projection, not the immutable canonical decision artifact.

## LearningManager / AdaptiveLearning

Layer 14 is a separate intake. `LearningRuntime` subscribes only to analytics and pattern events (`layer14_learning/learning_runtime.py:16-28`). `LearningManager` forwards `payload["metrics"]` and pattern lists (`learning_manager.py:31-49`). `AdaptiveLearning` stores snapshots and optimizes from analytics/patterns (`adaptive_learning.py:20-70`). It has no bridge from the Layer 10 dataset repository and receives no DecisionTrace-backed learning evidence.

This establishes B5-E: Layer 10 Prediction/Outcome row construction and Layer 14 analytics/pattern learning are competing, independent sources.

## B3 / B5 relationship

**B3 = PARTIAL.** The following is explicit and persisted:

```text
Outcome -> prediction_id -> persisted Prediction -> trace_id + execution_identity
```

But the required authoritative DecisionTrace segment is absent:

```text
Outcome -X-> DecisionTrace reference/resolver -X-> DecisionTrace.lifecycle_trace_id -X-> DecisionTrace
```

DecisionTrace's lifecycle reference can equal a live `trace_id` at creation, but the repository has no persisted/retrievable mapping from Outcome (or Prediction/execution) to the exact artifact. Matching values are not an artifact reference, so B3 cannot be closed for the requested Outcome → DecisionTrace proof.

## Test evidence

- `rg`/call-site analysis found exactly one production builder invocation: `OutcomeRuntime._build_and_persist_dataset_row()`.
- Production search found no DecisionTrace consumer/resolver in Layer 9, Layer 10, Layer 14, or storage.
- Bundled Python `compileall` passed for audited Layer 10, Layer 14, and DecisionTrace modules.
- Required pytest suites were attempted without changing tests. They could not start: `venv/pyvenv.cfg` points to missing `C:\Users\Romala\AppData\Local\Programs\Python\Python311\python.exe`; bundled Python has no `pytest`. This is an environment dependency, not a green result and not an architectural disposition.

## Architectural risk

The system can train on copied Prediction/analytics state without proving which immutable decision evidence authorized it. It cannot deterministically replay or audit the exact decision state, EV/probability/risk/capital context, especially when projections evolve or multiple decisions share a lifecycle.

## Smallest safe remediation proposal — not implemented

1. Persist the canonical immutable DecisionTrace at Layer 19, with its distinct artifact key and explicit `lifecycle_trace_id`.
2. Propagate an explicit immutable DecisionTrace reference (not inferred `trace_id`) through Execution, Prediction, and Outcome.
3. Require LearningDatasetBuilder to receive the canonical artifact or resolve that reference through authoritative storage; reject missing/ambiguous resolution before row persistence.
4. Keep analytics, pattern, signal, and feature values as visibly separate supplemental features.
5. Feed Layer 14 from persisted DecisionTrace-backed learning records or their authoritative projection.

Potential future files: DecisionTrace persistence/resolution boundary; execution/prediction/outcome contracts; `learning_dataset_builder.py`; `outcome_runtime.py`; Layer 14 intake wiring/tests. The EV, Capital, Risk, Execution business logic, Prediction/Outcome evaluation logic, frontend, Pattern Discovery implementation, and Adaptive Learning algorithms must remain untouched by this gate.

## Acceptance criteria

- Every persisted learning row contains an explicit deterministic reference that resolves to the exact immutable canonical DecisionTrace.
- `trace_id`, `prediction_id`, `candidate_id`, `execution_identity`, and copied fields alone are rejected as proof.
- Missing or ambiguous DecisionTrace resolution blocks persistence.
- Decision context is read from resolved canonical evidence, never reconstructed from projections or current state.
- Tests prove full DecisionTrace → lifecycle → allocation → execution → prediction → outcome → learning lineage, identity separation, replay/restart resolution, and rejection paths.

## Final B5 gate

```text
DecisionTrace consumption:       GAP
DecisionTrace reference:         MISSING
Decision reconstruction:         PRESENT (derived Prediction/analytics substitute; no EV recomputation found)
B3 outcome linkage:              PARTIAL
LearningDatasetBuilder runtime:  PASS (runtime reachability only)
Learning lineage:                NOT PROVEN

B5: REMEDIATION REQUIRED
```

No implementation was performed.
