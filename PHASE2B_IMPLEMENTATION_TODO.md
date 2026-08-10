# PHASE 2B — CANONICAL DECISIONTRACE & DECISION LIFECYCLE HARDENING — TODO

Status: COMPLETE / VERIFIED (final gate PASS)

## Steps
- [x] Phase 2A audit complete & source-verified (per prior phase)
- [x] Source-verify signal.confirmed = OBSERVABILITY ONLY (no change)
- [x] Source-verify DecisionState lifecycle producers (EXIT/PARTIAL/SCALE_IN/SCALE_OUT have NO producer — report as gap, do not invent)
- [x] Step 1: Extend frozen DecisionTrace additively (decision_trace.py)
- [x] Step 2: Wire new fields from EVEngine (ev_engine.py) — single producer, no EV math change
- [x] Step 2a: Refine decision_trace_validator.py TRACE-003 regex (no false positive on field declaration; still catches real mutation)
- [x] Step 3: Reconcile governance registries (decision_registry.json, state_ownership_matrix.json, canonical_data_dictionary.json)
- [x] Step 4: Add focused Phase 2B regression tests (`backend_v2/tests/test_phase2b_decision_trace.py` — 19 tests)
- [x] Step 5: Run governance suite + backend regression tests (71 passed; governance runner exit 0)
- [x] Step 6: Produce closure documents (6)
- [x] Step 7: Final Phase 2B gate + status report (PHASE_2B_STATUS.md — PASS)

## Constraints (non-negotiable)
- Preserve @dataclass(frozen=True)
- EVEngine remains single DecisionTrace producer
- EVEngine._decide remains sole FINAL decision producer
- SignalEngine = RAW_SIGNAL only; CurrentDecisionService = observer only
- No signal.confirmed behavioral change
- Layer 19 sole capital authority; CAP-003 closed
- No EV math change; ExpectedValueResult canonical
- No frontend/API/UI changes
- No fabricated lifecycle producers
- All existing Phase 2A tests remain green
