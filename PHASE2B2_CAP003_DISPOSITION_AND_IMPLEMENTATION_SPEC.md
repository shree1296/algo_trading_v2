# PHASE 2B.2 — CAP-003 DISPOSITION & IMPLEMENTATION SPECIFICATION

**Scope:** ANALYSIS / DESIGN ONLY. **ZERO production-code changes.**
**Role:** Principal backend architect + runtime/DI specialist + governance auditor.
**Authority:** Repository source code (primary). Previous recommendations re-verified independently.

---

## 1. EXECUTIVE VERDICT

### SELECTED DISPOSITION: **OPTION C2**

**Layer 19 is and remains the single canonical capital-intelligence owner. The
dead/broken Layer 8 capital infrastructure — stateful `CapitalManager`, shadowing
`PositionSizer` stub, broken `risk_runtime` wrapper, and the orphaned
`capital_orchestrator` event bridge — must be **deprecated/removed** rather than
revived. NO new mutable capital-state model is introduced into Layer 19.**

**Rationale in one line:** The evidence proves the ONLY live capital paths already
consume Layer 19's typed `CapitalAllocationResult` and do NOT depend on any
Layer 8 capital state, the DI `capital_manager`/`position_sizer` keys are
functionally inactive or shadowing stubs, `capital_orchestrator` and the
`CAPITAL_ALLOCATED/REJECTED` events are orphaned, and `risk_runtime` is
unreachable production code. There is therefore **no live consumer** requiring a
stateful `CapitalManager` abstraction or a compatibility adapter. Introducing one
would violate the architectural principle of ONE capital authority and create a
second mutable capital-state model.

---

## 2. SOURCE CROSS-CHECK (independent re-verification)

The following was re-derived from direct source (ripgrep across `backend_v2`),
not from Phase 2B.1.

### A. Capital state mutation (`allocate`/`deallocate`/`record_loss`/`can_allocate`/`available_capital`)

| Call site | Occurrence | Classification |
|---|---|---|
| `layer8_risk/capital_manager.py` | `can_allocate`/`available_capital`/`allocate`/`deallocate`/`record_loss` definitions | DEFINITION (not consumer) |
| `layer19_capital/capital_orchestrator.py:83` | `self.capital_manager.can_allocate(...)` | **DEAD** (orchestrator never registered → never called) |
| `layer8_risk/risk_engine.py:403` | `self.capital_engine.allocate(...)` → **Layer 19** | **LIVE** (reads typed result) |
| `services/portfolio_service.py:363` | `self._capital_engine.allocate(...)` → **Layer 19** | **LIVE** (reads typed result) |
| `layer19_capital/capital_engine.py:99/254/261` | `self.allocator.allocate(...)` internal | LIVE (Layer 19 internal) |

**No live execution path mutates Layer 8 `CapitalManager` state.** `allocate`/
`deallocate`/`record_loss` on the Layer 8 stateful manager have **zero** live callers.

### B. CapitalEngine consumers

| Caller | Action | Classification |
|---|---|---|
| `layer8_risk/risk_engine.py:403` | reads `CapitalAllocationResult`, **read-only** | LIVE CONSUMER |
| `services/portfolio_service.py:363` | reads `CapitalAllocationResult`, persists to dashboard | LIVE CONSUMER |
| `tests/*` | instantiate `CapitalEngine()` | TEST |

**No consumer mutates capital state, publishes capital events, or makes a
decision** — they consume the typed result. Layer 19 is pure compute.

### C. CapitalManager consumers

| Call site | Resolves to | Classification |
|---|---|---|
| `core/lifecycle.py:652` `resolve("capital_manager")` | **Layer 8** (first-registration-wins) | BOOTSTRAP (registers L8) |
| `core/lifecycle.py:654` `CapitalManager()` | Layer 8 fallback | BOOTSTRAP |
| `core/lifecycle.py:1213` `CapitalManager(repository, engine)` | **Layer 19** | BOOTSTRAP (registration IGNORED) |
| `core/dependencies.py:1273` `get_capital_manager()` | Layer 8 (container has it); else Layer 19 | PROVIDER (returns L8 → L19 never used) |
| `layer8_risk/risk_runtime.py:24` `RiskEngine(capital_manager=...)` | Layer 8 local | **BROKEN** (TypeError; unreachable) |
| `layer19_capital/capital_orchestrator.py:48` | Layer 8 (via container) | **DEAD** (orchestrator never registered/called) |
| `tests/*` | Layer 19 directly | TEST |

