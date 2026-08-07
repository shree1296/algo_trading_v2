# ROMALA AI — Phase 0 Implementation Specification

**Document:** Canonical Implementation Blueprint — Phase 0 (Governance & Registries)
**Authority:** Governed by `ENTERPRISE_ARCHITECTURE.md` (Constitution), `PLATFORM_CONSTITUTION_COMPANION.md` (Companion), `TRANSFORMATION_ROADMAP.md` (Roadmap).
**Scope:** Phase -1 (Architecture Inventory) + Phase 0 (Governance & Registries). Definitive, implementation-ready, deterministic.
**Revision:** 2.0 — incorporates enterprise-scale evolution refinements (namespaces, JSON-first registries, version history, severity, fingerprints, drift, no-runtime-leakage, plugin engines, evolution rules).
**Status:** APPROVED — canonical guide for developers.

> This document is the SINGLE SOURCE OF TRUTH for Phase -1 and Phase 0 execution. It is
> an implementation blueprint only. It writes NO production code and NO runtime logic.
> It creates governance registries, validators, and tests that DO NOT affect the
> operational backend.

---

## Phase 0 Mandate

Stand up the canonical governance registries as the single source of truth, plus the
governance validators and architecture tests that enforce them — **without any impact
on the running backend**.

### Immutable Constraints (from the Charter)

1. Existing backend continues to run.
2. Existing business logic remains the single owner.
3. Existing engines are NOT rewritten.
4. Existing files receive only minimal integration changes where absolutely necessary.
5. New architecture is introduced primarily through NEW files.
6. No duplicated business logic.
7. No duplicated formulas.
8. No duplicated ownership.
9. Backward compatibility is mandatory.
10. Every design decision follows the Constitution.

Phase -1 and Phase 0 deliver **documentation + inventory + validation + test
infrastructure only**. No runtime objects are created, registered, or invoked. The
Event Bus, Lifecycle, Projection Services, and all engines remain untouched.

---

## SECTION 0 — Phase -1: Architecture Inventory (Prerequisite)

**Purpose:** Discover everything that already exists so registries are populated from
the codebase, never by hand. This phase produces the seed fixtures that Phase 0 consumes.

**Principle:** The inventory is extracted **read-only** from the existing codebase. It
is a snapshot, not a dependency. It never imports or invokes runtime modules.

### Outputs (seed fixtures)

| Fixture | Discovered From | Content |
|---------|-----------------|---------|
| `seed_fields.json` | `core/contracts/*` dataclasses + Dashboard contract fields | Canonical field names, types, owners (best-effort) |
| `seed_engines.json` | `layer*` engine modules (`*_engine.py`, `*_manager.py`, `*_registry.py`) | Engine → layer mapping, event handlers |
| `seed_events.json` | `_SUBSCRIBED_EVENTS`, `_EVENTS`, `pipeline_events.py`, `bot_log_events.py` | `event_type` strings, producers, consumers |
| `seed_decisions.json` | Decision-producing engines (Brain AI, Risk, Signal) | Decision identifiers, inputs, outputs |
| `seed_formulas.json` | Formula-bearing modules (feature, probability, scoring) | Formula identifiers, dependency hints |
| `seed_features.json` | `layer4_features` derived scores | Feature identifiers |
| `seed_projections.json` | `services/*_service.py` projection services | Projection names, consumed events |
| `seed_apis.json` | `api/` routers + FastAPI routes | Route paths, methods |
| `seed_dependencies.json` | Import graph scan of `backend_v2/` | Node → dependency edges |

### Extraction Metadata (mandatory on every fixture)

Each fixture's top-level object includes:

```
{
  "generated_at": "<ISO8601 UTC>",
  "git_commit": "<sha>",
  "branch": "<branch>",
  "python_version": "<x.y.z>",
  "extractor_version": "<x.y.z>",
  "source_paths": ["<relative paths scanned>"],
  "records": [ ... ]
}
```

Future engineers can reproduce the exact snapshot from these fields.

### Validation Gate for Phase -1

- Every fixture parses as JSON.
- Every fixture has all 6 metadata fields populated.
- No fixture is produced by importing runtime modules (verified by static scan).
- Extraction is additive and idempotent (re-running produces the same records).

Phase 0 does not begin until Phase -1 fixtures are present and validated.

---

## Phase 0 — Overview

Phase 0 establishes the canonical registries, validators, and architecture tests as the
single source of truth. Follows the **JSON-first** model (Refinement 2).

---

## SECTION 1 — Directory Tree

All new Phase -1/0 artifacts live under a dedicated governance root. The tree is additive;
no existing directory is repurposed.

