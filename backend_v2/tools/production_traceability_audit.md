# Production Traceability Audit Report
## Generated: Pre-LIVE Trading Verification
### Objective: Verify dashboard_v2 uses the EXACT production AI model

---

## TASK 1: Complete Decision Pipeline Trace

```
Market Feed (Layer 1)
  └── backend_v2/layer1_market/market_feed.py :: WebsocketManager
  └── backend_v2/layer1_market/market_cache.py :: market_cache
  ↓ (FEATURE_VECTOR_UPDATED_EVENT)

Option Chain Builder (Layer 3)
  └── backend_v2/layer3_optionchain/chain_builder.py :: ChainBuilder
  └── backend_v2/layer3_optionchain/option_chain_manager.py :: OptionChainManager
  └── backend_v2/layer3_optionchain/pcr_engine.py :: PcrEngine
  └── backend_v2/layer3_optionchain/greeks_engine.py :: GreeksEngine
  ↓

Feature Engineering (Layer 4)
  └── backend_v2/layer4_features/feature_engine.py :: FeatureEngine
  └── backend_v2/layer4_features/feature_service.py :: FeatureEngineeringService
  └── backend_v2/layer4_features/feature_manager.py :: feature_manager
  ↓ (FEATURE_VECTOR_UPDATED_EVENT)

Scanner Layer (Layer 5)
  └── backend_v2/layer5_scanners/scanner_manager.py :: ScannerManager
  └── backend_v2/layer5_scanners/scanner_registry.py :: ScannerRegistry
  └── backend_v2/layer5_scanners/candidate_ranker.py :: CandidateRanker
  ↓ (SCANNER_CANDIDATE_EVENT)

Probability Engine (Layer 6)
  └── backend_v2/layer6_probability/probability_engine.py :: ProbabilityEngine
  └── backend_v2/layer6_probability/probability_manager.py :: ProbabilityManager
  └── backend_v2/layer6_probability/scoring_engine.py :: ScoringEngine
  └── backend_v2/layer6_probability/confidence_engine.py :: ConfidenceEngine
  └── backend_v2/layer6_probability/probability_registry.py :: ProbabilityRegistry
  ↓ (PROBABILITY_UPDATED_EVENT)

Signal Generator (Layer 7)
  └── backend_v2/layer7_signals/signal_engine.py :: SignalEngine
  └── backend_v2/layer7_signals/signal_manager.py :: SignalManager
  └── backend_v2/layer7_signals/entry_signal.py :: EntrySignal
  └── backend_v2/layer7_signals/exit_signal.py :: ExitSignal
  └── backend_v2/layer7_signals/risk_filter.py :: RiskFilter
  └── backend_v2/layer7_signals/confirmation_engine.py :: ConfirmationEngine
  ↓ (SIGNAL_GENERATED_EVENT)

Risk Engine (Layer 8)
  └── backend_v2/layer8_risk/risk_engine.py :: RiskEngine
  └── backend_v2/layer8_risk/risk_manager.py :: RiskManager
  ↓ (RISK_APPROVED_EVENT)

Execution Engine (Layer 9)
  └── backend_v2/layer9_execution/execution_manager.py :: ExecutionManager
  └── backend_v2/layer9_execution/execution_engine.py :: ExecutionEngine
  └── backend_v2/layer9_execution/broker_router.py :: BrokerRouter
  └── backend_v2/layer9_execution/order_builder.py :: OrderBuilder
  └── backend_v2/layer9_execution/order_validator.py :: OrderValidator
  └── backend_v2/layer9_execution/auto_trading.py :: AutoTradingGate
  └── backend_v2/layer9_execution/position_manager.py :: PositionManager
  └── backend_v2/layer9_execution/order_status_tracker.py :: OrderStatusTracker
  ↓ (via KiteClient / REST API)

Broker Router
  └── backend_v2/layer9_execution/broker_router.py :: BrokerRouter.route()
  └── backend_v2/broker/zerodha/kite_client.py :: KiteClient.place_order()
  ↓

Dashboard_v2
  └── backend_v2/api/current_decision_router.py :: GET /api/v1/scanner/current-decision
  └── backend_v2/api/dashboard_router.py :: GET /api/v1/dashboard/analytics
  └── backend_v2/api/dashboard_router.py :: GET /api/v1/dashboard/header
  └── backend_v2/api/portfolio_router.py :: GET /api/v2/portfolio/summary
```

**VERDICT: Pipeline is CONNECTED end-to-end from Market Feed → BrokerRouter via EventBus events.**

---

## TASK 2: Probability Calculation Trace

### Source File
`backend_v2/layer6_probability/probability_engine.py` :: `ProbabilityEngine.score_candidate()`

