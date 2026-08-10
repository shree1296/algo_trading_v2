# RUNTIME OWNERSHIP AUDIT — Phase 2A

**Purpose:** Prove, from the actual start-up wiring, which implementation wins at
runtime for the `capital_manager` / `position_sizer` / `risk_engine` keys. This
answers the "do not assume ownership — prove it" requirement for capital.
**Method:** Trace `core/lifecycle.py` bootstrap order + `core/dependencies.py` DI.
**Status:** The Layer 8 `CapitalManager` is **instantiated but runtime-orphaned** —
it is overwritten by Layer 19 under the same container key.

---

## 1. CONTAINER KEY `capital_manager` — TWO REGISTRATIONS

### Registration A — Layer 8 (runs first)

| | |
|---|---|
| File | `backend_v2/core/lifecycle.py` `_bootstrap_layer8` (line ~646) |
| Import | `from backend_v2.layer8_risk.capital_manager import CapitalManager` (line 647) |
| Instantiate | `capital_manager = CapitalManager()` (line 654) |
| Register | `self.dependency_container.register("capital_manager", capital_manager)` (line 656) |
| Also registered | `self.service_registry.register("capital_manager", capital_manager)` (line 657) |

### Registration B — Layer 19 (runs later → OVERWRITES)

| | |
|---|---|
| File | `backend_v2/core/lifecycle.py` `_bootstrap_layer19` (line ~1187) |
| Import | `from backend_v2.layer19_capital.capital_manager import CapitalManager` (line 1190) |
| Instantiate | `manager = CapitalManager(repository=repository, engine=engine)` (line 1213) |
| Register | `self.dependency_container.register("capital_manager", manager)` (line 1219) |
| Deferred runtime | `self._deferred_runtimes.append(manager)` (line 1221) |

Because `_bootstrap_layer8` runs before `_bootstrap_layer19` in the `layer_order`
list (lifecycle.py lines 96-118), and `dependency_container.register` replaces the
existing key, **the Layer 19 `CapitalManager` is what any post-bootstrap
`resolve("capital_manager")` returns.**

---

## 2. OTHER DI PATHS

### `core/dependencies.py:1279` (Layer 19 path)

| | |
|---|---|
| Evidence | `backend_v2/core/dependencies.py` line ~1279 instantiates
`layer19_capital.capital_manager.CapitalManager` directly and registers it |
| Consequence | Any code importing singletons from `core.dependencies` (e.g.
`get_capital_manager()`) gets the **Layer 19** manager |

### `risk_engine.py` (Layer 8)

| | |
|---|---|
| Evidence | `backend_v2/layer8_risk/risk_engine.py` references `self.capital_engine` |
| Meaning | The activated Layer 8 `RiskEngine` consumes **Layer 19's `CapitalEngine`**
result — it does NOT call the Layer 8 `CapitalManager` (`can_allocate`, `allocate`,
`record_loss`). Grep for those calls in `risk_engine.py` / `layer9_execution`
returned **no matches**. |

---

## 3. RUNTIME-CONSUMED CALLERS OF LAYER 8 CAPITAL METHODS

| Method | Called from risk_engine / execution? |
|---|---|
| `can_allocate()` | ❌ no match |
| `allocate()` | ❌ no match |
| `deallocate()` | ❌ no match |
| `record_loss()` | ❌ no match |
| `reset_daily()` | ❌ no match |

**Conclusion:** The Layer 8 `CapitalManager` stateful methods are not invoked from
the active risk/execution path. It is instantiated/registered but **orphaned at
runtime** (overwritten by Layer 19). Therefore it is `LEGACY_INSTANTIATED`, not an
active duplicate capital engine.

---

## 4. CONTAINER KEY `position_sizer` — TWO REGISTRATIONS

| Layer | File | Class | Has `size()`? |
|---|---|---|---|
| Layer 8 | `backend_v2/core/lifecycle.py` `_bootstrap_layer8` (line ~652) | `layer8_risk.position_sizer.PositionSizer` (stub) | **NO** — only `__init__` |
| Layer 19 | `backend_v2/layer19_capital/position_sizer.py` | `PositionSizer` | **YES** — `size()` |

At runtime, `resolve("position_sizer")` after Layer 19 bootstrap returns the Layer 19
`PositionSizer` (which has `size()`). The Layer 8 `PositionSizer` is a stub with no
method — if any code resolves it before Layer 19's overwrite, it would get a
can-do-nothing object. This is a landmine: the Layer 8 stub silently overrides
meaningful sizing between layer8 and layer19 bootstrap windows.

---

## 5. RUNTIME OWNERSHIP SUMMARY (code-backed)

| Key | Layer 8 registration | Layer 19 registration | Runtime winner |
|---|---|---|---|
| `capital_manager` | yes (orphaned) | yes | **Layer 19** |
| `position_sizer` | yes (stub) | yes | **Layer 19** (after overwrite) |
| `risk_engine` | yes (Layer 8) | n/a | Layer 8 (unique) |
| `capital_engine` | n/a | yes | Layer 19 (unique) |

---

## 6. VIOLATIONS / RISKS

| # | Severity | Finding |
|---|---|---|
| R1 | P1 | Two `CapitalManager` classes under the same DI key; Layer 19 wins only *because* bootstrap order happens to put layer19 last. Fragile: any reorder silently changes ownership |
| R2 | P1 | Layer 8 `PositionSizer` stub is registered under `position_sizer` and would be returned by any `resolve("position_sizer")` issued *before* layer19 bootstrap — a silently-no-op sizing path |
| R3 | P1 | Layer 8 `CapitalManager` is dead-ish code that still carries stateful risk-accounting logic; it is a maintenance and audit hazard even if not runtime-active |
| R4 | P2 | No test asserts "only one `capital_manager`/`position_sizer` is registered and it is Layer 19" |

---

## 7. RECOMMENDED REMEDIATION (audit-only; needs a decision)

The correct remediation depends on a **domain decision**: Is Layer 8 `CapitalManager`
a deprecated concept (→ remove from `_bootstrap_layer8`) or the intended live
position-accounting owner (→ promotes it and de-duplicates Layer 19)? This audit
only proves the current runtime state; it does not decide the target.

**Recommended sequencing (Phase 2A.2):**
1. Decide Layer 8 `CapitalManager` fate (deprecate vs keep).
2. If deprecate: remove `capital_manager`/`position_sizer` from `_bootstrap_layer8`
   and stop registering the stub under `position_sizer`.
3. Always: add a validator asserting a single `capital_manager`/`position_sizer`
   registration owned by Layer 19.

---

## DO NOT MODIFY YET

| File | Reason | Dependency / Preceding Decision |
|---|---|---|
| `backend_v2/core/lifecycle.py` (lines 646-660, 1187-1221) | Active wiring; changing it alters DI | Requires Phase 2A.2 decision |
| `backend_v2/core/dependencies.py:1279` | Active DI path | Requires Phase 2A.2 decision |
| `backend_v2/layer8_risk/capital_manager.py` | Runtime-orphaned but not conclusively delete-safe | Requires full call-chain trace + decision |
| `backend_v2/layer8_risk/position_sizer.py` | Stub; removal changes Layer 8 imports | Requires Layer 8 wiring audit + decision |
