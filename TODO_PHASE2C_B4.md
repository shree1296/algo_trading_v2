# TODO — PHASE 2C B4: LearningDatasetBuilder Runtime Wiring

**Status:** IN PROGRESS
**Scope:** Make the EXISTING `LearningDatasetBuilder` reachable from the
Decision → Execution → Outcome lifecycle (runtime wiring only, no new engines).
**B5 remains BLOCKED.**

## Approved Sequence (execution order)

- [ ] 1. Verify LearningDatasetBuilder contract
- [x] 1. `LearningDatasetBuilder.build(prediction: dict, evaluation: dict) -> dict` — consumes prediction + evaluation_result dicts. No signature change.
- [x] 2. Verify existing dataset persistence contract
- [x] 2. `OutcomeRepository.save_dataset_row(row)` exists and is architecturally intended for dataset persistence (used by `test_layer10_outcomes.py`). Reuse it.
- [x] 3. Verify existing persistent idempotency mechanism
- [x] 3. `PredictionLifecycleManager.transition_state(pid, "LEARNED")` persists `learning_status=LEARNED` to `PredictionRepository.predictions.json` (survives restart). In-memory `_built_prediction_ids` is only a fast-path optimization.
- [ ] 4. Make minimal OutcomeRuntime wiring (inject builder+repo; build+persist row; persistent idempotency guard)
- [ ] 5. Add B4 runtime tests (`test_phase2c_b4_learning_dataset_runtime.py`)
- [ ] 6. Run focused B4 tests
- [ ] 7. Run B1 / Phase 2B regression
- [ ] 8. Run Layer 8 / 10 / 19
- [ ] 9. Run learning + execution tests
- [ ] 10. Run governance
- [ ] 11. Update documentation (PHASE2C_STATUS.md / this file)
- [ ] 12. Produce 16-section B4 report
- [ ] 13. STOP (do not proceed into B5)

## Boundary

Touch ONLY:
- `backend_v2/layer10_outcomes/outcome_runtime.py`
- `backend_v2/tests/test_phase2c_b4_learning_dataset_runtime.py`
- this tracking doc + `PHASE2C_STATUS.md`

Do NOT touch: EVEngine, DecisionTrace, CapitalEngine, Layer 8, Layer 9, LearningManager,
AdaptiveLearning, Pattern Discovery, Pattern Library, Meta AI, Portfolio, Frontend, API.

## Lineage invariant (must preserve)
`lifecycle_trace_id != execution_identity != prediction_id` — builder consumes canonical
lineage, never derives it (no timestamp/symbol/name matching, no latest trace lookup,
no order or DecisionTrace reconstruction).
