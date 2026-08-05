# IMPORT_REPLACEMENT_REPORT.md

## Import Replacement: `backend.data.instrument_service` → `backend_v2.data.instrument_service`

**Status:** ✅ COMPLETE

---

## 1. Import Replacements

| File | Old Import | New Import |
|------|-----------|-----------|
| `backend_v2/core/underlying_registry.py` | `from backend.data.instrument_service import InstrumentService` | `from backend_v2.data.instrument_service import InstrumentService` |
| `backend_v2/data/instrument_service.py` | `from backend.data.instrument_service import InstrumentService` | Self-contained (native) — no legacy import |

## 2. Native Consumers (unchanged, already native)

| File | Import |
|------|--------|
| `backend_v2/layer1_market/option_chain_service.py` | `from backend_v2.data.instrument_service import InstrumentService` |
| `backend_v2/layer3_optionchain/expiry_manager.py` | `from backend_v2.data.instrument_service import InstrumentService` |

## 3. CSV Path Replacements

| File | Old Path | New Path |
|------|---------|---------|
| `backend_v2/layer1_market/market_state.py` | `Path(...).parents[2] / "data" / "instruments.csv"` | `Path(__file__).resolve().parents[1] / "data" / "instruments.csv"` (backend_v2/data) |
| `backend_v2/market_intelligence/sector_index_registry.py` | `Path(...).parents[2] / "data" / "instruments.csv"` | `Path(__file__).resolve().parents[1] / "data" / "instruments.csv"` (backend_v2/data) |

## 4. Verification

`rg "^\s*(from|import)\s+backend\." backend_v2 --glob "*.py"` → **0 matches**

No `backend.*` import remains in `backend_v2`.

## 5. Public API Preservation

All public methods of `InstrumentService` are preserved with identical signatures:
`load_instruments()`, `download_instruments()`, `build_token_symbol_map()`,
`get_token()`, `get_symbol()`, `get_lot_size()`, `get_strike_step()`,
`normalize_symbol()`, `is_supported()`, `iter_underlyings()`, `update_registry()`.

`InstrumentDiscoveryService` retained with `discover_underlyings()` and `update_registry()`.

No downstream code required modification.
