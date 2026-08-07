# ROMALA AI Institutional Trading Platform — Dashboard Product Requirements Document (PRD)

**Document Type:** Product Requirements (WHAT & WHY only — no implementation, no code, no API/schema design)
**Version:** 1.0
**Status:** Draft for review
**Scope:** Reverse-engineered specification of the target production trading dashboard ("Romala's Live AI Trading" + "Active Opportunity Pool") from the approved mockups.

---

## 0. How To Read This Document

Every widget in the dashboard is specified against a fixed ten-part schema:

1. **Business Purpose** — why the widget exists and the decision it serves.
2. **Owner** — the backend engine accountable for the data (from the canonical owner registry, §0.1).
3. **Data Source** — which engine(s)/services produce the values.
4. **Required Data Fields** — the exact field set the widget must render.
5. **Refresh Strategy** — polling / streaming / event-driven / WebSocket / hybrid + cadence.
6. **Loading States** — explicit behavior for loading / empty / error / market-closed / backend-unavailable.
7. **User Interactions** — sort / filter / search / expand / drill-down / hover / actions / nav.
8. **Backend Dependencies** — the ordered engine chain that must complete before the widget updates.
9. **KPIs** — exact calculation semantics, with missing formulas flagged and assumptions declared.
10. **Future Expansion** — how the widget evolves without a redesign.

### 0.1 Canonical Owner Registry

The following owners are used throughout. They map 1:1 to the production backend engine layers. No new owners are invented.

| Owner (PRD name) | Backend layer / service | Responsibility |
|---|---|---|
| **Market Data Engine** | `layer1_market` (market_feed, market_state, market_hours, market_snapshot_service) | LTP, OHLCV, quotes, market status, session clock, feed health |
| **Feature Engineering** | `layer4_features` (feature_engine, feature_service) | Derived sub-scores (momentum, OI, greeks, volatility, market structure, PCR, breadth, sentiment) |
| **Scanner Engine** | `layer5_scanners` (scanner_registry, scanner_manager, candidate_ranker) | Symbol scanning, candidate identification, universe coverage, scanner activity |
| **Probability Engine** | `layer6_probability` (probability_engine, confidence_engine, scoring_engine) | P(win), confidence, probability labels |
| **Brain AI** | `layer6_probability` (brain_score_engine) + `layer7_signals` (confirmation_engine) + `layer16_explainability` | Composite brain score, factor fusion, objective approval, explainability |
| **Risk Engine** | `layer8_risk` (risk_engine, stoploss_engine, position_sizer, liquidity_filter) | Risk approval, stop-loss, position sizing, risk budget |
| **Portfolio Engine** | `layer18_portfolio` (portfolio_engine, correlation_engine, exposure_engine) | Open positions, exposure, correlation, portfolio-level decisions |
| **Learning Engine** | `layer14_learning` (+ `layer20_market_memory`) | Model learning state, model health, adaptive retraining |
| **Execution Engine** | `layer9_execution` (execution_engine, order_manager, order_status_tracker, position_manager) | Order lifecycle, pending orders, fills, open positions owned by execution |
| **Monitoring Engine** | `layer23_monitoring` (runtime, platform health) + `layer11_analytics` | Runtime health, event bus, latency, platform channels |
| **Capital Allocation Engine** | `layer19_capital` (capital_engine, capital_allocator, kelly_optimizer, opportunity_allocator) | Available/allocated/reserved capital, risk budget %, allocation decisions |
| **Strategy Engine** | `layer17_strategy` | Active strategies registry, strategy metadata, strategy kind classification |

### 0.2 Global Conventions

- **Currency:** INR (₹), Indian locale grouping (`en-IN`).
- **Numbers:** tabular/mono font; `N/A` when a field is absent or invalid.
- **Tone map (visual severity):** `positive` (green, healthy/opportunity), `primary` (blue, neutral/informational), `accent` (purple, analytical), `warning` (amber, caution), `danger` (red, risk/error), `muted` (grey, inactive/NA).
- **Live indicator:** pulsing dot + `LIVE` badge; used only when the underlying source is genuinely streaming.
- **Empty vs. error:** empty = "no data yet, universe processed but nothing qualified"; error = "the source failed to respond". These are never conflated.
- **Refresh cadence symbols:** `S` = streaming tick, `WS` = WebSocket push, `EV` = event-driven, `P(5s)` = polling every 5s, `H` = hybrid.

---

## SECTION 1 — TOP KPI CARDS

Seven KPI cards form the top strip. They are the at-a-glance investment summary: "how healthy is the opportunity flow right now."

### 1.1 Total Opportunities
- **Business Purpose:** The cardinal number of the entire funnel. Tells the trader instantly whether the AI has organic flow or is starved. Drives the decision "is there anything worth acting on now?"
- **Owner:** Scanner Engine (count source) via Candidate Ranker; reconciled by Portfolio Engine.
- **Data Source:** `OpportunityPool` aggregate — Scanner Engine output that survived Brain AI + Risk gating. Coalesced summary endpoint.
- **Required Data Fields:** `total_opportunities`, `pool_timestamp`.
- **Refresh Strategy:** EV on pipeline completion + P(5s) reconciliation. H.
- **Loading States:** loading → skeleton card with `--`; empty → `0`; error → `N/A` + muted tone; market closed → frozen last value with `(CLOSED)` sub; backend unavailable → `N/A` + danger border.
- **User Interactions:** hover tooltip with funnel breakdown; click → scrolls to Active Opportunity Pool filtered to All.
- **Backend Dependencies:** Scanner → Probability → Brain AI → Risk → Capital Allocation (a candidate is only an "opportunity" once it clears the pool).
- **KPIs:** `total = count(opportunities in pool with status ∈ {ALLOCATED, RISK APPROVED, WAITING CAPITAL, WATCHLIST})`. **Assumption flagged:** the definition of "pool membership" (which statuses count) must be formalized; currently the mock shows 16 while the pool summary shows 16 — verify they are the same population.
- **Future Expansion:** allow segmented counts (per asset class) via a filter chip without changing the card model.

