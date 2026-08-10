# PHASE 2A CONSOLIDATED ARCHITECTURE AUDIT

**Output of an information-consolidation pass over the 15 Phase 2A audit
documents + the deterministic scanner.** This document is the SINGLE REVIEW
ARTIFACT for Phase 2A. It records only what the source audits *prove* from code;
it does not implement, fix, or reconcile anything.

**Authoring rule honored:** Where the audit evidence is insufficient, this
document writes **NOT PROVEN** rather than guessing. Code ownership, governance
ownership, runtime ownership, and final decision authority are kept distinct.

---

## Executive Verdict

### ARCHITECTURE CONDITIONALLY READY

The **code** already implements the intended single-owner Layer 19 architecture
for EV, capital, position sizing, ranking, decision state, and decision trace —
these are **proven** by the audits. The **gate** for Phase 2B is **BLOCKED** by two
correctability classes:

1. **P0 — Governance registry contradicts code.** `state_ownership_matrix.json`
   attributes EV/capital/qty/positionSize owners to the wrong engines. A validator
   enshrining the registry today would enforce the WRONG architecture. This is a
   *complete* blocker until a governance-reconciliation decision records
   "code is authoritative."
2. **P0/P1 — No ownership validators exist.** The four Phase 2 ownership validators
   are planned, not implemented. Until they exist, none of the proven ownership
   rules are protected against regression.

**Phase 2B status:** `CONDITIONALLY READY — BLOCKED until P0 reconciliation +
owner-validators are reviewed/approved.` Do NOT begin Phase 2B.

