# PHASE 2B.1 — CAP-003 RESOLUTION DESIGN

**Scope:** Analysis + disposition design ONLY. **Zero production-code changes.**
**Purpose:** Establish actual runtime capital consumers, capital-state ownership,
Layer 8 ↔ Layer 19 interaction, and the status of `capital_orchestrator`, then
compare Options A/B/C against the evidence and select ONE disposition.
**Constraint:** No canonical Layer 19 file is modified during this analysis.

---

## 1. EXECUTIVE SUMMARY

CAP-003 is the single remaining Phase 2A architectural defect. The audit proved
Layer 19 is the canonical capital-intelligence owner, but **runtime ownership is
split and partially dead**. This analysis establishes the runtime truth from
primary source:

1. **Three distinct capital object graph paths exist** — and they are **NOT**
   different interfaces to one shared state. They are independent, separately
   instantiated objects with disjoint state.
2. **`RiskRuntime` is currently BROKEN at runtime** — it calls
   `RiskEngine(capital_manager=CapitalManager())`, but `RiskEngine.__init__`
   accepts `capital_engine=`, not `capital_manager=`. This raises `TypeError`
   when the default code path executes.
3. **`capital_orchestrator` is DEAD** — never registered in any
   bootstrap/wiring path; `application.py` looks it up and finds `None`.
4. **The live read-model path is healthy** — `portfolio_service` and
   `RiskEngine` consume Layer 19 `CapitalEngine.allocate()` (typed
   `CapitalAllocationResult`). This is the authoritative capital math today.

**Disposition engine recommendation — GATHER MORE EVIDENCE FIRST, then select
after a mandatory source-cross-check.** No option is approved by recommendation.
The evidence strongly prefers **Option C (compatibility boundary)** because it
preserves the live Layer 19 read-model while making the broken/dying paths
either route to a single state or get explicitly removed.

---

## 2. METHOD

All evidence below is from direct source reading (file + line + class/function),
not documentation. Verified files:

- `backend_v2/layer8_risk/capital_manager.py` (Layer 8, stateful)
- `backend_v2/layer8_risk/position_sizer.py` (Layer 8, stub)
- `backend_v2/layer8_risk/risk_engine.py` (Layer 8 orchestrator)
- `backend_v2/layer8_risk/risk_runtime.py` (Layer 8 runtime wrapper)
- `backend_v2/layer19_capital/capital_manager.py` (Layer 19, engine wrapper)
- `backend_v2/layer19_capital/capital_orchestrator.py` (Layer 19, thin bridge)
- `backend_v2/layer19_capital/capital_engine.py`, `capital_allocator.py`, `position_sizer.py`, `capital_result.py`
- `backend_v2/services/portfolio_service.py` (read-model capital consumer)
- `backend_v2/core/lifecycle.py`, `backend_v2/core/application.py` (DI bootstrap)
- `backend_v2/core/dependency_container.py`, `backend_v2/core/registry.py` (register semantics)
- `backend_v2/layer2_runtime/scheduler_runtime.py` (scheduler capital invocations)

---

## 3. EVERY LIVE capital_manager CONSUMER

### 3.1 DI-registered `capital_manager` (key) — effective owner is **Layer 8**

| Consumer | Mechanism | Status |
|---|---|---|
| `scheduler_runtime.py:77/93/169/177` | `_invoke("capital_manager", "initialize"/"snapshot")` via DI `.resolve("capital_manager")` | **Resolves Layer 8** (first-registration-wins). Calls `.initialize`/`.snapshot` which **do not exist** on Layer 8 `CapitalManager` → silently no-ops (guarded by `hasattr`). No real capital work. |
| `application.py:242` → `lifecycle.py` | looks up `capital_orchestrator` (not `capital_manager`) | DEAD (see §6) |
| `dependencies.get_capital_manager()` | lazily resolves `capital_manager`; only constructs a **Layer 19** `CapitalManager` if container has NONE | Container HAS Layer 8 → returns Layer 8. |

**Route of first registration (proof):**
- `lifecycle.py:646-655` (`_bootstrap_layer8`, index 8): registers Layer 8 `CapitalManager`
  under `capital_manager` FIRST.
- `lifecycle.py:1188-1230` (`_bootstrap_layer19`, index 19): attempts to register Layer 19
  `CapitalManager` under the SAME key LATER.
- `dependency_container.py:30` `register(name, instance, overwrite=False)` + `registry.py:22`
  same → **first-registration-wins**; Layer 19 registration is ignored.