### Formula & Flow
```
1. specialist_model = get_specialist_model(pattern_type)   ← Pattern-specific model
   specialist_result = specialist_model.compute(payload)
   base_probability = specialist_result["probability"]

2. adjusted_prob, risk_discount = risk_adjustment_engine.adjust_probability(payload, base_probability)

3. regime_name, regime_adjustment = regime_analyzer.analyze_and_adjust(payload, pattern_type)
   adjusted_prob *= (1.0 + regime_adjustment)

4. confidence_boost, boost_type = pattern_confidence_booster.boost_confidence(payload)
   adjusted_prob *= confidence_boost

5. edge_adjustment = edge_case_handler.handle_edge_cases(payload)
   adjusted_prob *= (1.0 + edge_adjustment)

6. Final: adjusted_prob = min(100.0, max(0.0, adjusted_prob))

7. confidence = confidence_engine.compute_confidence(payload, adjusted_prob)
```

### Weighting Components
| Component | Source | Weight/Role |
|-----------|--------|-------------|
| Base probability | Specialist model per pattern type | Primary |
| Risk discount | RiskAdjustmentEngine | Reduces for risky setups |
| Regime adjustment | RegimeAnalyzer | ±adjustment based on market regime |
| Pattern confidence boost | PatternConfidenceBooster | Multiplier for multi-pattern confirmation |
| Edge case handling | EdgeCaseHandler | Fine-tune for edge conditions |
| Final confidence | ConfidenceEngine | 0.6×probability + 0.4×score + ... |

### AI Inputs to Probability
- Feature vectors from Layer 4
- Scanner scores from Layer 5
- Pattern type detection from scanner metadata
- Market regime from feature metadata
- PCR, OI, gamma data
- Volatility indicators

### Output
```json
{
  "win_probability": 0.0-100.0,
  "loss_probability": 0.0-100.0,
  "probability": 0.0-100.0,
  "confidence": 0.0-100.0,
  "metadata": {
    "scanner_name", "pattern_type", "specialist_model",
    "risk_discount", "regime", "regime_adjustment",
    "pattern_boost_type", "confidence_boost"
  }
}
```

### Dashboard_v2 Display
**YES** - dashboard_v2 displays this probability in the CurrentDecision component:
- `frontend/src/dashboard_v2/CurrentDecision/CurrentDecision.tsx` renders `fmt(decision.probability)` and `fmt(decision.confidence)`
- Data flows via `GET /api/v1/scanner/current-decision` → `CurrentDecisionService`

---

## TASK 3: Confidence Calculation Trace

### Source File
`backend_v2/layer6_probability/confidence_engine.py` :: `ConfidenceEngine.compute_confidence()`

### Formula
```
confidence = (0.6 × probability) + (0.4 × score) + (0.08 × scanner_strength) 
           + (0.06 × feature_strength × 100) + (0.04 × sentiment_score × 100)
clamped to [0.0, 100.0]
```

### Consumers of Confidence (Mandatory Filters)

| Consumer File | Min Confidence | Action |
|--------------|----------------|--------|
| `layer7_signals/risk_filter.py` | 75.0 | Reject candidate |
| `layer7_signals/confirmation_engine.py` | 75.0 | Fail confirmation |
| `layer7_signals/entry_signal.py` | 75.0 | Return NEUTRAL signal |
| `layer9_execution/auto_trading.py` | 75.0 | Block order placement |

**VERDICT: Confidence is a MANDATORY gate at 4 different layers before an order is placed.**

### Post-Execution Confidence Usage
The `OutcomeEvaluator.evaluate_prediction()` uses confidence for:
```
evaluation_score = probability × 0.7 + confidence × 0.3
```

---

## TASK 4: Model Evolution Components Status

| Component | File | Status | Evidence |
|-----------|------|--------|----------|
| **Pattern Library** | `backend_v2/layer13_library/pattern_library.py` | **ACTIVE** | Registered in LifecycleManager, PatternLibrary class maintains active/promoted/retired/archived patterns |
| **Learning Engine** | `backend_v2/layer14_learning/adaptive_learning.py` | **PARTIALLY USED** | Subscribes to ANALYTICS_UPDATED_EVENT and PATTERN_LIBRARY_UPDATED_EVENT but NOT to trade outcome events directly |
| **Adaptive Weight Engine** | `backend_v2/layer14_learning/weight_optimizer.py` | **PARTIALLY USED** | Initialized but outputs never injected back into ProbabilityEngine |
| **Meta AI** | Not found as a standalone class | **NOT USED** | No "MetaAI" class exists in the codebase |
| **Outcome Evaluator** | `backend_v2/layer10_outcomes/outcome_evaluator.py` | **ACTIVE** | Evaluates pending predictions from PredictionRepository, publishes PREDICTION_EVALUATED_EVENT |
| **Prediction Database** | `backend_v2/storage/prediction_repository.py` | **ACTIVE** | PredictionRepository used by OutcomeManager, OutcomeEvaluator |
| **MASTER_DATASET** | Not found | **NOT USED** | No "MASTER_DATASET" namespace found in the codebase |
| **Pattern Discovery** | `backend_v2/layer12_patterns/pattern_discovery.py` | **PARTIALLY USED** | PatternManager exists but NOT triggered by trade outcomes; only by its own runtime initialization |

