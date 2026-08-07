# Phase 1 — Enterprise Event Bus (Implementation Task Tracker)

Authority: ENTERPRISE_IMPLEMENTATION_SPEC.md (Phase 1) > TRANSFORMATION_ROADMAP.md > ENTERPRISE_ARCHITECTURE.md
Rule: Backward compatible with `backend_v2.core.event_bus`. Zero Dashboard UI change. Governance-gated. Additive + reversible.

## Approved Plan (with refinements)
- [ ] Step 1 — Restore the full eventbus package from `phase1_patches/eventbus/` → `backend_v2/eventbus/` (16 modules)
- [ ] Step 2 — Complete governance integration in `bus.py`/`instance.py`:
  - [ ] Add `EventContractRegistry` loaded from `EVENT_SCHEMA_REGISTRY`
  - [ ] Add `enable_contract_validation` constructor option
  - [ ] Expose `self.contracts`
  - [ ] Validate every published envelope; reject/mark unknown events
  - [ ] Record governance metrics
  - [ ] Support configurable behavior: STRICT / WARN / DISABLED
- [ ] Step 3 — Wire as backward-compatible compatibility facade (DI only; legacy bus untouched)
  - [ ] Add `get_enterprise_bus()` DI provider in `dependencies.py`
  - [ ] Register `enterprise_event_bus` in DependencyContainer during `application.py` lifespan
- [ ] Step 4 — Keep legacy bus intact (`core/event_bus.py` NOT deleted)
- [ ] Step 5 — Add Phase 1 test suite under `backend_v2/tests/eventbus/`:
  - [ ] test_event_envelope.py
  - [ ] test_event_store.py
  - [ ] test_ordering.py
  - [ ] test_idempotency.py
  - [ ] test_dead_letter.py
  - [ ] test_replay.py
  - [ ] test_contract_registry.py
  - [ ] test_bus.py (latency <10ms + backward compat)
  - [ ] test_backward_compatibility.py
  - [ ] test_event_schema_validation.py
  - [ ] test_subscription_health.py
  - [ ] test_partitioning.py
- [ ] Step 6 — Validation (in order):
  - [ ] Governance Runner exits 0
  - [ ] Governance tests pass
  - [ ] EventBus unit tests pass
  - [ ] Replay tests pass
  - [ ] Latency benchmark <10ms
  - [ ] Backward compatibility tests pass
  - [ ] Rollback verification
  - [ ] Application import verification (`import backend_v2.app`)
- [ ] Step 7 — Documentation:
  - [ ] `PHASE1_VALIDATION_REPORT.md`
  - [ ] `PHASE1_MIGRATION_REPORT.md` (changed files, compatibility matrix, rollback steps, limits, approvals, perf)
  - [ ] Update `TODO_PHASE1.md`
  - [ ] Record Phase 1 milestone in `TRANSFORMATION_ROADMAP.md`

## Constitutional Compliance
- [ ] Dashboard UI untouched
- [ ] No business logic moved
- [ ] Additive implementation
- [ ] Reversible
- [ ] Governance gated
- [ ] Backward compatible
