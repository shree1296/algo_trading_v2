# PHASE 2A.3 — FINAL GOVERNANCE RECONCILIATION & PHASE 2B ENTRY-GATE AUDIT

**Date:** Phase 2A.3 audit
**Scope:** Evidence-backed final Phase 2A disposition + Phase 2B entry gate.
**Operating rule:** Actual current source code is the primary evidence. Where
evidence is insufficient → **NOT PROVEN**. No implementation performed.

---

## 1. Executive Verdict

Phase 2A.1 and 2A.2 validators are **registered and green**; the governance
runner exits 0 and all 34 governance tests pass. Decision ownership (RAW_SIGNAL
vs FINAL_DECISION) and DecisionTrace immutability are **PROVEN** from source.

However, the **capital runtime ownership is NOT reconciled**. The CAP-003
hazard is real and confirmed: **`capital_manager` effective DI owner = Layer 8**,
**`position_sizer` effective DI owner = Layer 8 stub**, and the Layer 19
duplicate registrations are silently ignored (first-registration-wins). Critically,
the `capital_orchestrator` (the intended Layer 19 capital-decision bridge) is
**NOT registered in DI at all** → its `initialize()` is never reached; the
`LIQUIDITY_APPROVED_EVENT` is instead handled by `CurrentDecisionService`.

**Verdict: Phase 2B is CONDITIONALLY READY — NOT fully ready.** Decision scope is
reconciled; capital scope has a documented, unresolved dual-runtime hazard that
must be dispositioned (a P1 blocker for capital ownership) before capital
intelligence can be said to have ONE owner at runtime.

---

## 2. Phase 2A.1 Verification

| Check | Result |
|---|---|
| `python -m governance.validators.governance_runner` | exit code **0** |
| `ev_ownership_validator` registered | YES (`governance_runner.py`) |
| `capital_ownership_validator` registered | YES |
| EV ownership single-owner (ENG.CAPITAL) | PASS (registry + source) |
| Capital field ownership (ENG.CAPITAL) | PASS (per registry) |
| CAP-003 hazard noted (INFO) | YES (non-blocking) |

**CAP-002 INFO finding:** governance declares `capitalRequired` but no Layer 19
file uses that exact token (`capital`/`capital_percent`/`capital_deployed`
used instead). Non-blocking field-naming inconsistency.

---

## 3. Phase 2A.2 Verification

| Check | Result |
|---|---|
| `decision_ownership_validator` registered | YES |
| `decision_trace_validator` registered | YES |
| Phase-0 self-check covers all 4 validators | YES |
| No runtime imports in validators | YES (stdlib-only; confirmed in all 4) |
| Governance runner exit code 0 | YES |
| `python -m pytest governance/tests -q` | **34 passed** |

**DEC-001** canonical final-decision producer intact:
`backend_v2/layer19_capital/ev_engine.py::EVEngine._decide` writes
`decision_state` (PROVEN).
**DEC-002** SignalEngine RAW_SIGNAL-only; does not write `decision_state`
(PROVEN via `signal_engine.py` + `core/contracts/signal.py`).
**DEC-003** no duplicate `decision_state` producer outside canonical path
(PROVEN — clean).
**DEC-004** decision_registry does NOT declare FINAL_DECISION owner
→ **DECISION GOVERNANCE GAP** (WARNING / non-blocking).

---

## 4. CAP-003 Corrected Runtime Truth

### 4.1 `DependencyContainer.register()` semantics
- `register(name, instance, overwrite=False)` — **overwrite default = False**.
- Duplicate registration of an existing key → **logged warning, registration
  IGNORED** (first registration wins).
- Singleton container; `_instances` shared across instances.

### 4.2 Bootstrap order (from `lifecycle.py`)
- Layer 8 (`_bootstrap_layer8`, idx 8) registers `capital_manager` (Layer 8
  `CapitalManager`) and `position_sizer` (Layer 8 `PositionSizer`) **first**.
- Layer 19 (`_bootstrap_layer19`, idx 19) later registers `capital_manager`
  (Layer 19 `CapitalManager`) and `position_sizer` support — **IGNORED** because
  the keys already exist.

### 4.3 Effective runtime owner