**Conclusion:** The only *live* capital authority via DI is Layer 8 — but it is
**functionally inactive** (scheduler calls `initialize`/`snapshot` that don't exist,
guarded by `hasattr`). The Layer 19 manager is registered but its DI key is shadowed.

### D. PositionSizer consumers

| Call site | Reaches | Classification |
|---|---|---|
| `core/lifecycle.py:658` `resolve("position_sizer")` | **Layer 8 stub** (first-registration-wins) | BOOTSTRAP (shadowing stub) |
| `core/lifecycle.py:660` `PositionSizer()` | Layer 8 stub | BOOTSTRAP |
| `layer19_capital/capital_engine.py:57` `PositionSizer(risk_per_trade_pct=...)` | **Layer 19 full sizer** | LIVE (internal) |
| `layer19_capital/capital_engine.py:133` `.size(payload)` | Layer 19 full sizer | LIVE (internal) |

**Conclusion:** `.size()` is ONLY ever called on Layer 19's internal `PositionSizer`.
The DI `position_sizer` key resolves to the **Layer 8 stub** which has **no `size()`
method** → any live `.size()` on the DI key would crash. No live consumer does this.

### E. Event chain

| Event | Publisher | Subscriber | Status |
|---|---|---|---|
| `LIQUIDITY_APPROVED_EVENT` | `layer8_risk/liquidity_filter.py:175` | `capital_orchestrator.py:58` (NEVER — orphaned); `current_decision_service.py:925` (display only) | **PARTIAL** (liquidity→decision-lite display only) |
| `CAPITAL_ALLOCATED_EVENT` | `capital_orchestrator.py:117` (NEVER — orchestrator dead) | `current_decision_service.py:927` (`optional_events`, display) | **ORPHANED** (never published) |
| `CAPITAL_REJECTED_EVENT` | `capital_orchestrator.py:133` (NEVER — orchestrator dead) | `current_decision_service.py:928` (optional, display) | **ORPHANED** (never published) |

**Conclusion:** The `LIQUIDITY_APPROVED → CapitalAllocation → {ALLOCATED|REJECTED}`
gate is **ORPHANED**. The display-transition handlers in `current_decision_service`
that depend on the capital events are **dead at runtime** because the events are
never published. The `RISK_APPROVED_EVENT` → `_on_risk_approved` path
(`current_decision_service.py:900`) is the live decision-display path.

### F. risk_runtime

- **Who creates RiskRuntime?** No production file references `RiskRuntime` (ripgrep
  across all `*.py` returns zero hits outside `risk_runtime.py`).
- **Is it instantiated in production startup?** NO.
- **Is the broken `capital_manager=` path reachable?** NO — not imported by any
  production module.
- **Is it imported only by tests/dead code?** It is effectively orphaned.
- **Does fixing it belong inside CAP-003?** NO. It is unreachable; fixing a dead
  wrapper's constructor would drag in the L8→L19 adapter we have determined is
  unnecessary (no live L8 capital consumer).

---

## 3. ACTUAL RUNTIME CONSUMER GRAPH

```
                     ┌─────────────────────────────────────────────┐
                     │  LIVE (healthy)                             │
                     │                                             │
   portfolio_service ──► Layer 19 CapitalEngine.allocate() ──► CapitalAllocationResult
   RiskEngine        ──► Layer 19 CapitalEngine.allocate() ──► CapitalAllocationResult
                     └─────────────────────────────────────────────┘

                     ┌─────────────────────────────────────────────┐
                     │  DEAD / BROKEN / ORPHANED                    │
                     │                                             │
   DI "capital_manager"  → Layer 8 stateful manager  → no live calls (inactive)
   DI "position_sizer"   → Layer 8 stub               → no live .size() (shadow)
   risk_runtime          → RiskEngine(capital_manager=) → TypeError; unreachable
   capital_orchestrator  → get("capital_orchestrator")→ None; never registered (orphan)
                     └─────────────────────────────────────────────┘
```

---

## 4. CAPITAL STATE OWNERSHIP PROOF

- **Layer 19** is **STATELESS/PURE**: `CapitalEngine.allocate()` composes
  `CapitalAllocator` + internal `PositionSizer` + `CapitalCompetition`, computes a
  fresh `CapitalAllocationResult` from payload, clamps `capital_deployed` to
  `min(max_exposure, available_capital, allocated_capital)`. It carries NO
  `allocated_capital`/`daily_loss`/`open_exposure` mutable fields between calls.