### Critical Gap: Adaptive Weights → Probability Engine
The `AdaptiveLearning.coordinate_optimizers()` produces weight_updates and threshold_updates, but **nothing subscribes to these updates** in the ProbabilityEngine (Layer 6). The scoring engine and probability registry remain static.

---

## TASK 5: Learning Feedback Loop Trace

### Current Flow (What Actually Happens)
```
Order → ExecutionManager.handle_risk_approved()
  → BrokerRouter.route() → KiteClient.place_order()
  → POSITION_FILLED → POSITION_OPENED_EVENT
  → Position closed → ?
```

### The Learning Pipeline Break

**What SHOULD happen:**
```
Order → OutcomeEvaluator → LearningDataset → PatternDiscovery → PatternLibrary → AdaptiveWeights → ProbabilityEngine → Signals
```

**What ACTUALLY happens:**
```
1. ✅ Order placed via ExecutionManager
2. ✅ OutcomeRuntime subscribes to PREDICTION_EVALUATED_EVENT
3. ✅ OutcomeManager.update_latest() publishes OUTCOME_RESOLVED_EVENT
4. ✅ AnalyticsManager subscribes to OUTCOME_RESOLVED_EVENT → publishes ANALYTICS_UPDATED_EVENT
5. ✅ LearningRuntime subscribes to ANALYTICS_UPDATED_EVENT → LearningManager.handle_analytics_updated()
6. ❌ LearningManager awaits PATTERN_LIBRARY_UPDATED_EVENT but PatternDiscovery is NEVER triggered by trade outcomes
7. ❌ PatternRuntime.initialize() does NOT subscribe to OUTCOME_RESOLVED_EVENT or any outcome events
8. ❌ AdaptiveLearning.coordinate_optimizers() outputs are NEVER consumed by ProbabilityEngine
```

### Exact Break Points
| Break Point | File | Issue |
|-------------|------|-------|
| **Break #1** | `backend_v2/layer12_patterns/pattern_runtime.py:initialize()` | PatternRuntime does NOT subscribe to OUTCOME_RESOLVED_EVENT or TRADE_EXECUTED_EVENT |
| **Break #2** | `backend_v2/layer12_patterns/pattern_manager.py` | No event handler for outcome/trade events to trigger PatternDiscovery.discover() |
| **Break #3** | `backend_v2/layer6_probability/probability_engine.py` | No mechanism to receive weight_updates from AdaptiveLearning |
| **Break #4** | `backend_v2/layer14_learning/learning_runtime.py:initialize()` | Only subscribes to ANALYTICS_UPDATED_EVENT and PATTERN_LIBRARY_UPDATED_EVENT, not to outcome events directly |

**VERDICT: Learning pipeline is BROKEN at 4 points. The adaptive learning loop does NOT complete.**

---

## TASK 6: Dashboard Comparison

### Legacy vs Dashboard_v2 Widget Mapping

| Legacy Widget | Dashboard_v2 Status | Notes |
|--------------|-------------------|-------|
| **Average Win Rate** | **Still implemented** (WinningEdge: Win Rate) | Via analytics dashboard endpoint |
| **Best Win Rate** | **Removed** | Not present in dashboard_v2 |
| **AI Learning Score** | **Not connected** | Backend produces LEARNING_PROGRESS_EVENT but no frontend widget consumes it |
| **Learning %** | **Not connected** | No frontend widget |
| **Current Accuracy** | **Partially shown** | WinningEdge shows PnL but not accuracy metrics |
| **Patterns Learned** | **Not connected** | Layer 12/13 data not exposed to frontend |
| **Prediction Database** | **Not connected** | PredictionRepository not exposed via API |
| **Outcome Evaluator** | **Not connected** | Outcome data used for analytics but no dedicated widget |
| **Adaptive AI Version** | **Not connected** | aiVersion in header is hardcoded "v2.4.1" fallback |
| **Master Dataset** | **Removed** | Not present |
| **AI Confidence** | **Still implemented** (CurrentDecision: Confidence) | Via CurrentDecisionService |
| **Model Version History** | **Not connected** | Layer 14/15 data not exposed to frontend |
| **Learning Quality** | **Not connected** | No frontend widget |
| **Regime Coverage** | **Removed** | Not present |
| **Pattern Stability** | **Removed** | Not present |
| **Session Wins/Losses** | **Removed** | Not present |
| **Institutional Discovery Pipeline** | **Replaced** | Now shown as "Institutional Reasons" in CurrentDecision |
| **AI Prediction & Learning Pipeline** | **Not connected** | No widget shows the pipeline status |

### Key Missing AI Widgets
1. AI Learning Score
2. Learning %
3. Patterns Learned
4. Prediction Database
5. Outcome Evaluator
6. Adaptive AI Version
7. Model Version History
8. Learning Quality
9. Session Wins/Losses

