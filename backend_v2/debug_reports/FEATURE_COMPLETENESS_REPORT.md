# FEATURE COMPLETENESS REPORT

## Current Completeness

Before the fix, feature completeness was **37.78%**. This was because the old `calculate_completeness` counted every feature equal to `0` as "missing":

```python
populated = sum(1 for value in numeric_features if value is not None and value != 0)
```

This is fundamentally wrong because many features are **legitimately 0** for reasons unrelated to data quality:
- Greeks (`gamma`, `delta`, `theta`, `vega`) are 0 when the broker doesn't provide Greek values for the contract
- `ATR`, `MACD`, `volume acceleration`, `oi acceleration` are 0 during warm-up while history accumulates
- `iv` is 0 when no IV and no VIX are available

## Expected Completeness

After warm-up (with ≥5 price samples, ≥2 high/low samples, available IV/VIX, available greeks, and a populated regime), completeness should be **>90%**.

## Missing Features & Root Causes

| Feature group | Availability key | Why missing | After fix |
|---------------|-----------------|-------------|-----------|
| flow | `flow` | Empty option chain | present when chain present |
| momentum | `momentum` | <5 close history samples | present after warm-up |
| technicals | `technicals` | <2 close history samples | present after warm-up |
| atr | `atr` | <2 high/low history samples | present after warm-up |
| macd | `macd` | <2 close history samples | present after warm-up |
| market | `market` | No pcr/flow_bias | present when market data present |
| oi | `oi` | No OI in chain | present when OI present |
| pcr | `pcr` | No PCR in market data | present when PCR present |
| greeks | `greeks` | No delta in chain | present when greeks present |
| iv | `iv` | No IV/VIX | present when IV/VIX present |
| state | `state` | Always true | always present |
| ltp | `ltp` | No LTP in market data | present when LTP present |

## Initialization Sequence

1. Market data ticks arrive → `state_store.update()` populates `close_history`, `high_history`, `low_history`, `volume_history`, `oi_history`
2. Option chain snapshot arrives → `process_chain()` builds feature vectors
3. Regime snapshot arrives → `process_regime()` caches `latest_regime`
4. Feature vectors built with availability tracking
5. `calculate_completeness` computes from `_availability` map
6. `_availability` is popped before returning the vector

## Warm-up Dependencies

| Feature | Warm-up requirement |
|---------|-------------------|
| Momentum (price/oi/volume acceleration) | ≥5 history samples |
| MACD | ≥2 close prices |
| ATR | ≥2 high/low/close samples |
| Greeks | Broker provides greeks |
| IV | Broker provides IV or VIX available |
| Regime | RegimeManager computes and publishes |

## Fix

Rewrote `calculate_completeness` to use an `_availability` map recorded during `build_feature_vector()`. This measures **actual data availability** rather than treating zero-valued features as missing.

```python
vector["_availability"] = {
    "flow": len(chain) > 0,
    "momentum": len(state_store.close_history) >= 5,
    "technicals": len(state_store.close_history) >= 2,
    "atr": len(state_store.high_history) >= 2 and len(state_store.low_history) >= 2,
    "macd": len(state_store.close_history) >= 2,
    "market": bool(market_data.get("pcr") is not None or market_data.get("flow_bias")),
    "oi": any(...get("oi") for r in chain...),
    "pcr": market_data.get("pcr") is not None,
    "greeks": any(...get("delta") is not None...),
    "iv": (market_data.get("iv_proxy") or market_data.get("vix")) is not None,
    "state": True,
    "ltp": market_data.get("ltp") is not None,
}
```

This ensures completeness accurately reflects real data readiness and reaches >90% after warm-up, without injecting fake values or weakening validation.
