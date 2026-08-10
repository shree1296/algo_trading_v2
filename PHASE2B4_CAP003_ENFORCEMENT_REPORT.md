# PHASE 2B.4 / STEP 9 — CAP-003 ENFORCEMENT REPORT

## Status
**COMPLETE** — The capital ownership validator now machine-enforces the C2
single-capital-owner boundary via explicit CAP-003 sub-rules, with a refactored,
test-injectable scan helper and a dedicated regression test module.

## Objective (from Phase 2B.3 STEP 11, now executed)
Recorded-but-not-executed future governance change from Phase 2B.3:
> Add/strengthen a `capital_ownership_validator` (CAP-003) to permanently
> enforce the Layer 19 single-capital-owner boundary (e.g., flag any Layer 8
> capital DI registration as a violation).

This phase implements that strengthening as **Phase 2B.4 / STEP 9**.

## Scope Adhered To
- Modified ONLY the validator `governance/validators/capital_ownership_validator.py`
  and added a new test file `governance/tests/test_phase2b4_cap003_enforcement.py`.
- NO changes to backend runtime (`lifecycle.py`, `application.py`, Layer 19
  capital math, RiskEngine, portfolio_service, API, frontend, DecisionTrace,
  DecisionState).
- NO new runtime module imports; the validator remains stdlib-only and reads
  source as raw text (never imports `backend_v2` / `backend`).
- NO deletion of legacy files; deprecated-and-retained modules remain in-tree
  during the deprecation window.

## Changes Made

### 1. `governance/validators/capital_ownership_validator.py`
Refactored the monolithic CAP-003 block into a testable, module-level helper and
strengthened enforcement into explicit sub-rules:

- Added module-level `_CAP003_RULES` (CAP003-001..004) that detect genuine
  attempts to LIVE-WIRE / REGISTER / CONSTRUCT Layer 8 or legacy capital as a
  production authority:
  - **CAP003-001** — Layer 8 `capital_manager` must NOT be a live capital DI owner.
  - **CAP003-002** — Layer 8 `position_sizer` must NOT shadow the Layer 19 sizer.
  - **CAP003-003** — `CapitalOrchestrator` must NOT be live-wired as a capital owner.
  - **CAP003-004** — `RiskRuntime` must NOT be live-wired into the capital path.
- Added module-level `_is_deprecated_retained`, `_iter_repo_source_files`,
  `_read_optional`, and `_scan_cap003(report)` helpers.
- `validate_capital_ownership` now calls `_scan_cap003(report)` (replacing the
  inline monolithic block). The scan walks production `.py` files under
  `backend_v2`, skipping `tests / phase1_patches / qa / scripts / tools`.
- **False-positive protections** preserved:
  - Deprecated-and-retained modules (carrying the canonical
    `[DEPRECATED] ... LEGACY` header) are exempt → INFO allowance.
  - Display-only capital event subscribers (e.g. `current_decision_service`)
    and governance artifacts are NOT matched.
  - Layer 19's OWN canonical `capital_manager` / `position_sizer` identifiers
    are NOT flagged (tokens are Layer-8-prefixed).
- CAP-001 / CAP-002 / CAP-005 behavior unchanged.

### 2. `governance/tests/test_phase2b4_cap003_enforcement.py` (new)
Nine regression tests prove the enforcement without touching the repository
(monkeypatch injects a synthetic file set into `_iter_repo_source_files` /
`_read_optional`):

1. `test_cap003_passes_on_clean_tree` — real repo scan reports no ERROR.
2. `test_cap003_001_rejects_live_l8_capital_manager` — CAP003-001 error.
3. `test_cap003_002_rejects_live_l8_position_sizer` — CAP003-002 error.
4. `test_cap003_003_rejects_live_capital_orchestrator` — CAP003-003 error.
5. `test_cap003_004_rejects_live_risk_runtime` — CAP003-004 error.
6. `test_cap003_legacy_file_presence_not_violation` — legacy files present → PASS.
7. `test_cap003_comments_docs_not_violation` — docs/comments → PASS.
8. `test_cap003_deprecated_but_retained_is_exempt` — deprecated+retained module
   with a live token → INFO allowance, not ERROR.
9. `test_cap003_l19_canonical_capital_not_flagged` — Layer 19 canonical owner
   identifiers → PASS.

