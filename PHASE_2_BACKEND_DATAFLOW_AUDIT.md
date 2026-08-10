# PHASE 2 BACKEND DATAFLOW / OWNERSHIP MAP — Phase 2A

**Purpose:** Produce an actual code-derived architecture map for the EV/decision/
capital flow, marking every arrow with the module/class/function and whether the
link is SUPPORTED, MISSING, BROKEN, DUPLICATED, or UNKNOWN.
**Rule:** no theoretical architecture unless the code supports it.

---

## 1. THE MAP (code-backed)

```
L1 MarketData
   │  SUPPORTED — layer1_market.market_feed (WebsocketManager) / market_cache
   ▼
L1 MarketState (LIVE_QUOTES, market_state_store)
   │  SUPPORTED — core.event_bus publishes FEATURE_VECTOR_UPDATED_EVENT
   ▼
L3 OptionChain (analytics_service, pcr/iv/oi/greeks engines)
   │  SUPPORTED — feeds feature_service
   ▼
L4 Features (feature_engine, feature_service)
   │  SUPPORTED — produces feature vector input to scanners/probability
   ▼
L17 Strategy / L5 Scanners → L7 Signals (RAW_SIGNAL)
   │  SUPPORTED — signal_engine returns BUY/SELL/NEUTRAL (RAW_SIGNAL, NOT FINAL)
   ▼
L6 Probability / Confidence / Brain score (upstream EV INPUTS)
   │  SUPPORTED — probability_engine, confidence_engine, brain_score_engine
   ▼
L19 EVEngine.compute_ev ──► ExpectedValueResult (+ DecisionTrace, decision_state)
   │  SUPPORTED — single canonical producer
   ▼
OpportunityAllocator.rank_all (rank by EV) ──► CapitalCompetition.compete (capital)
   │  SUPPORTED — both CONSUME EVEngine; neither recomputes EV
   ▼
L19 CapitalEngine / CapitalManager (Layer 19) ──► AllocationPlan
   │  SUPPORTED — consuming EVCompetition/OpportunityAllocator
   ▼
L8 RiskEngine (validates capital result) ──► L9 Execution → Order
   │  SUPPORTED — risk_engine references Layer 19 capital_engine result
   ▼
L10 Outcome / Evaluation ──► L14 Learning / calibration
   │  PARTIAL — outcome tracked (Layer 10); learning consumes history; but
   │            DecisionTrace lacks an outcome_reference field (MISSING link)
   ▼
Future model improvement (L14/L21 calibration from EVRepository)
   │  SUPPORTED — EVRepository.history_stats feeds calibration
```

---

## 2. ARROW-BY-ARROW STATUS

| Arrow | Actual module/class/function | Status |
|---|---|---|
| MarketData → MarketState | `layer1_market.market_feed.WebsocketManager`, `market_cache`, `market_state.LIVE_QUOTES` | SUPPORTED |
| MarketState → OptionChain | `layer3_optionchain` engines consume market_state + OI/PCR/IV inputs | SUPPORTED |
| OptionChain → Features | `layer4_features.feature_service` consumes option-chain analytics | SUPPORTED |
| Features → Strategy/Scanners/Signals | `layer5_scanners.scanner_manager`, `layer7_signals.signal_engine` | SUPPORTED |
| Signals → Probability/EV inputs | `SignalEngine` consumes win_probability/brain_score/confidence | SUPPORTED (RAW_SIGNAL) |
| Probability/Confidence/Brain → EVEngine | `EVEngine.compute_ev` reads `probability`, `confidence`, `brain_score` | SUPPORTED |
| EVEngine → ExpectedValueResult | `EVEngine.compute_ev` builds `ExpectedValueResult` | SUPPORTED |
| ExpectedValueResult → DecisionTrace/decision_state | `compute_ev` builds `DecisionTrace` + derives `decision_state` | SUPPORTED |
| EV/rank → OpportunityAllocator | `OpportunityAllocator.rank_all` calls `ev_engine.enrich` | SUPPORTED |
| OpportunityAllocator → CapitalCompetition | both Layer 19; allocator ranks, competition allocates separately | SUPPORTED |
| CapitalCompetition → AllocationPlan | `CapitalCompetition.compete` returns allocated/unallocated/summary | SUPPORTED |
| CapitalEngine/Manager → execution | Layer 19 manager tracked as deferred runtime; Layer 8 RiskEngine consumes capital result | PARTIAL (see below) |
| Allocation → Execution → Order | `layer9_execution` (execution_engine, order_builder) | SUPPORTED |
| Execution → Outcome | `layer10_outcomes` (outcome_manager, prediction_tracker) | SUPPORTED |
| Outcome → Evaluation → Learning | `layer10_outcomes.outcome_evaluator`, `layer14_learning` | SUPPORTED |
| Decision → Outcome link (decision→outcome_reference) | `DecisionTrace` has no `outcome_reference` | **MISSING** |
| EVRepository → Learning calibration | `EVRepository.history_stats()` consumed by calibration | SUPPORTED (feeds L14/L21) |

