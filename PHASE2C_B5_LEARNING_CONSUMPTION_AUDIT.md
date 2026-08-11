# Phase 2C B5 — Learning Consumption Forensic Audit

**Audit date:** 2026-08-11 (re-verified against production code on branch `main`, HEAD `c4f11bb`)
**Scope:** Production learning boundary only. **No production logic, schema, or test was changed.**
**Method:** `rg` call-site analysis + AST/import inspection + actual pytest execution of the requested suites against the checked-in code.

## Executive finding

**B5 = OPEN / REMEDIATION REQUIRED.** The learning record is assembled by
`LearningDatasetBuilder.build(prediction: dict, evaluation: dict)` from a **persisted
Prediction dict** and an **evaluation/Outcome dict**. No canonical immutable
`DecisionTrace` artifact, reference, or resolver reaches the boundary.
 
- The only production invocation of the builder is
  `OutcomeRuntime._build_and_persist_dataset_row()` (`outcome_runtime.py:277`).
- The built row carries `prediction_id`, `trace_id` (live lifecycle), `execution_identity`,
  `candidate_id` and copied prediction/evaluation fields. It carries **no**
  `DecisionTrace.trace_id`, **no** `DecisionTrace.lifecycle_trace_id`, **no** `decision_state`,
  **no** `opportunity_id`, **no** `ev`, and **no** explicit deterministic reference that
  resolves to the canonical DecisionTrace.
- Layer 14 (`LearningManager` / `AdaptiveLearning`) is a **separate intake** that consumes
  analytics metrics and discovered patterns. It never reads the Layer 10 dataset repository
  and never receives decision evidence. In the production lifecycle its event runtime is not
  even initialized (see "Layer 14 production wiring" below).
- DecisionTrace is produced **only** by `EVEngine.compute_ev()` (`ev_engine.py:172`), which
  is invoked on the **read/competition path** (OpportunityAllocator, CapitalCompetition,
  OpportunitiesService), **not** on the live signal → risk → capital → execution → prediction
  → outcome path. `RiskEngine.evaluate()` → `CapitalEngine.allocate()` does not invoke EV.
 
Failure classification: **B5-A (DecisionTrace completely absent from the learning
boundary)**, **B5-D (persisted Prediction / Outcome evaluation used as the decision
substitute)**, and **B5-E (multiple competing learning sources)**. The repository shows no
reference that is merely "unresolved" (B5-B) or "non-authoritative" (B5-F): no DecisionTrace
identity or reference of any kind reaches the learning boundary

## Authoritative DecisionTrace contract

`backend_v2/layer19_capital/decision_trace.py:68` defines `DecisionTrace` as a frozen,
immutable observation record.
 
- **Producer (single):** `EVEngine.compute_ev()` (`ev_engine.py:172-190`) attaches it to
  `ExpectedValueResult.decision_trace` (`expected_value_models.py:56`).
- **Artifact identity:** `DecisionTrace.trace_id` — derived from the canonical opportunity id
  or `ev_<epoch_ms>` (`ev_engine.py:166`).
- **Explicit lifecycle reference:** `DecisionTrace.lifecycle_trace_id` — captured from
  `trace_id_service.current_id` at creation (`ev_engine.py:171`). Additive, optional, and
  distinct from `DecisionTrace.trace_id` (never inferred).
- **Persistence:** `EVEngine.compute_ev` calls `self.repository.save(result.to_dict())`
  (`ev_engine.py:215`); `ExpectedValueResult.to_dict()` serializes the DecisionTrace as a
  copied dict inside the EV record (`expected_value_models.py:87-88`). `EVRepository`
  (`ev_repository.py`) is an in-memory, append-only store keyed by opportunity id. There is
  **no DecisionTrace retrieval/resolution service** — nothing resolves a DecisionTrace by
  identity from storage, and no component below Layer 19 reads it.
 