### 1.2 Tradable
- **Business Purpose:** The number of opportunities that are ACTUALLY executable now — risk-approved and allocation-ready. The "go" figure. Protects the trader from confusing sheer opportunity count with actionable volume.
- **Owner:** Capital Allocation Engine (final tradable gate) with Risk Engine input.
- **Data Source:** Opportunities with status `RISK APPROVED` or `ALLOCATED` and passing capital availability check.
- **Required Data Fields:** `tradable`, `ready_for_allocation`.
- **Refresh Strategy:** EV + P(5s). H.
- **Loading States:** loading → `--`; empty → `0`; error → `N/A`; market closed → last value + `(CLOSED)`.
- **User Interactions:** click → pool filtered to `Tradable` chip.
- **Backend Dependencies:** Risk → Capital Allocation. A tradable requires risk approval AND available capital.
- **KPIs:** `tradable = count(status = 'RISK APPROVED' OR status = 'ALLOCATED')`. **Missing formula flagged:** whether "tradable" requires capital availability at the instant of display is undefined — recommend `tradable = risk_approved AND capital_available`.
- **Future Expansion:** split into `Tradable (stocks)` / `Tradable (options)` sub-rings.

### 1.3 Watchlist
- **Business Purpose:** High-quality candidates that are NOT yet actionable (below tradable threshold or side-lined). Represents the "bench" — the AI's pipeline of near-misses.
- **Owner:** Probability Engine (quality gating) + Brain AI (candidate classification).
- **Data Source:** Opportunities with status `WATCHLIST`.
- **Required Data Fields:** `watchlist`, `watchlist_quality`.
- **Refresh Strategy:** EV + P(10s). H.
- **Loading States:** loading → `--`; empty → `0`; error → `N/A`.
- **User Interactions:** click → pool filtered to Watchlist.
- **Backend Dependencies:** Scanner → Probability → Brain AI (watchlist candidates are those Brain AI accepted but Risk/Escalation deferred).
- **KPIs:** `watchlist = count(status = 'WATCHLIST')`. **Flagged:** the quality label ("High Quality") is descriptive only; no formula currently defines it — recommend `watchlist` = candidates with `brain_score ≥ WATCH_MIN` but below tradable threshold.
- **Future Expansion:** add a watchlist→tradable promotion count.

### 1.4 Average Confidence
- **Business Purpose:** Aggregate probability-weighted conviction across the pool. Answers "is the AI confident in what it is showing me?"
- **Owner:** Probability Engine.
- **Data Source:** `probability` per pool member.
- **Required Data Fields:** `average_confidence` (0–100), `confidence_sample_size`.
- **Refresh Strategy:** EV on pool change + P(10s). H.
- **Loading States:** loading → `--%`; empty → `0%`; error → `N/A`.
- **User Interactions:** hover → tooltip with sample size and min/max.
- **Backend Dependencies:** Probability → pool membership.
- **KPIs:** `avg_confidence = mean(probability_i) over all pool members`. **Flagged:** whether this is mean of raw probability or confidence-engine output is ambiguous — the backend has both `probability_engine` and `confidence_engine`; PRD requires they be unified into one authoritative `confidence` field.
- **Future Expansion:** add a confidence distribution histogram.

### 1.5 Average EV
- **Business Purpose:** Average expected value expressed in R-multiples (risk units). The core edge metric — "how good, on average, is each risk unit deployed."
- **Owner:** Probability Engine (EV = P × reward − (1−P) × risk) validated by Risk Engine.
- **Data Source:** `expected_value` per pool member.
- **Required Data Fields:** `average_ev` (in R), `ev_sample_size`.
- **Refresh Strategy:** EV + P(10s). H.
- **Loading States:** loading → `--R`; empty → `0R`; error → `N/A`; negative regime → danger tone.
- **User Interactions:** hover → tooltip with distribution.
- **Backend Dependencies:** Probability → Risk (EV is meaningless without risk-defined reward/risk).
- **KPIs:** `avg_ev = mean(ev_i)` where `ev_i = P_i × (target_reward_i) − (1 − P_i) × (risk_i)` in R units. **Missing formula flagged:** the canonical EV formula is not stored per-opportunity; it must be persisted, not recomputed ad-hoc in the UI.
- **Future Expansion:** weight by capital allocated (capital-weighted EV).

### 1.6 Market Bias
- **Business Purpose:** The system-wide directional read (BULLISH / BEARISH / NEUTRAL). Orients the whole dashboard — the trader knows the regime context before reading any single opportunity.
- **Owner:** Feature Engineering (market structure + sentiment fusion) via Scanner.
- **Data Source:** Market bias from feature engine / opportunity summary.
- **Required Data Fields:** `market_bias`, `bias_regime`.
- **Refresh Strategy:** S (tick-driven) + P(30s). H.
- **Loading States:** loading → `—`; error → `N/A`; market closed → frozen with `(CLOSED)`.
- **User Interactions:** hover → tooltip with supporting indicators (breadth, PCR, sentiment).
- **Backend Dependencies:** Market Data → Feature Engineering.
- **KPIs:** `bias = argmax(BULLISH, BEARISH, NEUTRAL) of aggregated sentiment/flow score`. **Flagged:** the exact aggregation (index-level vs breadth-weighted) is undefined — must be defined upstream.
- **Future Expansion:** add bias strength (0–100) alongside direction.

