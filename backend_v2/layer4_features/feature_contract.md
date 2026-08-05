# Layer 4 Feature Contract Specification

**Version:** 2.0
**Owner:** Layer 4 Feature Engineering (`feature_engine.py`, `market_state_store.py`)
**Status:** Stage 2 — Production Feature Correctness
**Scope:** Authoritative API contract for every Layer 4 feature consumed by Layers 5–8 and Layer 11.

This document is the single source of truth for Layer 4 feature names, types, units,
ranges, normalized ranges, availability conditions, producers, consumers, dependencies,
and formulas. Downstream layers MUST consume these values as-is and MUST NOT re-derive
or re-normalize them.

---

## 1. Feature Grouping

| Group | Subsection | Features |
|---|---|---|
| Open Interest Intelligence | §2 | oi_buildup, long_buildup, short_buildup, long_unwinding, short_covering (+ `_entry` dicts) |
| OI Level | §3 | total_oi, delta_oi, oi_change_pct, long_oi_pct, short_oi_pct, oi_imbalance, oi_strength |
| Momentum | §4 | price_acceleration, oi_acceleration, volume_acceleration (+ availability) |
| Market Structure | §5 | max_pain_distance, max_pain_distance_pct, max_pain_drift(_abs/_pct), magnet_strength, spread_pct, atm_concentration |
| Greeks | §6 | delta, gamma, theta, vega, gamma_k, gamma_exposure_pct, gamma_proxy, delta_bias, gamma_bias |
| Volatility | §7 | iv_proxy, iv_rank, volatility_pct, iv_state, avg_ce/pe/atm/otm_iv, volume_shock |
| Technicals | §8 | ema_9/21/50, vwap, rsi_14, atr_14, bollinger_upper/middle/lower, macd_line/signal/hist |
| Market/Regime | §9 | regime, trend_regime, volatility_regime, market_breadth, market_sentiment, flow_bias |
| PCR | §10 | pcr, change_pcr, pcr_change_pct |
| Derived Scores | §11 | sentiment_score, feature_strength, regime_adjusted_score, completeness_score |
| Metadata | §12 | feature_state, history_depth, history_ready, warmup_progress, feature_available, feature_version |

---

## 2. Open Interest Intelligence (OI-Weighted)

Replaces legacy strike-counting with OI-weighted magnitudes. Each flow exposes a raw
magnitude, normalized magnitude, confidence, and a WEAK/MODERATE/STRONG/EXTREME
classification via an `_entry` sub-dict, while preserving the legacy scalar key.

**Formula (per strike within ±200 pts of spot):**
```
coi = ce_change_oi + pe_change_oi
mag = |coi|
if coi > 0 and price_up:   long_buildup   += mag
if coi > 0 and not up:     short_buildup  += mag
if coi < 0 and price_up:   short_covering += mag
if coi < 0 and not up:     long_unwinding += mag
flow_oi_total = sum(mag)
```

| Feature | Formula | Units | Range | Normalized | Availability | Producer | Consumers |
|---|---|---|---|---|---|---|---|
| `long_buildup` | Σ\|coi\| over long-buildup strikes | contracts | ≥0 | `entry.normalized` | chain + flow volume | FeatureEngine | Scanner, Probability, Confidence, BrainScore |
| `long_buildup_entry` | {raw, normalized, confidence, classification, magnitude} | mixed | raw≥0, norm 0–1 | 0–1 | chain + flow | FeatureEngine | AI/explainability |
| `short_buildup` | Σ\|coi\| short-buildup strikes | contracts | ≥0 | `entry.normalized` | chain + flow | FeatureEngine | Scanner, Probability, BrainScore |
| `short_buildup_entry` | {raw, normalized, confidence, classification} | mixed | norm 0–1 | 0–1 | chain + flow | FeatureEngine | AI/explainability |
| `long_unwinding` | Σ\|coi\| long-unwinding strikes | contracts | ≥0 | `entry.normalized` | chain + flow | FeatureEngine | Scanner, Probability, BrainScore |
| `long_unwinding_entry` | {raw, normalized, confidence, classification} | mixed | norm 0–1 | 0–1 | chain + flow | FeatureEngine | AI/explainability |
| `short_covering` | Σ\|coi\| short-covering strikes | contracts | ≥0 | `entry.normalized` | chain + flow | FeatureEngine | Scanner, Probability, BrainScore |
| `short_covering_entry` | {raw, normalized, confidence, classification} | mixed | norm 0–1 | 0–1 | chain + flow | FeatureEngine | AI/explainability |
| `oi_buildup` | long_buildup + short_buildup | contracts | ≥0 | `entry.normalized` | chain + flow | FeatureEngine | Scanner |
| `oi_buildup_entry` | {raw, normalized, confidence, classification} | mixed | norm 0–1 | 0–1 | chain + flow | FeatureEngine | AI |
| `flow_oi_total` | Σ\|coi\| all flows | contracts | ≥0 | — | chain + flow | FeatureEngine | normalization |

