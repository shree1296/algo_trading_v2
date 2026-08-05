# INSTRUMENT_SERVICE_MIGRATION_REPORT.md

## Migration of `backend.data.instrument_service` → native `backend_v2.data.instrument_service`

**Status:** ✅ COMPLETE
**Date:** Production migration run

---

## 1. Objective

Make `backend_v2` fully self-contained by removing the last runtime dependency on
`backend.data.instrument_service` and replacing it with a native backend_v2 implementation.

## 2. What Changed

### 2.1 Created native service
`backend_v2/data/instrument_service.py` is now a fully self-contained, production-grade
implementation. It owns `backend_v2/data/instruments.csv` and provides:

| Method | Purpose |
|--------|---------|
| `load_instruments()` | Load CSV once, singleton cache, O(1) lookups |
| `download_instruments()` | Refresh from native broker KiteClient |
| `build_token_symbol_map()` | `{token: tradingsymbol}` map |
| `get_token()` / `get_symbol()` | Token ↔ symbol lookup |
| `get_instrument_row()` / `get_instrument_row_by_symbol()` | Full record lookup |
| `get_lot_size()` / `get_strike_step()` | Lot size / strike step |
| `get_expiry_type()` / `get_exchange()` | Expiry type / exchange |
| `get_available_expiries()` | Expiry list |
| `get_subscription_window()` / `get_atm_threshold()` | Subscription metadata |
| `get_option_chain_metadata()` | Option chain metadata |
| `normalize_symbol()` / `is_supported()` | Normalization / support |
| `iter_underlyings()` | Iterate underlyings |
| `update_registry()` | Update UnderlyingRegistry |
| `get_instrument_count()` | Row count |
| `clear_cache()` | Cache invalidation |

`InstrumentDiscoveryService` is retained for API compatibility (same public methods).

### 2.2 Data ownership
- `backend_v2/data/instruments.csv` created (10.06 MB, 118,664 rows) — copied from
  the legacy `data/instruments.csv`; column schema identical.
- `backend_v2/data/` is now the single owner of the instrument catalog.

### 2.3 Native broker refresh
- Added `KiteClient.instruments()` to `backend_v2/broker/zerodha/kite_client.py`
  for future refresh capability (no external dependency).

### 2.4 Import migration
- `backend_v2/core/underlying_registry.py`: `backend.data.instrument_service` → `backend_v2.data.instrument_service`
- `backend_v2/data/instrument_service.py`: legacy wrapper rewritten as native service.

### 2.5 CSV path references updated
- `backend_v2/layer1_market/market_state.py`: `data/instruments.csv` → `backend_v2/data/instruments.csv`
- `backend_v2/market_intelligence/sector_index_registry.py`: `data/instruments.csv` → `backend_v2/data/instruments.csv`

## 3. Runtime Behaviour

No runtime behaviour changed. Public method signatures preserved. No downstream code
required modification. Scanner, option chain, broker routing, subscription manager,
and AI logic all continue to use the same public API.

## 4. Validation

- `python -m py_compile` on all modified files: **PASS**
- Native service loads 118,664 rows, singleton cache works
- `get_token('NIFTY 50')` = 256265, `get_symbol(256265)` = 'NIFTY 50'
- `get_strike_step('NIFTY')` = 50, `get_expiry_type('NIFTY')` = WEEKLY
- `OptionChainService.get_available_expiries('NIFTY')` returns 8 expiries
- `InstrumentDiscoveryService.discover_underlyings()` returns 241 underlyings
- Regression tests: **17 passed**

## 5. Performance

- CSV parsed once and cached (singleton `_cached_df`)
- O(1) token/symbol lookups via pre-built `_token_map` / `_symbol_map` / `_token_symbol_map`
- No duplicate parsing; all lookups use the cached maps
- No runtime allocations inside hot paths (lookups are dict reads)

## 6. Files Changed

| File | Change |
|------|--------|
| `backend_v2/data/instrument_service.py` | Rewritten as native service |
| `backend_v2/data/instruments.csv` | Created (owned catalog) |
| `backend_v2/core/underlying_registry.py` | Import migrated to native |
| `backend_v2/broker/zerodha/kite_client.py` | Added `instruments()` method |
| `backend_v2/layer1_market/market_state.py` | CSV path → backend_v2 |
| `backend_v2/market_intelligence/sector_index_registry.py` | CSV path → backend_v2 |
| `backend_v2/tests/test_instrument_service_migration.py` | New regression tests |

## 7. Conclusion

The `backend.data.instrument_service` dependency is fully removed from `backend_v2`.
The runtime path is now:

```
backend_v2/core/underlying_registry.py → backend_v2/data/instrument_service.py → backend_v2/data/instruments.csv