---

## TASK 7: Execution Gating — Conditions Required Before BUY

**CRITICAL QUESTION: "What exact score causes BrokerRouter.place_order() to execute?"**

**Answer: There is NO single score threshold. BrokerRouter.route() is reached after ALL of the following gates pass sequentially. Here is the exact numeric path:**

---

### EXACT NUMERIC PATH TO BrokerRouter.route()

```
ProbabilityEngine.score_candidate()
  → outputs { "win_probability": X, "confidence": Y }
  ↓

Gate 1: RiskFilter.evaluate()        [layer7_signals/risk_filter.py]
  Y (confidence) >= 75.0        ← HARD FAIL if below
  X (probability) >= 65.0       ← HARD FAIL if below (only checked if probability exists)
  spread_pct <= 2.0
  volume >= 1000 (if volume > 0)
  oi >= 500 (if oi > 0)
  slippage <= 0.5
  ↓ (if passed)

Gate 2: ConfirmationEngine.evaluate()  [layer7_signals/confirmation_engine.py]
  X (probability) >= 72.0       ← HARD FAIL if below
  Y (confidence) >= 75.0        ← HARD FAIL if below
  PLUS: at least 3 of 6 checks must pass:
    - probability >= 72%         ✓ (already required above)
    - confidence >= 75%          ✓ (already required above)
    - feature_strength >= 0.7
    - scanner_strength >= 0.7
    - pcr >= 0.8 OR oi_buildup >= 0.2
    - (feature_strength >= 0.8 AND scanner_strength >= 0.8)
  ↓ (if passed)

Gate 3: EntrySignal.evaluate()        [layer7_signals/entry_signal.py]
  regime != "SIDEWAYS"           ← HARD FAIL
  X (probability) >= 72.0        ← HARD FAIL
  Y (confidence) >= 75.0         ← HARD FAIL
  expected_rr >= 1.5
  if probability < 80.0: expected_rr >= 2.0
  if probability < 70.0: expected_rr >= 2.5
  THEN directional check for BUY:
    regime starts with "MOMENTUM_BULL"        OR
    pcr >= 0.7                                OR
    (feature_strength >= 0.75 AND scanner_strength >= 0.75)
  ↓ (Signal(action="BUY", strength=Z) published as SIGNAL_GENERATED_EVENT)

Gate 4: RiskEngine.evaluate()          [layer8_risk/risk_engine.py]
  action == "BUY" (not NEUTRAL/HOLD)
  Z (strength) > 0.0
  spread_pct <= 2.0
  volume >= 1000 (if volume > 0)
  oi >= 500 (if oi > 0)
  slippage <= 0.5
  ↓ (if passed)

Gate 5: RiskManager.handle_signal()    [layer8_risk/risk_manager.py]
  No existing open position for same symbol
  ↓ (RISK_APPROVED_EVENT published)

Gate 6: AutoTradingGate.evaluate()     [layer9_execution/auto_trading.py]
  X (probability) >= 72.0
  Y (confidence) >= 75.0
  No blocking risk reasons
  spread <= 2%, volume >= 1000, oi >= 500, slippage <= 0.5
  regime != "SIDEWAYS"
  No existing open position for same symbol
  ↓ (if approved)

Gate 7: ExecutionEngine.execute()      [layer9_execution/execution_engine.py]
  → OrderBuilder.build()          ← Produces validated Zerodha payload
  → OrderValidator.validate()     ← Checks market_open, quantity>0, symbol, expiry, strike
  → BrokerRouter.route()          ← Calls client.place_order(**order)
```

### NUMERIC SUMMARY — The Minimum Scores Required

| Metric | Minimum | Source File | Line |
|--------|---------|-------------|------|
| **win_probability / probability** | **≥ 72.0%** | `entry_signal.py:__init__` | `self.entry_probability_threshold = 72.0` |
| **confidence** | **≥ 75.0%** | `entry_signal.py:__init__` | `self.entry_confidence_threshold = 75.0` |
| **RiskFilter confidence** | **≥ 75.0%** | `risk_filter.py:__init__` | `self.min_confidence = 75.0` |
| **RiskFilter probability** | **≥ 65.0%** | `risk_filter.py:evaluate()` | `if probability < 65.0: reasons.append("probability below gate")` |
| **ConfirmationEngine confidence** | **≥ 75.0%** | `confirmation_engine.py:__init__` | `self.confidence_threshold = 75.0` |
| **ConfirmationEngine probability** | **≥ 72.0%** | `confirmation_engine.py:__init__` | `self.probability_threshold = 72.0` |
| **AutoTradingGate probability** | **≥ 72.0%** | `auto_trading.py:evaluate()` | `if probability < 72.0: reasons.append(...)` |
| **AutoTradingGate confidence** | **≥ 75.0%** | `auto_trading.py:evaluate()` | `if confidence < 75.0: reasons.append(...)` |
| **Expected Risk/Reward** | **≥ 1.5** | `entry_signal.py:__init__` | `self.min_rr_threshold = 1.5` |
| **Expected RR (prob < 80%)** | **≥ 2.0** | `entry_signal.py:__init__` | `self.min_rr_for_medium_probability = 2.0` |
| **Expected RR (prob < 70%)** | **≥ 2.5** | `entry_signal.py:__init__` | `self.min_rr_for_low_probability = 2.5` |
| **Scanner candidate score** | **≥ 50.0** | `candidate_ranker.py:__init__` | `self.min_score = 50.0` |
| **Signal strength (for BUY)** | **> 0.0** | `risk_engine.py:evaluate()` | `strength_ok = True if ... float(strength) > 0.0` |

