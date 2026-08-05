# SELF_CONTAINMENT_CERTIFICATION.md

## Instrument Service Self-Containment Verification

**Status:** ✅ PASS

---

## 1. Instrument Service Components (all present in `backend_v2`)

| Component | Location | Status |
|-----------|----------|--------|
| Instrument Service | `backend_v2/data/instrument_service.py` | ✅ |
| Registry | `backend_v2/core/underlying_registry.py` | ✅ |
| Contracts | `backend_v2/core/contracts/` | ✅ |
| CSV | `backend_v2/data/instruments.csv` | ✅ |
| Cache | `InstrumentService._cached_df` (singleton) | ✅ |
| Discovery | `InstrumentDiscoveryService` | ✅ |
| Token lookup | `get_token()` / `get_symbol()` | ✅ |
| Metadata | `get_lot_size()`, `get_strike_step()`, `get_expiry_type()`, etc. | ✅ |
| Broker mappings | `backend_v2/broker/` | ✅ |
| Scanner mappings | `backend_v2/layer5_scanners/` | ✅ |
| Option chain mappings | `backend_v2/layer3_optionchain/` | ✅ |

## 2. No `backend.*` Dependency

`rg "^\s*(from|import)\s+backend\." backend_v2 --glob "*.py"` → **0 matches**

## 3. Verification Results

| Check | Result |
|-------|--------|
| CSV loads (118,664 rows) | ✅ |
| Singleton cache (same object on re-load) | ✅ |
| Token lookup `NIFTY 50` → 256265 | ✅ |
| Symbol lookup `256265` → `NIFTY 50` | ✅ |
| Token symbol map (118,664 entries) | ✅ |
| Discovery (241 underlyings) | ✅ |
| Strike step NIFTY = 50 | ✅ |
| Expiry type NIFTY = WEEKLY | ✅ |
| OptionChainService expiries (8) | ✅ |
| Regression tests (17 passed) | ✅ |

## 4. Conclusion

`backend_v2` is self-contained with respect to the instrument service. It satisfies
all self-containment requirements listed in the migration spec, without importing
`backend.*`.