```
governance/
├── README.md                                    # Governance root index (pointer doc)
├── REGISTRY_INDEX.md                            # Master index of all registries
├── GRAMMAR.md                                   # Registry Grammar v1 (canonical Markdown grammar)
├── machine/                                     # CANONICAL MACHINE-READABLE SOURCE (JSON)
│   ├── canonical_data_dictionary.json
│   ├── domain_model.json
│   ├── state_ownership_matrix.json
│   ├── engine_contract_registry.json
│   ├── engine_runtime_spec.json
│   ├── event_schema_registry.json
│   ├── decision_registry.json
│   ├── feature_registry.json
│   ├── strategy_registry.json
│   ├── formula_dependency_graph.json
│   ├── projection_registry.json
│   ├── api_contract_registry.json
│   ├── architecture_decision_records.json
│   ├── dependency_graph.json
│   ├── scheduler_architecture.json
│   ├── performance_budget.json
│   ├── failure_recovery.json
│   ├── storage_architecture.json
│   ├── configuration_architecture.json
│   ├── ai_memory_architecture.json
│   ├── ai_governance.json
│   ├── time_architecture.json
│   ├── security_architecture.json
│   ├── deployment_architecture.json
│   ├── infrastructure_architecture.json
│   ├── testing_constitution.json
│   └── registry_index.json
├── registries/                                  # RENDERED DOCS generated from machine/ (human review)
│   ├── canonical_data_dictionary.md
│   ├── domain_model.md
│   ├── state_ownership_matrix.md
│   ├── engine_contract_registry.md
│   ├── engine_runtime_spec.md
│   ├── event_schema_registry.md
│   ├── decision_registry.md
│   ├── feature_registry.md
│   ├── strategy_registry.md
│   ├── formula_dependency_graph.md
│   ├── projection_registry.md
│   ├── api_contract_registry.md
│   ├── architecture_decision_records.md
│   ├── dependency_graph.md
│   ├── scheduler_architecture.md
│   ├── performance_budget.md
│   ├── failure_recovery.md
│   ├── storage_architecture.md
│   ├── configuration_architecture.md
│   ├── ai_memory_architecture.md
│   ├── ai_governance.md
│   ├── time_architecture.md
│   ├── security_architecture.md
│   ├── deployment_architecture.md
│   ├── infrastructure_architecture.md
│   └── testing_constitution.md
├── specs/                                      # Mirror of the two immutable specs (read-only)
│   ├── ENTERPRISE_ARCHITECTURE.md              # Constitution (verbatim copy/pointer)
│   └── PLATFORM_CONSTITUTION_COMPANION.md      # Companion (verbatim copy/pointer)
├── validators/                                 # Governance validators (NEW, Python, stdlib-only)
│   ├── __init__.py
│   ├── registry_loader.py                      # Loads machine/ JSON (canonical source)
│   ├── markdown_renderer.py                    # Renders JSON → registries/*.md (Registry Grammar v1)
│   ├── reference_resolver.py                   # Resolves namespaced cross-references
│   ├── id_uniqueness.py                        # Detects duplicate namespaced IDs
│   ├── version_validator.py                    # Version history + registry dependency version check
│   ├── dependency_validator.py                 # DAG + cyclic dependency checks
│   ├── ownership_validator.py                  # Single-owner + mutation-ownership checks
│   ├── formula_validator.py                    # Formula uniqueness + dependency graph
│   ├── event_schema_validator.py               # Event payload vs EVENT_SCHEMA registry
│   ├── decision_validator.py                   # DECISION registry coverage
│   ├── projection_validator.py                 # PROJECTION registry coverage
│   ├── api_contract_validator.py               # API_CONTRACT registry coverage
│   ├── engine_contract_validator.py            # ENGINE_CONTRACT registry + plugin fields
│   ├── drift_validator.py                      # (Phase 5) code vs registry drift detection
│   ├── no_runtime_leak.py                      # (Phase -1/0) static no-runtime-leakage scan
│   ├── fingerprint.py                          # Computes Architecture Fingerprint (SHA256)
│   ├── report_writer.py                        # Structured validation_report.{json,md,html}
│   ├── dashboard_writer.py                     # Generates artifact/dashboard/*.json
│   ├── governance_runner.py                    # Orchestrates all; exit-code contract
│   └── models.py                               # Typed internal records (no runtime wire)
├── fixtures/                                   # Seed data from Phase -1 (read-only, with metadata)
│   ├── seed_fields.json
│   ├── seed_engines.json
│   ├── seed_events.json
│   ├── seed_decisions.json
│   ├── seed_formulas.json
│   ├── seed_features.json
│   ├── seed_projections.json
│   ├── seed_apis.json
│   └── seed_dependencies.json
├── tests/                                      # Architecture tests (NEW, pytest, stdlib-only)
│   ├── conftest.py
│   ├── test_phase0_registry_integrity.py       # Every machine/ JSON parses + is well-formed
│   ├── test_phase0_reference_resolution.py     # No broken namespaced cross-references
│   ├── test_phase0_id_uniqueness.py            # No duplicate namespaced IDs
│   ├── test_phase0_version_history.py          # Version lineages valid + dependency versions
│   ├── test_phase0_governance_headers.py       # Required metadata present
│   ├── test_phase0_fingerprint.py              # Fingerprint is stable & deterministic
│   ├── test_phase0_no_runtime_impact.py        # governance imports nothing from runtime
│   └── test_phase0_validator_selfcheck.py      # Validators validate the fixtures
└── artifacts/                                  # Generated outputs (git-ignored, reproducible)
    ├── ci/                                     # CI governance gate reports
    │   ├── validation_report.json
    │   ├── validation_report.md
    │   └── validation_report.html
    ├── fingerprent/                            # Architecture fingerprint snapshots
    │   └── fingerprint_latest.json
    ├── owners/                                 # Derived ownership matrix
    ├── deps/                                   # Derived dependency graph
    └── dashboard/                              # Governance dashboard (live later)
        ├── governance_summary.json
        ├── ownership_graph.json
        ├── dependency_graph.json
        ├── missing_refs.json
        ├── duplicate_ids.json
        └── drift_report.json
```

### Source-of-Truth Model (Refinement 2)

```
machine/ (JSON)  →  validators  →  registries/ (Markdown docs)  →  generated/ (HTML)
      ↑ (canonical)                    (human review)                (docs)
      │
  fixtures/ (seed) + authoring
```