### P0
1. `governance/machine/state_ownership_matrix.json` misattributes
   `expectedValue` → `ENG.PROBABILITY`; code owner is Layer 19 `ENG.CAPITAL`
   (`EVEngine`). (EV audit V1; Duplicate inventory #1; Remediation P0-1.)
2. Same registry misattributes `capitalRequired`, `qty`, `positionSize` →
   `ENG.RISK`; code owner is Layer 19 `ENG.CAPITAL` (`PositionSizer`,
   `CapitalEngine`). (Capital audit C1; Duplicate inventory #2/#3/#4; Remediation
   P0-2.)

### P1
1. Two `CapitalManager` classes (Layer 8 stateful + Layer 19) under the same DI
   key `"capital_manager"`; Layer 19 wins only by bootstrap order.
   (Runtime audit R1/R3; Capital audit C2; Remediation P1-1/P1-3.)
2. Layer 8 `PositionSizer` is a **stub** (no `size()`) registered under
   `position_sizer`; a point before layer19 bootstrap resolves a no-op object.
   (Runtime audit R2; Remediation P1-2.)
3. No regression test / validator asserts a single `capital_manager` /
   `position_sizer` registration owned by Layer 19. (Runtime audit R4; Test audit
   T5; Remediation P1-4.)

### P2 (Phase 2B prerequisites)
- Extend `DecisionTrace` with `opportunity_id`, `symbol`, `confidence`,
  `reasoning`, `decision_state`, `decision_version`, `outcome_reference`.
- ADR for RAW_SIGNAL (SignalEngine) vs FINAL_DECISION (EVEngine).
- Add `decision_ownership_validator` and `decision_trace_validator` and register
  the four owner-validators in `governance_runner`.
- Add `DecisionTrace.outcome_reference` to close the decision→outcome link.

### Key Proven Facts
- EV formula exists in exactly one place: `EVEngine.compute_ev`
  (`backend_v2/layer19_capital/ev_engine.py`, F_EV). **No duplicate EV formula in
  code.** (EV audit §4; Duplicate inventory #13.)
- `OpportunityAllocator` is ranking-only; it calls `EVEngine.enrich` and sorts —
  it computes no intelligence. (OpportunityAllocator audit, PASS.)
- `CapitalCompetition` is functionally stateless; only config thresholds
  (REQUIRED_DOMAIN_STATE) are held; per-call state is reconstructed locally.
  (CapitalCompetition audit, PASS.)
- `EVRepository` is persistence-only: `save/recent/for_opportunity/history_stats/
  count`; `history_stats` is calibration aggregation, **not** EV math; no
  `calculate_ev/compute_ev/derive_score`. (EVRepository audit, PASS.)
- A formal `DecisionState` enum EXISTS (8 values); only 4 are produced
  (`ACCEPT/REJECT/WATCH/WAIT`); the lifecycle states
  `EXIT/PARTIAL/SCALE_IN/SCALE_OUT` are declared but unproduced.
- An immutable (frozen) `DecisionTrace` EXISTS, emitted once per EV decision;
  multiple candidate fields are missing.
- `EVEngine._decide` is the only producer of canonical `decision_state`
  (FINAL_DECISION); `SignalEngine._generate_trade_signal` produces `signal.action`
  (BUY/SELL/NEUTRAL) — RAW_SIGNAL, never `decision_state`.

### Key Unproven Claims
- **DECISION AUTHORITY NOT FULLY PROVEN** as an enforced architectural rule:
  it is proven by *code structure* that EVEngine is the sole writer of
  `decision_state`, but there is **no ADR** and **no validator** codifying that
  rule. `SignalEngine`'s `confirmed=True` flag is a latent risk that could be
  mistaken for final authority (no consumer found today).
- **Layer 8 `CapitalManager` fate is NOT PROVEN / UNRESOLVED.** It is proven
  *runtime-orphaned* (overwritten by Layer 19), but whether it is a deprecated
  concept or the intended live position-accounting owner is a **domain decision
  the audit does not make.** Classification: `ORPHANED_REGISTERED_LEGACY_PATH`
  (instantiated + overridden; its stateful mutators are not invoked from
  risk_engine or execution).

---

## 1. OWNERSHIP MODEL & VOCABULARY

Per-audit classifications used throughout:

| Role | Meaning | Component (proven) |
|---|---|---|
| WRITE OWNER | computes/assigns the value | EV→EVEngine; capital/qty/position→Layer 19; decision_state→EVEngine |
| READ/CONSUMER | reads without recompute | OpportunityAllocator, CapitalCompetition, OpportunitiesService, RiskEngine |
| TRANSFORMER | maps a value without owning math | `DecisionState.from_legacy` (decision→state) |
| PERSISTENCE OWNER | stores/retrieves | EVRepository (EV), current_decision_service (decision display state) |
| FINAL AUTHORITY | gates capital/execution | EVEngine `_decide` (single producer of `decision_state`) |
| GOVERNANCE OWNER | registry-declared owner | currently WRONG for EV/capital fields (P0) |
| DUPLICATE/LEGACY OWNER | pre-existing/non-authoritative | Layer 8 `CapitalManager` (orphaned), Layer 8 `PositionSizer` (stub) |

Distinguish (never treated as equivalent):

- **existence** ≠ calculation ≠ transformation ≠ persistence ≠ decision authority
  ≠ execution authority.
- "Contains a field" ≠ "owns the field."

---

## 2. CRITICAL DECISION PIPELINE ANALYSIS

Decision-flow reconstruction **proven by the audit evidence**:

```
Layer 6 Probability/Confidence/Brain
   → win_probability, confidence, brain_score      [PROVEN]
        ↓
Layer 7 SignalEngine._generate_trade_signal
   → RAW_SIGNAL  (signal.action = BUY/SELL/NEUTRAL) [PROVEN — NOT final]
        ↓  (probability/confidence as upstream inputs)
Layer 19 EVEngine.compute_ev
   → ExpectedValueResult (ev)
   → EVEngine._decide → decision (TRADE/REJECT/DELAY/MONITOR)
   → DecisionState.from_legacy → decision_state (ACCEPT/REJECT/WATCH/WAIT)
   → DecisionTrace (frozen, emitted once)           [PROVEN — FINAL_DECISION]
        ↓
CapitalCompetition.compete (filters decision=="REJECT")
   → AllocationPlan (allocated/unallocated/summary) [PROVEN]
        ↓
Execution → Outcome → Evaluation → Learning        [PARTIAL — see dataflow §9]
```

**Competing-path check.** Is there a path `SignalEngine → FINAL_DECISION`?
**NOT PROVEN / NOT FOUND.** `SignalEngine` does not set `decision_state`, does not
compute EV, and its `confirmed` flag is not consumed by
`CapitalCompetition`/execution as a final decision in the audited code. The audits
recommend an ADR to *formalize* this so it stays true.

> **DECISION AUTHORITY NOT FULLY PROVEN** (as a *protected* invariant — no validator
> yet; only structural evidence).

---

## 3. CAPITAL RUNTIME ANALYSIS

Evidence consolidated around `layer8_risk/capital_manager.py`,
`layer8_risk/position_sizer.py`, `layer19_capital/`, `core/lifecycle.py`,
`core/dependencies.py`.

Questions and answers (from Runtime Ownership + Capital audits):

1. **Does Layer 8 merely contain legacy classes?** Partially — it contains a
   *fully stateful* `CapitalManager` (allocated_capital, daily_loss,
   open_exposure, _position_count; methods allocate/deallocate/record_loss/
   reset_daily/can_allocate/max_exposure/available_capital/reserved_margin) and a
   `PositionSizer` **stub** (only `__init__`, no `size()`).
2. **Are they instantiated?** Yes — `_bootstrap_layer8` (lifecycle.py ~646-657)
   instantiates both and registers them.
3. **Registered in DI?** Yes — under `"capital_manager"` and `"position_sizer"`.
4. **Are they called?** The stateful mutators (`can_allocate`, `allocate`,
   `deallocate`, `record_loss`, `reset_daily`) are **NOT called** from
   `risk_engine.py` or `layer9_execution` (grep: no matches).
5. **Are their results consumed?** No — no consumer invokes Layer 8 capital
   results; `risk_engine.py` consumes **Layer 19's `capital_engine`** result
   (`self.capital_engine`).
6. **Can their results reach execution?** Not through the audited path — Layer 19
   overwrites the `"capital_manager"` key (lifecycle.py ~1219) and
   `core/dependencies.py:1279` registers Layer 19 directly, so post-bootstrap
   `resolve("capital_manager")` returns the Layer 19 manager.
7. **Do they mutate state?** Layer 8 `CapitalManager` *does* mutate state, but that
   instance is overwritten/orphaned and its mutators are not invoked.
8. **Can Layer 8 and Layer 19 simultaneously affect capital decisions?** **No via
   runtime**, because bootstrap order makes Layer 19 win. **YES as a hazard** —
   the *fragility* is that any reorder of bootstrap changes the winner, and the
   Layer 8 `PositionSizer` stub silently returns a no-op if resolved in the
   layer8→layer19 window.

**Classification (exact):** `ORPHANED_REGISTERED_LEGACY_PATH`

- Instantiated + registered, then **overwritten** by Layer 19; mutators not invoked
  from the active risk/execution path. It is *not* `ACTIVE_DUPLICATE_RUNTIME_PATH`
  (its results don't reach execution) and not `DEAD_CODE` (it is constructed and
  registered). Its correct final disposition is an **unresolved domain decision**
  (deprecate vs promote to live position-accounting owner). Do not delete without
  a full call-chain + decision.

---

## 4. GOVERNANCE CONTRADICTION ANALYSIS

| Concept | Governance Owner (registry) | Code Owner (proven) | Status | Evidence | Severity |
|---|---|---|---|---|---|
| `expectedValue` | `ENG.PROBABILITY` | `ENG.CAPITAL` (EVEngine) | **CONTRADICTION** | `state_ownership_matrix.json:20` vs `ev_engine.py:69` | **P0** |
| `capitalRequired` | `ENG.RISK` | `ENG.CAPITAL` (CapitalEngine/Allocator) | **CONTRADICTION** | `state_ownership_matrix.json:21` vs `layer19_capital` | **P0** |
| `qty` | `ENG.RISK` | `ENG.CAPITAL` (PositionSizer) | **CONTRADICTION** | `state_ownership_matrix.json:22` vs `position_sizer.py:39` | **P0** |
| `positionSize` | `ENG.RISK` | `ENG.CAPITAL` (PositionSizer) | **CONTRADICTION** | `state_ownership_matrix.json:26` vs `position_sizer.py:39` | **P0** |
| `capitalAllocated` | `ENG.CAPITAL` | `ENG.CAPITAL` | match | `state_ownership_matrix.json:32` | none |
| `rank` | (see note) | `ENG.CAPITAL` (OpportunityAllocator) | **NOT PROVEN / dynamic** | rank is computed by allocator sort; registry ownership of "rank" not conclusively attributed in the audited matrix | P3 |
| `riskBudgetUsed` | `ENG.CAPITAL` | Layer 19 | match | Capital audit §5 | none |

**Do NOT silently reconcile.** Three distinct truths are:

- **GOVERNANCE TRUTH**: registry declares `ENG.PROBABILITY`/`ENG.RISK` for
  EV/capital/qty/positionSize.
- **CODE TRUTH**: Layer 19 (`ENG.CAPITAL`) owns all of the above (proven by
  source).
- **RUNTIME TRUTH**: Layer 19 wins the DI keys at runtime; Layer 8 orphaned.

These differ for `expectedValue`, `capitalRequired`, `qty`, `positionSize`. The
reconciliation decision ("code is authoritative") must be **recorded before any
validator is added**, otherwise a validator will fail on the as-is registry.

---

## 5. DECISION STATE ANALYSIS

### A. Declared enum values
`DecisionState(str, Enum)` — `backend_v2/layer19_capital/decision_trace.py` (~L31):
`ACCEPT, REJECT, WATCH, WAIT, EXIT, PARTIAL, SCALE_IN, SCALE_OUT` (8 total).

### B. Actually emitted states
`EVEngine._decide` returns only `{TRADE, REJECT, DELAY, MONITOR}` →
`DecisionState.from_legacy` → `{ACCEPT, REJECT, WAIT, WATCH}` (4).

### C. Referenced but never emitted
`EXIT, PARTIAL, SCALE_IN, SCALE_OUT` — declared, mapped
(`from_legacy` only maps TRADE/REJECT/DELAY/MONITOR), but **no producer**.

### D. Used by execution/lifecycle
`CapitalCompetition.compete` filters on `decision == "REJECT"` (via the legacy
`decision` field). Downstream consumers (opportunity_mapper,
current_decision_service, dashboard read-model) read `decision_state`. No consumer
emits lifecycle states.

### E. Future lifecycle states
`EXIT/PARTIAL/SCALE_IN/SCALE_OUT` are intended post-entry lifecycle states; no
producer exists today (Layer 9 position manager / Layer 10 outcome tracking do not
set a `DecisionState` value). add-minus: additive, not required by current
dashboard.

### F. Duplicate/conflicting state models
- Conflicting vocabulary: legacy `decision` (TRADE/REJECT/DELAY/MONITOR) vs
  canonical `decision_state` (ACCEPT/REJECT/WATCH/WAIT). Both live in Layer 19;
  `to_dict()` drops `decision` from API but keeps it internally → drift risk
  (Decision-ownership D1; EV audit V2).
- Signal vs Decision: `Signal.action` (BUY/SELL/NEUTRAL) is a SIGNAL; `DecisionState`
  is a DECISION. Distinct, correct, but there is no ADR codifying the boundary.
- `WATCH` vs `WAIT` are semantically distinct (WATCH=monitoring; WAIT=below-threshold)
  but both surface as dashboard "AI Watching"—acceptable; recommend documentation.

Minimum table:

| State | Declared | Produced | Consumed | Evidence | Classification |
|---|---|---|---|---|---|
| ACCEPT | yes | yes (TRADE) | gates capital | `ev_engine._decide`, `CapitalCompetition` | **ACTIVE** |
| REJECT | yes | yes | filtered by `CapitalCompetition` | `capital_competition.py:107` | **ACTIVE** |
| WATCH | yes | yes (MONITOR) | dashboard "AI Watching" | `ev_engine` insufficient-data path | **ACTIVE** |
| WAIT | yes | yes (DELAY) | dashboard "AI Watching" | `ev_engine._decide` DELAY | **ACTIVE** |
| EXIT | yes | no | none | declared only | **DECLARED_BUT_UNPRODUCED / FUTURE_LIFECYCLE** |
| PARTIAL | yes | no | none | declared only | **DECLARED_BUT_UNPRODUCED / FUTURE_LIFECYCLE** |
| SCALE_IN | yes | no | none | declared only | **DECLARED_BUT_UNPRODUCED / FUTURE_LIFECYCLE** |
| SCALE_OUT | yes | no | none | declared only | **DECLARED_BUT_UNPRODUCED / FUTURE_LIFECYCLE** |

---

## 6. DECISION TRACE FIELD-BY-FIELD INVENTORY

`DecisionTrace` (frozen dataclass, `backend_v2/layer19_capital/decision_trace.py` ~L82).

| Field | Exists? | Current Owner | Produced Where | Consumed Where | Status | Required? |
|---|---|---|---|---|---|---|
| identity (trace id) | MISSING | EVRepository (`record_id`) | repo.save | repo/recent | MISSING on trace | yes (Phase 2B) |
| timestamp | EXISTS | DecisionTrace default | `EVEngine.compute_ev` | serialization | EXISTS | yes |
| opportunity_id | MISSING on trace | ExpectedValueResult / EVRepository record | `compute_ev` payload | repo/serialization | MISSING on trace; **owned by EVRepository** | yes |
| symbol | MISSING on trace | ExpectedValueResult | `compute_ev` | serialization | MISSING on trace; **owned by ExpectedValueResult** | yes |
| strategy | MISSING | not captured anywhere in trace path | — | — | MISSING | Phase 2B (owner elsewhere = Layer 17 market_context) |
| market_context | MISSING | Layer 17 `MarketContext` | layer17_strategy/market_context | strategy pipeline | MISSING; **owned by Layer 17** | Phase 2B (do NOT recompute) |
| features | PARTIAL | `selected_features` tuple (names only, no values) | `compute_ev` payload | serialization | PARTIAL | yes |
| probability | EXISTS | DecisionTrace | `compute_ev` | serialization | EXISTS | yes |
| confidence | MISSING | not on trace | `ExpectedValueResult` / upstream Layer 6 | — | MISSING; owned by Layer 6 (input) | yes |
| EV | EXISTS | `expected_value` | `compute_ev` | serialization | EXISTS | yes |
| risk | PARTIAL | `risk_score` | `compute_ev` payload | serialization | PARTIAL | yes |
| reasoning | PARTIAL | `rejection_reason` (REJECT only) | `compute_ev` | serialization | full `reasoning` dict lives on ExpectedValueResult, not trace; **owned by EVEngine** | yes |
| allocation | PARTIAL | `capital_score` + `allocation_rank` | `compute_ev` payload | serialization | no explicit plan on trace; allocated by `CapitalCompetition` | Phase 2B |
| capital_required | MISSING | Layer 19 CapitalEngine/PositionSizer | `position_sizer.size`, `capital_engine` | capital pipeline | MISSING; **owned by Layer 19**, not by DecisionTrace | Phase 2B |
| portfolio_context | MISSING | Layer 18 PortfolioEngine | layer18_portfolio | portfolio pipeline | MISSING; **owned by Layer 18** | Phase 2B |
| decision_state | MISSING on trace | ExpectedValueResult.decision_state | `compute_ev` → `from_legacy` | serialization | MISSING on trace; **derived field** | yes |
| decision_version | MISSING | none | — | — | MISSING | yes (Phase 2B) |
| outcome_reference | MISSING | Layer 10 outcome (none) | — | — | MISSING — **hard dataflow gap** | yes (Phase 2B) |

**Anti-god-object guidance (from Decision-Trace audit):** For every missing field,
first check an existing owner already carries it — do NOT move calculation into
`DecisionTrace`. The trace should *reference* (not compute) `market_context`
(Layer 17), `opportunity_id`/`symbol` (ExpectedValueResult/EVRepository),
`capital_required` (Layer 19), `portfolio_context` (Layer 18), `confidence`
(Layer 6). Only additive fields that exist nowhere new (`identity`,
`decision_version`, `outcome_reference`, `decision_state`, `reasoning`) are the
trace's own contribution.

---

## 7. COMPONENT OWNERSHIP PROOF

| Component | Responsibility | Calculates? | Owns State? | Persists? | Final Authority? | Status |
|---|---|---|---|---|---|---|
| `EVEngine` | compute EV + `_decide` | YES — EV (F_EV) | no (config/lock) | delegates to EVRepository | **YES** (decision_state) | PASS (single owner) |
| `ExpectedValueResult` | typed EV result contract | no (carries EV) | no | no | no | PASS |
| `OpportunityAllocator` | rank by EV | no | no | no | no | PASS (orchestrator) |
| `CapitalCompetition` | portfolio-wide allocation | yes — capital per trade | no (stateless) | no | no (allocates, not final decision) | PASS |
| `CapitalEngine` | orchestrate allocation | yes | no | no | no | PASS (Layer 19) |
| `CapitalAllocator` | per-trade capital pct/max_exposure | yes | no | no | no | PASS (Layer 19) — overlap with Competition needs ADR |
| `PositionSizer` (L19) | position size (qty), capital_deployed, RR | yes | no | no | no | PASS (canonical) |
| `PositionSizer` (L8) | stub | no (`__init__` only) | no | no | no | **LEGACY STUB** |
| `EVRepository` | EV persistence + calibration aggregation | no EV math | stores records | YES | no | PASS |
| `DecisionState` | canonical enum + legacy mapping | (mapping) | no | no | no (vocabulary) | PASS |
| `DecisionTrace` | immutable decision artifact | no | no | no | no (record) | PASS but thin |
| `SignalEngine` | directional raw signal | yes — signal | no | no | **NO** (RAW_SIGNAL) | PASS as RAW_SIGNAL; boundary not ADR-protected |

---

## 8. DUPLICATE INTELLIGENCE

Consolidated duplicate inventory (per-category). Classification uses
NONE / LEGACY / ORPHANED / ACTIVE_DUPLICATE / GOVERNANCE_ONLY / NOT_PROVEN.
Terminology overlap is NOT treated as a duplicate.

| Category | Finding | Classification |
|---|---|---|
| EV **formula** | only in `EVEngine.compute_ev` | **NONE** (single owner) |
| EV **registry owner** | `state_ownership_matrix.json` says `ENG.PROBABILITY` | **GOVERNANCE_ONLY** (P0) |
| probability | Layer 6 produces; Signal/EV consume | **NONE** (legit input) |
| signal generation | Layer 7 SignalEngine only | **NONE** |
| decision generation | EVEngine `_decide` final; SignalEngine RAW_SIGNAL | **NONE** (two distinct vocabularies; no competing FINAL) |
| capital **calculation** | Layer 19 only computes | **NONE** (Layer 8 orphaned, see below) |
| position sizing | Layer 19 `PositionSizer.size` canonical; Layer 8 stub | **LEGACY/ORPHANED** (L8 stub) |
| quantity | Layer 19 PositionSizer canonical | **NONE** in code; registry says ENG.RISK (**GOVERNANCE_ONLY**) |
| allocation | Layer 19 `CapitalEngine`→`Allocator`/`Competition`; Layer 8 `CapitalManager` stateful | **ORPHANED** (L8 manager) |
| ranking | OpportunityAllocator sort by EV | **NONE** |
| state | `DecisionState` single enum; legacy `decision` internal | **DUPLICATE vocabulary (minor)** dual `decision`/`decision_state` |
| trace | `DecisionTrace` canonical; `PredictionTrace` Layer 16 separate concern | **NONE** (must NOT merge) |
| persistence | EVRepository only EV store | **NONE** |

**Explicit conclusion:** No ACTIVE_DUPLICATE_RUNTIME_PATH for EV or capital
intelligence. The Layer 8 `CapitalManager`/`PositionSizer` are
LEGACY / ORPHANED. The registry contradictions are GOVERNANCE_ONLY.

---

## 9. BACKEND DATAFLOW

Text architecture diagram — **only relationships marked by audit evidence.**

```
Market Data (L1)                                [PROVEN]
  ↓ WebsocketManager, market_cache, L1 LIVE_QUOTES
MarketState                                   [PROVEN]
  ↓ event_bus FEATURE_VECTOR_UPDATED_EVENT
OptionChain (L3)                              [PROVEN]
  ↓ analytics (pcr/iv/oi/greeks) → feature_service
Features (L4)                                 [PROVEN]
  ↓ feature_engine/feature_service
Probability/Confidence/Brain (L6)             [PROVEN]
  ↓ win_probability, confidence, brain_score
SignalEngine (L7) → RAW_SIGNAL (BUY/SELL/NEUTRAL) [PROVEN — NOT FINAL]
  ↓
EVEngine.compute_ev → ExpectedValueResult      [PROVEN — FINAL_DECISION]
  ↓ DecisionTrace + decision_state
OpportunityAllocator.rank_all (rank by EV)     [PROVEN → CapitalCompetition]
CapitalCompetition.compete → AllocationPlan    [PROVEN]
  ↓
CapitalEngine / CapitalManager (Layer 19)      [PARTIAL — L8/L19 capital overlap]
  ↓ RiskEngine (L8) validates capital result
Execution (L9) → Order                         [PROVEN]
  ↓
Outcome (L10)                                  [PROVEN]
  ↓ outcome_evaluator/prediction_tracker
Evaluation/Learning (L10/L14) → calibration    [PARTIAL — see MISSING link]
  ↓
Future model improvement (L14/L21)             [PROVEN via EVRepository.history_stats]
```

**MISSING / BROKEN / DUPLICATED / UNKNOWN links**

| Link | Actual module (evidence) | Status |
|---|---|---|
| MarketData→MarketState | `layer1_market.market_feed.WebsocketManager`, `market_cache`, `market_state.LIVE_QUOTES` | SUPPORTED |
| MarketState→OptionChain | `layer3_optionchain` engines | SUPPORTED |
| OptionChain→Features | `layer4_features.feature_service` | SUPPORTED |
| Features→Scanners/Signals | `layer5_scanners.scanner_manager`, `layer7_signals.signal_engine` | SUPPORTED |
| Signals→Probability/EV inputs | `SignalEngine` consumes win_probability/brain_score/confidence | SUPPORTED (RAW_SIGNAL) |
| Probability→EVEngine | `EVEngine.compute_ev` reads probability/confidence/brain_score | SUPPORTED |
| EVEngine→ExpectedValueResult | `compute_ev` builds result | SUPPORTED |
| ExpectedValueResult→DecisionTrace/state | `compute_ev` builds trace + derives state | SUPPORTED |
| EV/rank→OpportunityAllocator | `OpportunityAllocator.rank_all` → `ev_engine.enrich` | SUPPORTED |
| OpportunityAllocator→CapitalCompetition | both Layer 19 | SUPPORTED |
| CapitalCompetition→AllocationPlan | `compete` returns allocated/unallocated/summary | SUPPORTED |
| CapitalEngine/Manager→Execution | Layer 19 deferred runtime; Layer 8 RiskEngine consumes capital result | **PARTIAL (L8/L19 overlap)** |
| Allocation→Execution→Order | `layer9_execution` | SUPPORTED |
| Execution→Outcome | `layer10_outcomes` | SUPPORTED |
| Outcome→Evaluation→Learning | `outcome_evaluator`, `layer14_learning` | SUPPORTED |
| **Decision→Outcome(reference)** | `DecisionTrace` has NO `outcome_reference` | **MISSING** |
| EVRepository→Learning calibration | `EVRepository.history_stats()` → L14/L21 | SUPPORTED |

Flagged links:
- **Layer 19 → Layer 8 → Execution (capital):** `DUPLICATED/UNCLEAR` — two
  `capital_manager` registers; Layer 19 wins (Runtime audit). Needs decision.
- **CapitalEngine vs CapitalCompetition as allocation owner:** `OVERLAP` — both
  produce allocation-like numbers (`Competition.compete` per-trade capital vs
  `CapitalAllocator.allocate` capital_percent). Not a hard duplicate; needs ADR.
- **Decision → Outcome reference:** `MISSING` — the one hard dataflow gap.
- **Signal → FINAL decision:** `BROKEN-AMBIGUOUS` — `signal.confirmed` could be
  mistaken for FINAL; no consumer found today, but it is unprotected.

---

## 10. VALIDATOR ANALYSIS

### EXISTING framework (code-backed)
- `Finding` (severity INFO/WARNING/ERROR/CRITICAL, rule, message, registry,
  entry_id) — `governance/validators/models.py`.
- `ValidationReport` (aggregates; `has_error()` = any ERROR/CRITICAL) —
  same module.
- `RegistryDoc` — `governance/validators/models.py`.
- Standard signature: `validate_<name>(docs: List[RegistryDoc], report) -> None`.
- Orchestration: `governance/validators/governance_runner.py` `run()`; exit 0/1/2.
- Loading: `governance/validators/registry_loader.py` (`registry_index.json`).
- Existing validators: `ownership_validator` (single-writer + writer-in-owners),
  `decision_validator`, `formula_validator`, `no_runtime_leak`, plus Phase-0 set.
- Convention: **stdlib-only** (no runtime wire; enforced by `no_runtime_leak`).

### PLANNED (from VALIDATOR_PLAN; not implemented)
| Validator | Rule | Severity | Registry input |
|---|---|---|---|
| `ev_ownership_validator` | `expectedValue`/`ev`/`expected_value` write_owner MUST be `ENG.CAPITAL`; static scan: no EV formula outside `layer19_capital/ev_engine.py` | ERROR | `state_ownership_matrix`, `engine_contract_registry` |
| `capital_ownership_validator` | `capitalRequired`/`qty`/`positionSize` write_owner MUST be `ENG.CAPITAL`; static scan: L8 `PositionSizer` has no `size()`, L8 `CapitalManager` not active | ERROR | `state_ownership_matrix` |
| `decision_ownership_validator` | only `ENG.CAPITAL` (EVEngine) writes `decision_state`; SignalEngine only `signal.action` | ERROR/WARNING | `decision_registry`, `state_ownership_matrix` |
| `decision_trace_validator` | exactly one `DecisionTrace` type; only EVEngine writes it; must be frozen | ERROR/WARNING | `decision_registry` (or new trace registry) |

### MISSING
- The four validators above (PLANNED, not written).
- Registration of all four in `governance_runner.run()` (exit-gated CI).
- `governance/tests/test_phase2_*.py` + `test_runtime_di_singleton.py` +
  `test_ev_repository_persistence_only.py`.

**Do not implement.** This section only records the plan and the integration
points (`governance_runner` + the existing `Finding`/`ValidationReport` contract).

---

## 11. TEST COVERAGE

| Area | Existing Tests | Missing Tests | Risk | Required Before |
|---|---|---|---|---|
| EV ownership | `test_layer19_capital.py`, `priority6_failure/test_capital_portfolio_failures.py` (EVEngine unit) | arch validator preventing a 2nd EV calc | HIGH (P0) | Phase 2A.1/2B |
| capital ownership | Layer 19 unit tests | validator + L8 orphan guard | HIGH (P0/P1) | Phase 2A.1/2B |
| decision ownership | Signal/lifecycle/current-decision tests | validator that only EVEngine writes `decision_state` | HIGH (P2) | Phase 2B |
| DecisionState | indirect via EV result | enum producer/consumer test | MED | Phase 2B |
| DecisionTrace | via EV result (partial) | single+immutable trace validator | MED (P2) | Phase 2B |
| DI registration | none | `test_runtime_di_singleton.py` (single capital_manager/position_sizer = L19) | HIGH (P1) | Phase 2A.2 |
| duplicate capital paths | none | L8 orphan disposition test | MED (P1) | Phase 2A.2 |
| governance registry consistency | `test_phase0_registry_integrity.py` | ownership matrix vs code owner check | HIGH (P0) | Phase 2A.1 |
| OpportunityAllocator | `test_layer19_capital.py` | orchestrator-only validator (no formula) | LOW (P3) | Phase 2B |
| CapitalCompetition | stateless behavior tests | stateless validator | LOW (P3) | Phase 2B |
| EVRepository | repo tests | `test_ev_repository_persistence_only.py` | LOW (P3) | Phase 2B |

**Overall:** Layer-level unit tests exist (including Layer 19), but **no
architecture/ownership validators** and **no DI-singleton guard** → several
critical rules are **NO_PROTECTION**.

---

## 12. REMEDIATION CONSOLIDATION

Single ordered sequence. This is a **plan**, not implementation.

### P0 (gate blockers)
| # | Problem | Exact file(s) | Why | Prereq | Dep | Invariant after fix | Validator | Test | Phase 2B depends? |
|---|---|---|---|---|---|---|---|---|---|
| P0-1 | registry owns `expectedValue` as ENG.PROBABILITY | `governance/machine/state_ownership_matrix.json` (+ `canonical_data_dictionary.json` if present) | registry would enforce wrong EV owner | governance-reconciliation decision "code authoritative" | — | registry `expectedValue.write_owner == ENG.CAPITAL` | `ev_ownership_validator` | T1 (P4-1) | **YES** |
| P0-2 | registry owns `capitalRequired/qty/positionSize` as ENG.RISK | `governance/machine/state_ownership_matrix.json` | registry would enforce wrong capital owner | same as P0-1 | P0-1 | registry capital fields `write_owner == ENG.CAPITAL` | `capital_ownership_validator` | T2 (P4-2) | **YES** |

### P1 (ownership fixes)
| # | Problem | Exact file(s) | Why | Prereq | Dep | Invariant regex after fix | Validator | Test | Phase 2B? |
|---|---|---|---|---|---|---|---|---|---|
| P1-1 | two `CapitalManager` under same DI key | `core/lifecycle.py` (646-660, 1187-1221), `core/dependencies.py:1279` | ownership wins by fragile bootstrap order | decide L8 `CapitalManager` fate | P0 | single `capital_manager` = Layer 19 | `capital_ownership_validator` | T5 (P4-5) | partial |
| P1-2 | L8 `PositionSizer` stub registered | `core/lifecycle.py _bootstrap_layer8`, `layer8_risk/position_sizer.py` | no-op sizing before layer19 overwrite | Layer 8 import audit | P1-1 | no stub under `position_sizer` | `capital_ownership_validator` | T5 | partial |
| P1-3 | L8 `CapitalManager` orphaned hazard | `layer8_risk/capital_manager.py`, `_bootstrap_layer8` | stateful maintain-hazard, not runtime-active | call-chain trace (done) + decision | P1-1 | single documented owner | `capital_ownership_validator` | T5 | partial |
| P1-4 | no DI-singleton guard | new `test_runtime_di_singleton.py`; `capital_ownership_validator.py` | remove fragility | P1-1/2 | P1 | registration immutable | validator | test | partial |

### P2 (DecisionTrace / decision-integrity prerequisites)
| # | Problem | Exact file(s) | Why | Prereq | Phase 2B? |
|---|---|---|---|---|---|
| P2-1 | `DecisionTrace` thin (missing 7+ fields) | `layer19_capital/decision_trace.py` | not yet a complete canonical artifact; add additive defaults | Phase 2A review approval to extend | **YES** |
| P2-2 | `PredictionTrace` L16 boundary undirected | `layer16_explainability/prediction_trace.py` (docs) | must not become second decision trace | ADR | yes |
| P2-3 | `reasoning`/`decision_state` on result, not trace | `layer19_capital/expected_value_models.py` | trace is canonical decision artifact | P2-1 | yes |
| P2-4 | no single-immutable-trace validator | new `decision_trace_validator.py` | protect the artifact type | P2-1 | yes |
| P2-5 | RAW_SIGNAL vs FINAL boundary undirected | `layer7_signals/signal_engine.py` (docs), ADR, `decision_ownership_validator.py` | formalize SignalEngine≠FINAL | ADR | yes |
| P2-6 | no `outcome_reference` → decision→outcome gap | `layer19_capital/decision_trace.py` (+ Layer 10 target) | Learning can't close loop via trace | P2-1 | yes |

### P3 (validators)
`ev_ownership_validator`, `capital_ownership_validator`, `decision_ownership_validator`,
`decision_trace_validator`, register all in `governance_runner.py` (CI-gated).

### P4 (tests)
`test_phase2_ev_ownership.py`, `test_phase2_capital_ownership.py`,
`test_phase2_decision_ownership.py`, `test_phase2_decision_trace.py`,
`test_runtime_di_singleton.py`, `test_ev_repository_persistence_only.py`.

### P5 (optional cleanup)
- require `total_capital` in `CapitalCompetition.compete` (no magic default);
- `enrich` returns computed `ExpectedValueResult` to avoid double EV compute;
- document `OpportunityAllocator.prioritize` top-5 default;
- document `WATCH` vs `WAIT`; ADR `CapitalAllocator` vs `CapitalCompetition`.

---

## 13. FILE CHANGE BOUNDARY

### FILES THAT MAY EVENTUALLY REQUIRE CHANGE
- `governance/machine/state_ownership_matrix.json` (P0)
- `governance/machine/canonical_data_dictionary.json` (P0, if field-owner metadata)
- `backend_v2/core/lifecycle.py` (P1-1/P1-2)
- `backend_v2/core/dependencies.py` (P1-1)
- `backend_v2/layer8_risk/capital_manager.py` (P1-3 — deprecate/document)
- `backend_v2/layer8_risk/position_sizer.py` (P1-2 — remove/alias)
- `backend_v2/layer19_capital/decision_trace.py` (P2-1/P2-6)
- `backend_v2/layer19_capital/expected_value_models.py` (P2-3)
- `governance/validators/governance_runner.py` (P3)
- new: `governance/validators/ev_ownership_validator.py`,
  `capital_ownership_validator.py`, `decision_ownership_validator.py`,
  `decision_trace_validator.py`
- new: `governance/tests/test_phase2_*.py`,
  `backend_v2/tests/test_runtime_di_singleton.py`,
  `backend_v2/tests/test_ev_repository_persistence_only.py`

### FILES THAT MUST NOT BE CHANGED
- `backend_v2/layer19_capital/ev_engine.py` (single EV owner)
- `backend_v2/layer19_capital/ev_repository.py` (persistence-only)
- `backend_v2/layer19_capital/opportunity_allocator.py` (orchestrator, correct)
- `backend_v2/layer19_capital/capital_competition.py` (stateless, correct)
- `backend_v2/layer19_capital/capital_allocator.py`, `position_sizer.py`,
  `capital_result.py`, `capital_engine.py`, `capital_manager.py` (Layer 19 owner)
- `backend_v2/services/opportunities_service.py`
- `backend_v2/api/opportunity_mapper.py`
- `backend_v2/api/opportunities_router.py`
- **`frontend/**`** (no frontend changes by Phase 2 mandate)

> **Conflict flag:** The audit evidence does NOT prove any item on the
> "must NOT change" list is architecturally wrong. These exclusions are preserved
> as-is. (`opportunities_service`, `opportunity_mapper`,
> `opportunities_router` are working consumers; leaving them intact is correct.)

---

## 14. PHASE 2B ENTRY GATE

Before Phase 2B (canonical DecisionTrace + DecisionState lifecycle + ownership
fixes) may begin:

| Gate item | Status |
|---|---|
| P0 governance reconciliation (`code is authoritative` recorded) | **BLOCKED** (must be decided + applied) |
| P0 `state_ownership_matrix.json` corrected (ENG.CAPITAL owners) | **BLOCKED** (after reconciliation) |
| Layer 8 runtime disposition (deprecate vs promote `CapitalManager`) | **BLOCKED/PASS** — decision required (audit only proves orphaned, not target) |
| Decision-authority ADR (SignalEngine RAW vs EVEngine FINAL) | **BLOCKED** |
| Ownership validators implemented + registered in runner | **BLOCKED** |
| `DecisionTrace` contract + `outcome_reference` decided | **BLOCKED** |
| Phase 2A review of this consolidated document | **REQUIRED FIRST** |

None of the above is assumed complete merely because the audit recommends it.

---

## 15. DO NOT MODIFY YET

Until **Phase 2A review is complete**, the following changes are NOT authorized:

| Change | Blocking reason |
|---|---|
| `DecisionTrace` expansion | Not started; is a *Phase 2B* task; must follow from P0/P2 gate approval |
| `DecisionState` changes (add lifecycle producers) | Lifecycle states unproduced/undecided; additive only after product confirms post-entry lifecycle need |
| `EVEngine` changes | Already the correct single owner; untouched during audit |
| Capital refactoring (Layer 8 deletion / move) | Layer 8 `CapitalManager` fate is an UNRESOLVED domain decision; audit only proves it is orphaned — **do NOT delete** until call-chain + decision complete |
| `state_ownership_matrix.json` / governance changes | P0 reconciliation requires a recorded "code is authoritative" decision first; a validator added as-is would (rightly) fail |
| Validator implementation | Phase 2A.3 task; do not implement during audit |
| Frontend work / API changes | Frontend changes prohibited by Phase 2 mandate; no new endpoints permitted |
| `opportunities_service.py`, `opportunity_mapper.py`, `opportunities_router.py` | Working consumers; excluded from change boundary |
| `layer19_capital/*` owner files | Canonical owners; leave intact |

---

## 16. COUNT SUMMARY (for review handoff)

- Source documents read: **15 audit MDs + 1 scanner** (`tools/phase2a_audit_scan.py`) = **16 source artifacts**.
- P0 findings: **2** (EV registry owner; capital/qty/positionSize registry owner).
- P1 findings: **4** (L8/L19 dual `CapitalManager`; L8 `PositionSizer` stub; L8 orphan maintenance hazard; no DI-singleton guard).
- P2 findings: **6** (DecisionTrace thinness; PredictionTrace boundary; reasoning/state on result; trace validator; RAW_SIGNAL vs FINAL ADR; missing `outcome_reference`).
- Proven ownership relationships: **12** (EV→EVEngine; ranking→OpportunityAllocator; capital-per-trade→CapitalCompetition; position-size/qty→L19 PositionSizer; allocation%/max_exposure→CapitalAllocator; EV persistence→EVRepository; stateless→CapitalCompetition; orchestrator-only→OpportunityAllocator; DecisionState enum; DecisionTrace producer→EVEngine; RAW_SIGNAL→SignalEngine; FINAL_DECISION→EVEngine).
- Unresolved / NOT PROVEN relationships: **2** (decision-authority as *enforced* rule — no ADR/validator; Layer 8 `CapitalManager` final disposition — domain decision).
- **Phase 2B status:** `CONDITIONALLY READY` (code owners proven) but
  **BLOCKED** on P0 reconciliation + owner-validators review. Do NOT begin Phase 2B.

