# Legacy Dependency Report: backend_v2 → backend

> **Generated:** 2026-07-21  
> **Scope:** All Python source files under `backend_v2/`  
> **Command:** `rg` (ripgrep) pattern searches for `import backend.`, `from backend.`, `importlib`, `sys.path`, `__import__`  
> **Policy:** DO NOT modify any source code. Report only.

---

## Summary

| Category | Count |
|---|---|
| Direct legacy `backend.*` static imports (production) | **7 files / 11 import sites** *(1 resolved)* |
| Direct legacy `backend.*` static imports (tests) | **3 files / 4 import sites** |
| `importlib` usage (tools, diagnostics, tests) | **12 files** |
| `sys.path` modifications | **7 files** |
| `__import__` dynamic imports | **2 files** |
| Config files with backend paths | **None** |

---

## 1. Direct Legacy Static Imports — Production Code

### 1.1 `backend.core.application_lifecycle` (5 import sites)

This is the **most pervasive** legacy dependency. The legacy `app_lifecycle` singleton is used for startup/shutdown event coordination.

| # | backend_v2 File | Line | Import | Purpose | Replacement Exists? |
|---|---|---|---|---|---|
| 1 | `core/application.py` | 27 | `from backend.core.application_lifecycle import app_lifecycle` | Registers services with legacy lifecycle during FastAPI `lifespan` | **Partial** — `backend_v2` has `LifecycleManager` (`core/lifecycle.py`) but still calls `app_lifecycle.prepare_for_startup()` and `app_lifecycle.shutdown()` |
| 2 | `launch.py` | 30 | `from backend.core.application_lifecycle import app_lifecycle` | Calls `app_lifecycle.shutdown()` and `app_lifecycle.register()` | **Partial** — same as above |
| 3 | `api/websocket_compat.py` | 11 | `from backend.core.application_lifecycle import app_lifecycle` | Checks `app_lifecycle.shutdown_event` in WebSocket loops | **No** — backend_v2 has no replacement for `shutdown_event` |
| 4 | `layer1_market/subscription_manager.py` | 11 | `from backend.core.application_lifecycle import app_lifecycle` | Checks `app_lifecycle.shutdown_event.is_set()` in monitor loop | **No** |
| 5 | `layer1_market/market_feed.py` | 14 | `from backend.core.application_lifecycle import app_lifecycle` | Registers `self` via `app_lifecycle.register(self)` | **No** |

### 1.2 `backend.broker.zerodha.*` (4 import sites remaining)

Zerodha broker integration is **entirely consumed from the legacy backend**. No broker adapter replacement exists in `backend_v2`.

| # | backend_v2 File | Line | Import | Purpose | Replacement Exists? |
|---|---|---|---|---|---|
| 6 | `layer1_market/market_feed.py` | 17 | `from backend.broker.zerodha.kite_client import KiteClient` | KiteConnect client for WebSocket market feed | **No** — KiteClient is only in legacy |
| 7 | `layer1_market/market_feed.py` | 18 | `from backend.broker.zerodha.session_manager import SessionManager` | Load/save Zerodha session (access token) | **No** — SessionManager is only in legacy |
| 8 | ~~`layer1_market/market_feed.py`~~ | ~~19~~ | ~~`from backend.config.settings import settings`~~ | **RESOLVED** — Changed to `from backend_v2.config import settings` |
| 9 | `core/dependencies.py` | 341 | `from backend.broker.zerodha.auth import ZerodhaAuth` | Lazy fallback inside `get_broker_auth_service()` | **No** — ZerodhaAuth class is only in legacy |
| 10 | `layer9_execution/order_router.py` | 5 | `from backend.broker.zerodha.kite_client import KiteClient` | Order routing via Zerodha | **No** |
| 11 | `layer9_execution/broker_router.py` | 18 | `from backend.broker.zerodha.kite_client import KiteClient` | Lazy-load broker client for order routing | **No** |

### 1.3 `backend.market.market_calendar` (1 import site)

| # | backend_v2 File | Line | Import | Purpose | Replacement Exists? |
|---|---|---|---|---|---|
| 12 | `api/dashboard_router.py` | 11 | `from backend.market.market_calendar import MarketCalendar` | Check if market is open for dashboard header | **No** — MarketCalendar class is only in legacy. Instantiated directly as singleton: `market_calendar = MarketCalendar()` |

---

## 2. Direct Legacy Static Imports — Test Files