Production call-site search for `DecisionTrace` / `decision_trace` across `backend_v2`
(non-test) shows consumers only in: `ev_engine.py` (producer), `expected_value_models.py`
(container), `opportunity_mapper.py` / `opportunities_service.py` (API read projection),
`signal_engine.py:138` (a **non-canonical observability label**, see TRACE-004), and
`risk_engine.py:317-318` (trace-id extraction fallback reading a string key).
**No Layer 9, Layer 10, Layer 14, or storage module consumes the DecisionTrace artifact.**
 
## Learning runtime path (verified)

```text
PREDICTION_EVALUATED_EVENT / PredictionEvaluatedEvent        (OutcomeEvaluator, outcome_evaluator.py:159-160)
  -> OutcomeRuntime._handle_event(payload)                   (outcome_runtime.py:152, subscribed at :93/:98)
  -> state == "EVALUATED" gate                                (outcome_runtime.py:157)
  -> _build_and_persist_dataset_row(prediction_id, evaluation) (outcome_runtime.py:224, def :228)
  -> prediction = lifecycle.get_prediction(prediction_id)      (outcome_runtime.py:260, prediction_lifecycle_manager.py:286)
  -> LearningDatasetBuilder.build(prediction, evaluation)      (outcome_runtime.py:277; builder :14)
  -> OutcomeRepository.save_dataset_row(row)                   (outcome_runtime.py:283; outcome_repository.py:55)
  -> PredictionLifecycleManager.transition_state(prediction_id, "LEARNED") (outcome_runtime.py:290)
```

**Who creates the learning record?** `OutcomeRuntime._build_and_persist_dataset_row()`.
- **Who invokes `LearningDatasetBuilder.build()`?** Sole production caller is
  `OutcomeRuntime` (`outcome_runtime.py:277`); lifecycle wiring registers the builder
  (`lifecycle.py:798,822,830`). `rg` confirms no other production invocation.
- **What exact object is passed into `build()`?** A plain `dict` returned by
  `PredictionLifecycleManager.get_prediction(prediction_id)` plus the `evaluation_result`
  dict from the event payload. Neither is typed; neither is a DecisionTrace.

### Input provenance (per builder field)
 
`learning_dataset_builder.py:14-63` — every row key is a `.get()` on the two dicts:

| Row group | Actual source | Canonical DecisionTrace consumed? |
|---|---|---|
| `prediction_id`, `market_regime`, `option_chain`, `feature_vector`, `scanner_outputs`, `probability_outputs`, `signal`, `risk_values`, `execution_status` | persisted Prediction (`.get`) | No |
| `trace_id` (live lifecycle), `execution_identity`, `candidate_id`, `scanner`, `scanner_score`, `pattern`, `brain_score`, `probability`, `confidence`, `strategy`, `instrument` | copied persisted Prediction fields | No |
| `specialist_model`, `scoring_models`, `risk_reasons`, `approval_reason` | copied persisted Prediction fields | No |
| `execution_latency`, `slippage`, `spread`, `entry`, `exit`, `stoploss`, `target` | copied persisted Prediction fields | No |
| `outcome`, `pnl`, `correct`, `prediction_correct`, `direction_accuracy` | evaluation result (Outcome evaluation dict) | No |
 
Note: the persisted Prediction record (created in `prediction_lifecycle_manager.py:160-204`
from `POSITION_OPENED_EVENT`) never carries several builder-expected keys (`option_chain`,
`feature_vector`, `scanner_outputs`, `probability_outputs`, `signal`, `risk_values`,
`latency_ms`, `spread`, `exit_price`, `target`). Those row cells are `None` in the real
runtime, confirming the row is a best-effort projection of the Prediction record, not a
DecisionTrace-bound artifact.

### Fallback

If the persisted Prediction cannot be retrieved **and `prediction_lifecycle_manager` is
None**, `OutcomeRuntime` builds a minimal Prediction-shaped dict from evaluation fields
(`outcome_runtime.py:261-274`). When the lifecycle manager is present (always the case in
the production bootstrap, `lifecycle.py:818-824`) and the prediction is absent, the runtime
returns without persisting (guard at `outcome_runtime.py:253-257`). The fallback never
reconstructs a DecisionTrace, but it is a degraded prediction reconstruction that can
produce a row with no persisted decision context at all.
 
