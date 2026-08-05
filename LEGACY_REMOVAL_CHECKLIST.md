# LEGACY_REMOVAL_CHECKLIST.md

## Safe-Deletion Checklist for Legacy `backend/` Dependencies

**Status:** ✅ Dependency removal complete (backend_v2 self-contained)
**Deletion of `backend/`:** NOT performed — pending 100% runtime certification.

---

## 1. Dependency Removal (DONE)

| Dependency | Removed From backend_v2 | Replaced By |
|-----------|------------------------|-------------|
| `backend.data.instrument_service` | ✅ | `backend_v2.data.instrument_service` |
| `backend/data/instruments.csv` | ✅ | `backend_v2/data/instruments.csv` |
| `backend.broker.zerodha.kite_client` (refresh) | ✅ | `backend_v2.broker.zerodha.kite_client` |

## 2. Verified: `backend_v2` has NO `backend.*` imports

`rg "^\s*(from|import)\s+backend\." backend_v2 --glob "*.py"` → **0 matches**

## 3. Legacy `backend/` files that used `instrument_service` (deletion candidates)

These are internal to `backend/` and DO NOT affect backend_v2. They are listed for
the eventual safe-deletion of `backend/`:

- `backend/main.py`
- `backend/data/option_chain_service.py`
- `backend/api/routes/instrument_service.py`
- `backend/api/routes/market_routes.py`
- `backend/data/subscription_manager.py`
- `backend/data/scanner_stream.py`
- `backend/data/risk_worker.py`
- `backend/learning/learning_orchestrator.py`
- `backend/data/option_recorder.py`
- `backend/data/option_chain_worker.py`
- `backend/data/option_chain_stream.py`
- `backend/broker/market_snapshot_manager.py`
- `backend/api/routes/websocket_routes.py`
- `backend/api/routes/scanner_stream.py`
- `backend/api/routes/option_chain_stream.py`
- `backend/api/routes/market_stream_service.py`
- `backend/api/routes/main_distributed.py`
- `backend/api/routes/debug.py`

## 4. Pre-Deletion Guards (required before deleting `backend/`)

| Check | Status |
|-------|--------|
| `backend_v2` imports no `backend.*` | ✅ Pass |
| `backend_v2` owns its instrument CSV | ✅ Pass |
| `backend_v2` native InstrumentService works | ✅ Pass |
| Full runtime certification (startup, scanners, option chain, broker, execution, AI) | ⏳ Pending |
| 100% test suite passes | ⏳ Pending |

## 5. Deletion Steps (when certified)

1. Run full backend_v2 test suite. Confirm 100% pass.
2. Start backend_v2 app in isolation. Confirm startup + all subsystems.
3. Grep repo for `import backend`, `from backend`, `backend.` — confirm only `backend_v2` remains.
4. Confirm `backend_v2/data/instruments.csv` is the only live instrument catalog.
5. Only then delete `backend/` (archive first).

## 6. Conclusion

Dependency removal is complete. Deletion of `backend/` is deferred until the
100% runtime certification gate is met. See `BACKEND_V2_SELF_CONTAINED_CERTIFICATION.md`.
