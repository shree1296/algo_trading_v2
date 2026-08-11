# PHASE 2C — B5 REMEDIATION PLAN (EXPLICITLY APPROVED — NOT IMPLEMENTED)
 
**Status:** EXPLICITLY APPROVED (Option D) on 2026-08-11. Future implementation spec.
NO production code, tests, schemas, or runtime were modified.
**Repo evidence:** branch `main`, HEAD `c4f11bb`.
 
---
 
## 1. OBJECTIVE
 
Establish the smallest safe remediation so that every learning record answers:
 
> Which exact DecisionTrace produced the decision that generated this execution,
> prediction, outcome and learning record?
 
via an explicit, deterministic reference (`decision_trace_id`) to the authoritative
immutable `DecisionTrace` artifact. Never reconstruct or infer DecisionTrace.
 
---
 
## 2. APPROVED ARCHITECTURE (Option D)
 
```
EVEngine (sole producer, immutable DecisionTrace)
  └─ decision_trace_id = DecisionTrace.trace_id (artifact key)
       │  (B1 mechanics: compute_ev within live trace context captures lifecycle_trace_id)
       ▼
live decision payload ── carries decision_trace_id (additive)
       ▼
Execution → POSITION_OPENED_EVENT  (trace_id, execution_identity, decision_trace_id?)
       ▼
Prediction.decision_trace_id  (persisted, file-backed)
       ▼
Outcome.decision_trace_id
       ▼
LearningDatasetBuilder (authoritative Prediction + Outcome + decision_trace_id)
       ▼
LearningDatasetRecord (decision_trace_id, lifecycle_trace_id, execution_identity, prediction_id)
```
 
- `lifecycle_trace_id` is a **1:N index only**, NEVER a selector.
- Deterministic resolution: by `decision_trace_id` (artifact key) → exactly 0/1.
- Never infer DecisionTrace from `lifecycle_trace_id`, timestamps, strings, names,
  `opportunity_id`, `candidate_id`, `order_id`, `prediction_id`, or matching values.
- No new correlation service, trace service, engine, model, or `DecisionTraceV2`.
 
---
 
## 3. FINAL ARCHITECTURE REVIEW (verified against repository)
 
| # | Question | Verified finding |
|---|---|---|
| 1 | Where DecisionTrace is persisted | Embedded dict in EV record (`expected_value_models.py:87-88`), appended by `EVEngine.compute_ev` → `repository.save(result.to_dict())` (`ev_engine.py:207`) |
| 2 | Authoritative repository/API | `EVRepository` — append-only, `save`/`list`/`for_opportunity` (LIST) |
| 3 | Stable artifact id for `decision_trace_id` | `DecisionTrace.trace_id` (`ev_engine.py:166-167`: `str(opp_id) if opp_id else ev_<epoch_ms>`) |
| 4 | Reference changes DecisionTrace semantics? | NO (downstream field only; frozen class untouched) |
| 5 | Prediction produced/persisted | `prediction_lifecycle_manager.py:160-204`; `storage/prediction_repository.py` (JSON file) |
| 6 | Outcome produced/persisted | EVALUATED-event evaluation; `storage/outcome_repository.py` (in-memory) |
| 7 | LearningDatasetRecord produced/persisted | `learning_dataset_builder.py:14` @ `outcome_runtime.py:277`; `OutcomeRepository.save_dataset_row` (`:55`) |
| 8 | Exact propagation points | live payload → `execution_manager.py:291-302,404-442` → `prediction_lifecycle_manager.py:160-204` → `outcome_runtime.py:260-283` → builder |
| 9 | Existing contracts carrying it additively | `CapitalAllocationResult`, `ExecutionResult`, POSITION_OPENED_EVENT, PredictionEvaluatedEvent (all additive-optional) |
| 10 | Migration required? | NO (JSON-file + in-memory stores; additive key auto-persists) |
| 11 | Second DecisionTrace owner? | NO (resolver = read-only index over existing owner) |
 
---
 
## 4. IMPLEMENTATION SPEC (minimum future changes)
 
### A. DecisionTrace
- **Identity:** `DecisionTrace.trace_id` (artifact key).
- **Owner:** `EVEngine` — sole producer (`ev_engine.py:162-206`).
- **Persistence:** inside EV record dict; owner `EVRepository`.
- **`decision_trace_id` obtained by:** copying the produced `DecisionTrace.trace_id` at the
  live decision evaluation point. Never derived/inferred.
- **Immutability:** frozen; never mutated; never recomputed.
 
