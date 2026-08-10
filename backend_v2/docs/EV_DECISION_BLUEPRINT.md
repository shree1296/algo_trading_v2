# ROMALA AI — Profit Optimization Program: EV Decision Core Blueprint

**Document:** Enterprise Blueprint — Phase 1 (Approved Scope)
**Status:** Accepted
**Authority:** `PLATFORM_CONSTITUTION_COMPANION.md` (Companion Spec 2, 3, 4), `ENTERPRISE_ARCHITECTURE.md`
**Constraint:** All code lives inside `backend_v2/`. Dashboard UI is frozen. Existing services are enhanced, never replaced. Every module has exactly one owner.

---

## 1. Objective

ROMALA AI is an autonomous AI hedge fund. Its only objective is **maximize long-term
capital growth while minimizing drawdown**. Every trade must compete against every other
possible trade for scarce capital. The platform trades only when **expected value is
positive** after considering all costs, risks, and opportunity costs.

This phase establishes the decision-making **brain**:

1. **EV Engine** (single source of truth for trade quality)
2. **Decision Intelligence** (Trade / Reject / Delay / Monitor)
3. **Opportunity Ranking** (rank by EV, not confidence)
4. **Capital Competition Engine** (portfolio-wide allocation, not per-trade)

The Dashboard UI is untouched. No code exists outside `backend_v2/`. Existing services
are enhanced, not replaced.

---

## 2. Layer Mapping

| Capability | Layer | New/Owner Module | Responsibility |
|-----------|-------|------------------|----------------|
| EV Engine | Layer 19 | `ev_engine.py` | Single owner of expected-value computation |
| EV Models | Layer 19 | `expected_value_models.py` | Typed `ExpectedValueResult` dataclass |
| EV Repository | Layer 19 | `ev_repository.py` | Persist EV records for calibration/learning |
| Decision Intelligence | Layer 19 | `ev_engine.py` (`evaluate_decision`) | Trade / Reject / Delay / Monitor + reasoning |
| Opportunity Ranking | Layer 19 | `opportunity_allocator.py` (enhanced) | Rank by EV * confidence (EV-first) |
| Capital Competition | Layer 19 | `capital_competition.py` | Portfolio-wide EV-ranked capital allocation |
| Capital Engine | Layer 19 | `capital_engine.py` (enhanced) | Consume EV + competition in `allocate()` |

### Ownership invariants
- **EV Engine** produces `ev`, `expectedValue`, EV components, decision, reasoning.
- **OpportunityAllocator** produces `rank` (order only), consumes EV.
- **CapitalCompetition** produces the per-opportunity capital/priority allocation (portfolio-wide).
- **CapitalEngine** consumes EV + competition; still owns the typed `CapitalAllocationResult`.
- **OpportunitiesService** (read-model) only projects EV/rank — never computes them.
- **ExplainabilityEngine** (L16) renders EV reasoning verbatim — never synthesizes.
- **Learning/Research (L14/L21)** consume EV outcomes for calibration.

---

## 3. Data Flow

```
Scanner (L5) ──► Probability (L6) ──► Signal (L7) ──► Risk (L8)
                                                          │ approved
                                                          ▼
                                              EV Engine (L19)      ◄── history (win_rate, avg_win, avg_loss)
                                                          │         ◄── costs (slippage, fees)
                                                          │  ev / decision / reasoning
                                                          ▼
                                          CapitalCompetition (L19)  ◄── portfolio exposure, correlation, budget
                                                          │  capital / priority per opportunity
                                                          ▼
                                          CapitalEngine.allocate (L19)  ──► typed CapitalAllocationResult
                                                          │
                                                          ▼
                                          OpportunitiesService (read-model) ──► Opportunities page
                                          (projects EV + rank; never computes)
```

---

## 4. EV Engine — Expected Value Formula

Single authoritative formula (Companion Spec 4 — Decision Registry `F_EV`):