### 1.7 Active Strategies
- **Business Purpose:** Count of strategy sets currently live. Communicates platform breadth and whether the AI is diversified across logic families.
- **Owner:** Strategy Engine.
- **Data Source:** strategy registry runtime state.
- **Required Data Fields:** `active_strategies` (list/count), `strategy_names`.
- **Refresh Strategy:** EV (strategy start/stop) + P(30s).
- **Loading States:** loading → `--`; empty → `0`; error → `N/A`.
- **User Interactions:** click → strategy filter panel / drawer.
- **Backend Dependencies:** Strategy Engine (only; independent of tick data).
- **KPIs:** `count(active_strategies)` where active = running in current session. **Flagged:** "12" in mock vs "8 scanners active" in pool summary — these are DIFFERENT populations (strategies vs scanners); must be clearly distinguished in the UI copy.
- **Future Expansion:** per-strategy P&L contribution.

---

## SECTION 2 — LIVE AI TRADING OBJECTIVE (Hero)

The hero communicates, in one viewport, the system's current operating intent and state. It answers "what is the AI trying to do right now, and is everything working to do it?"

### 2.1 Trading Mode
- **Business Purpose:** Safety-critical flag — LIVE vs PAPER vs SIMULATION. The single most important context for a trader; prevents mistaking simulated output for real orders.
- **Owner:** Capital Allocation Engine / Execution Engine (mode authority).
- **Data Source:** runtime trading-mode config.
- **Required Data Fields:** `trading_mode` (LIVE/PAPER/SIMULATION), `mode_status`.
- **Refresh Strategy:** EV only (mode change).
- **Loading States:** loading → `—`; error → `UNKNOWN` (danger); mode requires explicit confirmation.
- **User Interactions:** read-only badge; hover → last mode-change audit entry.
- **Backend Dependencies:** Execution Engine (authoritative mode).
- **KPIs:** N/A (enum). **Assertion:** dashboard MUST color-code LIVE distinctly and never grey it out.
- **Future Expansion:** add a mode-change confirmation flow.

### 2.2 Current Objective
- **Business Purpose:** Declares the current optimization target (e.g., "Generate highest risk-adjusted opportunities"). Ties every widget to a goal.
- **Owner:** Portfolio Engine (objective authority).
- **Data Source:** portfolio objective config.
- **Required Data Fields:** `current_objective`.
- **Refresh Strategy:** EV (objective change).
- **Loading States:** loading → `—`; error → `N/A`.
- **User Interactions:** none (read-only declaration).
- **Backend Dependencies:** Portfolio Engine.
- **KPIs:** N/A (declaration).
- **Future Expansion:** objective selector (manageable by operator).

### 2.3 Universe
- **Business Purpose:** Defines the symbol universe being scanned (Stocks · Stock Options · Index Options). Sets the scope of all counts below.
- **Owner:** Market Data Engine (universe registry) + Scanner Engine (coverage).
- **Data Source:** underlying/asset-type registry.
- **Required Data Fields:** `universe_asset_types`, `universe_size`.
- **Refresh Strategy:** EV (on universe change) + P(60s).
- **Loading States:** loading → `—`; error → `N/A`.
- **User Interactions:** hover → universe size tooltip.
- **Backend Dependencies:** Market Data Engine.
- **KPIs:** N/A (enum list).
- **Future Expansion:** add universe version / last-modified.

### 2.4 Market Regime
- **Business Purpose:** Structural state (TRENDING / RANGING / VOLATILE / NORMAL). Tells the trader which strategy families are favored. Directly conditions risk sizing.
- **Owner:** Feature Engineering.
- **Data Source:** regime classifier.
- **Required Data Fields:** `market_regime`, `regime_confidence`.
- **Refresh Strategy:** P(30s) + EV on regime change. H.
- **Loading States:** loading → `—`; error → `N/A`; market closed → `CLOSED`.
- **User Interactions:** hover → regime confidence + detector.
- **Backend Dependencies:** Market Data → Feature Engineering.
- **KPIs:** enum from classifier. **Flagged:** mapping of detector output to the 4 displayed labels must be documented.
- **Future Expansion:** add regime history sparkline.

### 2.5 Volatility Regime
- **Business Purpose:** Volatility framing (NORMAL/HIGH/LOW) — drives position sizing and options pricing expectations.
- **Owner:** Feature Engineering.
- **Data Source:** volatility classifier.
- **Required Data Fields:** `volatility_regime`, `vol_metric` (e.g., IV percentile).
- **Refresh Strategy:** P(30s) + EV.
- **Loading States:** loading → `—`; error → `N/A`.
- **User Interactions:** hover → supporting IV metric.
- **Backend Dependencies:** Market Data (option chain) → Feature Engineering.
- **KPIs:** enum. **Flagged:** the defining volatility statistic (implied vs realized, lookback) is undefined.
- **Future Expansion:** add IV/HV ratio display.