| Component | Registered at runtime | Effective DI owner | 
|---|---|---|
| `capital_manager` | Layer 8 (idx 8) wins | **Layer 8 `CapitalManager`** |
| `position_sizer` | Layer 8 (idx 8) wins | **Layer 8 `PositionSizer` STUB** |
| `capital_engine` | Layer 19 | **Layer 19 `CapitalEngine`** |
| `opportunity_allocator` | Layer 19 | **Layer 19** |
| `capital_orchestrator` | **NOT REGISTERED** | **None (dead reference)** |

- Layer 19 `PositionSizer.size()` is the full implementation but is **never
  DI-registered under the `position_sizer` key** — the effective `position_sizer`
  is Layer 8's stub (no `size()` method).

### 4.4 Consumers / call-chain evidence
- **`capital_orchestrator.py` (Layer 19 file)** lazily resolves DI
  `capital_manager` → resolves to **Layer 8** impl; calls
  `capital_manager.can_allocate(...)` and reads `.available_capital`
  (Layer 8-only methods). Fallback imports `layer8_risk.capital_manager.CapitalManager`.
  **BUT it is never registered/initialized** — `application.py:242` does
  `service_registry.get("capital_orchestrator")` which returns `None`.
- **`RiskEngine` (Layer 8)** imports **Layer 19 `CapitalEngine`** and consumes
  the typed `CapitalAllocationResult` via `capital_engine.allocate(...)`. Pure
  consumption; no capital math.
- **`CurrentDecisionService`** handles `LIQUIDITY_APPROVED_EVENT` (the event the
  dead orchestrator was meant to consume) via `_on_liquidity_approved`.
- **`liquidity_filter.py` (Layer 8)** publishes `LIQUIDITY_APPROVED_EVENT` →
  consumed by `CurrentDecisionService`, NOT by the orphaned orchestrator.

### 4.5 CAP-003 Matrix

| Component | Registered | Effective DI owner | Consumers | Runtime active | Intended owner | Status |
|---|---|---|---|---|---|---|
| `capital_manager` | L8 then L19(lost) | **Layer 8** | orchestrator(lazy), CurrentDecisionService | ACTIVE (L8) | Layer 19 | **CONTRADICTION** |
| `position_sizer` | Layer 8 (stub) | **Layer 8 STUB** | (none direct) | ACTIVE (stub) | Layer 19 | **CONTRADICTION** |
| `capital_engine` | Layer 19 | Layer 19 | RiskEngine, CapitalOrchestrator(dead) | ACTIVE | Layer 19 | MATCH |
| `opportunity_allocator` | Layer 19 | Layer 19 | CapitalEngine | ACTIVE | Layer 19 | MATCH |
| `capital_orchestrator` | **NOT registered** | None | application.get→None | **INACTIVE (orphan)** | Layer 19 | **BROKEN/ORPHANED** |

### 4.6 Layer 8 classification
Layer 8 is **a DUPLICATE runtime path (D)** for `capital_manager`/`position_sizer`
in the DI sense, but it is **also actively consumed** via the orchestrator's lazy
resolution — so it is **NOT fully orphaned**. The most accurate classification is
**DUPLICATE runtime path (D) with active consumption** (a confirmed dual-owner
hazard). The `capital_orchestrator` itself is **ORPHANED** (code truth exists,
runtime never instantiates it).

---

## 5. CAP-003 Disposition — DECISION ONLY (no implementation)

| Option | Current consumers affected | Interface compatibility | Migration risk | Bootstrap implication | Validator implication | Test implication | Preserves behavior? | Aligns with Layer 19 intent? |
|---|---|---|---|---|---|---|---|---|
| **A. Keep Layer 8 as runtime capital owner** | orchestrator(lazy), CDS | Layer 8-only methods (`can_allocate`, `available_capital`) | LOW (no change) | none | none | none | YES | NO (contradicts Layer 19 ownership) |
| **B. Migrate runtime ownership to Layer 19** | orchestrator, RiskEngine, CDS | Layer 19 must expose Layer 8-compatible methods (`can_allocate`, `available_capital`, `deallocate`) | **HIGH** (interface change) | DI overwrite or new key | CAP-003 must be downgraded/updated | broad | **NO** (behavior change) | **YES** |
| **C. Explicit compatibility adapter/interface boundary** | all | adapter implements Layer 8 interface, delegates to Layer 19 | MEDIUM | register adapter under `capital_manager` | CAP-003→INFO(PASS) | add adapter tests | PARTIAL | **YES** (cleanest) |
| **D. Other** | — | — | — | — | — | — | — | — |