Machine-registry JSON is the canonical machine-readable source. Markdown registries are
**rendered documentation** for review, not the parse source. This eliminates arbitrary
Markdown parsing (Refinement 10) and keeps the parser deterministic via **Registry
Grammar v1**.

### Phase -1/0 Artifact / Responsibility Map

| Concern | Lives In |
|---------|----------|
| Canonical machine-readable source | `governance/machine/*.json` |
| Rendered documentation | `governance/registries/*.md` (generated, review-only) |
| Governance validators | `governance/validators/*.py` |
| Architecture tests | `governance/tests/*.py` |
| Documentation mirrors | `governance/specs/` |
| Generated artifacts | `governance/artifacts/` (git-ignored, non-runtime) |
| Seed fixtures | `governance/fixtures/*.json` (Phase -1, read-only, with metadata) |
| Governance dashboard | `governance/artifacts/dashboard/*.json` |
| CI gate | `governance_runner.py` invoked by CI; exit code 0/1/2 |

**Integration changes to existing files (minimal, allowed, enumerated):**
- `pytest.ini` — add `governance/tests` (test-only).
- CI config — add a governance gate job (test-only).
- No other existing file is modified in Phase -1/0.

---

## SECTION 2 — Registry Ownership

Every registry is owned by exactly one canonical owner and consumed by a defined set.
The owner is the **authoritative writer**; consumers may only read. Validation rules
are enforced by the governance validators. Ownership is recorded in the machine JSON.

| Registry | Owner | Consumers | Validation Rules | Depends On (versioned) | Lifecycle | Versioning |
|----------|-------|-----------|------------------|------------------------|-----------|------------|
| `CANONICAL_DATA_DICTIONARY` | Constitution (Architecture) | All validators, all registries | Unique namespaced IDs; single owner; no unregistered fields | — | Immutable once seeded; additive-only | Semver + version history |
| `DOMAIN_MODEL` | Constitution (Architecture) | Projection, Decision, Ownership validators | Every entity has owner + aggregate root + state machine; unique IDs | CANONICAL_DATA_DICTIONARY | Additive-only | Semver + version history |
| `STATE_OWNERSHIP_MATRIX` | Constitution (Architecture) | Ownership validator, all engines | One writer per field; writer ⊆ owners; unique rows | CANONICAL_DATA_DICTIONARY, DOMAIN_MODEL | Additive-only | Semver + version history |
| `ENGINE_CONTRACT_REGISTRY` | Engine Contract (Phase 2 adapter) | Engine-contract validator, tests | Unique engine IDs; contract fields; plugin fields optional | DOMAIN_MODEL | Seeded now; consumed Phase 2 | Semver + lineage |
| `ENGINE_RUNTIME_SPEC` | Engine Runtime (Phase 2) | Engine-contract validator | Lifecycle stages defined per engine | ENGINE_CONTRACT_REGISTRY | Seeded now; consumed Phase 2 | Semver + lineage |
| `EVENT_SCHEMA_REGISTRY` | Event Bus (Phase 1) | Event-schema validator, projections | Unique event IDs; versioned schema; lineage | CANONICAL_DATA_DICTIONARY | Seeded now; consumed Phase 1 | Semver + lineage |
| `DECISION_REGISTRY` | Decision/AI (Brain AI) | Decision validator, explainability | Unique decision IDs; explanation link | DOMAIN_MODEL | Additive-only | Semver + lineage |
| `FEATURE_REGISTRY` | Feature Engineering | Feature validator, learning | Unique feature IDs | CANONICAL_DATA_DICTIONARY | Additive-only | Semver + lineage |
| `STRATEGY_REGISTRY` | Strategy Engine | Strategy validator | Unique strategy IDs | DOMAIN_MODEL | Additive-only | Semver + lineage |
| `FORMULA_DEPENDENCY_GRAPH` | Formula Registry (Architecture) | Formula validator | Acyclic DAG; unique formula IDs | CANONICAL_DATA_DICTIONARY | Additive-only | Semver + lineage |
| `PROJECTION_REGISTRY` | Projection (Phase 3) | Projection validator | Unique projection IDs; consumes/produces versions | EVENT_SCHEMA_REGISTRY, ENGINE_CONTRACT_REGISTRY | Seeded now; consumed Phase 3 | Semver + lineage |
| `API_CONTRACT_REGISTRY` | API (Phase 4) | API-contract validator | Unique API IDs; owner/consumer/version | ENGINE_CONTRACT_REGISTRY | Seeded now; consumed Phase 4 | Semver + lineage |
| `ARCHITECTURE_DECISION_RECORDS` | Architecture | Governance gate | Unique ADR IDs; status lifecycle | — | Append-only | Sequential ADR numbers |
| `DEPENDENCY_GRAPH` | Architecture | Dependency validator | Acyclic DAG | ENGINE_CONTRACT_REGISTRY | Additive-only | Semver + lineage |
| `SCHEDULER_ARCHITECTURE` | Scheduler (Phase 2) | Scheduler tests | Cadence categories defined | ENGINE_RUNTIME_SPEC | Seeded now; consumed Phase 2 | Semver + lineage |
| `PERFORMANCE_BUDGET` | Performance (Phase 5) | Performance tests | Budget per stage ≤ defined | ENGINE_RUNTIME_SPEC | Seeded now; consumed Phase 5 | Semver + lineage |
| `FAILURE_RECOVERY` | Recovery (Phase 5) | Chaos/recovery tests | Failure path per engine | ENGINE_RUNTIME_SPEC | Seeded now; consumed Phase 5 | Semver + lineage |
| `STORAGE_ARCHITECTURE` | Storage (Phase 3) | Projection validator | Store per owner; single writer | CANONICAL_DATA_DICTIONARY | Seeded now; consumed Phase 3 | Semver + lineage |
| `CONFIGURATION_ARCHITECTURE` | Config (Phase 2) | Config tests | No constants in business logic | ENGINE_CONTRACT_REGISTRY | Seeded now; consumed Phase 2 | Semver + lineage |
| `AI_MEMORY_ARCHITECTURE` | Memory (Phase 6) | Memory tests | 6 memory layers defined | DOMAIN_MODEL | Seeded now; consumed Phase 6 | Semver + lineage |
| `AI_GOVERNANCE` | Governance | Governance gate | 14 governance rules enumerable | All registries | Immutable | Fixed |
| `TIME_ARCHITECTURE` | Time (Phase 6) | Replay tests | 7-time model defined | — | Seeded now; consumed Phase 6 | Semver + lineage |
| `SECURITY_ARCHITECTURE` | Security (Phase 7) | Security tests | Security controls defined | API_CONTRACT_REGISTRY | Seeded now; consumed Phase 7 | Semver + lineage |
| `DEPLOYMENT_ARCHITECTURE` | Deploy (Phase 7) | Deployment tests | Environments defined | ENGINE_RUNTIME_SPEC | Seeded now; consumed Phase 7 | Semver + lineage |
| `INFRASTRUCTURE_ARCHITECTURE` | Infra (Phase 7) | Infra tests | Worker topology defined | STORAGE_ARCHITECTURE | Seeded now; consumed Phase 7 | Semver + lineage |
| `TESTING_CONSTITUTION` | Testing | CI | Test categories defined | All | Immutable | Fixed |
| `REGISTRY_INDEX` | Architecture | Governance runner | Every registry listed; valid path | All | Immutable | Fixed |

