# CAPITAL COMPETITION AUDIT — Phase 2A

**Purpose:** Determine whether `CapitalCompetition` is functionally stateless.
**Status:** `PASS` — it is functionally stateless. It holds only configuration
(thresholds) which is REQUIRED_DOMAIN_STATE, not mutable allocation state.

---

## 1. INSPECTION

| | |
|---|---|
| File | `backend_v2/layer19_capital/capital_competition.py` |
| Class | `CapitalCompetition` |
| Entry | `compete(payload)` (line 53) |

### Instance attributes (from `__init__`, lines 38-46)

| Attribute | Kind | Classification |
|---|---|---|
| `self._lock` | threading.RLock | concurrency guard (non-domain) |
| `self.ev_engine` | injected/default EVEngine | dependency (stateless compute) |
| `self.max_exposure_pct` | config (0.80) | REQUIRED_DOMAIN_STATE |
| `self.max_per_sector_pct` | config (0.30) | REQUIRED_DOMAIN_STATE |
| `self.max_per_trade_pct` | config (0.20) | REQUIRED_DOMAIN_STATE |
| `self.total_capital` | config (1_000_000) | REQUIRED_DOMAIN_STATE |

### Explicit search for hidden/accidental state

Looked for:
- `self.previous_allocations` — ❌ absent
- `self.last_plan` — ❌ absent
- `self.internal_portfolio` — ❌ absent
- `self.cached_candidates` — ❌ absent
- `self.previous_plan` — ❌ absent
- module-level mutable state — ❌ none found
- global mutable state — ❌ none (only `RLock`)

**No field is mutated to persist a prior allocation.** All per-call allocation
state (`allocated`, `unallocated`, `sector_spend`, `allocated_total`, `remaining`)
is a *local* variable inside `compete()` (lines 135-160), reconstructed each call.

---

## 2. FUNCTIONAL CONTRACT

The contract matches the "pure evaluation" shape:

```
plan = capital_competition.compete(
    payload={ "opportunities": [...], "total_capital": ..., "portfolio_exposure": ... }
)
input  →  pure evaluation  →  AllocationPlan  (allocated / unallocated / summary)
```

`compete` is deterministic given the same inputs (no reliance on prior call state).
The only mutable resource is the `$RLock` used to serialize concurrent calls — not
domain state.

---

## 3. STATE CLASSIFICATION

| State | Classification | Justification |
|---|---|---|
| `max_exposure_pct`, `max_per_sector_pct`, `max_per_trade_pct`, `total_capital` | **REQUIRED_DOMAIN_STATE** | Configuration knobs that define the allocation policy; intentionally persistent |
| `RLock` | non-domain | concurrency guard |
| Per-call locals | none | reconstructed each invocation |

**No CACHE, ACCIDENTAL_STATE, or LEGACY_STATE found.**

---

## 4. VERDICT

| Criterion | Verdict |
|---|---|
| Functionally stateless | ✅ PASS |
| No hidden/previous/portfolio/cached state | ✅ PASS |
| Pure-evaluation contract | ✅ PASS |
| Config state is REQUIRED_DOMAIN_STATE | ✅ PASS |

---

## 5. VIOLATIONS / RISKS

| # | Severity | Finding |
|---|---|---|
| CC1 | P3 | `total_capital` defaults to 1,000,000 in the class — a magic default; callers normally pass it. If a caller forgets, large/small defaults silently apply. Document or require `total_capital`. |
| CC2 | P3 | `compete` calls `ev_engine.compute_ev(item)` AND `ev_engine.enrich(item)` (lines 94-95) — two EV computations for the same item (enrich recomputes). Minor redundant compute; not a correctness bug. |

---

## 6. RECOMMENDED REMEDIATION (audit-only)

1. **P3** — No functional change. Optionally require `total_capital` in the payload
   (no silent default) or document the default.
2. **P3** — In Phase 2B, consider `enrich` returning the already-computed
   `ExpectedValueResult` to avoid double EV computation (perf, not correctness).
3. **P3** — Add `capital_ownership_validator` assertion: `CapitalCompetition`
   contains no EV formula (only reads EV).

---

## DO NOT MODIFY YET

| File | Reason | Dependency / Preceding Decision |
|---|---|---|
| `backend_v2/layer19_capital/capital_competition.py` | Stateless-correct; leave intact | None |
| `backend_v2/layer19_capital/ev_engine.py` | Used by competition; leave intact | None |