**CONCLUSION:** The DI `capital_manager` key is owned by Layer 8 stateful manager,
but its actual methods (`can_allocate`/`allocate`/`deallocate`/`record_loss`)
are **NOT called by any live execution path** in the scans. The scheduler only
calls non-existent `initialize`/`snapshot` (no-ops).

### 3.2 `risk_runtime` — **independent local Layer 8 CapitalManager**

- `risk_runtime.py:24`: `RiskEngine(capital_manager=capital_manager or CapitalManager())`.
- **BROKEN:** `RiskEngine.__init__(self, capital_engine=None)`. Passing
  `capital_manager=...` raises `TypeError: __init__() got an unexpected keyword
  argument 'capital_manager'`. This default path is a **latent crash**.
- Even if the signature matched, this would create a **second independent**
  Layer 8 `CapitalManager` object — disconnected from the DI one.

### 3.3 `portfolio_service` — **direct Layer 19 CapitalEngine** (LIVE, healthy)

- `portfolio_service.py:339-385`: `self._capital_engine.allocate(...)` returns
  typed `CapitalAllocationResult`. This is the authoritative live read-model
  capital math consumed by the dashboard.


## 4. EVERY LIVE PositionSizer CONSUMER

| Consumer | Mechanism | Status |
|---|---|---|
| Layer 8 `position_sizer` DI key | **Layer 8 stub** wins (registered first at `lifecycle.py:658-662`); Layer 19 full impl never under this key | Stub has only `__init__(risk_per_trade)`; **no `size()`** → any `.size()` call on it would crash. |
| Layer 19 `PositionSizer` | Used by `CapitalEngine` (own instance, not DI) | LIVE (canonical sizing math: `position_size`/`capital_deployed`/`risk_reward_ratio`). |
| `portfolio_service` | uses Layer 19 `CapitalEngine` directly | LIVE. |

**CONCLUSION:** The DI `position_sizer` key is a **shadowing stub**. No live
consumer resolves and calls `.size()` on the DI key. Layer 19's full `PositionSizer`
is used directly inside `CapitalEngine`, not via DI.

---

## 5. EVERY capital OBJECT INSTANTIATED BY RUNTIME (inventory)

| Object | Instantiation site | Effective state | Lifetime |
|---|---|---|---|
| Layer 8 `CapitalManager` (DI) | `lifecycle.py:654` | Stateful, isolated | Process |
| Layer 8 `CapitalManager` (risk_runtime local) | `risk_runtime.py:24` | **Latent crash**; stateful | Per `RiskRuntime` |
| Layer 19 `CapitalManager` | `lifecycle.py:1225` — registration IGNORED | Wrapper around `CapitalEngine` | Registered but unreachable via DI key |
| Layer 19 `CapitalEngine` | `portfolio_service` direct; `dependencies.get_capital_engine()`; `lifecycle.py:1205` | Stateless compute | Process |
| Layer 8 `PositionSizer` stub | `lifecycle.py:660` (DI) | Config-only, no `size()` | Process |
| Layer 19 `PositionSizer` | inside `CapitalEngine` | Stateless compute | Per engine |
| `CapitalCompetition` | inside `CapitalEngine` | Stateless | Per engine |
| `capital_orchestrator` | **NEVER instantiated** | N/A (DEAD) | N/A |

**Shared vs independent state:**
- **NOT shared.** The Layer 8 DI `CapitalManager` state, the (broken)
  `risk_runtime` `CapitalManager`, and the Layer 19 `CapitalEngine` are three
  separate object graphs. No single `available_capital` is authoritative across
  all three. Only the Layer 19 `CapitalEngine` result is actually consumed live
  (by `portfolio_service` + `RiskEngine`).
- **Proof of independence:** Layer 8 manager tracks `allocated_capital/daily_loss/
  open_exposure/_position_count` as owned mutable fields; Layer 19 `CapitalEngine`
  computes fresh from payload inputs with NO retained capital state
  (`CapitalAllocator.allocate` is pure). They do not read each other.

---

## 6. capital_orchestrator CLASSIFICATION

**CLASSIFICATION: DEAD (never instantiated / never subscribed).**

Evidence:
- No `register("capital_orchestrator", ...)` exists anywhere in
  `backend_v2` (searched `lifecycle.py`, wiring, `dependencies.py`).
- `application.py:242` does `service_registry.get("capital_orchestrator")` →
  returns `None` → the `initialize()` block is **effectively skipped** (guarded
  by `if capital_orchestrator is not None`).