**Classification thresholds (on `normalized`):** WEAK <0.25 · MODERATE <0.50 · STRONG <0.75 · EXTREME ≥0.75.

**Availability:** requires `len(chain) > 0` and at least one contract with `change_oi`/`delta_oi`.

---

## 3. OI Level Features

| Feature | Formula | Units | Range | Normalized | Availability | Consumers |
|---|---|---|---|---|---|---|
| `total_oi` | Σ contract OI | contracts | ≥0 | — | oi_len ≥5 | Scanner |
| `delta_oi` | Σ change_oi | contracts | any | — | oi_len ≥5 | BrainScore, Scanner |
| `oi_change_pct` | (delta_oi / total_oi)·100 | % | any | min(1, abs/20) | oi_len ≥5 | Scanner, BrainScore |
| `long_oi_pct` | OI with +ve change / total | ratio | 0–1 | 0–1 | oi_len ≥5 | Confidence, BrainScore |
| `short_oi_pct` | OI with −ve change / total | ratio | 0–1 | 0–1 | oi_len ≥5 | Confidence, BrainScore |
| `oi_imbalance` | long_oi_pct − short_oi_pct | ratio | −1–1 | 0–1 (abs) | oi_len ≥5 | Confidence, Sentiment |
| `oi_strength` | \|oi_imbalance\| | ratio | 0–1 | 0–1 | oi_len ≥5 | FeatureStrength |

---

## 4. Momentum Features

Computed only from rolling history. **Never emits 0 when history is unavailable** — returns `None` with an explicit `momentum_availability` map.

**Formula (window = last 5 bars):**
```
price_acceleration = (P[-1]-P[-3]) - (P[-3]-P[-5])
oi_acceleration    = (OI[-1]-OI[-3]) - (OI[-3]-OI[-5])
volume_acceleration = (V[-1]-V[-3]) - (V[-3]-V[-5])
```

| Feature | Formula | Units | Availability | Normalized | Consumers |
|---|---|---|---|---|---|
| `price_acceleration` | Δ² price | index pts | close_len ≥5 | abs/100 cap 0–1 | Scanner, Confidence, BrainScore, Sentiment |
| `oi_acceleration` | Δ² OI | contracts | oi_len ≥5 | abs/20 cap 0–1 | Scanner, Confidence, BrainScore |
| `volume_acceleration` | Δ² volume | contracts | volume_len ≥5 | abs/5 cap 0–1 | Scanner, Confidence, BrainScore |
| `momentum_availability` | {price, oi, volume: bool} | — | — | — | downstream gating |

**Normalization contract:** The ONLY normalization is performed in Layer 4 `_normalization_metadata`
and `feature_service._normalize_features`. Downstream MUST NOT re-normalize.

---

## 5. Market Structure Features

### 5.1 Max Pain
| Feature | Formula | Units | Range | Normalized | Availability | Consumers |
|---|---|---|---|---|---|---|
| `max_pain_distance` | \|spot − max_pain\| | index pts | ≥0 | — | market_data.max_pain present | Scanner brain_inputs |
| `max_pain_distance_pct` | distance / spot (cap 1) | ratio | 0–1 | 0–1 | max_pain present | Confidence, BrainScore, FeatureStrength |
| `max_pain_drift` | mp[-1] − mp[-2] | index pts | any | — | max_pain_history ≥2 | BrainScore, Scanner |
| `max_pain_drift_abs` | \|mp[-1] − mp[-2]\| | index pts | ≥0 | — | max_pain_history ≥2 | explainability |
| `max_pain_drift_pct` | drift_abs / \|mp_prev\| | ratio | any | — | max_pain_history ≥2 | explainability |
| `max_pain_drift_available` | bool | — | — | — | max_pain_history ≥2 | gating |
| `previous_max_pain` | mp[-2] | index pts | — | — | max_pain_history ≥2 | explainability |

`max_pain_drift` is derived from **max_pain_history movement**, NOT spot drift.

### 5.2 Magnet
| Feature | Formula | Units | Presence |
|---|---|---|---|
| `magnet_strength` | 0.7·(1−distance_pct) + 0.3·atm_concentration_raw | normalized 0–1 | computed in Layer 4 |

### 5.3 Spread
| Feature | Formula | Units | Range | Normalized | Consumers |
|---|---|---|---|---|---|
| `spread_pct` | mean((ask−bid)/mid) over chain | % | ≥0 | min(1, /10) | Confidence, FeatureStrength, Scanner |