- **Layer 8 `CapitalManager`** is **STATEFUL** (`allocated_capital`, `daily_loss`,
  `open_exposure`, `_position_count`) — but has **no live mutator**, so its state
  is inert.
- **These are NOT shared state.** They are separate object graphs with disjoint,
  independent fields. `available_capital` on Layer 8 is computed from Layer 8's own
  (inert) state; `available_capital` on the Layer 19 result is computed from the
  payload.

**Authoritative capital state holder:** There is effectively **NONE** beyond the
immutable, pure `CapitalAllocationResult` produced per-call by Layer 19. This is
**sufficient** for every live consumer. No released/open-position state is required
by current live behavior.

---

## 5. capital_orchestrator — FINAL CLASSIFICATION

**DEAD / ORPHANED.**
- `application.py:242` calls `lifecycle_manager.service_registry.get("capital_orchestrator")`.
- **No `register("capital_orchestrator", ...)` exists** anywhere (`rg` across repo).
- Therefore the lookup returns `None` → `initialize()` (line 244, guarded by `is not None`) is **skipped**.
- `initialize()` is the only method that subscribes to `LIQUIDITY_APPROVED_EVENT`.
- Consequently `CAPITAL_ALLOCATED_EVENT`/`CAPITAL_REJECTED_EVENT` are **never published**; the event-gate is dead.

---

## 6. risk_runtime — FINAL CLASSIFICATION

**ISOLATE (dead code).**
- Not referenced by production start-up or any module.
- Its `RiskEngine(capital_manager=...)` constructor is a latent `TypeError` (constructor accepts `capital_engine=`).
- It is unreachable, so fixing it is unnecessary for CAP-003. Isolate/deprecate the
  file (remove in a later cleanup phase). Do NOT wire it into the live path.

---

## 7. EVENT-CHAIN VERIFICATION

- `liquidity_filter.py:175` **publishes** `LIQUIDITY_APPROVED_EVENT` (LIVE).
- `capital_orchestrator.py:58` would **subscribe** but is never initialized → not live.
- `current_decision_service.py:925/927/928` `optional_events` **subscribe** for
  **display-only**; the capital sub-handlers are unreachable because the capital
  events are never published.
- `RISK_APPROVED_EVENT` (`current_decision_service.py:900`) is the **live**
  decision-display path.

**Verdict:** The capital event chain is `LIQUIDITY_APPROVED → [ORPHANED] →
CAPITAL_*` — **PARTIAL/ORPHANED**. No live consumer depends on the capital events.

---

## 8. CRITICAL ARCHITECTURAL QUESTION — ANSWER

> **Does the system actually require a stateful CapitalManager abstraction, or can
> Layer 19's typed CapitalAllocationResult remain the sole capital authority
> without introducing a second mutable capital-state model?**

**It does NOT require a stateful CapitalManager abstraction.** Every live consumer
(`RiskEngine`, `portfolio_service`) consumes the typed `CapitalAllocationResult`
read-only. No live code calls Layer 8 `allocate`/`deallocate`/`record_loss`/
`can_allocate` or reads a live mutable `available_capital`. Therefore **`available_capital`,
`deallocate()`, `record_loss()` must NOT be introduced into Layer 19** merely to
satisfy the dead Layer 8 interface. Layer 19 keeps ONE pure typed result.

*Caveat:* If a future phase requires released/open-position capital tracking
(auto-trading gate), that will be a **separately specified** domain state, added
deliberately — not to satisfy a legacy interface.

---

## 9. OPTION EVALUATION TABLE

Legend: **L/M/H** = LOW/MEDIUM/HIGH. A HIGH rating is explained after the table.

| Criterion | A | B | C1 | C2 |
|---|---|---|---|---|
| Preserves live L19 path | **L** | **H** | H | H |
| Removes duplicate capital authority | L | M | M | **H** |
| Preserves existing behavior | M | M | M | **H** |
| Runtime complexity | M | L | **H** | **L** |
| Migration risk | **H** | M | **H** | M |
| Event-driven architecture | M | L | **H** | L |
| State consistency | L | M | M | **H** |
| DI safety | L | M | M | **H** |
| Future learning compatibility | L | M | M | **H** |
| Governance simplicity | L | M | M | **H** |
| Testing complexity | M | M | **H** | **L** |
| Long-term architecture fit | **L** | M | M | **H** |

**Explanations of every HIGH:**
- **A — Migration risk HIGH:** Removing Layer 19 (the only live math) breaks
  `RiskEngine` and `portfolio_service` → catastrophic.