## DecisionTrace consumption analysis
 
| Question | Answer |
|---|---|
| Is DecisionTrace directly consumed? | **No.** No layer below Layer 19 imports or reads it. |
| Is DecisionTrace retrieved by identity? | **No.** There is no resolver (`get_by_trace_id` / `get_by_opportunity` for the artifact). `EVRepository.for_opportunity()` returns EV records (which embed a copied `decision_trace` dict), but nothing in the learning path calls it. |
| Is DecisionTrace represented by copied fields? | **No copied DecisionTrace fields either.** The learning row does not even carry `decision_state`, `decision_trace_id`, `opportunity_id`, `expected_value`, or `lifecycle_trace_id`. |
| Is decision state reconstructed? | **Partially, from a non-authoritative source.** `PredictionLifecycleManager._build_prediction_payload()` derives `strategy`, `market_regime`, and `probability` defaults (`prediction_lifecycle_manager.py:117-155`). The builder assembles a decision-shaped projection from the Prediction dict. |
| Is EV / probability / risk / capital context reconstructed? | **No EV recomputation found.** The learning path carries `probability`/`confidence` copies only; EV, decision score, capital, and risk numbers from the EV record are absent. |
| Is there a fallback reconstruction path? | **Yes** — the minimal prediction-from-evaluation fallback (`outcome_runtime.py:261-274`), reachable only when no lifecycle manager is injected. |
| Is LearningManager consuming the canonical artifact? | **No.** `LearningManager` forwards `payload["metrics"]` (analytics) and pattern lists (`learning_manager.py:31-71`). |
| Does AdaptiveLearning receive canonical decision evidence? | **No.** `AdaptiveLearning` merges analytics snapshots and pattern lists (`adaptive_learning.py:24-45`); its optimizers consume only `analytics` + `patterns`. |

## Identity lineage analysis

The following identities are structurally distinct in the code. Their values may
coincide on some paths, but no two are interchangeable and **none is a DecisionTrace
reference**.
 
| Identity | Definition / producer | Present in learning row? | Why insufficient for B5 |
|---|---|---|---|
| `DecisionTrace.trace_id` | artifact identity: `opportunity_id` or `ev_<epoch_ms>` (`ev_engine.py:166`) | **No** | absent below Layer 19 |
| `DecisionTrace.lifecycle_trace_id` | explicit live-trace reference captured at EV creation (`ev_engine.py:171`) | **No** | not propagated, persisted, or resolved below Layer 19 |
| `trace_id` (`trace_id_service`) | canonical lifecycle identity `YYYYMMDD-HHMMSS-XXXXXX`, originated by `ScannerManager` (`scanner_manager.py:528`) | **Yes** (copied via `prediction_lifecycle_manager.py:139`, `:185`) | id equality is not artifact consumption |
| `execution_identity` | per-execution-attempt identity generated once at `ExecutionEngine.execute()` boundary, threaded through Execution/ExecutionResult/position/`POSITION_OPENED_EVENT` (`execution_manager.py:408-409,440`) | **Yes** | distinct from DecisionTrace |
| `prediction_id` | `pred-<uuid>` prediction/outcome lifecycle key (`prediction_lifecycle_manager.py:164`) and row idempotency key | **Yes** | not decision evidence |
| `candidate_id` | scanner/opportunity candidate id propagated via signal metadata (`signal_engine.py:106`) | **Yes** | projection metadata, not decision evidence |
| `order_id` / `broker_order_id` | broker-native order identities (`execution.py:16,24-26`) | **No** (order_id in Prediction only) | broker identity, not decision evidence |
 
Explicit propagation evidence:
- `ExecutionManager` stores `trace_id` + `execution_identity` in position data
  (`execution_manager.py:291-292`) and re-emits them, plus `candidate_id`/`brain_score`/
  `scanner_score`/`probability`/`confidence`/`pattern`, in `POSITION_OPENED_EVENT`
  (`execution_manager.py:404-442`). **No DecisionTrace reference is propagated.**
