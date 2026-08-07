# Phase 1 Rollback (Decision A) — Restore Pure Phase 0 Baseline

Authority: Decision A + PHASE0_IMPLEMENTATION_SPEC.md (Phase 0 isolation)
Rule: Active codebase must remain a pure Phase 0 baseline. No Phase 1 runtime modules.

## 1. Preserve Phase 1 work
- [x] Copy `backend_v2/eventbus/instance.py` -> `phase1_patches/eventbus/instance.py`
- [x] Copy `backend_v2/eventbus/event_contract_registry.py` -> `phase1_patches/eventbus/event_contract_registry.py`

## 2. Remove Phase 1 runtime leakage
- [x] Delete `backend_v2/eventbus/` package (16 files)

## 3. Restore original runtime wiring
- [x] Revert `backend_v2/core/application.py` (remove enterprise bus registration block)
- [x] Revert `backend_v2/core/dependencies.py` (remove get_enterprise_event_bus + __all__ entry)

## 4. Remove Phase 1 tests
- [x] Delete `backend_v2/tests/eventbus/test_eventbus_phase1.py`

## 5. Revalidate Phase 0
- [x] Governance Runner passes (exit 0)
- [x] Governance validators pass (registry, ownership, dependency, no-runtime-leak, dashboard-immutability)
- [x] All governance tests pass (23 passed)
- [x] `import backend_v2.app` succeeds (application + dependencies import cleanly)
- [x] `import backend_v2.eventbus` no longer resolves
- [x] Backward compatibility confirmed (legacy bus untouched)

## Deliverables
- [x] Report files preserved / removed / reverted
- [x] Validation report + test summary + runner result
