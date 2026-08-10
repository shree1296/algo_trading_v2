# DECISION_STATE DOMAIN MODEL AUDIT — Phase 2A

**Scope:** Determine whether a formal DecisionState domain model already exists,
which states are used, which are missing, and which are semantically duplicated
or signal-vs-decision.
**Status:** `PARTIAL` — a formal `DecisionState` enum EXISTS (single source of
truth). Only 4 of 8 states are actually emitted/used. The remaining 4
(EXIT/PARTIAL/SCALE_IN/SCALE_OUT) are declared but NOT emitted.

---

## 1. EXISTING FORMAL MODEL

**Yes — a formal domain model exists.**

| | |
|---|---|
| File | `backend_v2/layer19_capital/decision_trace.py` |
| Class | `DecisionState(str, Enum)` (line ~31) |
| Members | `ACCEPT`, `REJECT`, `WATCH`, `WAIT`, `EXIT`, `PARTIAL`, `SCALE_IN`, `SCALE_OUT` |
| Mapping | `DecisionState.from_legacy(decision)` maps TRADE→ACCEPT, REJECT→REJECT, DELAY→WAIT, MONITOR/None→WATCH (line ~51) |
| Contract | Documented in `decision_trace.py` docstring (Dashboard KPI semantics) |

**Do NOT create random string constants** — the canonical enum already exists.

---

## 2. HOW STATES ARE PRODUCED (the *only* producer)

`EVEngine.compute_ev` → `decision` (TRADE/REJECT/DELAY/MONITOR) → `_decide()` →
`DecisionState.from_legacy(decision)` → `decision_state`.

Only these 4 legacy values are ever produced by `_decide()`:
- TRADE → ACCEPT
- REJECT → REJECT
- DELAY → WAIT
- MONITOR → WATCH  (`_decide` returns MONITOR on insufficient data / RECON)
  Actually: `compute_ev` returns `decision="MONITOR"` on INSUFFICIENT_DATA path
  (lines 86, 104) → maps to WATCH.

---

## 3. STATE USAGE MATRIX

| State | Declared | Produced by EVEngine | Used downstream | Semantics |
|---|---|---|---|---|
| `ACCEPT` | yes | yes (TRADE) | gates capital (positive EV, above thresholds) | final accept |
| `REJECT` | yes | yes | filtered by `CapitalCompetition.compete` (line 107 `decision=="REJECT"`) | risk-blocked / negative EV |
| `WATCH` | yes | yes (MONITOR) | dashboard "AI Watching" | no trade, monitored |
| `WAIT` | yes | yes (DELAY) | dashboard "AI Watching" | below threshold, wait |
| `EXIT` | yes | **no — not emitted** | none | lifecycle exit |
| `PARTIAL` | yes | **no — not emitted** | none | partial position |
| `SCALE_IN` | yes | **no — not emitted** | none | add to position |
| `SCALE_OUT` | yes | **no — not emitted** | none | reduce position |

---

## 4. WHICH STATES ARE *ACTUALLY* USED IN CODE

Grep for `decision_state` assignments/reads confirmed the **produced** set is
`{ACCEPT, REJECT, WATCH, WAIT}`. Consumers (opportunity_mapper, current_decision_service,
dashboard) read `decision_state`; no consumer emits EXIT/PARTIAL/SCALE_IN/SCALE_OUT.

**Who emits the lifecycle states?** None currently. `layer9_execution` (position
manager) and `layer10_outcomes` may track position lifecycle but do NOT set a
`DecisionState` value. This is the semantic gap the Phase 2B plan addresses
(additive; not required by current architecture for the dashboard).

---

## 5. SIGNAL vs DECISION STATE

| Concept | Kind | Example |
|---|---|---|
| `Signal.action` (Layer 7) | **SIGNAL** (directional) | BUY / SELL / NEUTRAL |
| `DecisionState` (Layer 19) | **DECISION** (final authority) | ACCEPT / REJECT / WATCH / WAIT |

These are **distinct vocabularies**. `SignalEngine` emits SIGNALS;
`EVEngine` emits DECISIONS. No single code path conflates them, but both can
influence pipeline behavior — the ADR in DECISION_OWNERSHIP_AUDIT should formalize it.

---

## 6. MISSING / SEMANTICALLY DUPLICATED / UNKNOWN

| Check | Finding |
|---|---|
| Which states exist | ACCEPT, REJECT, WATCH, WAIT, EXIT, PARTIAL, SCALE_IN, SCALE_OUT (all 8 declared) |
| Which are used | ACCEPT, REJECT, WATCH, WAIT (4) |
| Which are missing | None missing from the enum. But lifecycle states have **no producer/consumer** yet |
| Semantically duplicated | `WATCH` vs `WAIT` — distinct (WATCH=monitoring, WAIT=below-threshold), but both map to dashboard "AI Watching"; acceptable but should be documented |
| Signal vs decision | `Signal.action` (BUY/SELL/NEUTRAL) is SIGNAL; `DecisionState` is DECISION — separate, correct |
| `decision` (legacy) vs `decision_state` | Legacy internal field vs canonical state — dual vocabulary (see DECISION_OWNERSHIP D1) |

---

## 7. RECOMMENDED REMEDIATION (audit-only)

1. **Do NOT add enums or string constants.** The formal `DecisionState` exists.
2. **P3** — Document `WATCH` vs `WAIT` distinction explicitly in
   `decision_trace.py` docstring (semantic clarity).
3. **P2 (Phase 2B)** — Only if the product requires post-entry lifecycle, add a
   producer for EXIT/PARTIAL/SCALE_IN/SCALE_OUT (e.g. from position manager in
   Layer 9) — additive, not required by current dashboard.
4. **P3** — Add `decision_trace_validator.py` to assert `decision_state` is a
   valid `DecisionState` and only written by allowed owners.

---

## DO NOT MODIFY YET

| File | Reason | Dependency / Preceding Decision |
|---|---|---|
| `backend_v2/layer19_capital/decision_trace.py` | Canonical `DecisionState` owner; leave intact | None |
| `backend_v2/layer7_signals/signal_engine.py` | Signal vocabulary; don't touch during audit | Requires decision-authority ADR |
| `backend_v2/layer9_execution/` | Potential future lifecycle-state producer; no change now | Requires Phase 2B scoping |