- `PredictionLifecycleManager` copies `trace_id`, `execution_identity`, `candidate_id`,
  `pattern`, etc. into the Prediction record (`prediction_lifecycle_manager.py:104-155`,
  `:185-191`). **No DecisionTrace reference is stored.**
- `OutcomeRuntime._handle_event` forwards `trace_id`, `execution_identity`, `candidate_id`
  into the outcome dict (`outcome_runtime.py:205-210`). **No DecisionTrace reference.**
 
The learning record therefore **cannot** answer "which exact DecisionTrace produced the
decision that generated this outcome" by reference. It can only offer a live `trace_id`
whose value *could* match a DecisionTrace's `lifecycle_trace_id` — an equality that the
code never asserts and no resolver can verify.

## Reconstruction analysis

No literal `reconstruct(...)`, `derive(decision)`, `recompute(ev)`, `recalculate`,
`infer(risk)`, or `rebuild(features)` computing EV/probability/risk/capital was found in
the Layer 10 / Layer 14 learning code (`rg` over `layer10_outcomes`, `layer14_learning`,
`storage/learning_repository.py`, `storage/outcome_repository.py` returned no such
decision-computation call sites).
 
However, **decision context is assembled (reconstructed) from non-authoritative
projections**:
 
1. `LearningDatasetBuilder` builds a decision-shaped row by copying option-chain/features,
   scanner/probability outputs, signal, risk, pattern, confidence, reasons, and execution
   fields out of the Prediction dict (`learning_dataset_builder.py:14-63`). These are
   lifecycle projections, not the immutable EV decision evidence.
2. `PredictionLifecycleManager._build_prediction_payload()` fabricates defaults for
   `strategy`, `market_regime`, and `probability` (`prediction_lifecycle_manager.py:117-120`).
3. The fallback prediction-shaped dict from evaluation fields (`outcome_runtime.py:261-274`).
 
These are best classified as **substitute decision evidence** (B5-D): legitimate
supplemental feature inputs would be fine, but here they fill the role the authoritative
DecisionTrace should occupy because the artifact is absent.
 
### Layer 14 production wiring (verified, strengthens B5-E)
 
- `LearningRuntime.initialize()` subscribes to `ANALYTICS_UPDATED_EVENT` and
  `PATTERN_LIBRARY_UPDATED_EVENT` (`learning_runtime.py:21-22`), but **no production path
  calls it**. `_bootstrap_layer14` registers `LearningManager`, `AdaptiveLearning`,
  `ModelVersionManager`, optimizers, and `LearningRegistry` only (`lifecycle.py:986-1026`);
  it never instantiates `LearningRuntime` or calls `initialize()`.
- `AnalyticsManager.initialize()` (layer 11) and `PatternManager.initialize()` (layer 12)
  are likewise **not invoked in the lifecycle bootstrap** (`_bootstrap_layer11`,
  `_bootstrap_layer12`). Their event subscriptions are therefore inactive in production.
- `OutcomeRuntime.initialize()` is the only learning-adjacent runtime actually activated in
  the production lifecycle (`lifecycle.py:847`, `application.py:252`).
 
Consequence: in the production lifecycle, (a) Layer 10 builds dataset rows from persisted
Predictions (B4), and (b) Layer 14's analytics/pattern intake is dormant. The two
"competing sources" are independent, and neither consumes DecisionTrace. When Layer 14 is
activated, it will consume analytics + patterns only.

## B3 / B5 relationship

**B3 = PARTIAL (confirmed, not silently closed).** The current implementation provides:

```text
Outcome (dict, outcome_runtime.py:187-211)
  -> prediction_id
  -> persisted Prediction (prediction_lifecycle_manager.py:160-204)
  -> trace_id (live lifecycle) + execution_identity
```

This is explicit, deterministic, and persisted for the Outcome → Prediction → live-trace
segment. But the required authoritative segment is absent:

```text
Outcome -X-> DecisionTrace reference/resolver -X-> DecisionTrace.lifecycle_trace_id -X-> DecisionTrace
```