### 5.4 ATM Concentration
| Feature | Formula | Units | Range | Availability | Consumers |
|---|---|---|---|---|---|
| `atm_concentration` | ATM-band OI / total OI (band = spot ±2%) | ratio | 0–1 | total_oi >0 | Risk (`_detect_risks`) |
| `atm_concentration_raw` | same as above | ratio | 0–1 | total_oi >0 | explainability |
| `atm_concentration_normalized` | min(1, raw/0.5) | ratio | 0–1 | total_oi >0 | Risk |
| `atm_concentration_available` | total_oi >0 | bool | — | — | gating |

---

## 6. Greeks

### 6.1 DiGamma K / Gamma Exposure
```
gamma_k = Σ (gamma · OI · spot · 0.01)          # dealer P&L for a 1% spot move
gamma_exposure_pct = min(1, |gamma_k| / (|net_delta|·total_oi·0.01))  # normalized 0–1
gamma_proxy = gamma_exposure_pct                 # genuine gamma-derived metric
```

| Feature | Formula | Units | Range | Normalized | Consumers |
|---|---|---|---|---|---|
| `delta` | OI-weighted mean delta | ratio | −1–1 | abs·100 | BrainScore, Confidence, Scanner |
| `gamma` | OI-weighted mean gamma | per-point | any | — | BrainScore |
| `theta` | OI-weighted mean theta | currency/day | any | abs·10 | BrainScore |
| `vega` | OI-weighted mean vega | currency/vol | any | /1000 | BrainScore |
| `gamma_k` | Σ gamma·OI·spot·0.01 | currency | any | — | AI |
| `gamma_exposure_pct` | see above | ratio | 0–1 | 0–1 | Confidence, FeatureStrength, BrainScore |
| `gamma_proxy` | = gamma_exposure_pct | ratio | 0–1 | 0–1 | Scanner (backward compat), BrainScore |
| `delta_bias` | BULLISH/BEARISH/NEUTRAL | enum | — | — | AI |
| `gamma_bias` | LONG_GAMMA/SHORT_GAMMA/NEUTRAL | enum | — | — | AI |

**Naming:** identical `delta`, `gamma`, `theta`, `vega`, `iv` everywhere in Layer 4. No aliases, no duplicate keys.

---

## 7. Volatility Features

| Feature | Formula | Units | Range | Normalized | Consumers |
|---|---|---|---|---|---|
| `iv_proxy` | avg_ATM_iv else avg_all_iv else market iv_proxy/vix | % | >0 | /100 | Scanner, BrainScore |
| `iv_rank` | min(1, iv_proxy/100) | ratio | 0–1 | 0–1 | FeatureStrength, BrainScore |
| `volatility_pct` | = iv_proxy | % | >0 | — | BrainScore, Risk |
| `iv_state` | HIGH/>30 · NORMAL · LOW/<15 | enum | — | — | AI |
| `avg_ce_iv` | mean CE IV | % | >0 | — | AI |
| `avg_pe_iv` | mean PE IV | % | >0 | — | AI |
| `avg_atm_iv` | mean ATM IV | % | >0 | — | IV proxy |
| `avg_otm_iv` | mean OTM IV | % | >0 | — | AI |
| `volume_shock` | 1 if HIGH vol regime else 0 | bool | 0/1 | — | AI |

---

## 8. Technicals

| Feature | Availability | Units |
|---|---|---|
| `ema_9`, `ema_21`, `ema_50` | close_len ≥ 9/21/50 | index pts |
| `vwap` | close_len ≥ 2 | index pts |
| `rsi_14` | close_len ≥ 15 | 0–100 |
| `atr_14` | high/low/close ≥ 15 | index pts |
| `bollinger_upper/middle/lower` | close_len ≥ 20 | index pts |
| `macd_line/signal/hist` | close_len ≥ 26 | index pts |

All return `None` when history insufficient (never fabricated).

---

## 9. Market / Regime Features

| Feature | Source | Range | Consumers |
|---|---|---|---|
| `regime` | regime_data.market_regime/regime | enum | BrainScore, Scanner |
| `trend_regime` | regime_data.trend/market_regime | enum | BrainScore |
| `volatility_regime` | regime_data/volatility_regime | enum NORMAL/HIGH/LOW | volume_shock |
| `market_breadth` | MOMENTUM_BULL→1, BEAR→0, else 0.5 | 0–1 | Sentiment |
| `market_sentiment` | BULLISH/BEARISH/NEUTRAL | enum | AI |
| `flow_bias` | market_data.flow_bias | BULLISH/BEARISH/NEUTRAL | Sentiment |