### THE MINIMUM PROBABILITY THAT SURVIVES ALL GATES

**To reach `BrokerRouter.route()`, the minimum required probability is 72.0% AND the minimum required confidence is 75.0%.**

At probability = 72.0%, the risk-reward requirement is RR ≥ 2.0 (since 72.0 < 80.0, `min_rr_for_medium_probability = 2.0` applies).
At probability = 69.9%, the risk-reward requirement becomes RR ≥ 2.5 (since 69.9 < 70.0, `min_rr_for_low_probability = 2.5` applies).

### THE MINIMUM CONFIDENCETHAT SURVIVES ALL GATES

**The minimum confidence across ALL gating layers is 75.0%.** This is enforced at:
1. `risk_filter.py` — `self.min_confidence = 75.0`
2. `confirmation_engine.py` — `self.confidence_threshold = 75.0`
3. `entry_signal.py` — `self.entry_confidence_threshold = 75.0`
4. `auto_trading.py` — `if confidence < 75.0: block`

A confidence of exactly 74.9% is rejected at every single gate above. Therefore **75.0% is the absolute minimum confidence** for BrokerRouter.route() to execute.

### PRECISE EXECUTION CONDITION

`BrokerRouter.route()` is called when, and only when:
```
probability >= 72.0 AND confidence >= 75.0 AND regime != "SIDEWAYS"
AND (pcr >= 0.7 OR regime=="MOMENTUM_BULL" OR (feature>=0.75 AND scanner>=0.75))
AND expected_rr >= 2.0 AND no open position AND spread<=2%
AND volume>=1000 AND oi>=500 AND slippage<=0.5
AND at least 3/6 confirmation checks pass
AND OrderValidator accepts the payload
```

**Total: 7 gates with ~25 individual conditions must all pass before a BUY order is placed.**

---

## TASK 8: Best Model Selection

### Current Behavior
The execution pipeline does **NOT** select between multiple models. It uses a **STATIC** approach:

1. `ProbabilityEngine.score_candidate(payload)` uses `get_specialist_model(pattern_type)` which returns a fixed specialist model based on detected pattern type
2. There is NO mechanism to select between:
   - "Latest model" ❌
   - "Best historical model" ❌
   - "Highest win-rate model" ❌
   - "Highest confidence model" ❌
   - "Adaptive ensemble" ❌
   
3. The `AdaptiveLearning` (Layer 14) produces `weight_updates` and `threshold_updates` via `coordinate_optimizers()`, but these are:
   - Saved to repository (`AI_MODEL_VERSION`, `AI_WEIGHT_HISTORY`, `AI_THRESHOLD_HISTORY`)
   - Published as `MODEL_UPDATED_EVENT`
   - **Never consumed by ProbabilityEngine, SignalEngine, or RiskEngine**

4. `ModelVersionManager` in Layer 14 tracks versions but has no influence on execution

**VERDICT: Model is STATIC. No adaptive model selection occurs before execution. The strongest model is NOT selected — the only available model is used.**

---

## TASK 9: Production Readiness

### Tomorrow's Order Will Use:
| Component | Status | Details |
|-----------|--------|---------|
| Market Feed → Feature Engineering | ✅ CONNECTED | Via EventBus |
| Scanner Layer | ✅ CONNECTED | ScannerManager → SCANNER_CANDIDATE_EVENT |
| Probability Engine | ✅ CONNECTED | ProbabilityManager subscribes to SCANNER_CANDIDATE_EVENT |
| Confidence Engine | ✅ CONNECTED | Integrated in ProbabilityEngine |
| Signal Generation | ✅ CONNECTED | SignalManager subscribes to PROBABILITY_UPDATED_EVENT |
| Risk Filtering | ✅ CONNECTED | RiskManager subscribes to SIGNAL_GENERATED_EVENT |
| Execution | ✅ CONNECTED | ExecutionManager subscribes to RISK_APPROVED_EVENT |
| Broker Router | ✅ CONNECTED | BrokerRouter routes to KiteClient |
| Dashboard_v2 | ✅ CONNECTED | CurrentDecisionService subscribes to pipeline events |