---

## 3. FLAGGED LINKS

| Link | Flag | Detail |
|---|---|---|
| Layer 19→Layer 8→Execution (capital) | **DUPLICATED / UNCLEAR** | Two `capital_manager` registers; Layer 19 wins at runtime (RUNTIME_OWNERSHIP). The Layer 8 `CapitalManager` orphan. Needs decision |
| CapitalEngine vs CapitalCompetition as allocation owner | **OVERLAP** | Both produce allocation-like numbers; `CapitalCompetition.compete` computes per-trade capital AND `CapitalAllocator.allocate` computes capital_percent — two overlapping concepts (allocation vs competition). Not a hard duplicate; needs an ADR |
| Decision → Outcome reference | **MISSING** | DecisionTrace has no `outcome_reference`; Learning cannot close the loop via the trace alone |
| Layer 7 signal → FINAL decision | **BROKEN-AMBIGUOUS** | `SignalEngine` produces RAW_SIGNAL (BUY/SELL/NEUTRAL); EVEngine produces FINAL `decision_state`. If any downstream treats `signal.confirmed` as FINAL, that is a broken-authority link. Currently no such consumer found, but it is unprotected |

---

## 4. SUPPORTED / UNSUPPORTED SUMMARY

- Fully supported end-to-end: Market → Features → Probability → EV → Rank →
  CapitalCompetition → Allocation → Execution → Outcome → Learning.
- The one **MISSING** hard link is `DecisionTrace.outcome_reference`.
- The one **DUPLICATED/UNCLEAR** area is the capital runtime ownership (Layer 8 vs
  Layer 19) for `capital_manager` / `position_sizer`.
- The **BROKEN-AMBIGUOUS** risk is treating `SignalEngine`'s BUY/SELL as a final
  decision — currently no consumer does, so it is latent, not active.

---

## 5. RECOMMENDED REMEDIATION (audit-only)

1. **P2** — Add `outcome_reference` to `DecisionTrace` so the decision→outcome
   link is real (Phase 2B).
2. **P1** — Resolve the capital runtime ownership (decide Layer 8 fate).
3. **P3** — Add a validator that `SignalEngine.action` is never the source of
   `decision_state` (protects the RAW_SIGNAL vs FINAL boundary).
4. **P2** — ADR clarifying `CapitalAllocator` (per-trade capital pct) vs
   `CapitalCompetition` (portfolio-wide competition) responsibilities.

---

## DO NOT MODIFY YET

| File | Reason |
|---|---|
| `layer19_capital/decision_trace.py` | will add `outcome_reference` (Phase 2B) |
| `layer19_capital/capital_competition.py`, `capital_allocator.py` | no change until capital-ADR |
| `core/lifecycle.py`, `core/dependencies.py` | capital runtime-owner decision first |
| `layer7_signals/signal_engine.py` | raw-signal ADR first |