---

## 10. PCR Features

| Feature | Formula | Units | Availability | Consumers |
|---|---|---|---|---|
| `pcr` | market_data.pcr (default 1.0 only if absent) | ratio | pcr present | Sentiment, BrainScore, Confidence |
| `change_pcr` | change_pcr.pcr_change | delta | change_pcr present | Sentiment |
| `pcr_change_pct` | change_pcr.pcr_change_pct | % | change_pcr present | Sentiment |

---

## 11. Derived Scores

| Feature | Range | Normalized | Consumers |
|---|---|---|---|
| `sentiment_score` | 0–1 | 0–1 | Scanner, Confidence, BrainScore |
| `feature_strength` | 0–1 | 0–1 | Scanner, Confidence, BrainScore, FeatureStrength |
| `regime_adjusted_score` | 0–1 | 0–1 | BrainScore, Scanner |
| `completeness_score` | 0–100 | 0–100 | Confidence, BrainScore, Risk |

---

## 12. Metadata / Warm-up

| Feature | Values | Notes |
|---|---|---|
| `feature_state` | INITIALIZING / WARMING_UP / READY | READY at 50 bars |
| `feature_available` | bool | READY only |
| `history_depth` | dict of lengths | — |
| `history_ready` | bool | — |
| `warmup_progress` | 0–100 | — |
| `feature_version` | "2.0" | — |
| `_availability` | per-feature bools | retained for normalization |
| `feature_availability` | per-feature AVAILABLE/UNAVAILABLE/state | in feature_metadata |
| `_normalization` | documented ranges | in feature_metadata + `normalization` |

---

## 13. Availability States

Every feature exposes one of:
- **AVAILABLE** — feature computed and state == READY
- **WARMING_UP** — feature computed but overall state warming
- **INITIALIZING** — insufficient data
- **UNAVAILABLE** — data source absent

No feature emits fabricated values or substituted neutral defaults.

---

## 14. Normalization Policy

- **0–1** features: `gamma_exposure_pct`, `gamma_proxy`, `magnet_strength`, `max_pain_distance_pct`, `atm_concentration*`, `iv_rank`, `market_breadth`, `sentiment_score`, `feature_strength`, `regime_adjusted_score`, `long/short_oi_pct`, `oi_imbalance`, `oi_strength`.
- **0–100** features: `completeness_score`, `rsi_14`.
- **percent** features: `spread_pct`, `volatility_pct`, `iv_proxy`, `oi_change_pct`, `pcr_change_pct`, `max_pain_drift_pct`.
- **ratio** features: `pcr`, `gamma_exposure_pct`, `atm_concentration`.
- **raw** features: `price_acceleration`, `oi_acceleration`, `volume_acceleration`, `gamma_k`, `max_pain_drift`, `total_oi`, `delta_oi`, greeks.

These are NEVER mixed without explicit `_normalization_metadata` documentation.

---

## 15. Consumers

| Consumer Layer | Consumes |
|---|---|
| Layer 5 Scanner | brain_inputs (oi, momentum, market_structure), feature_strength, completeness_score, feature_state |
| Layer 6 Probability | feature_strength, sentiment_score, momentum, oi, market_structure, greeks, liquidity, completeness |
| Layer 6 Confidence | probability, scanner, feature_strength, sentiment, market_structure, oi, momentum, liquidity, completeness |
| Layer 6 Brain Score | probability, scanner, confidence, feature_strength, completeness, oi, momentum, market_structure, greeks, pcr, regime, patterns, risk |
| Layer 7 Signal | probability, confidence, brain_score, feature_state |
| Layer 8 Risk | spread_pct, gamma_exposure_pct, atm_concentration, completeness_score, volatility_pct, max_pain_distance_pct |
| Layer 11 Learning | feature_metadata, normalization, contribution_breakdown, feature_importance |

---

## 16. Dependencies

| Feature | Depends On |
|---|---|
| OI flows | `ce_change_oi`, `pe_change_oi`, spot |
| momentum | close/oi/volume history (≥5) |
| max_pain_drift | max_pain_history (≥2) |
| magnet_strength | max_pain, spot, atm_concentration |
| gamma_k / gamma_exposure | delta, gamma, oi, spot |
| atm_concentration | chain OI, spot |
| iv_proxy | atm/all IV or market vix |
| spread_pct | bid/ask or market spread |

---

## 17. Change Log

| Version | Date | Change |
|---|---|---|
| 2.0 | Stage 2 | OI-weighted flows; genuine gamma_k/gamma_proxy; max_pain_drift from history; magnet_strength computed in L4; atm_concentration; normalization metadata; per-feature availability |