**RECOMMENDED DISPOSITION: Option C (explicit compatibility adapter/interface
boundary).** It preserves a stable Layer 8 interface contract for the active
consumers (orchestrator / CurrentDecisionService) while routing the underlying
capital math to the canonical Layer 19 owner. This is the only option that
reconciles CODE truth (Layer 19 owns math) with RUNTIME truth (Layer 8 interface
is consumed) without a risky behavior change.

**CONFIDENCE: MEDIUM.** The recommendation is sound on architecture grounds, but
the exact consumer set is partially inferred (the orchestrator itself is dead at
runtime, so the "live" Layer 8-interface consumer is primarily
`CurrentDecisionService`). Confidence is MEDIUM, not HIGH, because the live
runtime path for `capital_manager.can_allocate()` requires deeper runtime
verification before committing to the adapter boundary.

> **FUTURE IMPLEMENTATION REQUIREMENT (Phase 2B or later):** If Option B/C is
> chosen, Layer 19 must expose Layer 8-compatible methods `can_allocate()`,
> `available_capital`, and `deallocate()`. **NOT implemented now.**

---

## 6. Governance / Code / Runtime Ownership Matrix

| Field | Governance Owner | Code Owner | Runtime Owner | Validator Status |
|---|---|---|---|---|
| `expectedValue` | ENG.CAPITAL (registry) | Layer 19 `ev_engine` | Layer 19 | PASS (EV-001) |
| `capitalRequired` | ENG.CAPITAL (registry) | Layer 19 (token gap) | Layer 19 | PASS w/ naming gap (CAP-002 INFO) |
| `qty` | ENG.CAPITAL (registry) | Layer 19 `position_sizer` | **Layer 8 stub** | **CONTRADICTION** (CAP-003) |
| `positionSize` | ENG.CAPITAL (registry) | Layer 19 `position_sizer` | **Layer 8 stub** | **CONTRADICTION** (CAP-003) |
| `decision_state` | **MISSING** (registry) | Layer 19 `EVEngine._decide` | Layer 19 | PASS source / GAP registry (DEC-004) |
| final decision owner | **MISSING** (registry) | Layer 19 `EVEngine._decide` | Layer 19 | PASS source / GAP registry (DEC-004) |

**Remaining reconciliation items (NOT authorized to change):**
- decision_registry lacks FINAL_DECISION owner (DEC-004).
- capitalRequired field-name token mismatch (CAP-002 INFO).
- CAP-003 runtime ownership conflict (qty/positionSize resolve to Layer 8 stub).

---

## 7. Decision Authority Proof

| Claim | Classification | Evidence |
|---|---|---|
| SignalEngine = RAW_SIGNAL producer | **PROVEN** | `signal_engine.py` produces `signal.action` (BUY/SELL/NEUTRAL); `confirmed` observability flag; does NOT write `decision_state`, does NOT compute EV |
| EVEngine._decide = FINAL_DECISION producer | **PROVEN** | `ev_engine.py::_decide` → `DecisionState.from_legacy` → `decision_state` |
| CurrentDecisionService = persistence/display/state-machine consumer, NOT decision-intelligence owner | **PROVEN** | subscribes to events; never computes EV/decision; drives display state machine |
| CapitalCompetition = allocation/filtering, NOT final decision authority | **PROVEN** | `capital_competition.compete()` filters by EV & allocates capital; reads `expected_value`/`decision` but does not produce the final decision |
| `signal.confirmed=True` treated as final authority by any consumer | **NOT PROVEN** | `signal.py` documents it as pure observability; `production_pipeline_validator.py:731` checks `signal.confirmed is True` as a pipeline gate (health check), but no evidence it overrides `decision_state`. Marked NOT PROVEN — needs explicit confirmation it is not treated as final decision authority in the execution path. |

**Note (SignalEngine `decision_trace` metadata):** `signal_engine.py` embeds a
`decision_trace` dict in signal metadata purely as a serialization/observability
label. It is **NOT** the canonical `DecisionTrace` artifact (see §8).

---

## 8. Decision Registry Gap

- decision_registry declares per-stage decision owners (SCANNER/PROBABILITY/
  BRAIN/RISK/CAPITAL/EXECUTION) but **none is the FINAL_DECISION owner**.
- It does not explicitly identify RAW_SIGNAL owner, FINAL_DECISION owner, or
  DecisionTrace owner.
- **DECISION GOVERNANCE GAP** recorded.
- Per Phase 2A policy and the existing validator framework, this remains a
  **WARNING / non-blocking** finding (source evidence proves ownership; the
  registry is stale). No actual ownership violation exists in code, so it must
  NOT be escalated to ERROR.