## Verification / Test Results
- **Validator syntax**: `ast.parse` → SYNTAX OK.
- **New CAP-003 tests**: `governance/tests/test_phase2b4_cap003_enforcement.py`
  → **9 passed**.
- **Existing validator regression**:
  `test_phase0_validator_selfcheck.py` + `test_phase2a2_decision_validators.py`
  → **8 passed**.
- **Full governance suite**: `governance/tests` → **43 passed**.
- **End-to-end governance gate**: `python scripts/run_governance_gate.py` →
  `governance_runner exit code: 0` (clean; no ERROR/CRITICAL).

## Architectural State (Confirmed)
- The strengthened CAP-003 scan is wired through
  `validate_capital_ownership` → `_scan_cap003`, which the governance runner
  already invokes (`capital_ownership_validator.validate_capital_ownership`).
- The real repository currently reports **no** live Layer 8 / legacy capital
  authority → CAP-003 passes (INFO).
- Layer 19 remains the SOLE capital owner; Layer 8 is risk-authority-only.

## Files Changed
- `governance/validators/capital_ownership_validator.py`
- `governance/tests/test_phase2b4_cap003_enforcement.py` (new)

## Files NOT Changed (per scope)
- Security / fix scope untouched: `lifecycle.py`, `application.py`
- Layer 19 capital math (`capital_engine`, `capital_allocator`, `position_sizer`,
  `capital_competition`, `ev_engine`, etc.)
- `RiskEngine`, `RiskRuntime`, `portfolio_service`, API routers, frontend,
  DecisionTrace, DecisionState
- Legacy files (`layer8_risk/capital_manager.py`, `position_sizer.py`,
  `risk_runtime.py`, `layer19_capital/capital_orchestrator.py`) — retained.

---

# PHASE 2B.4 / STEP 10 — LEGACY MODULE DEPRECATION

## Status
**COMPLETE** — The four confirmed dead/orphaned legacy capital modules have been
formally deprecated via strengthened module-level docstrings. **DEPRECATION ONLY.**
No module was deleted, moved, rewritten, refactored, re-wired, or changed in logic.

## Target Modules Inspected (STEP 1)
| Module | Docstring before (pre-existing) | Imports | Deprecation markers |
|--------|--------------------------------|---------|---------------------|
| `backend_v2/layer8_risk/capital_manager.py` | Already `[DEPRECATED]` | `typing.Any` only | `LEGACY / NON-LIVE / ORPHANED` |
| `backend_v2/layer8_risk/position_sizer.py` | Already `[DEPRECATED]` | none | `LEGACY / NON-LIVE / ORPHANED` |
| `backend_v2/layer8_risk/risk_runtime.py` | Already `[DEPRECATED]` | risk_engine/risk_manager/capital_manager | `LEGACY / NON-LIVE / ORPHANED` |
| `backend_v2/layer19_capital/capital_orchestrator.py` | Already `[DEPRECATED]` | event_bus, bot_log_events, lazy L8 capital fallback | `LEGACY / NON-LIVE / ORPHANED` |

All four already carried a `[DEPRECATED]` header (from Phase 2B.3). STEP 10
**strengthened** the headers to uniformly and explicitly declare every marker
required by the STEP 10 objective.

## STEP 2 — Exact Deprecation Documentation Added
Each module's module-level docstring was strengthened to explicitly state:

1. `[DEPRECATED]` + `NON-LIVE / ORPHANED`
2. `CAP-003 / C2 disposition` — module is NOT part of the live capital path
3. `DO NOT USE FOR LIVE CAPITAL OWNERSHIP`
4. Canonical replacement/authority (`Layer 19 = SOLE capital authority` /
   `ENG.CAPITAL`, pointing to `CapitalEngine / CapitalManager /
   CapitalAllocationResult`, and the canonical `PositionSizer.size` for the
   Layer 8 sizer)
5. Retained temporarily for compatibility/audit/history
6. Deletion intentionally deferred until a later cleanup phase
7. Prohibited actions (re-registering / re-wiring / treating fields as canonical)

Wording was **not** blindly copied where the replacement authority differs:
- `capital_orchestrator.py` retains its explicit **CAP-003 shadow-capital hazard**
  warning about the Lazy Layer 8 `CapitalManager` fallback (kept, with
  `DO NOT re-wire`).