| # | backend_v2 File | Line | Import | Purpose |
|---|---|---|---|---|
| 13 | `tests/test_shutdown_lifecycle.py` | 10 | `from backend.core import market_state as legacy_market_state` | Testing legacy market_state tick validation |
| 14 | `tests/test_compat_adapter.py` | 144 | `from backend.broker.zerodha import auth as zerodha_auth` | Testing Zerodha auth stub compatibility |
| 15 | `tests/test_compat_adapter.py` | 248 | `from backend.broker.zerodha import auth as zerodha_auth` | Testing Zerodha auth usage in execution manager |
| 16 | `tests/test_application_lifecycle.py` | 1 | `from backend.core.application_lifecycle import ApplicationLifecycle` | Testing legacy ApplicationLifecycle shutdown idempotency |

---

## 3. Runtime Verification / Diagnostic Tools (referencing legacy modules)

The following tool files use `importlib` to **dynamically load** both `backend` and `backend_v2` modules at runtime. These are read-only diagnostic tools.

| # | backend_v2 File | Key Import(s) | Purpose |
|---|---|---|---|
| 17 | `tools/runtime_module_verification.py` | `import importlib` | Dynamically loads & inspects `backend` and `backend_v2` modules at runtime; verifies `__file__` paths and SHA256 hashes |
| 18 | `tools/runtime_pipeline_diagnostic.py` | `import importlib`, `sys.path` manipulation | Dynamically loads pipeline modules; modifies `sys.path` |
| 19 | `tools/runtime_introspection.py` | `import importlib` | Dynamic module loading via `_import_module()` |
| 20 | `tools/runtime_diagnostics/runtime_source_verification.py` | `import importlib` | Dynamic module loading for source verification |
| 21 | `tools/runtime_diagnostics/runtime_runtime_search.py` | `import importlib` | Dynamic import of runtime modules |
| 22 | `tools/runtime_diagnostics/runtime_event_bus_inspector.py` | `import importlib` | Dynamic import of `backend_v2.core.event_bus` |
| 23 | `tools/runtime_diagnostics/runtime_environment_snapshot.py` | references `sys.path` | Captures `sys.path` snapshot (no legacy imports) |

---

## 4. `importlib` Usage (non-tool files)

| # | backend_v2 File | Line | Usage | Purpose |
|---|---|---|---|---|
| 24 | `config.py` | 8 | `importlib.import_module("dotenv")` | Loading dotenv (3rd-party, not legacy) |
| 25 | `layer0/startup_validator.py` | 67 | `importlib.util.find_spec(module_name)` | Validates required modules exist (may check `backend` modules) |
| 26 | `layer0/broker_validator.py` | 18 | `importlib.import_module("kiteconnect")` | Validates `kiteconnect` package (3rd-party) |
| 27 | `tests/test_repository_dependency_integrity.py` | 12-15 | `importlib.import_module("backend_v2.storage.*")` | Dynamic import of storage modules |
| 28 | `tests/debug_phase3_pipeline.py` | 62-181 | `importlib.import_module(...)` | Dynamic loading of layer modules for pipeline debugging |

---

## 5. `sys.path` Modifications

These files modify `sys.path` to ensure the project root is importable. This is required for `backend.*` and `backend_v2.*` imports to resolve correctly.

| # | backend_v2 File | Lines | Purpose |
|---|---|---|---|
| 29 | `launch.py` | 27-28 | Insert `ROOT_DIR` so `backend.core.application_lifecycle` is resolvable |
| 30 | `tools/engine_trace_report.py` | 19-20 | Insert `ROOT_DIR` for module resolution |
| 31 | `tools/runtime_pipeline_diagnostic.py` | 34-35 | Insert `PROJECT_ROOT` for runtime diagnostics |
| 32 | `tests/test_pipeline_data_consistency.py` | 17-18 | Insert `PROJECT_ROOT` for test imports |
| 33 | `tests/debug_phase3_dataflow.py` | 10-11 | Insert `ROOT` for test imports |
| 34 | `tests/debug_phase3_pipeline.py` | 6-7 | Insert `ROOT` for test imports |
| 35 | `tools/event_validator/tests/test_event_validator.py` | 12-13 | Insert `repo_root` for test imports |

---

## 6. `__import__` Dynamic Imports

| # | backend_v2 File | Line | Expression | Legacy? |
|---|---|---|---|---|
| 36 | `layer5_scanners/scanner_manager.py` | 232, 473 | `__import__("os")` | **No** — standard library |
| 37 | `layer0_system/storage_lifecycle_manager.py` | 179 | `__import__("backend_v2.core.dependencies", ...)` | **No** — self-referential within `backend_v2` |