There is **no persisted or retrievable mapping from Outcome (or Prediction / execution) to
the exact DecisionTrace artifact**. `DecisionTrace.lifecycle_trace_id` can *equal* a live
`trace_id` at creation, and the B1 tests prove that equality when EV runs inside a live
trace context — but no storage record, join, or resolver turns that value into an artifact
reference. Matching values are not an artifact reference. B3 therefore remains PARTIAL for
the requested Outcome → DecisionTrace proof.
 
B1 remains `PASS (live path) / READ-PATH GAP (documented)` per `PHASE2C_STATUS.md`: the
join `DecisionTrace.lifecycle_trace_id == trace_id_service.current_id ==
CapitalAllocationResult.trace_id` is proven through the actual producers in tests
(`test_phase2c_decisiontrace_live_join.py`, `test_phase2c_b1_full_chain.py`). Note that in
production the EV read path and the live execution path are still separate pipelines;
`RiskEngine.evaluate()` → `CapitalEngine.allocate()` never invokes EV.
 
## Evidence by file / function
 
| File:line | Role |
|---|---|
| `layer19_capital/decision_trace.py:68-137` | Canonical frozen `DecisionTrace`; `lifecycle_trace_id` field |
| `layer19_capital/ev_engine.py:162-190` | Sole DecisionTrace producer; `lifecycle_trace_id = trace_id_service.current_id` (:171) |
| `layer19_capital/expected_value_models.py:87-88` | DecisionTrace serialized into EV record dict |
| `layer19_capital/ev_repository.py:32-44` | EV record persistence (in-memory, keyed by opportunity) |
| `layer19_capital/capital_engine.py:69-182` | `allocate()` does not invoke EVEngine |
| `layer8_risk/risk_engine.py:360-429` | Live path: `capital_engine.allocate()` only; no EV / DecisionTrace |
| `layer5_scanners/scanner_manager.py:528` | Origin of live lifecycle trace (`trace_id_service.next_id()`) |
| `layer9_execution/execution_manager.py:274-302, 404-442` | Propagates `trace_id` + `execution_identity`; no DecisionTrace |
| `layer10_outcomes/prediction_lifecycle_manager.py:160-204` | Prediction record creation; `_build_prediction_payload` defaults (:117-155) |
| `layer10_outcomes/outcome_evaluator.py:145-163` | Publishes `PREDICTION_EVALUATED_EVENT` / `PredictionEvaluatedEvent` with evaluation_result |
| `layer10_outcomes/outcome_runtime.py:152-293` | Learning-row builder invocation; fallback (:261-274) |
| `layer10_outcomes/learning_dataset_builder.py:14-63` | `build(prediction: dict, evaluation: dict)` — no DecisionTrace |
| `storage/outcome_repository.py:55-58` | `save_dataset_row` (in-memory list) |
| `layer14_learning/learning_runtime.py:17-31` | Event subscriptions — never initialized in production |
| `layer14_learning/learning_manager.py:31-71` | Consumes analytics metrics + pattern lists |
| `layer14_learning/adaptive_learning.py:24-76` | Consumes analytics + patterns; optimizers; no dataset/decision intake |
| `core/lifecycle.py:779-849` (layer10), `986-1026` (layer14), `_bootstrap_layer11/12` | Wiring: OutcomeRuntime initialized; Layer 11/12/14 runtimes not initialized |
| `services/learning_service.py:55-64` | Dashboard read-model projection only (non-live mode) |
 
## Test evidence (executed 2026-08-11, no tests modified)
 
Environment was made runnable (dependency installation only: pytest, kiteconnect,
fastapi, uvicorn, httpx2). No production code or test was changed.
 
Requested suites (consolidated run):
 