### B. Prediction
- **Field:** `decision_trace_id` (additive optional).
- **Producer:** `prediction_lifecycle_manager.py` (`:160-204`).
- **Source:** `POSITION_OPENED_EVENT` payload (from Execution when present).
- **Persistence:** `storage/prediction_repository.py` (JSON file; no migration).
 
### C. Outcome
- **Field:** `decision_trace_id` (additive optional).
- **Propagation source:** persisted Prediction record (same key) forwarded through
  `outcome_runtime.py`.
- **Persistence:** `storage/outcome_repository.py` (in-memory).
 
### D. LearningDatasetRecord
- **Field:** `decision_trace_id` + `decision_reference` (`OK` | `INCOMPLETE`).
- **Propagation source:** `LearningDatasetBuilder.build(prediction, evaluation)` @
  `outcome_runtime.py:277`.
- **Persistence:** `OutcomeRepository.save_dataset_row` (`outcome_repository.py:55`).
 
### Reference entry and propagation (exact)
```
EVEngine.compute_ev
  → DecisionTrace.trace_id → decision_trace_id (live decision payload, additive)
  → ExecutionEngine / POSITION_OPENED_EVENT
  → Prediction.decision_trace_id
  → Outcome.decision_trace_id
  → LearningDatasetBuilder
  → LearningDatasetRecord.decision_trace_id
```
 
---
 
## 5. RESOLUTION CONTRACT
 
```
resolve(decision_trace_id):
  exactly 1 artifact   → return it
  0                    → UNRESOLVED / quarantine / INCOMPLETE (existing repository conventions)
  >1                   → INTEGRITY FAILURE; NEVER choose arbitrarily
 
forbidden:
  lifecycle_trace_id selection
  opportunity_id / candidate_id inference
  timestamp / string matching
  DecisionTrace reconstruction
```
 
Implemented as a read-only index by artifact id inside `EVRepository` (existing owner).
No new correlation service.
 
---
 
## 6. FAILURE-HANDLING POLICY
 
| Case | Behavior | Convention |
|---|---|---|
| DecisionTrace exists | row COMPLETE, reference resolves 1:1 | valid record |
| Missing reference | `decision_trace_id=None` → INCOMPLETE | existing "never fabricates" convention (cf. CapitalEngine None + non-SUCCESS) |
| Multiple DecisionTraces | resolve by artifact id only (0/1); lifecycle index returns list | ambiguity → integrity failure, no row |
| Zero DecisionTraces | no fabrication | INCOMPLETE |
| Duplicate outcome | B4 EVALUATED/LEARNED gate idempotency | append-only repo unchanged |
| Restart/replay | persisted `decision_trace_id` → deterministic lineage | file-backed Prediction + dataset rows |
 
---
 
## 7. LEARNING BOUNDARY
 
`LearningDatasetBuilder` consumes: authoritative Prediction, authoritative
Outcome/evaluation, explicit `decision_trace_id`, authoritative DecisionTrace (via
resolver), and the existing lifecycle/execution identities.
 
MUST NOT: recompute EV; recompute probability/risk/capital; reconstruct DecisionState;
reconstruct DecisionTrace from analytics; reconstruct DecisionTrace from patterns; select
DecisionTrace by `lifecycle_trace_id`.
 
Analytics/pattern data remain enrichment only.
 
---
 
## 8. B3 DETERMINATION
 
Current: `Outcome → prediction_id → Prediction → trace_id + execution_identity`
(persisted) — **PARTIAL**; no `Outcome → DecisionTrace`.
 
After approved spec: `Outcome.decision_trace_id → resolve() → exact DecisionTrace` closes
the *reference* gap. B3 becomes **PASS in production only when** `decision_trace_id` is
populated on the live decision path (reference-carrier prerequisite per B1 mechanics;
today `CapitalEngine.allocate` never invokes EV — `capital_engine.py:69-182`).
 
**B3: PARTIAL.** Remaining dependency: populate `decision_trace_id` on the live decision
path. Do NOT mark B3 PASS merely because fields exist.
 
---
 
## 9. GOVERNANCE (future assertions — B5-001..B5-010)
 
Follow the existing `governance/validators/decision_trace_validator.py` `n1..n4` rule
pattern. Do not implement now.
 
- **B5-001** Learning record carries an explicit `decision_trace_id` (or explicit INCOMPLETE).
- **B5-002** `decision_trace_id` resolves to exactly one persisted DecisionTrace (0/1).
- **B5-003** `lifecycle_trace_id` never acts as selector (1:N index only).
- **B5-004** DecisionTrace remains immutable.
- **B5-005** EVEngine remains sole producer.
- **B5-006** Learning never reconstructs DecisionTrace.
- **B5-007** Missing reference cannot silently pass (None → INCOMPLETE; never inferred).
- **B5-008** Multiple candidates cannot silently pass (ambiguity → integrity failure).
- **B5-009** Identities remain distinct (decision_trace_id != lifecycle_trace_id !=
  execution_identity != prediction_id != candidate_id != order_id).