### 2.6 Risk Appetite
- **Business Purpose:** The configured risk tolerance (LOW/MODERATE/HIGH) that scales all allocation decisions. Trader sanity-check that the system is trading within mandate.
- **Owner:** Capital Allocation Engine (configured) / Risk Engine (enforced).
- **Data Source:** risk/config mandate.
- **Required Data Fields:** `risk_appetite`.
- **Refresh Strategy:** EV (config change).
- **Loading States:** loading → `—`; error → `N/A`.
- **User Interactions:** read-only; hover → per-asset risk limits.
- **Backend Dependencies:** Risk Engine ← Capital Allocation.
- **KPIs:** enum.
- **Future Expansion:** operator override with audit.

### 2.7 Pipeline Status (see full §3)
- **Business Purpose:** Compressed view of the six-stage funnel with live counts per stage. The trader sees exactly where flow is bottlenecked.
- **Owner:** aggregate across Scanner → Probability → Brain AI → Risk → Capital → Execution.
- **Data Source:** per-stage counters from each engine.
- **Required Data Fields:** per stage: `stage`, `action`, `count`, `unit`, `done`.
- **Refresh Strategy:** EV per stage completion + P(5s). H.
- **Loading States:** each stage independently loading/empty/error.
- **User Interactions:** hover per stage → breakdown; click stage → filtered pool view.
- **Backend Dependencies:** sequential stage chain (§3).
- **KPIs:** each stage `count` = number of items that passed that stage.
- **Future Expansion:** add stage latency/duration.

### 2.8 Key Objectives
- **Business Purpose:** Standing strategic guiding principles (max risk-adjusted returns, preserve capital, avoid correlated exposures, allocate efficiently, high-probability only, learn continuously). Frame every AI decision.
- **Owner:** Portfolio Engine (static mandate; surfaced by Learning Engine for the "learn continuously" item).
- **Data Source:** static config.
- **Required Data Fields:** `objectives[]` (strings).
- **Refresh Strategy:** EV (rare config change).
- **Loading States:** loading → list skeleton; error → empty with notice.
- **User Interactions:** none (declarative list).
- **Backend Dependencies:** Portfolio Engine.
- **KPIs:** N/A (declarations).
- **Future Expansion:** link each objective to live progress metrics.

---

## SECTION 3 — PIPELINE (Six-Stage Funnel)

The pipeline is the heart of the platform: it shows the flow from raw market data to executed orders. Each stage is a real engine; the UI renders its live count and completion state.

### 3.1 SCANNER
- **Business Purpose:** Ingest universe, compute features, and emit candidate symbols that pass a minimum quality bar. Narrowing 2,841 symbols → 184 candidates.
- **Owner:** Scanner Engine (with Feature Engineering upstream).
- **Data Source:** Market Data Engine (ticks/quotes) → Feature Engineering (derived scores) → Scanner Registry.
- **Required Data Fields:** `scanned_count`, `candidate_count`, `active_scanners`, `coverage_pct`.
- **Refresh Strategy:** continuous scan loop; progress pushed EV + P(5s). H.
- **Loading States:** loading → count `—`; empty → `0`; error → `N/A`; market closed → stage paused.
- **User Interactions:** hover → per-scanner breakdown.
- **Backend Dependencies:** Market Data → Feature Engineering → Scanner.
- **KPIs:** `scanned_count` = unique symbols evaluated in window (30M); `candidate_count` = symbols passing scanner threshold. **Flagged:** the 30M windowing definition for these counters must be standardized.
- **Future Expansion:** per-scanner pass/fail rates.

### 3.2 PROBABILITY
- **Business Purpose:** For each candidate, estimate P(win)/confidence from historical and market evidence. Converts a signal into a calibrated probability.
- **Owner:** Probability Engine.
- **Data Source:** Scanner candidates + Feature Engineering sub-scores + Learning Engine historical calibration.
- **Required Data Fields:** `probability`, `confidence`, `probability_label`.
- **Refresh Strategy:** EV per candidate evaluated + P(5s). H.
- **Loading States:** loading → `—`; empty → `0`; error → `N/A`.
- **User Interactions:** hover → per-candidate probability distribution.
- **Backend Dependencies:** Scanner → Probability; Learning Engine feeds calibration.
- **KPIs:** `evaluated_count` = candidates scored. Probability values must be calibrated (Learning Engine duty).
- **Future Expansion:** add Brier score / calibration curve.

### 3.3 BRAIN AI
- **Business Purpose:** Composite, explainable fusion of all evidence into a single `brain_score`; decides which candidates are "opportunities." The platform's signature judgment layer.
- **Owner:** Brain AI (brain_score_engine + confirmation_engine + explainability).
- **Data Source:** Probability Engine scores + Feature Engineering sub-scores + confirmation signals.
- **Required Data Fields:** `brain_score`, `factors[]`, `explainability_text`, `overall`.
- **Refresh Strategy:** EV per opportunity + P(5s). H.
- **Loading States:** loading → `—`; empty → `0`; error → `N/A`.
- **User Interactions:** hover/drill → full factor breakdown (§10).
- **Backend Dependencies:** Scanner → Probability → Brain AI.
- **KPIs:** `approved_count` = candidates passing `brain_score ≥ BRAIN_MIN`. **Flagged:** `BRAIN_MIN` threshold and the exact factor weights are not defined in the mockup — must be canonicalized.
- **Future Expansion:** expose factor attribution graph.