- **A — Long-term fit LOW:** Keeps a stateful L8 manager as canonical, contradicting
  the proven live L19 authority.
- **C1 — Runtime complexity HIGH:** Would require reviving `capital_orchestrator`,
  registering it, and adding stateful `available_capital`/`can_allocate`/
  `deallocate` to Layer 19 → new mutable state + a second interface for no live need.
- **C1 — Migration risk HIGH:** Activating an orphaned event bridge introduces new
  runtime dependencies and event-side effects with zero existing consumers.
- **C1 — Test complexity HIGH:** Would need a new event chain + stateful adapter
  test suite that no current live path exercises.
- **C1 — Event-driven HIGH:** This is its only plus — it revives the (desired)
  event gate, but with no live consumer it is speculative.
- **C2 — Removes duplicate authority HIGH:** Eliminates Layer 8 stateful capital
  + stub position sizer + orphaned orchestrator → single authority.
- **C2 — Preserves behavior HIGH:** Only touches dead/broken code; the live L19
  path is byte-for-byte preserved → lowest behavior risk.
- **C2 — Runtime/DI/State/Governance/Test/Fit HIGH:** Simplest possible outcome —
  one pure owner, one typed result, no adapter, no shadow keys, no orphan.

---

## 10. MANDATORY FINAL DECISION

### **SELECTED: OPTION C2**

- **Layer 8 keeps** its **risk** authority (`RiskEngine` = risk/brainscore/liquidity
  gate). It **drops** the capital-state and position-sizing responsibilities.
- **Layer 19 remains the sole capital authority** (pure `CapitalAllocationResult`).
- **Compatibility adapter:** NOT required — proven no live Layer 8 capital consumer
  exists.
- **Do NOT revive** `capital_orchestrator`, the `CAPITAL_ALLOCATED/REJECTED`
  events, the DI `capital_manager` L8 variant, or the DI `position_sizer` stub.
- **Do NOT introduce any mutable capital state into Layer 19.**

The evidence fully determines this decision — no critical evidence gap blocks it.

---

## 11. IMPLEMENTATION SPECIFICATION (design ONLY — not executed)

### 1. Files to modify
- `backend_v2/core/lifecycle.py` — `_bootstrap_layer8`: remove/stop registering
  Layer 8 `CapitalManager` under `capital_manager` (lines 646-655) and Layer 8
  `PositionSizer` under `position_sizer` (lines 658-662). `_bootstrap_layer19`:
  let its `capital_manager`/engine registration become the canonical, effective key
  (unchanged code; now un-shadowed).
- `backend_v2/core/application.py` — remove the dead `capital_orchestrator`
  lookup/initialize block (lines ~240-247).
- `backend_v2/layer8_risk/capital_manager.py` — **deprecate** (module-level
  `DeprecationWarning` + header) pending removal in a later cleanup pass.
- `backend_v2/layer8_risk/position_sizer.py` — **deprecate/remove** the stub (it
  shadows a live-capable key and has no `.size()`).
- `backend_v2/layer19_capital/capital_orchestrator.py` — **deprecate/remove** the
  orphan (do not revive).
- `governance/machine/state_ownership_matrix.json` — P0 reconcile owners to
  `ENG.CAPITAL` for `ev`, `qty`, `positionSize`, `capitalRequired` (BEFORE/AFTER in §13).
- `governance/validators/capital_ownership_validator.py` — strengthen to catch any
  re-registration of Layer 8 capital owners / shadow DI keys (P3 validator).

### 2. Files to delete
Only after deprecation window / explicit approval:
- `backend_v2/layer8_risk/capital_manager.py`
- `backend_v2/layer8_risk/position_sizer.py`
- `backend_v2/layer19_capital/capital_orchestrator.py`
- `backend_v2/layer8_risk/risk_runtime.py` (unreachable; or keep isolated for now)

**Justification:** all are proven dead/broken/orphaned with no live consumer
(see cross-check). Deferred so the deprecation can be validated in a CI cycle.

### 3. Files to add
- `backend_v2/layer19_capital/capital_ownership.py` (optional): a small
  ownership-constant/documentation marker only if the governance validator contract
  demands a machine-readable owner token. Otherwise none. Not required by evidence.

### 4. Files explicitly frozen (canonical, MUST remain untouched)
- `backend_v2/layer19_capital/ev_engine.py`, `expected_value_models.py`, `ev_repository.py`
- `backend_v2/layer19_capital/capital_engine.py`, `capital_allocator.py`,
  `position_sizer.py`, `capital_result.py`, `capital_competition.py`, `capital_manager.py`,
  `capital_registry.py`, `kelly_optimizer.py`, `daily_allocator.py`, `scanner_budget.py`
