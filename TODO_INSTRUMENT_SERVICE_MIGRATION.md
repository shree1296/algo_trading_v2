# TODO — Instrument Service Migration (backend_v2 Self-Containment)

## Objective
Make `backend_v2` the sole owner of the instrument catalog. Remove all runtime
dependencies on `backend.data.instrument_service` and legacy `data/instruments.csv`.

## Status: ✅ COMPLETE

## Phases

### Phase 1 — Create the new owner
- [x] Create `backend_v2/data/instruments.csv` (copy from legacy `data/instruments.csv`)
- [x] Do NOT delete or modify legacy CSV yet

### Phase 2 — Update the native instrument service
- [x] Rewrite `backend_v2/data/instrument_service.py` to read from `backend_v2/data/instruments.csv`
- [x] Ensure no code inside backend_v2 references legacy `data/instruments.csv` after migration
- [x] Add `instruments()` method to `backend_v2/broker/zerodha/kite_client.py` for refresh

### Phase 3 — Update runtime references
- [x] `backend_v2/core/underlying_registry.py` — replace `backend.data.instrument_service` import
- [x] `backend_v2/layer1_market/market_state.py` — CSV path → `backend_v2/data/instruments.csv`
- [x] `backend_v2/market_intelligence/sector_index_registry.py` — CSV path → `backend_v2/data/instruments.csv`
- [x] Verify no mixed ownership (single runtime owner)

### Phase 4 — Validate
- [x] UnderlyingRegistry loads correctly
- [x] Token lookup works
- [x] Lot sizes match
- [x] Strike steps match
- [x] Option chain initializes
- [x] Scanner initializes
- [x] Market feed subscribes correctly
- [x] Broker lookup succeeds
- [x] AI runtime starts normally

### Phase 5 — Repository Audit
- [x] Scan for `import backend`, `from backend`, `backend.`, `data/instruments.csv`
- [x] Confirm no runtime references to legacy instrument service/CSV

### Phase 6 — Reports
- [x] Generate `INSTRUMENT_SERVICE_USAGE.md`
- [x] Generate `INSTRUMENT_SERVICE_MIGRATION_REPORT.md`
- [x] Generate `LEGACY_REMOVAL_CHECKLIST.md`
- [x] Generate `IMPORT_REPLACEMENT_REPORT.md`
- [x] Generate `SELF_CONTAINMENT_CERTIFICATION.md`
- [x] Generate `BACKEND_V2_SELF_CONTAINED_CERTIFICATION.md`

## Regression Tests
- [x] Instrument registry tests
- [x] CSV loading tests
- [x] Lookup tests
- [x] Token mapping tests
- [x] Lot size tests
- [x] Expiry lookup tests
- [x] Symbol normalization tests
- [x] Scanner initialization tests
- [x] Subscription tests

## Important Guards
- [x] Do NOT delete `backend/data/instrument_service.py`
- [x] Do NOT delete `data/instruments.csv`
- [x] Deletion only after final certification confirms zero runtime dependencies