---

## SECTION 3 — Registry Schema

### 3.1 Namespaced IDs (Refinement 4)

Hierarchical, dot-delimited namespaces scale without collision. The namespace is the
registry kind; the second segment is the domain; the tail is the instance.

| Kind | Namespace | Example |
|------|-----------|---------|
| Field | `FIELD.` | `FIELD.BRAIN.SCORE` |
| Event | `EVENT.` | `EVENT.SCANNER.CANDIDATE` |
| Engine | `ENG.` | `ENG.BRAIN.AI`, `ENG.RISK.PORTFOLIO` |
| Entity | `ENTITY.` | `ENTITY.OPPORTUNITY` |
| Store | `STORE.` | `STORE.EVENT.STORE` |
| Decision | `DECISION.` | `DECISION.BRAIN.001` |
| Feature | `FEATURE.` | `FEATURE.MOMENTUM.SCORE` |
| Strategy | `STRATEGY.` | `STRATEGY.001` |
| Formula | `FORMULA.` | `FORMULA.PROBABILITY.001` |
| Projection | `PROJECTION.` | `PROJECTION.LEARNING` |
| API | `API.` | `API.DASHBOARD.GET` |
| ADR | `ADR.` | `ADR.0001` |

**Global uniqueness:** IDs are globally unique across all registries (kind + domain +
instance). `id_uniqueness.py` enforces it.

### 3.2 Registry Status Lifecycle (Refinement 5)

Every registry and every entry carries a status drawn from a fixed lifecycle:

```
PROPOSED → UNDER_REVIEW → APPROVED → ACTIVE → DEPRECATED → RETIRED
                                        ↑
                                   (re-proposed)
```

- **PROPOSED / UNDER_REVIEW** — not yet authoritative; not consumed by gates.
- **APPROVED** — accepted; ready to become ACTIVE.
- **ACTIVE** — authoritative; consumed by validators and phases.
- **DEPRECATED** — still valid for back-compat; consumers warned; new use forbidden.
- **RETIRED** — no longer valid; references flagged as errors.

Ideal for ADR evolution.

### 3.3 Registry Version History (Refinement 3)

Every versioned entry includes a version lineage to make replay deterministic:

| Field | Type | Purpose |
|-------|------|---------|
| `version` | semver | Current version |
| `effective_from` | ISO date | When this version became authoritative |
| `effective_until` | ISO date or null | When superseded (null = current) |
| `previous_version` | semver or null | Direct predecessor |
| `supersedes` | list<semver> | Versions this version replaces |
| `breaking_change` | bool | Whether this is a major / breaking change |

Example lineage for `EVENT.SCANNER.CANDIDATE`:

```
1.0 (effective_from 2024-01-01) → 1.1 (additive) → 2.0 (breaking, effective_from X)
```

Replay reads the lineage to apply the correct schema per event offset.

### 3.4 Registry Dependency Version Validation (Refinement 8)

A consumer registry may pin the version range of a dependency registry it supports.
Example: `PROJECTION_REGISTRY` declares it consumes `EVENT_SCHEMA_REGISTRY v2`, not v1.
`version_validator.py` ensures the declared dependency's ACTIVE version is within the
supported range. A mismatch is an ERROR (prevents inconsistent replay).

### 3.5 Common Metadata Header (required in every machine registry)

```
{
  "registry": "<NAME>",
  "version": "<semver>",
  "owner": "<owner>",
  "status": "<PROPOSED|UNDER_REVIEW|APPROVED|ACTIVE|DEPRECATED|RETIRED>",
  "schema_version": 1,
  "dependencies": [ { "registry": "<NAME>", "version_range": ">=1.0 <3" } ],
  "history": [ { "version", "author", "adr", "reason", "date" } ],
  "cross_refs": ["<NAME>", ...]
}
```