- `backend_v2/layer19_capital/decision_trace.py`, `opportunity_allocator.py`
- `backend_v2/services/portfolio_service.py`, `backend_v2/api/*` (live consumers)
- `backend_v2/layer8_risk/risk_engine.py` (risk authority — keep invariants)
- `frontend/**`

### 5. DI changes (design)

| current key | current owner | target key | target owner | order | overwrite |
|---|---|---|---|---|---|
| `capital_manager` | Layer 8 (stateful, inactive) | `capital_manager` | **Layer 19** (canonical) | remove L8 registration; L19 becomes effective | `overwrite=False` (kept) |
| `position_sizer` | Layer 8 (stub) | `position_sizer` | **Layer 19** full sizer (or none — used internally) | remove L8 stub registration | `overwrite=False` |
| `capital_orchestrator` | (none registered) | — (removed) | — | n/a | n/a |

No `overwrite=True` is added. Determinism comes from removing the L8 shadow
registrations, making first-registration-wins yield Layer 19.

### 6. Runtime changes (desired call graph)

```
CURRENT (conceptual)                       TARGET
---------------------------------          -----------------------------
L8 DI CapitalManager  (inactive)      →    (removed / deprecate)
L8 PositionSizer stub (shadow)        →    (removed / deprecate)
risk_runtime (broken, unreachable)    →    (isolate / deprecate)
capital_orchestrator (orphan)         →    (removed / deprecate)
                                          L8 RiskEngine ─► L19 CapitalEngine.allocate()
                                          L19 CapitalEngine.allocate() ─► CapitalAllocationResult
                                          portfolio_service ─► L19 CapitalEngine.allocate()
                                               │
                                               ▼
                                          CapitalAllocationResult (single authority)
```

### 7. Event changes (C2)
Remove the orphaned capital event bridge. Justification: **no live consumer requires
the `LIQUIDITY_APPROVED → capital → {ALLOCATED|REJECTED}` chain** (proven in §7).
Keeping it would (a) leave dead display handlers and (b) imply a stateful capital
gate that live behavior does not exercise. Remove `CAPITAL_*` as capital-gate
inputs. If the target autonomous fund-manager later needs an explicit capital-gate
event, it will be specified fresh as part of that phase — not revived from an orphan.
`LIQUIDITY_APPROVED_EVENT` remains published by `liquidity_filter` (used for
display via `current_decision_service` → `_on_liquidity_approved`).

### 8. risk_runtime disposition
**ISOLATE.** Not referenced in production; broken; unreachable. Do NOT fix (would
require an unnecessary adapter). Deprecate file; remove in a later cleanup.

### 9. State model
**STATELESS** for capital. Authoritative holder: **`CapitalAllocationResult`**
immutable/pure output of Layer 19 `CapitalEngine.allocate()`. No other holder.

### 10. Compatibility contract
**Not required.** There are no live Layer 8 capital consumers to bridge. Explicitly
declared out of scope to avoid an unnecessary adapter.

---

## 12. FILES MUST NOT CHANGE (hard safety)

All §4 frozen files plus `risk_engine.py`. No `overwrite=True`. No adapter. No
new mutable capital state. No frontend.

---

## 13. GOVERNANCE RECONCILIATION PLAN (design; not executed)

**`state_ownership_matrix.json`**
| field | BEFORE | AFTER |
|---|---|---|
| `ev` | (misattributed – e.g. layer6/feature) | `ENG.CAPITAL` owner (Layer19 EVEngine) |
| `qty` | (misattributed) | `ENG.CAPITAL` owner (Layer19 PositionSizer) |
| `positionSize` | (misattributed) | `ENG.CAPITAL` owner (Layer19 PositionSizer) |
| `capitalRequired` | (misattributed) | `ENG.CAPITAL` owner (Layer19 CapitalEngine) |

**`canonical_data_dictionary.json`** — ensure `qty`/`position_size`/
`capital_required`/`available_capital` are referenced as Layer19-owned fields.

**`decision_registry.json`** — no change required for CAP-003 (decision ownership
is frozen PASS); only confirm `capital_allocated/rejected` event entries are
marked orphaned/removed.

