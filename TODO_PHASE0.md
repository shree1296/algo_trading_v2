# Phase 0 — Governance & Registries (Implementation Tracker)

Authority: PHASE0_IMPLEMENTATION_SPEC.md > TRANSFORMATION_ROADMAP.md > ENTERPRISE_IMPLEMENTATION_SPEC.md
Rule: Create ONLY governance artifacts. Zero runtime impact. No backend_v2/eventbus, engines, CQRS, projections, API, memory, explainability, infra.

**Status: PHASE 0 COMPLETE** — all Phase -1 + Phase 0 tasks delivered, validated, and recorded. See `TRANSFORMATION_ROADMAP.md`.

## Rollback (Decision A)
- [x] Move `backend_v2/eventbus/*` (Phase 1 runtime) out of active codebase → `phase1_patches/eventbus/`
- [x] Verify `backend_v2/` has zero new runtime modules from Phase 1
- [x] Verify `import backend_v2.eventbus` no longer resolves

## Phase -1 (Architecture Inventory, read-only)
- [x] Create `governance/` root: README.md, .gitignore, GRAMMAR.md
- [x] Create `governance/specs/` mirrors of Constitution + Companion
- [x] Create `governance/fixtures/` — 9 seed JSON files (fields, engines, events, decisions, formulas, features, projections, apis, dependencies) each with 6 metadata fields
- [x] Create `governance/validators/no_runtime_leak.py`

## Phase 0 (Registries + Validators)
- [x] Create `machine/registry_index.json`
- [x] Create `validators/models.py` + `validators/__init__.py`
- [x] Create `validators/markdown_renderer.py`
- [x] Create `validators/reference_resolver.py` + `validators/id_uniqueness.py`
- [x] Create `validators/version_validator.py`
- [x] Create remaining validators (ownership, formula, event_schema, decision, projection, api_contract, engine_contract, dependency, drift, fingerprint, report_writer, dashboard_writer, dashboard_immutability)
- [x] Create `validators/governance_runner.py`
- [x] Create `governance/tests/` — 8+ architecture tests (23 tests, all passing)
- [x] Author the 26 `machine/*.json` registries (dependency order)
- [x] Render `registries/*.md` + `artifact/dashboard/*`
- [x] Wire CI gate (runner invocation) — `.github/workflows/governance-gate.yml` + `scripts/run_governance_gate.py`
- [x] Edit `pytest.ini` to include `governance/tests`
- [x] Run governance runner + full backend suite; verify zero runtime impact
- [x] Record `PHASE0_COMPLETE` in TRANSFORMATION_ROADMAP.md

## Final Verification (accepted)
- [x] Governance runner exit code 0 (no ERROR/CRITICAL); validation_report.json: 0 errors, 49 warnings, 48 info
- [x] 23/23 governance pytest tests pass
- [x] `backend_v2/eventbus` does not exist; `phase1_patches/eventbus/` preserves the Phase 1 work
- [x] `import backend_v2.app` succeeds (backend unchanged — zero runtime impact)
- [x] Fingerprint stable: SHA256 `b5ca21142c554418fe1598668b5e61f49e00064742892c3828a5816552c38f5c` over 26 registries
- [x] Rendered 26 `registries/*.md` + 6 `artifacts/dashboard/*.json` + 3 `artifacts/ci/validation_report.*`