- `risk_runtime.py` retains the note that Layer 8 `RiskEngine` remains the
  *risk-scoring* owner but must NOT own capital allocation math.
- `capital_manager.py` retains the note that its capital fields are NOT canonical
  (owned by ENG.CAPITAL / Layer 19).

## STEP 3 — DeprecationWarning Policy
**No executable `DeprecationWarning` was introduced.** The repository has **no
established module-deprecation-warning pattern**; the only `warnings.warn` /
`DeprecationWarning` hits in `backend_v2` are in `market_intelligence/*` engines
and `market_state_store.py` (data-staleness warnings, unrelated to module
deprecation). Per STEP 3 policy, a module-level docstring is sufficient.
A docstring avoids import-time side effects on tests/bootstrap/downstream consumers.

## STEP 4 — Logic Preservation
Only the module-level docstring/header was modified in each of the four modules.
**No class, function, algorithm, import, method signature, state, constant, event
behavior, DI behavior, or capital/risk calculation was changed.**

One subtle note: the CAP-003 validator's `_is_deprecated_retained()` exemption
requires both `[DEPRECATED]` and `LEGACY` markers to allow a module to keep a
living `layer8_risk.capital_manager` reference. `capital_orchestrator.py` carries
the documented Lazy Layer 8 fallback (a retained audit/shadow-capital hazard), so
its header was kept as `[DEPRECATED] LEGACY / NON-LIVE / ORPHANED` — preserving
the legitimate deprecated-and-retained exemption and keeping the gate green while
still formally deprecating it. This is documentation, not a logic change.

## STEP 5 — Live Consumer Audit
Repository searches (`rg`) for `capital_manager`, `position_sizer`,
`risk_runtime`, `capital_orchestrator` across `backend_v2/*.py` confirm:
- **`capital_manager`** — the live `capital_manager` DI key resolves to the
  **Layer 19** `CapitalManager` (`layer19_capital/capital_manager.py`) in
  `lifecycle.py` / `dependencies.py`. Layer 8 `capital_manager.py` is only
  referenced from the deprecated `risk_runtime.py` and `capital_orchestrator.py`
  lazy fallback. **No live Layer 8 DI registration.**
- **`position_sizer`** — Layer 19 `position_sizer.py` is the canonical owner
  (used by `capital_engine.py`). Layer 8 stub has **no live consumers.**
- **`risk_runtime`** — only commented-out reference in `lifecycle.py` (explicitly
  NOT wired). **No live bootstrap wiring.**
- **`capital_orchestrator`** — only documentation/comment references in
  `validation_models.py`, `current_decision_service.py`, `liquidity_filter.py`,
  `application.py`. **No live registration/import.**

Classification: A-doc/comments, B-tests/fixtures, C-deprecated module definitions,
D-production imports → **none live**. No previously-unknown live consumer found.

## STEPS 6-8 — Verification
- **AST/syntax**: all four modules → `SYNTAX OK`.
- **Targeted CAP-003 test**: `test_phase2b4_cap003_enforcement.py` → **9 passed**.
- **Validator regression**: `test_phase0_validator_selfcheck.py` +
  `test_phase2a2_decision_validators.py` → **8 passed**.
- **Governance gate**: `python -m governance.validators.governance_runner` →
  **exit code 0**, no ERROR, no CRITICAL.

## STEP 9 — Files Changed (this step)
Production changes are **ONLY the four legacy modules** (docstring headers):
1. `backend_v2/layer8_risk/capital_manager.py`
2. `backend_v2/layer8_risk/position_sizer.py`
3. `backend_v2/layer8_risk/risk_runtime.py`
4. `backend_v2/layer19_capital/capital_orchestrator.py`

NOT modified: `lifecycle.py`, `application.py`, `current_decision_service.py`,
`validation_models.py`, `capital_ownership_validator.py`, Layer 19 capital math,
`RiskEngine`, `portfolio_service`, API, frontend, `scheduler_runtime`,
`DecisionTrace`, `DecisionState`. No tests required modification.

## STEP 10 — Do NOT Proceed Further
This task ends after STEP 10 verification. No STEP 11+, no backend closure, no
frontend work, no broad cleanup, no deletion of legacy modules.