**New/strengthened validator:**
- `capital_ownership_validator.py` — ADD rule: reject any register of
  `capital_manager`/`position_sizer` by a non-Layer-19 module; reject a Layer 8
  `CapitalManager` class with mutable capital fields from appearing as a live DI
  owner.

---

## 14. TEST PLAN (design; to be added at implementation)

**DI tests**
- exactly one canonical `capital_manager` resolves to **Layer 19**, not Layer 8.
- exactly one canonical `position_sizer` resolves to Layer 19 (or is unregistered;
  `.size()` resolves to Layer 19 internal sizer).
- duplicate / Layer 8 registration of `capital_manager`/`position_sizer` is rejected
  (no L8 shadow).
- bootstrap is deterministic (same resolution across repeated runs).

**Runtime tests**
- `RiskEngine()` initializes with no keyword error (`capital_engine=` default).
- `portfolio_service` receives a valid `CapitalAllocationResult` (status SUCCESS).
- no Layer 8 shadow object is consumed at runtime.
- no broken `RiskEngine(capital_manager=...)` path exists (risk_runtime isolated).

**Capital tests**
- allocation success; rejection (market closed / no live price / no capital).
- `available_capital`, `position_size`, `max_exposure` correctness (Layer 19).
- repeated `CapitalEngine.allocate()` are pure/idempotent (no state leakage).
- exposure ceiling invariant (`capital_deployed ≤ min(max_exposure, available, allocated)`).

**Event tests (C2)**
- prove no live consumer requires `CAPITAL_ALLOCATED/REJECTED` (assert zero
  production subscriber that gates execution).
- ensure removing the orphan does not break `_on_risk_approved`/
  `_on_liquidity_approved` decision-display path.

**Governance tests**
- CAP-003 → **PASS**.
- no duplicate capital owner in the matrix.
- validator catches future reintroduction of an L8 capital owner / shadow key.
- existing 34 governance tests remain green.

---

## 15. VERIFICATION GATE (commands to run after implementation)

```
python -m governance.validators.governance_runner
python -m pytest governance/tests -q
python -m pytest -q
python -m pytest backend_v2/tests/test_layer19_capital.py -q
```

**Expected results:**
- governance runner → exit 0
- governance tests → 0 failures
- full suite → 0 failures
- CAP-003 → PASS (via `capital_ownership_validator`)

---

## 16. ROLLBACK STRATEGY

Because CAP-003 (C2) only touches **dead/broken/orphaned** code, the live path is
untouched. Rollback is therefore low-risk and reversible:
1. **Revert `lifecycle.py` & `application.py`** — restore the L8 `capital_manager`/
   `position_sizer` registration and the `capital_orchestrator` lookup block. This
   restores the pre-change DI behavior exactly (first-registration-wins → L8).
2. **Restore deprecated files** from VCS (they remain present, just deprecated) —
   no code loss.
3. **Governance registry** — revert `state_ownership_matrix.json`/`canonical_data_dictionary.json`
   owners to prior values.
4. **No data migration** required — capital state was inert; no persisted state changes.
5. Re-run the §15 verification gate to confirm green after rollback.

---

## 17. REMAINING EVIDENCE GAPS

- **`canonical_data_dictionary.json` / `state_ownership_matrix.json` exact current
  owner strings** were not read in full (only identified as misattributed). The exact
  BEFORE value for each field must be captured at implementation time before editing.
- **`validation_models.py`** references `capital_orchestrator` as a service key
  (line 185) and lists `CAPITAL_ALLOCATED_EVENT` as expected eventbus output
  (lines 250/341/406/487). These configuration entries must be reconciled to C2
  (mark orphaned/removed) — exact handling deferred to implementation.
- **`current_decision_service` `optional_events`** capital sub-handlers are dead;
  whether to remove them is a minor display-scope decision, deferred.

None of these gaps **block** the C2 disposition — they are implementation-time
bookkeeping. The decision is evidence-backed and final.

---

## 18. FINAL SUCCESS CONDITION

The repository now has a **single, evidence-backed CAP-003 disposition**:
**OPTION C2** — Layer 19 is the sole capital authority (pure
`CapitalAllocationResult`), Layer 8 keeps risk authority only, and the dead/broken/
orphaned Layer 8 capital infrastructure (`CapitalManager` stateful, `PositionSizer`
stub, `risk_runtime`, `capital_orchestrator`) is deprecated/removed. The
implementation spec, governance reconciliation, test plan, verification gate, and
rollback strategy are all defined and ready. **No production code was written.**
**Phase 2B implementation is not started. DecisionTrace is not expanded.**