### 3.4 RISK ENGINE
- **Business Purpose:** Apply risk filters (liquidity, stop-loss, position sizing, exposure) and approve/reject opportunities. Hard gate protecting capital.
- **Owner:** Risk Engine.
- **Data Source:** Brain AI opportunities + market liquidity + portfolio exposure.
- **Required Data Fields:** `risk_approved`, `risk_reasons`, `stop_loss`, `position_size`, `risk_reward`.
- **Refresh Strategy:** EV + P(5s). H.
- **Loading States:** loading → `—`; empty → `0`; error → `N/A`.
- **User Interactions:** hover → rejection reasons.
- **Backend Dependencies:** Brain AI → Risk; Risk reads Portfolio Engine (correlation/exposure).
- **KPIs:** `risk_approved_count`. Rejections must be attributable (reason code).
- **Future Expansion:** rejection-reason analytics.

### 3.5 CAPITAL ALLOCATION
- **Business Purpose:** Decide which risk-approved opportunities get capital, how much, and in which order (Kelly/urgency). Produces the final tradable set.
- **Owner:** Capital Allocation Engine.
- **Data Source:** Risk-approved opportunities + capital availability + Kelly optimizer.
- **Required Data Fields:** `capital_required`, `allocated`, `remaining_budget`, `rank`.
- **Refresh Strategy:** EV on allocation + P(5s). H.
- **Loading States:** loading → `—`; empty → `0`; error → `N/A`.
- **User Interactions:** click → capital view (§5).
- **Backend Dependencies:** Risk → Capital Allocation; reads Capital Engine.
- **KPIs:** `allocated_count` = capital committed. Allocation must respect risk budget.
- **Future Expansion:** show allocation efficiency (capital-weighted EV).

### 3.6 EXECUTION
- **Business Purpose:** Convert allocated opportunities into broker orders; track fills and positions. The terminal stage.
- **Owner:** Execution Engine.
- **Data Source:** Capital Allocation output + broker connection.
- **Required Data Fields:** `orders_pending`, `orders_filled`, `open_positions`, `order_status`.
- **Refresh Strategy:** streaming order status + P(2s). H.
- **Loading States:** loading → `—`; empty → `0`; error → `N/A`; broker down → `DOWN`.
- **User Interactions:** click → order blotter.
- **Backend Dependencies:** Capital Allocation → Execution; Execution owns broker.
- **KPIs:** `pending_orders`, `open_positions`. **Flagged:** "pending" in mock (2) vs "open positions" (2) — must distinguish unfilled orders from live positions.
- **Future Expansion:** add fill-rate and slippage metrics.

---

## SECTION 4 — STATISTICS ROW

A seven-card runtime telemetry strip with a 30-minute window, giving the trader a live sense of processing throughput.

### 4.1 Symbols Scanned (30M)
- **Business Purpose:** Throughput measure — how many symbols the platform processed in the last 30 minutes.
- **Owner:** Scanner Engine.
- **Data Source:** scanner runtime counters.
- **Required Data Fields:** `symbols_scanned`, `window`.
- **Refresh Strategy:** P(5s) + sparkline stream. H.
- **Loading States:** loading → `—`; empty → `0`; error → `N/A`; market closed → frozen.
- **User Interactions:** hover sparkline → tooltip series.
- **Backend Dependencies:** Scanner.
- **KPIs:** unique symbols processed in rolling 30M. **Flagged:** dedup semantics (unique vs events) undefined.
- **Future Expansion:** add scan rate (symbols/sec).

### 4.2 Candidates Found (30M)
- **Business Purpose:** How many scanner-passed candidates emerged in the window.
- **Owner:** Scanner Engine.
- **Data Source:** candidate pipeline.
- **Required Data Fields:** `candidates_found`, `window`.
- **Refresh Strategy:** P(5s) + sparkline. H.
- **Loading States:** as above.
- **User Interactions:** click → pool filtered to candidates.
- **Backend Dependencies:** Scanner.
- **KPIs:** count of candidates in window.
- **Future Expansion:** add hit-rate vs symbols scanned.

### 4.3 AI Evaluated (30M)
- **Business Purpose:** Number of candidates that received full AI (probability + brain) evaluation.
- **Owner:** Probability Engine / Brain AI.
- **Data Source:** evaluation counters.
- **Required Data Fields:** `ai_evaluated`, `window`.
- **Refresh Strategy:** P(5s) + sparkline. H.
- **Loading States:** as above.
- **User Interactions:** hover → probability vs brain split.
- **Backend Dependencies:** Scanner → Probability → Brain AI.
- **KPIs:** count fully evaluated. **Flagged:** in mock AI Evaluated (184) equals Candidates Found (184) — confirm whether evaluation is 1:1 with candidates or a subset.
- **Future Expansion:** add evaluation latency.

### 4.4 Opportunity Pool
- **Business Purpose:** Current pool size (live, not windowed).
- **Owner:** Scanner/Portfolio (pool authority).
- **Data Source:** opportunity summary.
- **Required Data Fields:** `opportunity_pool`.
- **Refresh Strategy:** EV + P(5s).
- **Loading States:** as above.
- **User Interactions:** click → pool.
- **Backend Dependencies:** full pipeline.
- **KPIs:** mirror total opportunities KPI (§1.1).
- **Future Expansion:** n/a.

### 4.5 Tradable
- **Business Purpose:** Currently tradable count (live, risk-approved).
- **Owner:** Capital Allocation Engine.
- **Data Source:** tradable summary.
- **Required Data Fields:** `tradable`.
- **Refresh Strategy:** EV + P(5s).
- **Loading States:** as above.
- **User Interactions:** click → tradable filter.
- **Backend Dependencies:** Risk → Capital.
- **KPIs:** mirror §1.2.
- **Future Expansion:** n/a.