```
EV = (WinProbability × AverageWin)
   − (LossProbability × AverageLoss)
   − (SlippageEstimate + Fees)

Where:
  WinProbability      = probability / 100                    (calibration-adjusted)
  LossProbability     = 1 − WinProbability
  AverageWin          = per-unit reward (|target − entry| / entry), from historical avg_win if available
  AverageLoss         = per-unit risk  (|entry − stop| / entry), from historical avg_loss if available
  SlippageEstimate    = execution cost per unit (percent)
  Fees                = broker + exchange fees per unit (percent)

Confidence dampening: ev *= (0.5 + confidence / 200.0)   (keeps EV comparable across universe)
```

**Emission scale:** EV is emitted on a **0–100 percent scale** (multiplied by 100) to
remain backward-compatible with the existing frontend contract thresholds
(EV filter >5 / >8 / >10; colour bands 0/5/8). Ranking order is preserved (monotonic ×100).

### Decision outputs (Decision Intelligence)
| Decision | Condition | Action |
|----------|-----------|--------|
| `TRADE` | EV ≥ `min_ev` AND decision score ≥ threshold AND risk approved | Allocate capital |
| `REJECT` | EV < 0 OR risk blocked OR correlation breach | No capital, no order |
| `DELAY` | EV positive but below threshold OR liquidity marginal | Hold, re-evaluate next tick |
| `MONITOR` | EV unknown / insufficient data | Watch, gather evidence |

Every decision includes a `reasoning` block (evidence, formula ID, contributing factors,
conflicting evidence, confidence, history) for the ExplainabilityEngine (L16).

---

## 5. Capital Competition Engine

Current allocation is per-trade. This phase enhances it to **portfolio-wide**:

1. Enrich every risk-approved opportunity with EV (EV Engine).
2. Filter: drop negative-EV and high-correlation opportunities.
3. Sort by EV (descending).
4. Allocate capital greedily down the EV-ranked list until the portfolio capital,
   exposure ceiling, and per-sector/per-index budget are exhausted.
5. Emit `priority` (rank) and `capital` per opportunity.

**Success criteria:** highest-EV opportunities receive capital first; low/negative-EV
opportunities receive none; portfolio exposure is never breached.

---

## 6. Integration Points (enhance, not replace)

| Existing component | Enhancement |
|-------------------|-------------|
| `opportunity_allocator.py` | `rank_all` now consumes `ev_engine.compute_ev` (single owner) and sorts by EV; retains `expected_value`/`expectedValue` keys. |
| `capital_engine.py` | `allocate()` records EV/decision; new `compete()` method composes `CapitalCompetition`. |
| `OpportunitiesService` | Now projects EV/rank from the enhanced allocator (already delegates; no compute). |
| `dependencies.py` | Register `ev_engine`, `capital_competition`; wire into `capital_engine`. |
| `__init__.py` (Layer 19) | Export new modules. |

---

## 7. Migration & Compatibility Strategy

- **Backward compatible:** existing `rank_all`, `process()`, `allocate()` signatures
  unchanged; EV keys `expected_value`/`expectedValue` preserved.
- **Additive:** new modules (`ev_engine.py`, `expected_value_models.py`,
  `ev_repository.py`, `capital_competition.py`) are new files inside Layer 19.
- **Rollback:** disable EV-driven ranking by reverting `opportunity_allocator` to the
  prior formula; new modules are inert unless wired.
- **No ownership violations:** EV computed only by EV Engine; rank only by
  OpportunityAllocator; capital only by Capital Competition/Engine.

---

## 8. Future Phases (deferred — UI only, thin projections)

- Market Intelligence Situation Room (UI over L1/L3/L17)
- Portfolio Manager redesign (UI over L18)
- Learning Lab / research (UI over L14/L21)
- Backtesting Lab (UI over L21)
- AI Performance Center (UI over L10/L11/L14)
- Opportunity Ranking UI (UI over opportunities_service)
- Decision Center UI (UI over EV decision + explainability)

These become thin visualization layers over the production engines. No business logic
in the frontend.

---

## 9. Success Criteria (Phase 1)

- [x] EV becomes the single profitability metric consumed downstream.
- [x] Every opportunity is ranked by EV rather than raw confidence.
- [x] Capital allocation is portfolio-aware (not per-trade).
- [x] Existing services enhanced, not replaced.
- [x] No ownership violations across Layers 0–23.
- [x] No code outside `backend_v2/`.
- [x] Dashboard UI completely unchanged.
</content>
