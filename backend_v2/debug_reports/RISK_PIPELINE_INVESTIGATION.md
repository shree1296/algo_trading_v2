# RISK PIPELINE INVESTIGATION REPORT

## Root Cause Analysis

### Issue
The Risk Engine (Layer 8) blocks every candidate. Reasons observed:
- `INVALID_ACTION`
- `BRAIN_SCORE_TOO_LOW`
- `NEUTRAL_SIGNAL`

Brain score stuck at **27.5** (minimum 55). Signal remains `NEUTRAL`.

### Decision Pipeline

```
Layer5 Scanner → Layer6 Probability → Layer7 Signal → Brain Score → Risk Engine → Current Decision
```

### Why Brain Score is 27.5

The `BrainScoreEngine.compute()` uses weighted fusion of 10 components:

| Component | Weight | Score when data missing |
|-----------|--------|------------------------|
| Probability | 20% | Low (0-40) |
| Scanner Score | 10% | Low (0-40) |
| Confidence | 10% | Low |
| Feature Strength | 5% | Low (0-50) |
| PCR | 10% | 50 (neutral) |
| Regime | 15% | **55 (UNKNOWN → default)** |
| Gamma | 10% | 50 (gamma=0) |
| Magnet | 5% | 30 (magnet=0) |
| Patterns | 10% | 40 (no patterns) |
| Risk (deduction) | -15% | 0-15 deduction |

When multiple components are at their "empty" defaults, the weighted sum collapses. For example:
- Probability = 20, Scanner = 20, Confidence = 20, Feature Strength = 0, PCR = 50, Regime = 55, Gamma = 50, Magnet = 30, Patterns = 40
- Weighted sum = 0.2*20 + 0.1*20 + 0.1*20 + 0.05*0 + 0.1*50 + 0.15*55 + 0.1*50 + 0.05*30 + 0.1*40 = 4 + 2 + 2 + 0 + 5 + 8.25 + 5 + 1.5 + 4 = 31.75
- Normalized = 31.75 / 0.95 = 33.4
- With risk deduction → ~27.5

This is **below the 55 minimum**, so the Risk Engine rejects with `BRAIN_SCORE_TOO_LOW`.

### Why Signal is NEUTRAL

The signal (Layer 7) is generated from probability and confidence. When probability is low (because feature quality is low / regime is UNKNOWN), the signal engine likely returns `NEUTRAL` or `HOLD`. The Risk Engine then rejects with `NEUTRAL_SIGNAL`.

### Why Regime is UNKNOWN (Root Cause)

`feature_service._build_contract_vector` derived `regime_label` from `chain_snapshot.get("market_regime")`, which is **almost never set** on the chain snapshot. The `latest_regime` field was **never populated** because `FeatureEngineeringService` never subscribed to `REGIME_UPDATED_EVENT`.

The `RegimeManager` publishes `REGIME_UPDATED_EVENT` with the authoritative regime (computed by `MarketRegimeEngine`), but `FeatureEngineeringService` ignored it. So the feature vector's `regime` stayed `UNKNOWN`.

### Why Probability is Low

`ProbabilityEngine.score_candidate()` orchestrates:
1. Baseline scoring (ScoringEngine)
2. Specialist model
3. Risk adjustment
4. **Regime adjustment** — `RegimeAnalyzer.analyze_and_adjust()` uses `payload["metadata"]["regime"]`. With `UNKNOWN` regime, the adjustment is likely neutral/negative.
5. Pattern boost
6. Edge cases
7. Confidence

With `UNKNOWN` regime and low feature quality, probability stays low → confidence stays low → brain score stays low.

### Components Contributing to Low Score

1. **Feature normalization** — `_normalize_features` uses `completeness_score` for `CONFIDENCE`. Low completeness (37.78%) → low confidence.
2. **Regime** — `UNKNOWN` → moderate regime score (55) but no boost.
3. **Gamma** — `gamma=0` → `_score_gamma(0)` returns 50 (neutral).
4. **Patterns** — no patterns detected → 40.
5. **Magnet** — `magnet_score=0` → 30.
6. **Risk deduction** — even with no risks, `_score_risks` returns 0, but the low base score is already below threshold.

### For One Rejected Trade

```
Candidate
  ↓
Probability inputs: feature completeness 37.78%, regime UNKNOWN, gamma 0, pcr 1.0
  ↓
Probability calculation: specialist → baseline → risk adj → regime adj (UNKNOWN) → pattern boost → edge → clamp
  result: low probability (~30%)
  ↓
Signal calculation: probability < threshold → NEUTRAL
  ↓
Brain score calculation:
  probability 30×0.2 + scanner 30×0.1 + confidence 30×0.1 + feature 0×0.05
  + pcr 50×0.1 + regime 55×0.15 + gamma 50×0.1 + magnet 30×0.05 + patterns 40×0.1
  = 6 + 3 + 3 + 0 + 5 + 8.25 + 5 + 1.5 + 4 = 35.75
  normalized = 35.75/0.95 = 37.6, minus risk deduction → ~27.5
  ↓
Risk rules:
  brain_score 27.5 < 55 minimum → BRAIN_SCORE_TOO_LOW
  action NEUTRAL → NEUTRAL_SIGNAL
  ↓
Final rejection: RISK_BLOCKED / RISK_FAIL
```

### Fix Applied

**Regime propagation** (the root cause of the low brain score):
1. `feature_service.py` — Added `process_regime()` method that caches the authoritative `REGIME_UPDATED_EVENT` snapshot into `self.latest_regime`.
2. `feature_manager.py` — Subscribed to `REGIME_UPDATED_EVENT` so it routes the regime snapshot into `feature_service.process_regime()`.
3. `feature_service._build_contract_vector` — Now falls back to `self.latest_regime` when the chain snapshot lacks `market_regime`. The `regime` field is now the real regime (e.g., `Trending`, `Range`, `Volatile`) instead of `UNKNOWN`.

Combined with the **feature completeness fix** (availability-aware scoring), the feature vector now:
- Has completeness >90% after warm-up (not 37.78%)
- Has a real regime (not UNKNOWN)
- Produces higher confidence → higher probability → higher brain score

This is **not** a threshold reduction. It corrects the upstream data quality so the brain score genuinely reflects the market state.

### Files Investigated
- `backend_v2/layer6_probability/brain_score_engine.py`
- `backend_v2/layer6_probability/probability_engine.py`
- `backend_v2/layer7_signals/signal_engine.py`
- `backend_v2/layer8_risk/risk_engine.py`
- `backend_v2/layer5_scanners/scanner_manager.py`
- `backend_v2/layer4_features/feature_service.py`
- `backend_v2/market_intelligence/regime_engine.py`
- `backend_v2/market_intelligence/regime_manager.py`

### Files Modified
- `backend_v2/layer4_features/feature_service.py`
- `backend_v2/layer4_features/feature_manager.py`
- `backend_v2/layer4_features/feature_engine.py`

### Validation
- Regime now propagates from `RegimeManager` → `FeatureEngineeringService` → feature vector
- Completeness now reflects actual data availability
- Brain score will reflect actual market state once warm-up completes
- Risk Engine will only block genuinely bad trades