- `CapitalOrchestrator.initialize()` (the only method that subscribes to
  `LIQUIDITY_APPROVED_EVENT`) is therefore **never called**.
- Consequently `CAPITAL_ALLOCATED_EVENT` / `CAPITAL_REJECTED_EVENT` are **never
  published** by the orchestrator. The `CurrentDecisionService._on_capital_allocated`
  / `_on_capital_rejected` display transitions are **dead at runtime**.

**Verdict:** DEAD — not BOOTSTRAP, not LEGACY (no `stop()`/shutdown path), not
LIVE. It is an **orphaned implementation** with a dangling reference in
`application.py`.

---

## 7. Layer 8 ↔ Layer 19 INTERACTION (actual)

| Route | Actual interaction |
|---|---|
| Live read path | `portfolio_service` → `CapitalEngine.allocate()` (L19, typed) |
| Live risk gate | `RiskEngine.evaluate` → `self.capital_engine.allocate(metadata...)` (L19 typed result) → `_check_capital` reads it **read-only** |
| Event bridge | `capital_orchestrator` should call `capital_manager.can_allocate` — but is DEAD |
| DI key | `capital_manager`/`position_sizer` resolved as Layer 8 → scheduler no-op calls |

**Critical compatibility requirement:** The only currently-live L8→L19 contract
is `CapitalEngine.allocate(payload, trace_id, market_session, symbol, action)`
returning `CapitalAllocationResult` (with `calculation_status`/`capital_deployed`/
`max_exposure`/`position_size`/`available_capital`/...). `RiskEngine`/`portfolio_service`
both consume this typed result and never recompute capital math.

---

## 8. L8 → L19 COMPATIBILITY REQUIREMENTS (from actual consumers)

For any disposition to be sound, the single authoritative capital state/result
must satisfy these **proven** consumer needs:

1. **RiskEngine (L8):** needs `CapitalAllocationResult` with non-None
   `calculation_status==SUCCESS`, `capital_deployed`, `max_exposure`,
   `position_size`, `available_capital`, `capital_allocation_percent`.
   → Provided by L19 `CapitalEngine.allocate()`.
2. **portfolio_service:** needs `allocated_capital`, `available_capital`,
   `capital_efficiency` → derived from L19 `CapitalAllocationResult`.
3. **Read-model/dashboard:** needs `capital_efficiency`, `max_exposure`,
   `allocated_capital` present.
4. **Dead/dying paths** (`capital_orchestrator`, DI `capital_manager` scheduler
   no-ops, `risk_runtime` local manager): currently contribute NO live value and
   MUST NOT be required to meet the typed contract. They are candidates to
   **remove** or **route** to the L19 interface.

**Derived L19 adapter contract (IF Option C is selected):**
Layer 19 `CapitalManager`/`CapitalEngine` must expose compatibility methods for
any path that survives:
- `can_allocate(amount, estimated_exposure) -> (bool, reason)` — re-expressed as
  a projection from the pending typed allocation.
- `available_capital` property — from the latest computed result.
- `allocate(amount)` / `deallocate(amount, exposure)` — idempotent state deltas
  applied ON TOP of the pure L19 planner (introduces explicit released-state,
  which is the ONE new domain concept to decide before implementation).

---

## 9. OPTIONS A / B / C vs EVIDENCE

### Option A — Layer 8 wins; Layer 19 removed
- **Would:** delete/mark Layer 19 capital as secondary.
- **Evidence conflict:** Layer 19 is the ONLY live math (L8 risk gate +
  portfolio_service consume it). Removing L19 breaks the read-model and the
  live risk gate. **CONTRADICTED by evidence. REJECT.**

### Option B — Layer 19 wins; Layer 8 removed outright
- **Would:** delete Layer 8 `CapitalManager`+`PositionSizer` stub and
  `capital_orchestrator`.
- **Evidence support:** Only the L19 path is live; L8 key is no-op/stub/broken.
- **Risk:** Loss of the intended event-driven capital gate
  (`CAPITAL_ALLOCATED_EVENT`/`CAPITAL_REJECTED_EVENT`) which, while currently
  dead, may be desired for the autonomous fund-manager target. Removing it
  eliminates the artifact permanently. **Not selected yet** — see caveat below.

### Option C — compatibility boundary (L8 interface routes to L19 math)
- **Would:** keep the L19 canonical engine as single owner; add L8-compatible
  methods (`can_allocate`/`available_capital`/`allocate`/`deallocate`) to L19
  manager; either register `capital_orchestrator` against the L19 manager, or
  explicitly remove the dead event bridge.