### However
| Missing Component | Impact | 
|------------------|--------|
| Learning feedback loop | Model does NOT improve from trades |
| Adaptive weight injection | Static thresholds, no optimization |
| Pattern discovery → probability | Discovered patterns don't influence future predictions |
| Outcome → AdaptiveWeights | No weight adjustment from outcomes |

### Blocker Summary
**No hard blockers for LIVE trading.** The fundamental decision pipeline (Market→Broker) is fully connected and will produce orders. However, the AI model will NOT adapt or improve from trade outcomes.

---

## TASK 10: Final Report

### 1. End-to-End Architecture Diagram
```
Layer 1: Market Data (Feed, Cache, Subscriptions)
    ↓ FEATURE_VECTOR_UPDATED_EVENT
Layer 3: Option Chain (Chain Builder, PCR, Greeks, OI, IV)
    ↓
Layer 4: Feature Engineering
    ↓ FEATURE_VECTOR_UPDATED_EVENT
Layer 5: Scanners (Registry → CandidateRanker)
    ↓ SCANNER_CANDIDATE_EVENT
Layer 6: Probability Engine (Specialist Models → Confidence)
    ↓ PROBABILITY_UPDATED_EVENT
Layer 7: Signal Generation (RiskFilter → Confirmation → EntrySignal)
    ↓ SIGNAL_GENERATED_EVENT
Layer 8: Risk Engine (RiskEngine → RiskManager)
    ↓ RISK_APPROVED_EVENT
Layer 9: Execution (AutoGate → OrderBuilder → Validator → BrokerRouter → KiteClient)
    ↓
Zerodha Broker API
```

### 2. AI Pipeline Diagram
```
Feature Vector → Pattern Detection → Specialist Model Selection
  ↓
Base Probability → Risk Adjustment → Regime Adjustment
  → Pattern Confidence Boost → Edge Case Handling
  → Final Probability → Confidence Score
  ↓
Pass to SignalEngine (Layer 7)
```

### 3. Learning Pipeline Diagram
```
Trade Outcome → OutcomeEvaluator (Layer 10) → OutcomeManager
  ↓ OUTCOME_RESOLVED_EVENT
AnalyticsManager (Layer 11) → PERFORMANCE_METRICS
  ↓ ANALYTICS_UPDATED_EVENT
LearningManager (Layer 14) → AdaptiveLearning
  → coordinate_optimizers() → weight_updates + threshold_updates
  ↓ (SAVED TO REPOSITORY)
❌ NOT CONSUMED BY PROBABILITY ENGINE ❌
```

### 4. Probability Pipeline
```
Specialist Model → compute(payload) → base_probability
  → RiskAdjustmentEngine.adjust_probability()
  → RegimeAnalyzer.analyze_and_adjust()
  → PatternConfidenceBooster.boost_confidence()
  → EdgeCaseHandler.handle_edge_cases()
  → clamp [0, 100]
  → ConfidenceEngine.compute_confidence()
```

### 5. Confidence Pipeline
```
ConfidenceEngine.compute_confidence(payload, probability)
  = 0.6×probability + 0.4×score + 0.08×scanner_strength
  + 0.06×feature_strength×100 + 0.04×sentiment_score×100
  
Used by: RiskFilter (min 75%), ConfirmationEngine (min 75%),
         EntrySignal (min 75%), AutoTradingGate (min 75%)
```

### 6. Model Evolution Pipeline
```
PatternDiscovery (Layer 12) → PatternLibrary (Layer 13)
  → AdaptiveLearning (Layer 14) → coordinate_optimizers()
  → ModelVersionManager → WeightOptimizer → ThresholdOptimizer
  
BUT: No feedback into ProbabilityEngine or SignalEngine
Model evolution is "write-only" — versions are saved but never loaded for execution
```

### 7. Dashboard Mapping
```
dashboard_v2 CurrentDecision:
  - action ← from CurrentDecisionService (subscribes to pipeline events)
  - probability ← from ProbabilityEngine via CurrentDecisionService
  - confidence ← from ConfidenceEngine via CurrentDecisionService
  - institutionalReasons ← from signal metadata
  - state machine ← from pipeline events (SCANNING→ANALYZING→SIGNAL_READY→RISK→EXECUTION)

dashboard_v2 WinningEdge:
  - netPnL, winRate, winningTrades, avgWin
  - from AnalyticsManager → PerformanceEngine → OutcomeRepository

dashboard_v2 Header:
  - capital, dailyPnL, availableMargin ← from ExecutionManager.get_account_summary()
  - aiVersion ← HARDCODED "v2.4.1" fallback
```

