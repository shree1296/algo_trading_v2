# feature_registry

- **Registry:** FEATURE_REGISTRY
- **Version:** 1.0.0
- **Owner:** Feature Engineering
- **Status:** ACTIVE
- **Schema_version:** 1

## Records

| id | feature | owner | derived_from | status |
| --- | --- | --- | --- | --- |
| FEATURE.MOMENTUM.SCORE | momentum_score | ENG.FEATURE | ["price"] | ACTIVE |
| FEATURE.OI.SCORE | oi_score | ENG.FEATURE | ["open_interest"] | ACTIVE |
| FEATURE.GREEKS.SCORE | greeks_score | ENG.FEATURE | ["delta", "gamma", "theta", "vega"] | ACTIVE |
| FEATURE.VOLATILITY.SCORE | volatility_score | ENG.FEATURE | ["implied_volatility"] | ACTIVE |
| FEATURE.PCR.SCORE | pcr_score | ENG.FEATURE | ["put_call_ratio"] | ACTIVE |
| FEATURE.STRUCTURE.SCORE | market_structure_score | ENG.FEATURE | ["sweeps", "fair_value_gap", "liquidity"] | ACTIVE |
