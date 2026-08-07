# ROMALA AI — Governance Root

**Phase 0 (Governance & Registries) — Single Source of Truth**

Authority: `ENTERPRISE_ARCHITECTURE.md` (Constitution) > `PLATFORM_CONSTITUTION_COMPANION.md` (Companion) > `TRANSFORMATION_ROADMAP.md` > `PHASE0_IMPLEMENTATION_SPEC.md`.

This directory is the canonical governance home. It is **additive-only** and holds
**zero runtime impact**. Nothing under `governance/` is imported by `backend_v2`.
Validators import only Python stdlib + `governance/fixtures/` + `governance/machine/`.

## Contents

| Path | Purpose |
|------|---------|
| `README.md` | This index |
| `REGISTRY_INDEX.md` | Master index of all registries |
| `GRAMMAR.md` | Registry Grammar v1 (canonical Markdown grammar) |
| `machine/` | Canonical machine-readable source (JSON) — source of truth |
| `registries/` | Rendered docs (Markdown) generated from `machine/` |
| `specs/` | Mirrors of the immutable specs (Constitution + Companion) |
| `validators/` | Governance validators (Python, stdlib-only) |
| `fixtures/` | Seed fixtures from Phase -1 (read-only, with metadata) |
| `tests/` | Architecture tests (pytest, stdlib-only) |
| `artifacts/` | Generated outputs (git-ignored, reproducible) |

## Source-of-Truth Model

```
machine/ (JSON)  →  validators  →  registries/ (Markdown docs)
      ↑ (canonical)                    (human review)
      │
  fixtures/ (seed) + authoring
```

Machine-registry JSON is canonical. Markdown registries are rendered documentation.

## No Runtime Leakage

Forbidden dependency chain:
```
governance → backend → runtime → database → event bus → services → engines
```
Allowed dependency chain:
```
governance → stdlib → json → markdown (rendered docs)
```
`validators/no_runtime_leak.py` enforces this statically.

## Phase 0 Gate

`validators/governance_runner.py` orchestrates all validators; exits 0/1/2. CI runs the
runner; non-zero fails the build. See `tests/` for the architecture test suite.
