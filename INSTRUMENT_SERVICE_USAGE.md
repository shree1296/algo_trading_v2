# INSTRUMENT_SERVICE_USAGE.md

## Instrument Service Migration — Phase 1 Audit

**Date:** Production migration run
**Scope:** Audit every usage of `backend.data.instrument_service` across the repository.

---

## 1. Summary

The legacy `backend.data.instrument_service.InstrumentService` was the final runtime
dependency that `backend_v2` still imported from the legacy `backend/` package.

This audit catalogued every usage and classified each as either:
- **Native (backend_v2)** — already pointing at `backend_v2.data.instrument_service`
- **Legacy (backend)** — required migration to the native service

---

## 2. Audit Findings

### 2.1 Root imports of `backend.data.instrument_service` (legacy → migrated)

| File | Usage | Status |
|------|-------|--------|
| `backend_v2/core/underlying_registry.py` | `from backend.data.instrument_service import InstrumentService` → `_discover_from_csv()` | **MIGRATED** → `backend_v2.data.instrument_service` |
| `backend_v2/data/instrument_service.py` | `from backend.data.instrument_service import InstrumentService` (legacy wrapper) | **MIGRATED** → rewritten as native service |

### 2.2 Native consumers (already on `backend_v2.data.instrument_service`)

| File | Usage |
|------|-------|
| `backend_v2/layer1_market/option_chain_service.py` | `InstrumentService.load_instruments()` |
| `backend_v2/layer3_optionchain/expiry_manager.py` | `InstrumentService.load_instruments()` |

These consumers already imported the native module path. They only require
`load_instruments()` to keep working, which the native service provides.

### 2.3 Legacy backend files (NOT in scope — `backend/` must not be deleted)

| File | Usage (legacy, self-contained within `backend/`) |
|------|-------|
| `backend/main.py` | Legacy startup |
| `backend/data/option_chain_service.py` | Legacy option chain |
| `backend/api/routes/instrument_service.py` | Legacy instrument API |
| `backend/api/routes/market_routes.py` | Legacy market routes |
| `backend/data/subscription_manager.py` | Legacy subscription |
| `backend/data/scanner_stream.py` | Legacy scanner |
| `backend/data/risk_worker.py` | Legacy risk worker |
| `backend/learning/learning_orchestrator.py` | Legacy learning |
| `backend/data/option_recorder.py` | Legacy option recorder |
| `backend/data/option_chain_worker.py` | Legacy option chain worker |
| `backend/data/option_chain_stream.py` | Legacy option chain stream |
| `backend/broker/market_snapshot_manager.py` | Legacy market snapshot |
| `backend/api/routes/websocket_routes.py` | Legacy websocket routes |
| `backend/api/routes/scanner_stream.py` | Legacy scanner stream |
| `backend/api/routes/option_chain_stream.py` | Legacy option chain stream |
| `backend/api/routes/market_stream_service.py` | Legacy market stream |
| `backend/api/routes/main_distributed.py` | Legacy distributed main |
| `backend/api/routes/debug.py` | Legacy debug |

> These legacy files are internal to `backend/` and do not affect `backend_v2` self-containment.
> They are documented for the safe-deletion checklist only.

---

## 3. Dependency Graph (post-migration)

```
backend_v2/core/underlying_registry.py
        │
        ▼
backend_v2/data/instrument_service.py   (native, self-contained)
        │
        ├── backend_v2/data/instruments.csv   (owned CSV)
        │
        └── backend_v2/broker/zerodha/kite_client.py  (native refresh)
```

No `backend.*` import in the runtime path.

---

## 4. Classification by subsystem

| Subsystem | Status |
|-----------|--------|
| Scanner | Clean — uses underlying_registry (native) |
| Execution | Clean — native broker path |
| Option chain | Clean — `option_chain_service.py` native |
| Subscription manager | Clean — native |
| Market feed | Clean — native |
| Broker router | Clean — native |
| UnderlyingRegistry | **MIGRATED** — native InstrumentService |
| InstrumentDiscoveryService | **MIGRATED** — native InstrumentService |

---

## 5. Conclusion

The only legacy `backend.data.instrument_service` imports in `backend_v2` were the two
files identified in §2.1. Both have been migrated to the native
`backend_v2.data.instrument_service`. No runtime dependency on `backend/` remains.