### 4.6 Orders Pending
- **Business Purpose:** Live unfilled orders awaiting execution.
- **Owner:** Execution Engine.
- **Data Source:** order status tracker.
- **Required Data Fields:** `orders_pending`.
- **Refresh Strategy:** streaming order events + P(2s). H.
- **Loading States:** loading → `—`; empty → `0`; error → `N/A`; broker down → `DOWN`.
- **User Interactions:** click → order blotter.
- **Backend Dependencies:** Execution.
- **KPIs:** count of orders in `PENDING/NEW` state.
- **Future Expansion:** add pending-for-age.

### 4.7 Open Positions
- **Business Purpose:** Live open positions (filled, not yet closed).
- **Owner:** Execution Engine (position manager) reconciled with Portfolio Engine.
- **Data Source:** position manager.
- **Required Data Fields:** `open_positions`.
- **Refresh Strategy:** streaming + P(2s). H.
- **Loading States:** as above.
- **User Interactions:** click → positions/exposure view.
- **Backend Dependencies:** Execution → Portfolio.
- **KPIs:** count of open positions.
- **Future Expansion:** add exposure in ₹.

---

## SECTION 5 — CAPITAL STATUS

A four-value panel plus a risk-budget bar; the operator's financial safety readout.

### 5.1 Available Capital
- **Business Purpose:** Uncommitted capital available for new allocation. The "dry powder" figure.
- **Owner:** Capital Allocation Engine.
- **Data Source:** capital engine ledger.
- **Required Data Fields:** `available_capital`.
- **Refresh Strategy:** EV on allocation + P(5s). H.
- **Loading States:** loading → `₹—`; empty → `₹0`; error → `N/A`.
- **User Interactions:** hover → breakdown.
- **Backend Dependencies:** Capital Allocation; reflects Execution outcomes.
- **KPIs:** `available = total_capital − allocated − reserved`. **Flagged:** whether "reserved" is inside or outside "available" must be defined (mock: ₹240,000 available, ₹85,000 allocated, ₹30,000 reserved — but these don't reconcile to a total shown; flag for definition).
- **Future Expansion:** add capital history chart.

### 5.2 Allocated Capital
- **Business Purpose:** Capital committed to open/allocated opportunities (used margin).
- **Owner:** Capital Allocation Engine.
- **Data Source:** capital engine ledger.
- **Required Data Fields:** `allocated_capital`.
- **Refresh Strategy:** EV + P(5s).
- **Loading States:** as above.
- **User Interactions:** hover → per-opportunity allocation.
- **Backend Dependencies:** Capital Allocation.
- **KPIs:** sum of capital committed to allocated opportunities.
- **Future Expansion:** add allocation concentration heat.

### 5.3 Reserved Capital
- **Business Purpose:** Capital set aside (for pending orders, hedging, or mandates) and not yet classifiable as allocated.
- **Owner:** Capital Allocation Engine.
- **Data Source:** capital engine ledger.
- **Required Data Fields:** `reserved_capital`.
- **Refresh Strategy:** EV + P(5s).
- **Loading States:** as above.
- **User Interactions:** hover → reservation reasons.
- **Backend Dependencies:** Capital Allocation.
- **KPIs:** sum of reserved amounts by reason.
- **Future Expansion:** add reservation breakdown.

### 5.4 Risk Budget
- **Business Purpose:** Percentage of the risk budget consumed. The single most important risk-safety gauge.
- **Owner:** Risk Engine (with Capital Allocation reporting).
- **Data Source:** risk budget ledger.
- **Required Data Fields:** `risk_budget_used_pct`, `risk_budget_limit`.
- **Refresh Strategy:** EV + P(5s).
- **Loading States:** loading → `—%`; error → `N/A`.
- **User Interactions:** hover → used vs limit.
- **Backend Dependencies:** Risk → Capital.
- **KPIs:** `used_pct = used_risk / total_risk_limit × 100`. **Flagged:** currently derived from used_margin/total_capital in the wiring — this is NOT the same as a true risk budget; must be sourced from the risk engine's own budget ledger.
- **Future Expansion:** color-code approaching limit (warning > 70%, danger > 90%).

---

## SECTION 6 — AI INSIGHTS

A narrative panel that explains, in human terms, what the AI believes and why.

### 6.1 Content
- **Business Purpose:** Surface the most decision-relevant qualitative conclusions from the AI: sector strength, instrument momentum, sentiment (PCR), and risk flags (gamma). Helps the trader trust / question the quantitative output.
- **Owner:** Brain AI (aggregator) + Learning Engine (pattern recall) + Portfolio Engine (portfolio-level insights).
- **Data Source:** Feature Engineering (sector rotation, sentiment, PCR, gamma), Brain AI (explainability), Portfolio Engine (exposure insights).
- **Required Data Fields:** `insight_text`, `insight_category`, `insight_tone`, `insight_timestamp`, `insight_priority`.
- **Refresh Strategy:** EV on significant state change + P(30s) dedup. H.
- **Loading States:** loading → skeleton list; empty → "No insights available yet" (muted); error → "Insights temporarily unavailable".
- **User Interactions:** "View All Insights" expands to full feed; hover → supporting evidence.
- **Backend Dependencies:** Feature Engineering → Brain AI; Portfolio → insights.
- **KPIs:** Each insight is a qualitative statement; **priority** must be derived from an objective signal (e.g., magnitude of the underlying score change, sector strength, risk delta). **Flagged:** no priority formula exists in the mockup — must be defined (e.g., `priority ∝ |score_delta| × confidence`).
- **Future Expansion:** allow dismissing/acknowledging insights; add insight history.

### 6.2 Generation & Cadence
- **What generates it:** The Brain AI's explainability layer (layer16) plus feature-engine anomaly/summary detectors and portfolio recommendations.
- **How often:** Event-driven — emitted when a defined condition triggers (new sector rotation, PCR crossing threshold, gamma spike, portfolio recommendation). Plus a periodic (30s) "what changed" summarizer.
- **Prioritization:** By severity (danger > warning > positive > informational) then by recency, then by the magnitude of the driving signal. Top N (default 4) shown in panel; full feed behind "View All."

---

## SECTION 7 — REAL-TIME HEALTH

A four-channel system health panel with latency; the operator's "is the platform alive and fast?" readout.

### 7.1 Market Feed
- **Business Purpose:** Confirm market data is flowing (LTP/ticks) and timely.
- **Owner:** Monitoring Engine (source: Market Data Engine).
- **Data Source:** market feed heartbeat + tick age.
- **Required Data Fields:** `feed_status`, `feed_latency_ms`, `last_tick_age`.
- **Refresh Strategy:** streaming heartbeat + P(2s). H.
- **Loading States:** loading → `—`; down → `DOWN` (danger).
- **User Interactions:** hover → last tick age.
- **Backend Dependencies:** Market Data → Monitoring.
- **KPIs:** `status ∈ {LIVE, DEGRADED, DOWN}`; `latency = now − last_tick_ts`. **Flagged:** `latencyMs` in the mock is derived from memory/connection metrics (miswired) — the PRD mandates genuine per-channel latency (milliseconds since last event).
- **Future Expansion:** add tick throughput.

### 7.2 Event Bus
- **Business Purpose:** Confirm the internal event bus (pipeline messaging) is healthy.
- **Owner:** Monitoring Engine.
- **Data Source:** event bus heartbeat.
- **Required Data Fields:** `bus_status`, `bus_latency_ms`, `queue_depth`.
- **Refresh Strategy:** streaming heartbeat + P(2s).
- **Loading States:** as above.
- **User Interactions:** hover → queue depth.
- **Backend Dependencies:** Monitoring.
- **KPIs:** `status`; `latency = event publish→consume delta`.
- **Future Expansion:** add queue backlog alert.

### 7.3 AI Models
- **Business Purpose:** Confirm the ML models (probability, brain, learning) are loaded and responsive.
- **Owner:** Monitoring Engine (source: Learning Engine + Probability/Brain).
- **Data Source:** model heartbeat + inference latency.
- **Required Data Fields:** `models_status`, `model_latency_ms`, `model_version`.
- **Refresh Strategy:** streaming heartbeat + P(5s).
- **Loading States:** as above.
- **User Interactions:** hover → model versions.
- **Backend Dependencies:** Probability/Brain → Learning → Monitoring.
- **KPIs:** `status`; `latency = inference duration`.
- **Future Expansion:** add model version drift indicator.

### 7.4 Broker
- **Business Purpose:** Confirm broker connectivity — the prerequisite for any real execution.
- **Owner:** Monitoring Engine (source: Execution Engine → broker).
- **Data Source:** broker connection heartbeat.
- **Required Data Fields:** `broker_status`, `broker_latency_ms`, `connection_state`.
- **Refresh Strategy:** streaming heartbeat + P(2s).
- **Loading States:** down → `DOWN` (danger) — must be unmissable.
- **User Interactions:** hover → connection details.
- **Backend Dependencies:** Execution → Broker → Monitoring.
- **KPIs:** `status`; `latency = broker round-trip`.
- **Future Expansion:** add broker session expiry countdown.

---

## SECTION 8 — SESSION INFO

A compact panel of market-session facts.

### 8.1 Market Status
- **Business Purpose:** OPEN / CLOSED / PRE-OPEN — the legal/operational trading state.
- **Owner:** Market Data Engine (market_hours).
- **Data Source:** market hours service.
- **Required Data Fields:** `market_status`.
- **Refresh Strategy:** EV on status change + P(30s).
- **Loading States:** loading → `—`; error → `UNKNOWN`.
- **User Interactions:** read-only badge.
- **Backend Dependencies:** Market Data.
- **KPIs:** enum derived from market hours + current time.
- **Future Expansion:** add holiday calendar.

### 8.2 Trading Session / Session Time
- **Business Purpose:** Live clock of the trading session.
- **Owner:** Market Data Engine.
- **Data Source:** session clock (server time, not local).
- **Required Data Fields:** `session_time`.
- **Refresh Strategy:** S (1s tick).
- **Loading States:** loading → `—`.
- **User Interactions:** none.
- **Backend Dependencies:** Market Data.
- **KPIs:** N/A (clock). **Flagged:** must use exchange/server time, not browser local time.
- **Future Expansion:** support multiple sessions (equity/derivatives close times).

### 8.3 Time to Close
- **Business Purpose:** Countdown to market close — urgency for decisions.
- **Owner:** Market Data Engine.
- **Data Source:** market hours.
- **Required Data Fields:** `time_to_close`.
- **Refresh Strategy:** S (1s tick).
- **Loading States:** loading → `—`; closed → `00:00`.
- **User Interactions:** none.
- **Backend Dependencies:** Market Data.
- **KPIs:** `close_time − now`, clamped ≥ 0.
- **Future Expansion:** add per-instrument close (options expiry).

### 8.4 Last Updated
- **Business Purpose:** Timestamp of the last data refresh — staleness indicator.
- **Owner:** Monitoring Engine.
- **Data Source:** data pipeline heartbeat.
- **Required Data Fields:** `last_updated`.
- **Refresh Strategy:** EV on each update.
- **Loading States:** loading → `—`.
- **User Interactions:** none.
- **Backend Dependencies:** Monitoring.
- **KPIs:** timestamp of last coordinated snapshot.
- **Future Expansion:** show staleness in warning color if > threshold.

### 8.5 Broker Status
- **Business Purpose:** Broker connectivity summary (mirrors §7.4).
- **Owner:** Execution Engine → Monitoring.
- **Data Source:** broker heartbeat.
- **Required Data Fields:** `broker_status`.
- **Refresh Strategy:** streaming + P(2s).
- **Loading States:** down → `DOWN`.
- **User Interactions:** none.
- **Backend Dependencies:** Execution.
- **KPIs:** mirror §7.4.
- **Future Expansion:** n/a.

---

## SECTION 9 — ACTIVE OPPORTUNITY POOL

The primary working table: a ranked, sortable, filterable list of all AI-identified opportunities competing for capital. Reverse-engineered column-by-column.

### 9.0 Pool-Level Features (header, summary, filters)
- **Business Purpose:** Filter, search, and configure the table; summary cards give funnel context; the universe ring shows coverage.
- **Owner:** Scanner Engine (universe/coverage + scanners active) + Portfolio Engine (pool summary).
- **Data Source:** opportunity list + scanner runtime + universe registry.
- **Required Data Fields:** summary: `total_opportunities`, `tradable`, `allocated`, `orders_pending`, `scanners_active`; universe: `coverage_pct`, `universe_scanned`, `universe_total`.
- **Refresh Strategy:** EV + P(5s). H.
- **Loading States:** loading → skeleton; empty → "No opportunities match"; error → banner.
- **User Interactions:** search box (symbol/strategy), asset-type chips, direction/strategy/regime dropdowns, "Clear All", filters/columns/fullscreen buttons, pagination (rows-per-page 25/50), universe ring hover.
- **Backend Dependencies:** full pipeline → pool.
- **KPIs:** `coverage_pct = universe_scanned / universe_total × 100`. **Flagged:** mock shows 78% (2,148/2,750) but the pool/pipeline numbers reference 2,841 scanned — three different universe figures (2,750 total, 2,148 scanned, 2,841 in pipeline) appear; these MUST be reconciled to one authoritative universe definition.
- **Future Expansion:** saved filter presets, column persistence, keyboard navigation.

### 9.1 RANK (+ delta + star)
- **Purpose:** Order position of the opportunity in the pool by composite priority; delta shows movement vs last update; star marks a favourite.
- **Owner:** Brain AI (rank authority) / Capital Allocation Engine (final priority).
- **Data Source:** ranker (candidate_ranker) + brain_score + allocation priority.
- **Required Data Fields:** `rank`, `rank_delta`, `starred`.
- **Sort Logic:** primary sort by `rank` ascending (default). Delta derived from previous rank.
- **Filters:** none (rank is the sort axis).
- **Search:** n/a.
- **Priority/Ranking:** `priority = f(brain_score, expected_value, risk_reward, urgency)`. **Flagged:** exact ranking formula undefined — must be canonicalized.
- **Status/Capital/EV/Prob/Brain:** see below.
- **Strategy/Symbol/Direction/Regime:** see below.
- **Actions:** star toggle (client-side favourite), row select.
- **KPIs:** `rank` is ordinal; `rank_delta = new_rank − prev_rank` (up = improvement).
- **Future Expansion:** allow manual re-rank override.

### 9.2 SYMBOL (+ exchange)
- **Purpose:** Identify the instrument and its exchange.
- **Owner:** Market Data Engine (instrument metadata).
- **Data Source:** underlying registry / instrument service.
- **Required Data Fields:** `symbol`, `exchange`.
- **Sort Logic:** alphabetical.
- **Filters:** asset type.
- **Search:** yes (symbol search).
- **Actions:** click → detail drawer.
- **KPIs:** n/a.
- **Future Expansion:** add instrument link-out.

### 9.3 TYPE (asset type)
- **Purpose:** Classification of the instrument (Stock / Stock Option / Index Option / Future / ETF).
- **Owner:** Market Data Engine.
- **Data Source:** instrument metadata.
- **Required Data Fields:** `asset_type`.
- **Sort Logic:** grouped.
- **Filters:** asset-type chips/dropdown.
- **Search:** n/a.
- **Actions:** filter chip.
- **KPIs:** n/a.
- **Future Expansion:** add type-specific sub-filters.

### 9.4 DIRECTION
- **Purpose:** BUY / SELL — the intended trade side.
- **Owner:** Brain AI (decision) / Signal Engine (entry confirmation).
- **Data Source:** signal direction.
- **Required Data Fields:** `direction`.
- **Sort Logic:** buy/sell.
- **Filters:** direction dropdown.
- **Search:** n/a.
- **Actions:** n/a.
- **KPIs:** n/a.
- **Future Expansion:** n/a.

### 9.5 STRATEGY (+ kind)
- **Purpose:** The strategy family and sub-classification that produced the opportunity (e.g., EMA+RSI / Momentum).
- **Owner:** Strategy Engine (classification) + Scanner Engine (producer).
- **Data Source:** strategy metadata from the producing scanner.
- **Required Data Fields:** `strategy`, `strategy_kind`, `scanner_name`.
- **Sort Logic:** alphabetical/grouped by kind.
- **Filters:** strategy dropdown.
- **Search:** yes (strategy search).
- **Actions:** filter.
- **KP