| Suite | Result |
|---|---|
| Phase 2B DecisionTrace (`test_phase2b_decision_trace.py`) | PASS |
| Phase 2C B1 full-chain (`test_phase2c_b1_full_chain.py`) | PASS |
| Phase 2C live join (`test_phase2c_decisiontrace_live_join.py`) | PASS |
| Phase 2C B4 learning runtime (`test_phase2c_b4_learning_dataset_runtime.py`) | PASS |
| Phase 2C B6 outcome wiring (`test_phase2c_b6_outcome_runtime_wiring.py`) | PASS |
| Layer 10 (`test_layer10_outcomes.py`) | PASS |
| Layer 14 learning (`test_layer14_learning.py`) | 1 FAIL (see below) |
| Learning contract / replay / runtime e2e / validation | PASS |
| Layer 19 capital (`test_layer19_capital.py`) + Layer 8 risk (`test_layer8_risk.py`) | PASS |
| Layer 8 execution (`test_layer8_execution.py`) | 6 FAIL (see below) |
| Governance (`governance/tests`, `test_layer15_governance.py`) | 1 FAIL (see below) |
| `governance_runner` (`python3 -m governance.validators.governance_runner`) | exit code 0 |
| Layer 11/12 + eventbus + engines | 177 passed / 1 failed (see below) |
 
Consolidated requested-suite count: **133 passed, 8 failed**.
 
Failure disposition (stale tests / wiring gaps, NOT B5 regressions, NOT relabeled):
 
1. `test_layer14_learning.py::test_lifecycle_initializes_layer14_services` — asserts
   `service_registry.has("learning_runtime")`; production `_bootstrap_layer14` registers
   managers/repository only and never registers or initializes `LearningRuntime`. **Stale
   test relative to production; corroborates the Layer 14 intake wiring gap.**
2. `test_layer8_execution.py` (6 tests) — `OrderBuilder.build() got unexpected keyword
   argument 'strike'` (removed parameter), `ExecutionEngine must be injected by
   LifecycleManager` (constructor changed), status `ERROR` vs `SUBMITTED`, `NOT_STARTED` vs
   `READY`. **Stale tests relative to current production constructors/contracts; unrelated
   to the learning boundary.**
3. `test_layer15_governance.py::test_lifecycle_initializes_layer15_governance_services` —
   asserts `governance_runtime` registration; production `_bootstrap_layer15` does not
   register it. **Stale test of the same lifecycle-runtime pattern.**
4. `test_layer11_analytics.py::test_analytics_manager_updates_and_publishes_event` —
   publishes `OUTCOME_RECORDED_EVENT` with `outcome:"UP"` and asserts an
   `ANALYTICS_UPDATED_EVENT` was produced; the manager's handler did not fire. Stale test
   data against the analytics handler contract; upstream of Layer 14, not the learning
   boundary decision evidence.
 
A full `backend_v2/tests` sweep was attempted but could not complete within a bounded
window (integration tests with poll/websocket loops) and was terminated; it is not required
for this audit's conclusion.
 
## Failure classification
 
**B5 = OPEN / REMEDIATION REQUIRED** — primary classifications, in order:
 
- **B5-A — DecisionTrace completely absent from the learning boundary.** No DecisionTrace
  object, dict, or reference reaches `LearningDatasetBuilder`, `OutcomeRuntime`, the
  learning row, or Layer 14.
- **B5-D — Prediction / Outcome used as a substitute.** The persisted Prediction + Outcome
  evaluation dict are the decision evidence consumed by learning.
- **B5-E — Multiple competing learning sources.** Layer 10 (Prediction/Outcome → dataset
  rows) and Layer 14 (analytics/patterns → weight/threshold optimization) are independent;
  neither consumes the other, and neither consumes DecisionTrace.
 
No B5-B (identity exists but never resolved) or B5-F (reference exists but not
authoritative): no reference exists to resolve.


## Architectural risk

The system can train on copied Prediction/analytics state without proving which immutable
EV decision evidence authorized the trade. It cannot deterministically replay or audit the
exact decision state or EV/probability/risk/capital context from a learning row, cannot
distinguish multiple decisions sharing a lifecycle, and cannot close the Outcome →
DecisionTrace lineage requested by the architecture. Enabling Layer 14's intake would add a
second independent learner fed by analytics/patterns, further widening B5-E.
 
## Remediation candidates (NOT implemented — smallest safe set)
 