---

## 9. Decision Trace Audit

### DECISION TRACE STATUS
| Aspect | Status |
|---|---|
| EXISTS | YES — `backend_v2/layer19_capital/decision_trace.py` |
| PRODUCER | EVEngine (documented; produced once per evaluated opportunity) |
| IMMUTABILITY | **PROVEN** — `@dataclass(frozen=True)` |
| COMPUTATION | **NONE** — pure observation record (TRACE-001 clean) |
| MUTATION | **NONE** — does not write decision_state (TRACE-003 clean) |
| DUPLICATE TYPES | **DecisionTrace ≠ PredictionTrace** (PROVEN) |
| MISSING FIELDS | identity, opportunity_id, strategy, symbol, market_context, features, confidence, EV, risk(partial), capital(partial), portfolio_context, outcome_reference — **MISSING (Phase 2B)** |
| OUTCOME LINK | **MISSING** — no `outcome_reference` field (Phase 2B) |

### DecisionTrace vs PredictionTrace
- **DecisionTrace** (`layer19_capital/decision_trace.py`): frozen dataclass,
  immutable, produced by EVEngine, holds `expected_value`, `risk_score`, etc.
- **PredictionTrace** (`layer16_explainability/prediction_trace.py`): produces a
  *stage-path string* (`Tick→Scanner→Probability→Signal→Risk→ExecutionCandidate`)
  with timestamps. It is a **different type** — a pipeline-stage trace, not a
  decision artifact. **DecisionTrace ≠ PredictionTrace — PROVEN.**

**Do NOT add missing fields now — they remain Phase 2B.**

---

## 10. Validator Coverage Audit

| Validator | Rule | Source inspected | Severity | Failure behavior | False-positive risk | Runtime imports | Registered | Test coverage |
|---|---|---|---|---|---|---|---|---|
| `ev_ownership_validator` | EV-001/002/003 | ev_engine.py + registries | CRITICAL/ERROR/WARNING | non-zero exit on CRITICAL/ERROR | LOW (heuristic EV pattern) | NONE | YES | YES |
| `capital_ownership_validator` | CAP-001/002/003 | position_sizer/capital pipeline + registries | CRITICAL/INFO | non-zero on CRITICAL | LOW | NONE | YES | YES |
| `decision_ownership_validator` | DEC-001..004 | ev_engine, signal_engine, expected_value_models, registries | CRITICAL/ERROR/WARNING/INFO | non-zero on CRITICAL/ERROR | LOW | NONE | YES | YES |
| `decision_trace_validator` | TRACE-001..004 | decision_trace, signal_engine | CRITICAL/ERROR/INFO | non-zero on CRITICAL/ERROR | LOW | NONE | YES | YES |

**Architectural-guard confirmation:** All 4 are **architectural guards**, not
business-logic reimplementations. Verified:
- **NO EV calculation duplicated** in validators (they only regex-detect patterns).
- **NO capital calculation duplicated** in validators.
- **NO decision mathematics duplicated** in validators.
- **NO runtime backend imports** (all stdlib-only; confirmed source).
- **NO fabricated metrics** — all findings derive from registry + source scan.

---

## 11. Remaining Phase 2A Findings

| ID | Finding | Severity | Current Status | Proven? | Remediation Phase |
|---|---|---|---|---|---|
| CAP-003 | `capital_manager`/`position_sizer` effective runtime owner = Layer 8 stub; Layer 19 dup ignored | **P1 BLOCKER** | UNRESOLVED | PROVEN (DI + bootstrap) | **P1 / Phase 2B** |
| CAP-ORPHAN | `capital_orchestrator` never DI-registered → dead reference | P1 | ORPHANED | PROVEN (no `register`) | P1 / Phase 2B |
| DEC-004 | decision_registry lacks FINAL_DECISION owner | P2 (WARNING) | GAP | PROVEN | Phase 2B |
| CAP-002 | `capitalRequired` token mismatch | P3 (INFO) | NAMING | PROVEN | Phase 2B cleanup |
| signal.confirmed as final authority | not proven | NOT PROVEN | UNDETERMINED | NOT PROVEN | Phase 2B verify |
| DecisionTrace missing fields | MISSING | Phase 2B | PROVEN | PROVEN | Phase 2B |
| DecisionTrace outcome_reference | MISSING | Phase 2B | PROVEN | PROVEN | Phase 2B |