### 8. Missing Integrations
| Missing Integration | Files Involved | Impact |
|--------------------|---------------|--------|
| Pattern Discovery → Pattern Library | `pattern_discovery.py` → `pattern_library.py` | Patterns discovered but never promoted for production use |
| AdaptiveWeights → ProbabilityEngine | `weight_optimizer.py` → `probability_engine.py` | Weight optimization has no effect on live predictions |
| ThresholdOptimizer → EntrySignal | `threshold_optimizer.py` → `entry_signal.py` | Thresholds never adapt to market conditions |
| ModelVersion → Execution | `model_version_manager.py` → no consumer | Best model never selected for execution |
| Learning Quality → Dashboard | `adaptive_learning.py` → no API endpoint | AI learning metrics not exposed |

### 9. Live Trading Blockers
**NONE.** The pipeline from Market Feed → BrokerRouter is fully operational and will place live orders tomorrow.

### ADDENDUM: Order ID Trace — Does `place_order()` invoke real Zerodha API and propagate the real exchange order ID?

**Answer: YES, in LIVE mode. NO synthetic IDs are injected after the broker responds.**

Here is the exact trace of the order ID from `KiteClient.place_order()` → `PositionManager` → `dashboard`:

#### Step-by-step trace

**1. `KiteClient.place_order()` — Real API call**
```
File: backend_v2/broker/zerodha/kite_client.py

self._call("place_order", variety, exchange, tradingsymbol,
           transaction_type, quantity, product, order_type,
           price=price, ...)
```
- `_call()` → `self.rate_limiter.check()` → `self.circuit_breaker.allow()` → `self.retry_policy.execute()` → `self._call_raw()`
- `_call_raw()`: `method = getattr(self.kite, method_name)` → `result = method(*args, **kwargs)` → **this calls `kiteconnect.KiteConnect.place_order(...)` directly** — the real Zerodha API
- Raw response from Zerodha flows back without modification

**2. `KiteClient.place_order()` return value**
```python
# kite_client.py lines ~210-221
raw = self._call("place_order", ...)
if isinstance(raw, str):
    return {"order_id": raw}                          # Real order_id from Zerodha
return {"order_id": raw.get("order_id", ""), ...}     # Real order_id extracted
```
**No synthetic ID generated here** — the `order_id` is the exact string returned by `kiteconnect`.

**3. `BrokerRouter.route()` — Only synthetic in MOCK mode**
```python
# broker_router.py
market_mode = settings.MARKET_MODE
if market_mode == "MOCK":
    return self._simulate_response(order)    # ← SYNTHETIC: "sim-order-NIFTY-093000"
# LIVE mode:
client = self._get_client()
raw = client.place_order(**order)            # ← REAL Zerodha response
order_id = raw.get("order_id", "")
exchange_order_id = raw.get("exchange_order_id", raw.get("order_id", ""))
return {
    "order_id": order_id,
    "exchange_order_id": exchange_order_id,
    "status": "SUBMITTED",
    "broker": "zerodha",
    "raw_response": raw,
}
```
**LIVE mode: REAL order_id and exchange_order_id from Zerodha are preserved.**
**MOCK mode: Synthetic `sim-order-{hash}-{time}` is generated.**

**4. `ExecutionEngine._build_submitted()` — Direct pass-through**
```python
# execution_engine.py
Execution(
    order_id=broker_order_id,                    # routed["order_id"] — real Zerodha ID
    broker_order_id=broker_order_id,             # same real ID
    exchange_order_id=exchange_order_id,         # routed["exchange_order_id"] — real exchange ID
    broker=routed.get("broker"),                 # "zerodha"
    status="SUBMITTED",
    ...
)
```
**No transformation of the order ID. The real broker IDs are placed directly into the `Execution` contract.**

**5. `ExecutionManager.handle_risk_approved()` — Stores to PositionManager**
```python
# execution_manager.py
order_id = execution.broker_order_id or execution.order_id    # Real Zerodha ID
broker_order_id = execution.broker_order_id                    # Real Zerodha ID
exchange_order_id = execution.exchange_order_id                # Real exchange ID

position_data = {
    "order_id": order_id,
    "broker_order_id": broker_order_id,
    "exchange_order_id": exchange_order_id,
    "broker": "zerodha",
    "status": "SUBMITTED",
    ...
}
self.position_manager.store_position(execution.symbol, position_data)

# Also registered with OrderStatusTracker for polling
self.order_status_tracker.register_order(order_id, {
    "symbol": execution.symbol,
    "broker_order_id": broker_order_id,
    "exchange_order_id": exchange_order_id,
    "broker": "zerodha",
})
```
**Real order IDs stored in PositionManager — no replacement.**

**6. `OrderStatusPoller` polls broker using the real order_id**
```python
# execution_manager.py
self.order_status_poller.register_poll(order_id, {"symbol": execution.symbol})
```
The poller uses the real Zerodha `order_id` to call `kite.order_history(order_id)` / `kite.order_trades(order_id)` for status updates.

**7. `OrderStatusTracker._on_order_filled()` — Updates position**
```python
# execution_manager.py _on_order_filled()
self.position_manager.update_position(symbol, {
    "status": "OPEN",
    "entry_price": avg_price,
    "filled_quantity": filled_qty,
    "average_price": avg_price,
})
```
**Position remains linked by symbol, not by order_id. But the order_id is already stored in the position_data from step 5.**

