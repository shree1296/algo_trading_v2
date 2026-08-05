# Import Migration Report — Phase 1

> **Generated:** 2026-07-21  
> **Objective:** Replace every `backend.*` import with `backend_v2.*` where an equivalent implementation already exists.  
> **Policy:** No file deletion, renaming, or code changes beyond import statements. Only update imports.

---

## Summary

| Metric | Value |
|---|---|
| Total legacy `backend.*` import sites in production code | **12** |
| Imports with direct `backend_v2` equivalent (migrated) | **1** |
| Imports without `backend_v2` equivalent (P0 blockers) | **11** |
| Tests with legacy imports (not migrated, non-blocking) | **4** |

---

## Migrated Import

| File | Line | Old Import | New Import | Status |
|---|---|---|---|---|
| `backend_v2/layer1_market/market_feed.py` | 19 | `from backend.config.settings import settings` | `from backend_v2.config import settings` | ✅ **MIGRATED** |

### Verification

- ✅ `backend_v2.config.Settings` class has identical fields: `KITE_API_KEY`, `KITE_API_SECRET`, `KITE_USER_ID`, `KITE_PASSWORD`, `KITE_TOTP`
- ✅ Both classes load from `.env` via `dotenv`
- ✅ Runtime validation confirmed: `settings type == backend_v2.config`

---

## Blocked Migrations — No backend_v2 Equivalent

These imports have **no replacement** in `backend_v2` and must remain as legacy dependencies until new implementations are built.

### `backend.core.application_lifecycle` (5 sites — P0)

| File | Line | Usage | Blocking Reason |
|---|---|---|---|
| `core/application.py` | 27 | `app_lifecycle.prepare_for_startup()` + `app_lifecycle.shutdown()` | backend_v2 `LifecycleManager` has no `shutdown_event` mechanism |
| `launch.py` | 30 | `app_lifecycle.shutdown()` | No replacement for legacy lifecycle coordination |
| `api/websocket_compat.py` | 11 | `app_lifecycle.shutdown_event` checks | backend_v2 has no `shutdown_event` attribute |
| `layer1_market/subscription_manager.py` | 11 | `app_lifecycle.shutdown_event.is_set()` | Same — no equivalent |
| `layer1_market/market_feed.py` | 14 | `app_lifecycle.register(self)` | No equivalent registration contract in v2 |

### `backend.broker.zerodha.*` (4 sites — P0)

| File | Line | Import | Blocking Reason |
|---|---|---|---|
| `layer1_market/market_feed.py` | 17 | `from backend.broker.zerodha.kite_client import KiteClient` | No broker adapter in backend_v2 |
| `layer1_market/market_feed.py` | 18 | `from backend.broker.zerodha.session_manager import SessionManager` | No replacement |
| `core/dependencies.py` | 341 | `from backend.broker.zerodha.auth import ZerodhaAuth` | Only in legacy |
| `layer9_execution/order_router.py` | 5 | `from backend.broker.zerodha.kite_client import KiteClient` | Order routing requires broker adapter |
| `layer9_execution/broker_router.py` | 18 | `from backend.broker.zerodha.kite_client import KiteClient` | Lazy broker client load |

### `backend.market.market_calendar` (1 site — P1)

| File | Line | Import | Blocking Reason |
|---|---|---|---|
| `api/dashboard_router.py` | 11 | `from backend.market.market_calendar import MarketCalendar` | No `MarketCalendar` in backend_v2 (`backend_v2.core.market_calendar` does not exist) |

---

## Test Files (Not Migrated — Non-blocking)

| File | Line | Legacy Import | Reason |
|---|---|---|---|
| `tests/test_shutdown_lifecycle.py` | 10 | `from backend.core import market_state` | Only used for legacy compatibility testing |
| `tests/test_compat_adapter.py` | 144, 248 | `from backend.broker.zerodha import auth` | Tests legacy auth adapter |
| `tests/test_application_lifecycle.py` | 1 | `from backend.core.application_lifecycle import ApplicationLifecycle` | Tests legacy lifecycle directly |

---

## Runtime Verification Results

| Check | Result |
|---|---|
| Unit tests (import-dependent subset) | ✅ Pass — 1 pre-existing failure (unrelated) |
| Settings import (`backend_v2.config` → `settings`) | ✅ `settings` resolves to `backend_v2.config` |
| EventBus initialization | ✅ `EventBus` class loaded, `subscribers = []` |
| App factory (`create_app()`) | ✅ 59+ routes registered |
| market_feed import chain | ✅ `WebsocketManager` loads cleanly |

---

## Next Steps (Phase 2)

1. **Build broker adapter** in `backend_v2` to replace `backend.broker.zerodha.*`
2. **Implement `MarketCalendar`** in `backend_v2` (or use `layer0_system.storage_lifecycle_manager`'s `_is_market_open_safe` approach)
3. **Eliminate `app_lifecycle`** dependency by adding shutdown event support to `backend_v2`'s `LifecycleManager`
4. After all replacements are built, retest: `python -m pytest backend_v2/tests/ -x -q`