---

## 12. Phase 2B Entry Gate

| Gate | Status | Evidence | Blocking? |
|---|---|---|---|
| 1. EV ownership proven | **PASS** | ev_engine single owner; EV-001/002 clean | NO |
| 2. Capital ownership proven | **BLOCKED** | CAP-003 resolves qty/positionSize to Layer 8 stub at runtime | **YES** |
| 3. Decision ownership proven | **PASS** | EVEngine._decide single FINAL producer; SignalEngine RAW | NO |
| 4. DecisionTrace ownership proven | **PASS** | frozen, EVEngine producer, observation-only | NO |
| 5. Governance registry reconciled | **NOT PROVEN** | DEC-004 gap + CAP-002 naming + CAP-003 | YES (for capital) |
| 6. CAP-003 runtime disposition decided | **PENDING DECISION** | Options A–D tabled; recommendation C | **YES** |
| 7. SignalEngine RAW vs EVEngine FINAL boundary formalized | **PASS** | source-proven; validators enforce | NO |
| 8. DecisionTrace contract approved | **PASS** (current) / PENDING (expansion) | current fields immutable; expansion is Phase 2B scope | NO (for current) |
| 9. outcome_reference requirement decided | **PENDING DECISION** | field missing; must be decided in Phase 2B | YES (for Phase 2B scope) |
| 10. validators implemented | **PASS** | 4 validators present | NO |
| 11. validators registered | **PASS** | governance_runner registers all 4 | NO |
| 12. tests passing | **PASS** | 34 passed | NO |
| 13. governance runner passing | **PASS** | exit 0 | NO |

---

## 13. DO NOT MODIFY YET (Phase 2B / Future)

- DecisionTrace field expansion — **Phase 2B**.
- DecisionState lifecycle producers — **Phase 2B**.
- CAP-003 migration (Option A/B/C) — **pending disposition / Phase 2B**.
- Layer 8 deletion or aliasing — **FUTURE**.
- Layer 19 compatibility methods (`can_allocate`, `available_capital`,
  `deallocate`) — **FUTURE**.
- DI `overwrite=True` — **FUTURE**.
- Governance registry changes (decision_registry / state_ownership_matrix /
  canonical_data_dictionary) — **FUTURE** (not yet authorized).
- ADR implementation — **FUTURE**.
- Frontend / API behavior changes — **FUTURE** (out of Phase 2A scope).

---

## 14. Evidence Gaps / NOT PROVEN

- Whether any execution-path consumer treats `signal.confirmed=True` as the
  **final trading authority** (vs merely an observability/pipeline-health flag).
  `production_pipeline_validator.py` checks it as a health gate, but its role in
  the final decision chain is **NOT PROVEN**.
- The **live runtime consumer set** of `capital_manager.can_allocate()` /
  `available_capital` (the orchestrator is dead; `CurrentDecisionService` is the
  confirmed handler of `LIQUIDITY_APPROVED_EVENT`, but the exact live call sites
  for capital state mutation `allocate/deallocate/record_loss` were not fully
  traced). → CAP-003 confidence MEDIUM.
- The exact intended vs actual `CapitalOrchestrator` wiring (whether it was ever
  run) — only the class + an unreachable `application.py` get exist.

---

## 15. Final Recommendation

1. **Do NOT begin Phase 2B capital work** until the CAP-003 disposition is
   decided. Decision-scope Phase 2B (DecisionTrace expansion + DecisionState
   lifecycle) is **safe to proceed** with the current DecisionTrace (frozen,
   verified) and the formalized RAW/FINAL boundary.
2. **Resolve CAP-003** (recommend Option C: compatibility adapter/interface
   boundary) and **decide gate 9 (outcome_reference)** before or as the first
   item of Phase 2B.
3. **Reconcile the governance registries** (DEC-004 FINAL owner, CAP-002 field
   naming) as part of Phase 2B — these are governance-only, non-behavioral.
4. **Verify `signal.confirmed`** role in the execution chain before treating it
   as authoritative (currently NOT PROVEN).
5. Keep the 4 validators as the enforcement anchor; extend them only as Phase 2B
   concrete changes land.

The purpose of Phase 2A.3 was to establish whether architecture, governance,
runtime ownership, and decision-authority contracts are reconciled enough to
enter Phase 2B. **Conclusion: decision contracts are reconciled; capital runtime
ownership is NOT.** Phase 2B is CONDITIONALLY READY.