**Required:** `registry`, `version`, `owner`, `status`, `schema_version`, `history`.
**Optional:** `dependencies`, `cross_refs`, `description`, `generated_at`, `source`.

### 3.6 Registry Change Log (Refinement 11)

Every registry embeds a `history` array (also in `ARCHITECTURE_DECISION_RECORDS.md`):

```
{ "version": "2.0",
  "author": "<person/resource>",
  "adr": "ADR.0001",
  "reason": "breaking change",
  "date": "2024-01-01" }
```

The change log is **authoritative**; Git history is supplementary. `version_validator.py`
ensures every version transition has a log entry and an ADR reference for breaking changes.

### 3.7 Per-Registry Schema Highlights

| Registry | Required Fields per Entry | Optional Fields |
|----------|---------------------------|-----------------|
| `CANONICAL_DATA_DICTIONARY` | `id` (FIELD.*), `field`, `owner`, `type`, `status`, `version_lineage` | `description`, `source`, `units`, `deprecated` |
| `DOMAIN_MODEL` | `id` (ENTITY.*), `entity`, `owner`, `lifecycle`, `aggregate_root`, `state_machine`, `status` | `immutable_fields`, `mutable_fields`, `events_emitted`, `relationships`, `invariants` |
| `STATE_OWNERSHIP_MATRIX` | `id` (FIELD.*), `field`, `read_owners`, `write_owner`, `status` | `notes` |
| `ENGINE_CONTRACT_REGISTRY` | `id` (ENG.*), `engine`, `layer`, `contract_version`, `status` | `plugin`, `plugin_owner`, `plugin_version`, `plugin_contract`, `health`, `runtime_metrics`, `event_handlers`, `projection_interfaces`, `validators`, `explainability`, `replay` |
| `EVENT_SCHEMA_REGISTRY` | `id` (EVENT.*), `event_type`, `event_version`, `schema_version`, `producer`, `payload_fields`, `status` | `consumer`, `idempotency_key`, `ordering`, `durable` |
| `DECISION_REGISTRY` | `id` (DECISION.*), `decision`, `owner`, `explanation_ref`, `status` | `inputs`, `outputs`, `alt_decision` |
| `FEATURE_REGISTRY` | `id` (FEATURE.*), `feature`, `owner`, `status` | `derived_from`, `deprecated` |
| `STRATEGY_REGISTRY` | `id` (STRATEGY.*), `strategy`, `owner`, `enabled`, `status` | `regime`, `params` |
| `FORMULA_DEPENDENCY_GRAPH` | `id` (FORMULA.*), `formula`, `owner`, `depends_on`, `status` | `description`, `version` |
| `PROJECTION_REGISTRY` | `id` (PROJECTION.*), `projection`, `owner`, `consumes` (with version range), `produces`, `refresh_mode`, `version`, `status` | `snapshot_schema`, `cache_policy`, `replay_support` |
| `API_CONTRACT_REGISTRY` | `id` (API.*), `path`, `method`, `owner`, `consumer`, `version`, `status` | `request`, `response`, `latency_sla`, `auth`, `deprecation` |
| `ARCHITECTURE_DECISION_RECORDS` | `id` (ADR.*), `title`, `date`, `status`, `decision` | `context`, `consequences` |
| `DEPENDENCY_GRAPH` | `node`, `depends_on`, `owner`, `status` | `kind` |
| `REGISTRY_INDEX` | `registry`, `path`, `owner`, `status` | `version` |

### 3.8 Plugin Engine Future-Proofing (Refinement 16)

`ENGINE_CONTRACT_REGISTRY.md` supports future plugin engines (Risk, Broker, ML, Crypto,
News) without schema change:

- `plugin: true` marks a plugin engine.
- `plugin_owner` / `plugin_version` / `plugin_contract` carry plugin metadata.
- Validators treat plugin engines identically for contract conformance but allow
  external `plugin_owner`.

---

## SECTION 4 — Governance Validator Architecture

The validators are a **new, isolated Python package** under `governance/validators/`.
They import ONLY Python stdlib + `governance/fixtures/` + `governance/machine/`. They
NEVER import `backend_v2`. Enforced by `no_runtime_leak.py` (Refinement 15).

### 4.1 No Runtime Leakage Rule (Formalized — Refinement 15)

**Allowed dependency chain:**
```
governance → stdlib → json → markdown (rendered docs)
```
**Forbidden dependency chain:**
```
governance → backend → runtime → database → event bus → services → engines
```
`no_runtime_leak.py` statically scans all `governance/` imports and rejects any that
resolve into `backend_v2`, `backend`, or any runtime module. Violation = CRITICAL.

### 4.2 Registry Grammar v1 (Refinement 10)

`governance/GRAMMAR.md` defines the ONLY supported Markdown grammar for rendered
registries: **header, tables, structured sections**. Everything else is ignored by the
renderer/reader. The parser is deterministic because the grammar is closed. The
canonical source is JSON (`machine/`), so Markdown is a rendering of a known structure,
never an arbitrary parse target.

### 4.3 File Discovery

- `governance_runner.py` reads `machine/registry_index.json` as the authoritative list.
- It loads each `machine/*.json`.
- It renders each to `registries/*.md` via `markdown_renderer.py` (deterministic).
- Any `machine/*.json` not indexed, or indexed but missing, is an ERROR.
- Validators are invoked by stable explicit import, not glob, for determinism.

### 4.4 Validation Pipeline (deterministic order)

