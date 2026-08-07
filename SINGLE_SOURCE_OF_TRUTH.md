# ROMALA AI — Single Source of Truth Architecture

**Purpose:** Permanent architectural discipline document. Establishes the canonical ownership rules, layer ownership, canonical implementation rules, merge policy, deprecation policy, wrapper policy, and no-duplication policy for ROMALA AI.

**Scope:** Applies to all current and future phases. This is the governing rule for the local, performance-focused, single-user trading platform.

---

## 1. Principles

1. **One Implementation** — every capability has exactly one authoritative implementation.
2. **One Owner** — every component has exactly one owning layer.
3. **One Import Path** — every capability is reached through exactly one import path.
4. **One Lifecycle** — every component has exactly one lifecycle owner.
5. **One Registry** — every registry kind exists exactly once.
6. **One Public Interface** — every contract/interface is defined exactly once.
7. **Enhance Existing Layers First** — create new folders only when no existing layer owns the capability.
8. **No Duplicate Runtime Logic** — legacy compatibility via thin wrappers only, never duplicated behavior.

---

## 2. Layer Ownership

| Layer | Owns |
|-------|------|
| Layer 0 | Infrastructure, boot validation, config loading, broker validation |
| Layer 1 | Market data |
| Layer 2 | Runtime, scheduling, lifecycle, execution coordination |
| Layer 3 | Option chain |
| Layer 4 | Feature engineering |
| Layer 5 | Scanners |
| Layer 6 | Probability |
| Layer 7 | Signals |
| Layer 8 | Risk |
| Layer 9 | Execution |
| Layer 10 | Outcomes |
| Layer 11 | Analytics (trading metrics computation) |
| Layer 12 | Patterns |
| Layer 13 | Library |
| Layer 14 | Learning |
| Layer 15 | Governance, contracts, registries, dependency graph |
| Layer 16 | Explainability |
| Layer 17 | Strategy |
| Layer 18 | Portfolio |
| Layer 19 | Capital |
| Layer 20 | Market memory |
| Layer 21 | Research |
| Layer 22 | Promotion |
| Layer 23 | Monitoring, metrics abstraction, health, alerts, circuit breakers |

### Cross-cutting (no single-layer owner)
| Component | Home |
|-----------|------|
| Event transport | `backend_v2/eventbus/` |
| Shared utilities (multi-layer) | `backend_v2/shared/` |
| Core infrastructure | `backend_v2/core/` |
| Configuration | `backend_v2/config/` |
| Broker integration | `backend_v2/broker/` |

---

## 3. Canonical Implementation Rules

- Each capability has exactly one file that owns its logic (Category A).
- Engine-specific logic lives in its owning layer, never in a parallel framework folder.
- Cross-cutting utilities go to `backend_v2/shared/` ONLY if they genuinely serve multiple layers.
- Registries live in Layer 15 governance (or per-layer `*_registry.py` bound to the single governance registry).
- Contracts are defined once (Layer 15 governance) and referenced everywhere.

---

## 4. Merge Policy

When a duplicate is found:
1. Choose the canonical owner (per Section 2).
2. Migrate missing functionality into the canonical file.
3. Update all imports to the canonical path.
4. Remove the duplicate implementation.
5. Re-run governance, event bus, engine, runtime, smoke, and regression tests.
6. Proceed only if all tests remain green.

Never leave duplicate implementations behind.

---

## 5. Deprecation Policy

- A deprecated capability moves to `DEPRECATED` status in its registry.
- It remains valid for backward compatibility; consumers are warned; new use is forbidden.
- Obsolete (unused) capabilities are Category D — deleted after a dead-code scan confirms no usage.

---

## 6. Wrapper Policy

- Legacy compatibility is provided ONLY through thin wrappers (Category C).
- A wrapper must forward calls and contain zero business logic.
- Never duplicate runtime behavior in a wrapper.
- Example: `core/event_bus.py` may become a thin wrapper forwarding to the canonical `eventbus/`.

---

## 7. No-Duplication Policy

Forbidden:
- Two implementations of the same capability (e.g., two event buses, two schedulers, two metrics, two health managers).
- Two registries of the same kind.
- Two schedulers.
- Two metrics implementations.
- Two health implementations.
- Two lifecycle owners.
- Two coordinators.
- Two adapters for the same engine.
- Two contract definitions.
- Two configuration loaders.

---

## 8. Success Criteria

Consolidation is complete only when:
- Every capability has exactly one implementation.
- Every component has exactly one owner.
- No duplicate runtime logic exists.
- Legacy compatibility is provided only through thin wrappers.
- All governance, event bus, engine, runtime, and regression tests pass.
- Enterprise documentation reflects the final canonical architecture.

---

## 9. Relation to Roadmap

This discipline governs how future phases are implemented:
- **Phase 3 (Projections):** enhance existing projection services; no parallel framework folders.
- **Phase 4 (UI conformance):** dashboard frozen; audit only.
- **Phase 5 (Testing/Observability):** enhance Layer 23 monitoring + governance automation.
- **Phase 6 (Memory/Explainability/Time):** enhance Layer 20, Layer 16; add time model.
- **Phase 7 (Security/Deploy/Infra):** enhance Layer 0 + infra.

The objective remains: maximize trading performance and maintainability for a locally hosted personal trading platform, not build a generic enterprise product.
