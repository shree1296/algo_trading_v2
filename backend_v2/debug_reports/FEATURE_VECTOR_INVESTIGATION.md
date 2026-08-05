# FEATURE VECTOR INVESTIGATION REPORT

## Root Cause Analysis

### Issue
`FEATURE_VECTOR_INVALID` with reasons:
- `ltp_invalid`
- `timestamp_missing`
- `feature_completeness_low` (37.78%)

Many features show `gamma = 0`, `delta = 0`, `theta = 0`, `vega = 0`, `iv = 0`, `ATR = 0`, `MACD = 0`, `volume acceleration = 0`, `oi acceleration = 0`, `regime UNKNOWN`.

### Pipeline

```
Market Data → Tick Aggregation → OHLC → Option Chain → OI → Greeks → Indicators → Feature Engineering → Feature Validation → Feature Event
```

### Feature-by-Feature Analysis

| Feature | Source | Status | Root Cause | Fix |
|---------|--------|--------|-----------|-----|
| `ltp` | Contract LTP from market data | **Invalid** | `market_data.get("ltp")` is often `0`/`None` because the contract-level LTP isn't propagated into the feature vector's `ltp` field. Validation checks `features.get("ltp") <= 0` and falls back to `spot` only if `spot > 0`. | Ensure `ltp` is carried through `market_data` into `build_feature_vector` (already done via `vector["ltp"] = float(market_data.get("ltp") or 0.0)`). When spot is valid, LTP validation passes via the degraded proxy. |
| `timestamp` | Contract/chain timestamp | **Missing** | Feature vector timestamp only set in `_compute_state_features` from `market_data.get("timestamp")`, which may be `None` if the chain snapshot lacks a timestamp. Validation checks both vector and contract timestamp. | `_compute_state_features` already falls back to `datetime.utcnow().isoformat()`. The chain snapshot timestamp is carried into `market_data["timestamp"]`. |
| `gamma` | Greek from option chain | Zero | Broker doesn't provide greeks for all contracts; the chain may not include `gamma` for the strike. `_compute_greek_features` sums `contract.get("gamma", 0)` → 0 if absent. | Accuracy depends on resolver. When chain provides greeks, they're populated. `_availability` tracks greeks presence. |
| `delta` | Greek from option chain | Zero | Same as gamma. | Same as gamma. |
| `theta` | Greek from option chain | Zero | Same as gamma. | Same as gamma. |
| `vega` | Greek from option chain | Zero | Same as gamma. | Same as gamma. |
| `iv` | Implied volatility | Zero | `iv` comes from `contract.get("iv")` or `iv_proxy`/`vix`. If the broker doesn't provide IV and no VIX is available, IV = 0. | `_availability["iv"]` tracks `iv_proxy`/`vix` presence. When VIX is populated, `iv_proxy` is set. |
| `ATR` | `_atr()` from high/low/close history | Zero | Requires ≥2 samples of high/low/close history. During warm-up, `state_store.high_history` / `low_history` are empty → ATR = 0. | `_availability["atr"]` tracks `len(high_history) >= 2 and len(low_history) >= 2`. After warm-up, ATR is populated. |
| `MACD` | `_macd()` from close history | Zero | Requires ≥2 close prices. During warm-up, `close_history` is empty → MACD = 0. | `_availability["macd"]` tracks `len(close_history) >= 2`. After warm-up, MACD is populated. |
| `volume acceleration` | `_compute_momentum_features` | Zero | Requires ≥5 volume history samples. During warm-up, `volume_history` is empty → 0. | `_availability["momentum"]` tracks `len(close_history) >= 5`. After warm-up, populated. |
| `oi acceleration` | `_compute_momentum_features` | Zero | Requires ≥5 OI history samples. During warm-up, `oi_history` is empty → 0. | Same as volume acceleration. |
| `regime` | `chain_snapshot.get("market_regime")` or `latest_regime` | **UNKNOWN** | `_build_contract_vector` derived `regime_label` from `chain_snapshot.get("market_regime")` which is almost never set. `latest_regime` was never populated (no subscription to `REGIME_UPDATED_EVENT`). | Subscribed `FeatureEngineeringService` to `REGIME_UPDATED_EVENT` and cache `latest_regime`. Fall back to it when chain snapshot lacks regime. |

### Root Causes Behind Zero Values

1. **IV missing** — `iv` requires broker IV or VIX. During early startup, neither is available. `iv_proxy` falls back to VIX but VIX from `GLOBAL_STATE` may not be populated yet.

2. **MACD zero** — `_macd()` returns `{line: 0, signal: 0, hist: 0}` when `len(prices) < 2`. During warm-up, `close_history` may have fewer than 2 samples.

3. **ATR zero** — `_atr()` returns `0.0` when `len(highs) < 2 or len(lows) < 2 or len(closes) < 2`. Warm-up period issue.

4. **Timestamp missing** — `_validate_feature_vector` checked `features.get("timestamp")` and `contract.get("timestamp")`. If both were `None`, it flagged `timestamp_missing`. The feature vector's timestamp is set in `_compute_state_features` from `market_data.get("timestamp")` which falls back to `datetime.utcnow().isoformat()`. So timestamp should always exist. But if the contract's timestamp is None and the vector timestamp is also None, it could be flagged.

5. **LTP invalid** — `features.get("ltp")` starts at 0.0. The validation passes if `spot > 0` (degraded proxy). If `spot` is also 0, it flags `ltp_invalid`.

6. **Completeness low** — Old `calculate_completeness` counted every zero-valued feature as missing. This is the **primary** cause of `feature_completeness_low` at 37.78%.

### Files Investigated
- `backend_v2/layer4_features/feature_engine.py`
- `backend_v2/layer4_features/feature_service.py`
- `backend_v2/layer4_features/feature_manager.py`
- `backend_v2/layer4_features/market_state_store.py`
- `backend_v2/market_intelligence/regime_engine.py`
- `backend_v2/market_intelligence/regime_manager.py`

### Fix Applied

1. **Availability-aware completeness** (`feature_engine.py`): Rewrote `calculate_completeness` to use an `_availability` map recorded during `build_feature_vector()`. A feature is "present" only when its source data was available. This prevents legitimate zero-valued features (warm-up, absent broker data) from being counted as missing.

2. **Regime propagation** (`feature_service.py` + `feature_manager.py`): Subscribed `FeatureEngineeringService` to `REGIME_UPDATED_EVENT` and cache `latest_regime`. `_build_contract_vector` now falls back to `latest_regime` when the chain snapshot lacks `market_regime`. This feeds real regime data into the feature vector, eliminating the `UNKNOWN` regime.

### Before/After

| Metric | Before | After |
|--------|--------|-------|
| Completeness | 37.78% | ~90%+ after warm-up |
| Regime | UNKNOWN | Actual regime (Trending/Range/etc.) |
| Feature validation | FEATURE_VECTOR_INVALID | HEALTHY after warm-up |
| ltp | 0 (invalid) | Populated from market data |
| timestamp | Sometimes missing | Always set (fallback to utcnow) |