1. **Registry integrity** — every machine JSON parses; metadata present; grammar valid.
2. **ID uniqueness** — no duplicate namespaced IDs across all registries.
3. **Reference resolution** — every namespaced cross-reference resolves; broken = ERROR.
4. **Version validation** — lineages valid; dependency version ranges satisfied.
5. **Ownership** — single writer per field; writer ∈ owners.
6. **Formula** — uniqueness + acyclic dependency graph.
7. **Event / Decision / Projection / API / Engine-contract** coverage.
8. **Fingerprint** — compute Architecture Fingerprint; compare to last snapshot.
9. **Drift (Phase 5)** — compare current code extraction vs registry (stub in Phase 0).
10. **Report + dashboard** writing.

### 4.5 Severity Levels (Refinement 7)

| Severity | Meaning | CI Effect |
|----------|---------|-----------|
| `INFO` | Informational | Never fails |
| `WARNING` | Quality gap | Reported; does not fail |
| `ERROR` | Violation | Fails build |
| `CRITICAL` | Architecture violation / runtime leak / duplicate formula | Fails build immediately |

Examples: missing description → WARNING; duplicate formula → CRITICAL; broken
reference → ERROR; runtime leak → CRITICAL.

### 4.6 How CI Fails

- `governance_runner.py` runs all validators, aggregates results, writes
  `artifact/ci/validation_report.{json,md,html}`.
- Exits `0` if no ERROR/CRITICAL; `1` if any ERROR/CRITICAL; `2` if runner misconfigured.
- CI gate runs the runner; non-zero fails the build. WARNINGS/INFO do not fail.

### 4.7 Structured Output (Refinement 6)

Validators produce structured reports in three forms:
- `validation_report.json` — machine-consumable (CI parses).
- `validation_report.md` — human-readable.
- `validation_report.html` — browsable.

Pipeline: machine → Markdown → Human → CI.

### 4.8 Architecture Fingerprint (Refinement 13)

`fingerprint.py` computes

```
SHA256( canonical_registries + ADRs + dependency_graph + formulas + ownership )
```

(canonicalized JSON of the machine registries). The fingerprint is written to
`artifact/fingerprint/fingerprint_latest.json`. If the fingerprint differs from the last
accepted snapshot, the architecture changed → **an ADR is required** before the change
is ACTIVE. `test_phase0_fingerprint.py` asserts the fingerprint is stable and
deterministic across runs (ignoring timestamps/absolute paths).

---

## SECTION 5 — Dependency Graph

Dependency direction is `A → B` means "A depends on B".

```
Constitution (ENTERPRISE_ARCHITECTURE.md)
   ↑
Companion (PLATFORM_CONSTITUTION_COMPANION.md)
   ↑
TRANSFORMATION_ROADMAP.md
   ↑
PHASE0_IMPLEMENTATION_SPEC.md
   ↑
governance/
  ├── machine/*.json (canonical)
  ├── fixtures/*.json (Phase -1, with metadata) ◄── extracted from backend_v2 (read-only)
  ├── validators/*.py ◄─────────────── parse machine + fixtures (stdlib-only)
  │     └── governance_runner.py ───► orchestrates all validators
  ├── registries/*.md ◄────────────── rendered from machine/ (docs)
  ├── tests/*.py ◄─────────────────── validate machine + fixtures + validators
  └── artifacts/ (reports + dashboard) ◄── written by runner
        └── governance gate job (CI) ──► exits 0/1/2
```

**Edge:** validators/tests import ONLY stdlib + fixtures + machine. They never import
`backend_v2`, so no cyclic dependency and no runtime coupling. The graph is acyclic by
construction.

---

## SECTION 6 — Migration Strategy

### 6.1 Create Every New Registry Without Affecting Runtime

- All Phase -1/0 artifacts are new files under `governance/`. None are imported by
  `backend_v2`. The FastAPI app, Event Bus, Lifecycle, projections, and engines are not
  referenced.
- **Proof:** `test_phase0_no_runtime_impact.py` + `no_runtime_leak.py` assert no
  `governance/` module imports any runtime module, and no `backend_v2` imports `governance`.

### 6.2 Seed Registries (from Phase -1 fixtures)

- Machine registries are authored JSON-first, seeded from `fixtures/*.json`.
- Markdown registries are **rendered** from machine JSON (never hand-edited as source).
- The registry source of truth is machine JSON; Markdown is documentation.

### 6.3 Validate Existing Architecture

- Phase 0 tests validate registries are internally consistent, reference-valid,
  version-valid, and fingerprint-stable. They do NOT yet gate the live codebase (that
  is Phase 5). They prove registries are well-formed and validators work.

### 6.4 Keep Existing Code Operational

- No runtime change. The only edits are `pytest.ini` (test discovery) and CI config
  (gate). Both reversible and test-only. Backend continues to run unchanged.

---

## SECTION 7 — Acceptance Criteria

For every registry, acceptance has Done / Not Done / Warnings / Errors. Severity per
finding is applied (Refinement 7). Example for `EVENT_SCHEMA_REGISTRY`:

| Registry | Done | Not Done | Warnings | Errors |
|----------|------|----------|----------|--------|
| `CANONICAL_DATA_DICTIONARY` | Header valid; unique FIELD.* IDs; ≥1 owner per field; lineage valid | Missing/invalid header; duplicate IDs; field without owner | Deprecated field not flagged (WARNING) | Unregistered field referenced; no owner (ERROR/CRITICAL) |
| `DOMAIN_MODEL` | Every entity has owner+aggregate_root+state_machine; unique ENTITY.* IDs | Missing entity; no state machine; duplicate ID | Entity incomplete events (WARNING) | Unregistered entity; broken ref (ERROR) |
| `STATE_OWNERSHIP_MATRIX` | Single writer per field; writer ∈ owners | Missing row; multiple writers | Notes present (INFO) | Field with no writer; duplicate row (ERROR) |
| `ENGINE_CONTRACT_REGISTRY` | Every engine listed; unique ENG.* IDs; contract fields; plugin fields valid | Missing engine; no contract fields | Engine contract partial (WARNING) | Duplicate engine; unregistered engine (ERROR) |
| `EVENT_SCHEMA_REGISTRY` | Every event listed; versioned with lineage; unique EVENT.* IDs | Missing event; no version | Event payload incomplete (WARNING) | Duplicate event; unregistered event; broken lineage (ERROR) |
| `DECISION_REGISTRY` | Every decision has explanation_ref; unique DECISION.* IDs | Missing decision | Decision without inputs (WARNING) | Broken explanation ref (ERROR) |
| `FEATURE_REGISTRY` | Unique FEATURE.* IDs; owner per feature | Missing feature | Feature without derived_from (WARNING) | Duplicate feature (ERROR) |
| `STRATEGY_REGISTRY` | Unique STRATEGY.* IDs; owner | Missing strategy | Strategy not enabled (WARNING) | Duplicate strategy (ERROR) |
| `FORMULA_DEPENDENCY_GRAPH` | Acyclic; unique FORMULA.* IDs | Cycle present | Orphan formula (WARNING) | Duplicate formula (CRITICAL); cycle (CRITICAL) |
| `PROJECTION_REGISTRY` | Unique PROJECTION.* IDs; owner/consumes(version range)/produces | Missing projection | No replay_support (WARNING) | Duplicate; consumes unsupported event version (ERROR) |
| `API_CONTRACT_REGISTRY` | Unique API.* IDs; owner/consumer/version | Missing API | No latency_sla (WARNING) | Duplicate API (ERROR) |
| `ARCHITECTURE_DECISION_RECORDS` | Unique ADR.* IDs; status lifecycle | Missing ADR | No consequences (WARNING) | Duplicate ADR (ERROR) |
| `DEPENDENCY_GRAPH` | Acyclic; unique nodes | Cycle present | Node without kind (WARNING) | Duplicate node (ERROR) |
| `REGISTRY_INDEX` | Lists all registries; valid paths | Missing registry | — | Index/registry mismatch (ERROR) |

**Cross-cutting acceptance:** All namespaced references resolve; no duplicate IDs;
version lineages valid; dependency version ranges satisfied; fingerprint stable; no
runtime leakage; governance runner exits clean; backend suite unchanged.

---

## SECTION 8 — Future Hooks

### Phase 1 (Event Bus) consumes
- `EVENT_SCHEMA_REGISTRY` (versioned schemas + lineage for replay).
- `FORMULA_DEPENDENCY_GRAPH` (no formula cycles in event-driven compute).
- `version_validator.py` (replay applies correct schema per event offset via lineage).

### Phase 2 (Engine Contract + engine-first packaging) consumes
- `ENGINE_CONTRACT_REGISTRY` (+ plugin fields), `ENGINE_RUNTIME_SPEC`.
- `DOMAIN_MODEL` + `STATE_OWNERSHIP_MATRIX` (single-owner, no cross-mutation).
- `DEPENDENCY_GRAPH`, `SCHEDULER_ARCHITECTURE`, `CONFIGURATION_ARCHITECTURE`.

### Phase 3 (Projection Services / CQRS) consumes
- `PROJECTION_REGISTRY` (versioned consumes), `STORAGE_ARCHITECTURE`.
- `projection_validator.py` (no projection logic).

### Phase 4 (UI conformance) consumes
- `API_CONTRACT_REGISTRY`, `PROJECTION_REGISTRY`.

### Phase 5 (Testing/Observability/Governance) consumes
- `TESTING_CONSTITUTION`, `PERFORMANCE_BUDGET`, `FAILURE_RECOVERY`, `SCHEDULER_ARCHITECTURE`.
- `drift_validator.py` becomes active: code → extract → compare → registry → drift_report.json.
- Full validator suite becomes the CI gate.

### Phase 6 (Memory/Explainability/Time) consumes
- `AI_MEMORY_ARCHITECTURE`, `STORAGE_ARCHITECTURE` (Memory Store), `TIME_ARCHITECTURE`.

### Phase 7 (Security/Deploy/Infra) consumes
- `SECURITY_ARCHITECTURE`, `DEPLOYMENT_ARCHITECTURE`, `INFRASTRUCTURE_ARCHITECTURE`.

### Governance Dashboard (live eventually)
- `artifact/dashboard/*.json` feeds a live governance dashboard: summary, ownership
  graph, dependency graph, missing refs, duplicate IDs, drift report.

---

## SECTION 9 — Risk Analysis