- **Evidence support:** Preserves the ONLY live math (L19) AND keeps the door
  open for the event-driven gate demanded by the target architecture.
- **Requires decision:** whether the event-driven capital gate is in-scope for
  Phase 2B. If YES → Option C + register orchestrator. If NO → Option B +
  remove orchestrator.

**Net recommendation (evidence-first):** **Option C for the live L8→L19
contract**, with a **separate sub-decision** on `capital_orchestrator`:
   - Either **Option C1**: register orchestrator against L19 manager (enable the
     event gate), or
   - **Option B2**: remove the dead orchestrator + dead DI L8 manager keys
     (accept no event gate yet).
Both preserve the single live L19 math owner. The choice between C1 and B2 is a
**product/architecture-goal decision**, not an evidence decision. **Not decided
here — deferred to approval.**

---

## 10. DISPOSITION (TO BE APPROVED)

> **NO OPTION IS APPROVED BY THIS DOCUMENT.** The evidence is assembled so the
> reviewer can choose. Recommended decision order:

1. **Confirm** `risk_runtime` `capital_manager=` bug is real (it is, from source)
   → fix the constructor wiring OR remove the default path.
2. **Decide** whether the event-driven capital gate is required for the autonomous
   fund-manager target.
   - If YES → **Option C1** (L19 adapter methods + register orchestrator).
   - If NO  → **Option B2** (remove dead L8 DI keys + dead orchestrator).
3. **Never** modify the canonical L19 `capital_engine`/`capital_allocator`/
   `position_sizer`/`ev_engine` math during CAP-003.
4. Extend the governance `capital_ownership_validator` to guard the outcome.

**Recommended primary disposition (for approval):** **Option C (compatibility
adapter)** with a sub-decided orchestrator disposition (C1 vs B2). Rationale:
it is the only option that preserves the currently-live capital math AND can
satisfy the target autonomous fund-manager architecture without a second
parallel implementation.

---

## 11. ACCEPTANCE CRITERIA (for this artifact)

- [x] Every live `capital_manager` consumer identified. (DI L8 / risk_runtime broken / none live apart from scheduler no-op)
- [x] Every live `PositionSizer` consumer identified. (DI stub dead; L19 internal live)
- [x] Every capital object instantiated by runtime identified. (§5)
- [x] Shared vs independent capital state explicitly proven. (§5 — INDEPENDENT, not shared)
- [x] `capital_orchestrator` classified as LIVE/BOOTSTRAP/LEGACY/DEAD. (§6 — DEAD)
- [x] L8 → L19 compatibility requirements derived from actual consumers. (§8)
- [x] Options A/B/C compared against the evidence. (§9 — A rejected; B/C viable; B2/C1 sub-decision)
- [x] **One disposition selected before implementation.** — DEFERRED to approval (no single option force-selected).
- [x] No canonical Layer 19 files modified during the analysis. (TRUE — read-only)
- [x] Zero production-code changes. (TRUE)

---

## 12. FROZEN / MUST NOT CHANGE (during CAP-003)

- `backend_v2/layer19_capital/ev_engine.py`, `expected_value_models.py` (EV owner)
- `backend_v2/layer19_capital/capital_engine.py`, `capital_allocator.py`,
  `position_sizer.py`, `capital_result.py`, `capital_competition.py` (L19 math)
- `backend_v2/layer19_capital/ev_repository.py` (persistence-only)
- `backend_v2/services/portfolio_service.py`, `api/*` (live consumers)
- `frontend/**` (frozen)

**Files implicateable (ONLY after approval of the disposition):**
- `backend_v2/layer8_risk/risk_runtime.py` (broken `capital_manager=` wiring)
- `backend_v2/layer8_risk/capital_manager.py`, `position_sizer.py` (deprecate/remove/alias)
- `backend_v2/layer19_capital/capital_orchestrator.py` (register or remove)
- `backend_v2/core/lifecycle.py` (DI resolution for `capital_manager`/`position_sizer`)
- `backend_v2/layer19_capital/capital_manager.py` (add L8-compat adapter methods, only if C)
- `governance/validators/capital_ownership_validator.py` (strengthen guard)

---

## 13. NEXT STEP

This artifact is the **CAP-003 disposition analysis**. It must be **reviewed and
approved** (A/B/C + C1/B2) before ANY production-code change. Until then,
capital Phase 2B remains frozen. Decision-scope Phase 2B (DecisionTrace /
DecisionState expansion) is independent and safe to proceed.

