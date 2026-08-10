# Production Readiness Checklist — Release Gate

**Status:** 🎯 ACTIVE GATE. This is the **release gate** for `algo_trading_v2`. Nothing gets merged until every checkbox passes. It contains only measurable gates — no subjective criteria.

**Current objective (Phase 1 — Runtime Stabilization):** Get the existing production pipeline **completely green** across startup, DI, event bus, every layer, dashboard, validators, and end-to-end production flow.

**Milestone:** Tag `v2.0-runtime-stable` only after **Sprint 4** (below) is fully green. Do **NOT** start migration or ROMALA AI until this gate passes.

---

## How to use

- Check a box only when the observable criterion is **verified green** (manual run or green validator/test).
- A component is **PASS** only when its checkboxes are all checked.
- Record the evidence (command/log/test name) in the **Evidence** column.
- If any box is unchecked, the release is **NOT ready**.

---

## BOOT

| # | Gate | Pass | Evidence |
|---|------|------|----------|
| B1 | App starts successfully via `backend_v2.launch.main()` | [ ] | |
| B2 | Lifecycle bootstrap completes (Layers 0→23) | [ ] | |
| B3 | No duplicate services registered in `ServiceRegistry`/`DependencyContainer` | [ ] | |
| B4 | Exactly one scheduler instance (`layer2_runtime.scheduler`) | [ ] | |
| B5 | Exactly one event bus instance (`core/event_bus.EventBus`) | [ ] | |
| B6 | All 8 required startup services present (event_bus, scheduler, runtime_manager, service_monitor, prediction_repository, prediction_lifecycle_manager, shadow_report_generator, execution_engine) | [ ] | |
| B7 | No crash on startup in LIVE or MOCK mode | [ ] | |

## DEPENDENCY INJECTION

| # | Gate | Pass | Evidence |
|---|------|------|----------|
| D1 | `get_execution_manager` resolves correctly (single definition) | [ ] | |
| D2 | `get_execution_coordinator()` resolves from `layer2_runtime` | [ ] | |
| D3 | No duplicate `get_*` provider definitions in `core/dependencies.py` | [ ] | |
| D4 | All layer services resolve from container by registered name | [ ] | |

## EVENT BUS

| # | Gate | Pass | Evidence |
|---|------|------|----------|
| E1 | Event bus health check returns `HEALTHY` | [ ] | |
| E2 | `FEATURE_VECTOR_UPDATED_EVENT` delivered to subscribers | [ ] | |
| E3 | `SCANNER_CANDIDATE_EVENT` delivered to leaderboard | [ ] | |
| E4 | No dropped events for required event types | [ ] | |
| E5 | Enterprise facade wraps legacy bus additively (no duplicate publish) | [ ] | |

## LAYER 4 — FEATURES

| # | Gate | Pass | Evidence |
|---|------|------|----------|
| F1 | Feature vectors generated | [ ] | |
| F2 | Layer 4 reaches READY state | [ ] | |
| F3 | Per-symbol feature state verified | [ ] | |
| F4 | Contract vector validates against `feature_contract` (checksum match) | [ ] | |

## LAYER 5 — SCANNERS

| # | Gate | Pass | Evidence |
|---|------|------|----------|
| S1 | Candidate generated | [ ] | |
| S2 | Shadow candidates filtered | [ ] | |
| S3 | ScannerManager wired to downstream engines (probability/signal/risk/execution) | [ ] | |

## LAYER 6 — PROBABILITY

| # | Gate | Pass | Evidence |
|---|------|------|----------|
| P1 | Probability computed | [ ] | |
| P2 | Brain Score computed independently | [ ] | |
| P3 | Confidence computed independently | [ ] | |

## LAYER 7 — SIGNALS

| # | Gate | Pass | Evidence |
|---|------|------|----------|
| G1 | BUY signal generated | [ ] | |
| G2 | Signal event delivered (`SIGNAL_GENERATED_EVENT`) | [ ] | |

## LAYER 8 — RISK

| # | Gate | Pass | Evidence |
|---|------|------|----------|
| R1 | Capital allocated | [ ] | |
| R2 | Risk validation passes on generated signals | [ ] | |

## LAYER 9 — EXECUTION

| # | Gate | Pass | Evidence |
|---|------|------|----------|
| X1 | Mock execution succeeds | [ ] | |
| X2 | Execution engine registered in container | [ ] | |
| X3 | No orphaned `engines/` execution coordinator used | [ ] | |

## DASHBOARD

| # | Gate | Pass | Evidence |
|---|------|------|----------|
| H1 | Opportunity appears on Dashboard | [ ] | |
| H2 | Brain Score displayed | [ ] | |
| H3 | Probability displayed | [ ] | |
| H4 | Confidence displayed | [ ] | |
| H5 | Capital displayed | [ ] | |
| H6 | WebSocket index-stream delivers live updates (with HTTP fallback) | [ ] | |

## VALIDATORS

| # | Gate | Pass | Evidence |
|---|------|------|----------|
| V1 | Production validator green | [ ] | |
| V2 | Runtime validator green | [ ] | |
| V3 | Event validator green | [ ] | |
| V4 | Layer 0–23 test suite green | [ ] | |
| V5 | Enterprise eventbus integrity/replay tests green | [ ] | |

## OVERALL / PRODUCTION PIPELINE

| # | Gate | Pass | Evidence |
|---|------|------|----------|
| O1 | End-to-end production validator green | [ ] | |
| O2 | No crashes during a full pipeline run | [ ] | |
| O3 | No placeholder values in any output | [ ] | |
| O4 | No duplicated runtime components active | [ ] | |
| O5 | Startup report (`docs/ENTERPRISE_STARTUP_REPORT.md`) status = READY | [ ] | |

---

## Sprint Plan (Phase 1 — Production Stabilization Sprint)

| Sprint | Scope | Exit Gate |
|--------|-------|-----------|
| **Sprint 1** | Green startup · green validators · green event flow · green runtime | B1–B7, D1–D4, E1–E5, V1–V5 |
| **Sprint 2** | Green Layer 4 · Layer 5 · Layer 6 · Layer 7 · Layer 8 | F1–F4, S1–S3, P1–P3, G1–G2, R1–R2 |
| **Sprint 3** | Green Layer 9 · Dashboard · WebSocket · Execution | X1–X3, H1–H6 |
| **Sprint 4** | Green end-to-end production validator · no crashes · no placeholders · no duplicated runtime | O1–O5 |

**Sprint 4 completion → tag `v2.0-runtime-stable`.**

---

## Milestones (locked roadmap)

```
algo_trading_v2
  1. Phase 0 Architecture Discovery ........... ✅ DONE (frozen)
  2. Phase 1 Runtime Stabilization ........... 🚧 CURRENT (this checklist = gate)
        → tag v2.0-runtime-stable
  3. Migration (M1.2 → Phase 2) ............... ⏸ on hold until stable
        → tag v2.1-migration-complete
  4. Repository Cleanup ....................... ⏸ archive debug/legacy/.bak
  5. ROMALA AI Enterprise ..................... ⏸ new project on stable base
```

**Hard rule:** Do NOT begin migration, repository cleanup, or ROMALA AI until the Production Readiness Checklist is fully green and `v2.0-runtime-stable` is tagged.

---

*End of Production Readiness Checklist. Cross-reference: `docs/ARCHITECTURE_BASELINE.md` (the law), `MASTER_CANONICAL_MAP.md` (source of truth), `TODO_STABILIZATION.md` (backlog).*