| Risk | Probability | Impact | Mitigation | Rollback |
|------|-------------|--------|------------|----------|
| Registry drifts from code | High | Medium | Fixtures are read-only snapshots with metadata; Phase-5 drift validator catches | Re-run Phase -1 extraction; re-seed |
| Validators accidentally import runtime | Low | High | `no_runtime_leak.py` + `test_phase0_no_runtime_impact.py` (stdlib-only) | Fix import; re-run gate |
| Duplicate IDs / namespace collisions | Medium | Medium | `id_uniqueness.py`; namespaced IDs | Reassign ID; re-validate |
| Broken cross-references | Medium | Medium | `reference_resolver.py` reports all; CI gates | Fix reference; re-run |
| Version lineage inconsistent | Medium | High | `version_validator.py`; lineage required | Fix lineage; re-run |
| Dependency version mismatch (proj vs event) | Medium | High | `version_validator.py` range check | Align version range; re-run |
| CI gate too strict blocks legit work | Medium | Medium | Only ERROR/CRITICAL fail; WARNING/INFO don't | Adjust severity; re-run |
| Backend regression from Phase 0 | Very Low | High | No runtime import; leak scan; backend suite unchanged | Delete `governance/` — backend unaffected |
| JSON-first migration complexity | Medium | Low | Deterministic renderer; fixture self-check tests | Revert to docs; re-render |
| Seed extraction incomplete | Medium | Medium | Additive extraction; missing entries become later-phase errors | Complete extraction; re-seed |
| Test discovery config breaks CI | Low | Low | Minimal `pytest.ini` edit; reversible | Revert `pytest.ini` |
| Fingerprint non-determinism | Low | Medium | Canonicalized JSON; ignore timestamps/abs paths; test asserts stability | Normalize; re-compute |

**Rollback of all Phase -1/0:** delete `governance/` and revert the two test-only
config edits. The backend is byte-identical to pre-Phase-0.

---

## SECTION 10 — Architecture Evolution Rules (Refinement 17)

Governance for how registries evolve. Centrally defined so future changes are not ad hoc.

### Allowed (no ADR)
- Add a registry entry.
- Deprecate an entry (move to DEPRECATED).
- Add an optional field / additive minor version.

### Requires ADR
- Rename a field / entry.
- Remove a field / entry.
- Change an owner.
- Change an aggregate / entity.
- Change an event schema **major** version (breaking).
- Change a dependency's supported version range in a breaking way.
- Change a formula's definition.

### Forbidden (always rejected)
- Two owners for the same field/entity.
- Formula duplication (same definition under two IDs).
- Runtime ownership transfer without a migration ADR.
- Any runtime leakage from governance.

---

## SECTION 11 — Implementation Order

Every step is atomic, reversible, and has a validation gate. Execute in this exact
order. Do not proceed past a failing step.

### Phase -1 (Architecture Inventory)

1. **Create `governance/` root** with `README.md`, `.gitignore` (artifacts/), `GRAMMAR.md`.
   - Validate: exists; `.gitignore` present.
2. **Create `governance/specs/`** mirrors of Constitution + Companion (read-only).
   - Validate: files present; byte-match source or pointer verified.
3. **Create `governance/fixtures/`** — run the extraction to produce the 9 seed JSON
   files from the codebase (read-only), each with the 6 metadata fields.
   - Validate: each JSON parses; metadata fields populated; no runtime import.
4. **Create `governance/validators/no_runtime_leak.py`** — static leak scan.
   - Validate: passes on fixtures; would reject a deliberately-runtime import in a test fixture.

### Phase 0 (Registries + Validators)

5. **Create `machine/registry_index.json`** (master index).
   - Validate: header schema valid.
6. **Create `governance/validators/models.py` + `__init__.py`** (internal records).
   - Validate: stdlib-only; self tests pass.
7. **Create `governance/validators/markdown_renderer.py`** (Registry Grammar v1 renderer).
   - Validate: renders a small machine JSON to a registrar `.md` correctly.
8. **Create `governance/validators/reference_resolver.py` + `id_uniqueness.py`** (namespaced).
   - Validate: detects a deliberately broken ref + duplicate ID in a test fixture.
9. **Create `governance/validators/version_validator.py`** (lineage + dependency ranges).
   - Validate: rejects a broken lineage and a version-range mismatch.
10. **Create remaining validators** (ownership, formula, event, decision, projection,
    api, engine_contract, dependency, fingerprint, report_writer, dashboard_writer).
    - Validate: each passes self-check on seed fixtures.
11. **Create `governance/validators/governance_runner.py`** (orchestrator; exit code).
    - Validate: exits 0 clean, 1 error, 2 misconfig.
12. **Create `governance/tests/`** — the 8 architecture tests.
    - Validate: all pass; `test_phase0_no_runtime_impact.py` + `test_phase0_fingerprint.py` pass.
13. **Author the 26 `machine/*.json` registries** seeded from fixtures, in dependency
    order (data dictionary → domain → ownership → engine → event → decision → feature →
    strategy → formula → projection → api → adr → dependency → scheduler →
    performance → failure → storage → config → memory → governance → time → security →
    deploy → infra → testing).
    - Validate after each: parses; references resolve; no duplicate IDs; lineage valid.
14. **Render `registries/*.md`** from machine JSON (docs), and `artifact/dashboard/*`.
    - Validate: rendered docs match machine source; dashboard artifacts generated.
15. **Wire CI gate job** (runs `governance_runner.py`).
    - Validate: gate passes on clean tree; fingerprint snapshot recorded.
16. **Edit `pytest.ini`** to include `governance/tests`.
    - Validate: full backend + governance suite passes; backend unchanged.
17. **Run the full Phase -1/0 acceptance suite** (Section 7).
    - Validate: all "Done"/"Warnings" met; no "Errors"; backend green.
18. **Record `PHASE0_COMPLETE`** in `TRANSFORMATION_ROADMAP.md` and open the next phase.

---

## Final Note

Phase -1 and Phase 0 introduce **inventory + governance only**. They establish the
canonical JSON source, the rendered documentation, the validators, and the architecture
tests as the single source of truth — with **zero runtime impact**. The backend
continues to run unchanged. Every step is atomic, reversible, and gated. The next
phase (Enterprise Event Bus) will consume the seeded, versioned `EVENT_SCHEMA_REGISTRY`
and `FORMULA_DEPENDENCY_GRAPH` as its authoritative contracts.