**8. Dashboard — Reads from CurrentDecisionService**
```
CurrentDecisionService subscribes to EXECUTION_CREATED_EVENT
→ state = STATE_POSITION_OPEN
→ executionStatus = "POSITION OPEN"
→ Frontend renders: action, probability, confidence, execution status
```
The order_id itself is NOT sent to the frontend (it's not in the `get_current()` return dict), but the **execution state** reflects the real broker result.

#### MOCK mode caveat

In MOCK mode (`settings.MARKET_MODE == "MOCK"`):
- `BrokerRouter.route()` calls `_simulate_response()` → returns `sim-order-{hash}-{time}` 
- `KiteClient.place_order()` is **never called**
- The synthetic ID flows through `ExecutionEngine` → `ExecutionManager` → `PositionManager`
- This is expected behavior for simulation/testing

#### Summary

| Mode | Broker API Called? | Order ID Source | Exchange Order ID | Dashboard Shows |
|------|-------------------|-----------------|-------------------|-----------------|
| **LIVE** | ✅ `kite.place_order(...)` | Real Zerodha response | Real exchange ID | Real execution state |
| **MOCK** | ❌ Skipped | Synthetic `sim-order-...` | Same synthetic ID | Simulated state |

**VERDICT: In LIVE mode, the real Zerodha `order_id` and `exchange_order_id` propagate unmodified through `BrokerRouter` → `ExecutionEngine` → `ExecutionManager` → `PositionManager`. No synthetic ID is injected at any layer after the broker call.**

**The only synthetic IDs in the system come from `BrokerRouter._simulate_response()` in MOCK mode, which is by design and completely bypasses KiteClient.**

### 10. Final Conclusion

**NO.**

**Explanation:** Tomorrow's order will use our institutional AI pipeline (ProbabilityEngine with specialist models, ConfidenceEngine, regime analysis, risk adjustments, 7-layer gating). However, it will NOT use "our strongest adaptive learning model" because:

1. **No model selection exists** — execution always uses the same static ProbabilityEngine
2. **Adaptive weights are NEVER injected** — `AdaptiveLearning.coordinate_optimizers()` outputs weight_updates but nothing feeds them into the ProbabilityEngine
3. **Pattern discovery results are NEVER consumed** — `PatternDiscovery` findings go to `PatternLibrary` but never back to probability estimation
4. **Thresholds are static** — `ThresholdOptimizer` recommendations are saved but never applied to `EntrySignal`, `ConfirmationEngine`, or `RiskFilter`

### Files That Must Be Connected (without redesign, without new features)

To complete the adaptive learning loop, the following EXISTING files need their event subscriptions and data flow connected:

1. **`backend_v2/layer12_patterns/pattern_runtime.py`** — Needs to subscribe to `OUTCOME_RESOLVED_EVENT` (already exists in EventBus) to trigger `PatternDiscovery.discover()`

2. **`backend_v2/layer12_patterns/pattern_manager.py`** — Needs an event handler for outcome events that calls `PatternDiscovery.discover()` with evaluated outcomes

3. **`backend_v2/layer14_learning/learning_runtime.py`** — Needs to also subscribe to `OUTCOME_RESOLVED_EVENT` directly (not just depend on analytics) so `AdaptiveLearning` gets trade-level data

4. **`backend_v2/layer6_probability/probability_engine.py`** — Needs an `update_weights(weight_updates)` method that accepts weight optimizations from `AdaptiveLearning`

5. **`backend_v2/layer6_probability/probability_registry.py`** — Needs to store and expose learned weights that the scoring engine can reference

6. **`backend_v2/layer7_signals/entry_signal.py`** — Needs to accept dynamic thresholds from `ThresholdOptimizer` instead of hardcoded 72%/75%

7. **`backend_v2/layer8_risk/risk_filter.py`** — Needs to accept dynamic confidence gates from learning, not hardcoded 75%

---

## Summary

| Aspect | Status |
|--------|--------|
| Decision Pipeline (Market→Broker) | ✅ FULLY CONNECTED |
| Probability Engine | ✅ ACTIVE with specialist models |
| Confidence Engine | ✅ ACTIVE with mandatory gating |
| Dashboard_v2 Display | ✅ CONNECTED to live pipeline |
| Execution Gating | ✅ 7 gates, 25+ conditions |
| Adaptive Learning Loop | ❌ BROKEN at 4 points |
| Model Selection | ❌ NOT IMPLEMENTED |
| Pattern Discovery → Probability | ❌ NOT CONNECTED |
| Weight/Threshold Optimization | ❌ WRITE-ONLY (no feedback) |

**Tomorrow's trades will execute through the institutional AI pipeline, but the AI will NOT adapt or improve from its outcomes until the learning feedback loop is connected.**