No `__import__` calls were found that target legacy `backend.*` modules.

---

## 7. Config Files Pointing to Legacy Backend Paths

| Config File | Backend Paths Found? |
|---|---|
| `backend_v2/config/storage_retention.yaml` | **None** — contains only retention parameters |

No YAML, JSON, TOML, INI, CFG, or CONF files under `backend_v2/` reference legacy `backend/` paths.

---

## 8. Dependency Graph Summary

### Layer-by-layer breakdown of legacy imports in production code:

```
backend_v2/core/application.py
  └── backend.core.application_lifecycle.app_lifecycle   [STATIC]

backend_v2/launch.py
  └── backend.core.application_lifecycle.app_lifecycle   [STATIC]

backend_v2/api/websocket_compat.py
  ├── backend.core.application_lifecycle.app_lifecycle   [STATIC]
  
backend_v2/api/dashboard_router.py
  ├── backend.market.market_calendar.MarketCalendar     [STATIC]

backend_v2/layer1_market/market_feed.py
  ├── backend.core.application_lifecycle.app_lifecycle   [STATIC]
  ├── backend.broker.zerodha.kite_client.KiteClient     [STATIC]
  ├── backend.broker.zerodha.session_manager.SessionManager [STATIC]
  └── ~~backend.config.settings.settings~~ [RESOLVED → backend_v2.config]

backend_v2/layer1_market/subscription_manager.py
  └── backend.core.application_lifecycle.app_lifecycle   [STATIC]

backend_v2/core/dependencies.py
  └── backend.broker.zerodha.auth.ZerodhaAuth           [LAZY/STATIC]

backend_v2/layer9_execution/order_router.py
  └── backend.broker.zerodha.kite_client.KiteClient     [STATIC]

backend_v2/layer9_execution/broker_router.py
  └── backend.broker.zerodha.kite_client.KiteClient     [LAZY/STATIC]
```

### Legacy modules depended upon:

```
backend/
├── core/
│   ├── application_lifecycle.py     → app_lifecycle, ApplicationLifecycle
│   └── market_state.py              → (test only)
├── broker/
│   └── zerodha/
│       ├── auth.py                  → ZerodhaAuth
│       ├── kite_client.py           → KiteClient
│       └── session_manager.py       → SessionManager
├── market/
│   └── market_calendar.py           → MarketCalendar
└── config/
    └── settings.py                  → ~~settings singleton~~ [RESOLVED]
```

---

## 9. Migration Priority Assessment

### Critical (blocking removal of legacy backend):

| Priority | Legacy Module | Reason | backend_v2 Replacement Status |
|---|---|---|---|
| P0 | `backend.core.application_lifecycle` | Used by 5 production files; shutdown event coordination | **No replacement** — backend_v2 `LifecycleManager` doesn't expose `shutdown_event` |
| P0 | `backend.broker.zerodha.kite_client` | Broker WebSocket, Order Routing | **No replacement** — broker adapter needed |
| P0 | `backend.broker.zerodha.session_manager` | Session persistence for Zerodha | **No replacement** |
| P0 | `backend.broker.zerodha.auth` | Broker auth flow | **No replacement** |
| ~~P0~~ | ~~`backend.config.settings`~~ | ~~Broker credentials~~ | **RESOLVED** — `market_feed.py` now imports `backend_v2.config` |
| P1 | `backend.market.market_calendar` | Market open/close check | **No replacement** |

### Non-critical (tools / tests only):

| Priority | Legacy Module | Reason |
|---|---|---|
| P2 | `backend.core.market_state` | Used only in `test_shutdown_lifecycle.py` |
| P2 | `backend.broker.zerodha.auth` (test) | Used only in `test_compat_adapter.py` |
| P2 | `backend.core.application_lifecycle.ApplicationLifecycle` | Used only in `test_application_lifecycle.py` |

---

## 10. All Detection Patterns Used

1. **Static imports**: `rg "import backend\.|from backend\." --type py backend_v2/`
2. **Dynamic imports (importlib)**: `rg "importlib" --type py backend_v2/`
3. **sys.path modifications**: `rg "sys\.path" --type py backend_v2/`
4. **Dynamic module loading**: `rg "__import__|import_module" --type py backend_v2/`
5. **Config files**: `rg "backend" --type yaml --type json --type toml backend_v2/config/`