1. **Persist the canonical immutable DecisionTrace at Layer 19** with its distinct artifact
   key (`DecisionTrace.trace_id`) and explicit `lifecycle_trace_id`, behind an
   authoritative repository/retrieval boundary (not the in-memory EV record store alone).
2. **Propagate an explicit immutable DecisionTrace reference** (not an inferred `trace_id`)
   through Execution → Prediction → Outcome, additively on the existing contracts, exactly
   as `execution_identity` was propagated in B2.
3. **Require `LearningDatasetBuilder` to receive the canonical artifact or resolve that
   reference through authoritative storage**; reject missing/ambiguous resolution before
   row persistence (reuse the B4 idempotency/guard structure).
4. **Keep analytics, pattern, signal, and feature values as visibly separate supplemental
   features** in the row, clearly distinct from the decision-evidence block.
5. **Feed Layer 14 from persisted DecisionTrace-backed learning records** (or their
   authoritative projection) and initialize its runtime in the lifecycle only after the
   reference exists.
 
## Files potentially affected (future remediation)
 
DecisionTrace persistence/resolution boundary (new, Layer 19); `execution.py`,
`execution_result.py`, `execution_manager.py` (additive decision reference); `prediction_lifecycle_manager.py`;
`outcome_runtime.py`; `learning_dataset_builder.py`; Layer 14 intake wiring (`learning_runtime.py`,
`lifecycle.py` `_bootstrap_layer14`); associated tests.
 
## Files that must remain untouched
 
`decision_trace.py` (canonical contract — do not mutate), `ev_engine.py`, `capital_engine.py`
/ `capital_allocator.py` / `position_sizer.py` (capital math), `risk_engine.py`, the
evaluation math in `outcome_evaluator.py`, frontend, Pattern Discovery implementation, and
Adaptive Learning algorithms. Learning-dataset **consumption** by Layer 14 may be added,
but its optimizer algorithms must not be rewritten by this gate.
 
## Acceptance criteria (for the future B5 gate)
 
- Every persisted learning row contains an explicit deterministic reference that resolves
  to the exact immutable canonical DecisionTrace.
- `trace_id`, `prediction_id`, `candidate_id`, `execution_identity`, and copied fields
  alone are rejected as proof.
- Missing or ambiguous DecisionTrace resolution blocks persistence.
Decision context is read from resolved canonical evidence, never reconstructed from
  projections or current state.
- Tests prove full DecisionTrace → lifecycle → allocation → execution → prediction →
  outcome → learning lineage, identity separation, replay/restart resolution, and rejection
  paths.

## Final B5 gate

```text
PHASE 2C B5 FORENSIC AUDIT:
DecisionTrace consumption:       GAP
DecisionTrace reference:         MISSING
Decision reconstruction:         PRESENT (derived Prediction/analytics substitute; no EV recomputation found)
B3 outcome linkage:              PARTIAL (Outcome -> prediction_id -> Prediction -> trace_id/execution_identity present and persisted; Outcome -> DecisionTrace absent)

LearningDatasetBuilder runtime:  PASS (runtime reachability only)
Learning lineage:                NOT PROVEN

B5: REMEDIATION REQUIRED
 
P0:  B1 live-path join PASS (read-path gap documented) — DecisionTrace never on live
     execution path in production; no artifact reference below Layer 19
P1:  B5-A / B5-D / B5-E — learning consumes persisted Prediction + Outcome and (when
     activated) analytics/patterns; DecisionTrace absent
P1:  B3 — Outcome has no authoritative DecisionTrace reference/resolver
P2:  Layer 11/12/14 runtime event intake not initialized in production lifecycle
     (stale lifecycle tests reflect this gap)
 
REMAINING BLOCKS:
    DecisionTrace reference propagation below Layer 19
    LearningDatasetBuilder canonical-artifact intake
    Layer 14 DecisionTrace-backed intake
    Pattern Discovery, Adaptive Learning, Meta AI, Portfolio
 
NEXT GATE:
    B5 ARCHITECTURE REVIEW / REMEDIATION DESIGN
 
IMPLEMENTATION:
    NOT PERFORMED
```

No implementation was performed.