- **B5-010** Replay is deterministic (persisted reference; historical records → INCOMPLETE,
  never fabricated).
 
---
 
## 10. TEST DESIGN (future — DO NOT implement now)
 
1. Prediction receives the exact `decision_trace_id`.
2. Outcome preserves it.
3. LearningDatasetRecord preserves it.
4. Resolver returns exactly one artifact.
5. Missing reference never fabricates one.
6. Multiple matches never select arbitrarily.
7. `lifecycle_trace_id` never used as selector.
8. DecisionTrace remains immutable.
9. EVEngine remains sole producer.
10. `execution_identity != lifecycle_trace_id`.
11. `prediction_id !=` DecisionTrace identity.
12. Replay/duplicate events remain idempotent.
13. Learning consumes the authoritative DecisionTrace.
14. No reconstruction occurs.
15. Full lineage: `LearningDatasetRecord → Outcome → Prediction → execution_identity →
    lifecycle_trace_id → decision_trace_id → exact DecisionTrace`.
 
---
 
## 11. COMPATIBILITY
 
- **Additive, non-breaking** (optional fields; no event contract changes).
- **Old Prediction/Outcome:** `decision_trace_id` absent/None.
- **Old dataset rows:** `decision_trace_id=None`, `decision_reference=INCOMPLETE`.
- **Migration:** none.
- **Historical replay:** INCOMPLETE; NEVER fabricate references.
 
---
 
## 12. FILE IMPACT
 
### MAY CHANGE (minimum required files only)
- `backend_v2/layer19_capital/ev_repository.py` — read-only index/resolver by
  `decision_trace.trace_id` (0/1) under the EV persistence owner.
- `backend_v2/layer10_outcomes/prediction_lifecycle_manager.py` — record
  `decision_trace_id` from POSITION_OPENED_EVENT.
- `backend_v2/layer10_outcomes/outcome_runtime.py` — forward `decision_trace_id` to builder.
- `backend_v2/layer10_outcomes/learning_dataset_builder.py` — emit `decision_trace_id` +
  `decision_reference` (existing `.get()` pattern).
- `backend_v2/layer9_execution/execution_manager.py` — thread `decision_trace_id` on the
  live event (analogous to existing `trace_id` + `execution_identity` at `:291-302,404-442`).
 
### Likely NO change (verify at implementation)
- `backend_v2/storage/prediction_repository.py` (wholesale JSON persistence).
- `backend_v2/storage/outcome_repository.py` (wholesale row persistence).
- `backend_v2/layer19_capital/decision_trace.py` (frozen contract).
 
### MUST NOT CHANGE
- EV calculation: `ev_engine.py`, `capital_engine.py`, `capital_allocator.py`,
  `position_sizer.py`, `kelly_optimizer.py`, `capital_validator.py`, `capital_competition.py`,
  `opportunity_allocator.py`.
- DecisionTrace producer semantics (EVEngine).
- Layer 8 risk; `trace_id_service`; `execution_identity` generation.
- `layer14_learning/*` (stay BLOCKED); Pattern Discovery; AdaptiveLearning; MetaAI;
  Portfolio; frontend.
 
---
 
## 13. NON-GOALS
 
- Redesign B1; redo B2/B4/B6/B7.
- Implement Pattern Discovery / Adaptive Learning / Meta AI / Portfolio.
- Make `DecisionTrace.outcome_reference` required (optional reverse link only).
- Schema/migration/frontend work.
 
---
 
## 14. STOP / STATUS
 
```
PHASE 2C B5 ARCHITECTURE APPROVAL
 
Forensic finding:
 B5-A / B5-D / B5-E
 
DecisionTrace authoritative:
 YES
 
Recommended architecture:
 OPTION D
 
Reference:
 decision_trace_id
 
Lifecycle trace:
 1:N INDEX ONLY — NOT SELECTOR
 
Resolution:
 EXACT ARTIFACT ID — 0/1
 
B3:
 PARTIAL (remaining dependency: populate decision_trace_id on the live decision path)
 
Learning:
 MUST CONSUME AUTHORITATIVE DECISIONTRACE
 
Reconstruction:
 FORBIDDEN
 
Production implementation:
 NOT PERFORMED
 
Architecture approval:
 APPROVED
 
NEXT GATE:
 B5 REMEDIATION IMPLEMENTATION
```
 
STOP after architecture decision/specification. DO NOT IMPLEMENT B5.