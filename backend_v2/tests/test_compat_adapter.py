from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.broker_router import router as broker_router
from backend_v2.api.compat_router import router as compat_router
from backend_v2.api.debug_router import router as debug_router
from backend_v2.api.scanner_router import router as scanner_router
from backend_v2.api.shadow_dashboard_router import router as shadow_dashboard_router
from backend_v2.core import dependencies as deps
from backend_v2.layer3_optionchain.option_chain_manager import OptionChainManager
from backend_v2.layer5_scanners.scanner_manager import ScannerManager
from backend_v2.layer7_signals.signal_manager import SignalManager
from backend_v2.layer9_execution.execution_manager import ExecutionManager
from backend_v2.layer15_governance.governance_manager import GovernanceManager


class StubMarketFeed:
    def is_healthy(self):
        return True


class StubOptionChain:
    def compute_analytics(self, symbol: str):
        return {"symbol": symbol, "implied_vol": 0.25}


class StubSignalManager:
    def get_signals_for_symbol(self, symbol: str):
        return [{"symbol": symbol, "signal": "BUY", "confidence": 0.9, "timestamp": "2026-01-01T00:00:00Z"}]


class StubScannerManager:
    def start(self, scanner_id: str):
        return True

    def stop(self, scanner_id: str):
        return True


class StubExecution:
    def get_broker_profile(self):
        return {"name": "stub-broker"}

    def get_positions(self):
        return [{"symbol": "ABC", "quantity": 10}]

    def get_holdings(self):
        return [{"symbol": "ABC", "value": 1000}]


class StubGovernance:
    def list_patterns(self):
        return [{"id": "p1", "weight": 0.5}]


def setup_app():
    app = FastAPI()
    app.include_router(compat_router, prefix="/api/v1")

    app.dependency_overrides[deps.get_market_feed] = lambda: StubMarketFeed()
    app.dependency_overrides[deps.get_option_chain_manager] = lambda: StubOptionChain()
    app.dependency_overrides[deps.get_signal_manager] = lambda: StubSignalManager()
    app.dependency_overrides[deps.get_scanner_manager] = lambda: StubScannerManager()
    app.dependency_overrides[deps.get_execution_manager] = lambda: StubExecution()
    app.dependency_overrides[deps.get_governance_manager] = lambda: StubGovernance()

    return app


def test_health_and_feed_and_optionchain_and_signals_and_scanner_and_broker():
    app = setup_app()
    client = TestClient(app)

    r = client.get("/api/v1/system/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    r = client.get("/api/v1/market/feed-health")
    assert r.status_code == 200
    assert r.json()["ok"] is True

    r = client.get("/api/v1/optionchain/ABC/analytics")
    assert r.status_code == 200
    body = r.json()
    assert body["symbol"] == "ABC"
    assert "analytics" in body

    r = client.get("/api/v1/signals/ABC")
    assert r.status_code == 200
    signals = r.json()["signals"]
    assert isinstance(signals, list) and signals[0]["symbol"] == "ABC"

    r = client.post("/api/v1/scanner/s1/start")
    assert r.status_code == 200
    assert r.json()["status"] in ("started", "stopped")

    r = client.post("/api/v1/scanner/s1/stop")
    assert r.status_code == 200

    r = client.get("/api/v1/broker/profile")
    assert r.status_code == 200
    assert r.json()["profile"]["name"] == "stub-broker"


def test_execution_manager_adapts_broker_service(monkeypatch):
    class StubBrokerService:
        def get_profile(self):
            return {"name": "broker"}

        def get_positions(self):
            return [{"symbol": "NIFTY", "quantity": 1}]

        def get_holdings(self):
            return [{"symbol": "NIFTY", "quantity": 2}]

    monkeypatch.setattr(deps, "get_broker_auth_service", lambda: StubBrokerService())

    manager = ExecutionManager()

    assert manager.get_broker_profile()["name"] == "broker"
    assert manager.get_positions()[0]["symbol"] == "NIFTY"
    assert manager.get_holdings()[0]["quantity"] == 2


def test_debug_stats_uses_broker_margins(monkeypatch):
    class StubBrokerService:
        def get_margins(self):
            return {"equity": {"available": 25000.0, "net": 30000.0}}

    monkeypatch.setattr(deps, "get_broker_auth_service", lambda: StubBrokerService())

    app = FastAPI()
    app.include_router(debug_router, prefix="/api/v1")

    client = TestClient(app)
    response = client.get("/api/v1/debug/stats")

    assert response.status_code == 200
    assert response.json()["data"]["available_capital"] == 25000.0
    assert response.json()["data"]["available_margin"] == 25000.0


def test_debug_stats_uses_zerodha_auth_margins(monkeypatch):
    from archive.backend_legacy.broker.zerodha import auth as zerodha_auth

    class StubKiteClient:
        def get_margins(self):
            return {
                "equity": {
                    "enabled": True,
                    "net": 1000,
                    "available": {
                        "adhoc_margin": 0,
                        "cash": 0,
                        "opening_balance": 0,
                        "live_balance": 12345.0,
                        "collateral": 0,
                        "intraday_payin": 1000,
                    },
                }
            }

    service = object.__new__(zerodha_auth.ZerodhaAuth)
    service.kite = StubKiteClient()

    monkeypatch.setattr(deps, "get_broker_auth_service", lambda: service)

    app = FastAPI()
    app.include_router(debug_router, prefix="/api/v1")

    client = TestClient(app)
    response = client.get("/api/v1/debug/stats")

    assert response.status_code == 200
    assert response.json()["data"]["available_capital"] == 12345.0


def test_debug_stats_handles_broker_timeout(monkeypatch):
    class StubBrokerService:
        def get_margins(self):
            raise RuntimeError("timeout retrieving margins")

    monkeypatch.setattr(deps, "get_broker_auth_service", lambda: StubBrokerService())

    app = FastAPI()
    app.include_router(debug_router, prefix="/api/v1")

    client = TestClient(app)
    response = client.get("/api/v1/debug/stats")

    assert response.status_code == 200
    assert response.json()["data"]["available_capital"] == 0.0
    assert response.json()["data"]["available_margin"] == 0.0


def test_compat_managers_expose_legacy_adapter_methods():
    option_chain = OptionChainManager()
    signal_manager = SignalManager()
    scanner_manager = ScannerManager()
    governance = GovernanceManager(model_registry=None, approval_engine=None, rollback_manager=None, audit_tracker=None, event_bus=None)

    assert callable(getattr(option_chain, "compute_analytics", None))
    assert callable(getattr(signal_manager, "get_signals_for_symbol", None))
    assert callable(getattr(scanner_manager, "start", None))
    assert callable(getattr(scanner_manager, "stop", None))
    assert callable(getattr(governance, "list_patterns", None))


def test_broker_and_scanner_routers_return_200_with_fallbacks():
    app = FastAPI()
    app.include_router(broker_router, prefix="/api/v1")
    app.include_router(scanner_router, prefix="/api/v1")

    client = TestClient(app)

    assert client.get("/api/v1/zerodha/status").status_code == 200
    assert client.get("/api/v1/zerodha/profile").status_code == 200
    assert client.get("/api/v1/zerodha/margins").status_code == 200
    assert client.get("/api/v1/zerodha/positions").status_code == 200
    assert client.get("/api/v1/zerodha/holdings").status_code == 200
    assert client.get("/api/v1/zerodha/session").status_code == 200
    assert client.get("/api/v1/scanner/status").status_code == 200
    assert client.get("/api/v1/scanner/results").status_code == 200


def test_callback_and_scanner_control_routes_are_compatible():
    app = FastAPI()
    app.include_router(broker_router, prefix="/api/v1")
    app.include_router(scanner_router, prefix="/api/v1")

    client = TestClient(app)

    callback_response = client.get("/api/v1/callback", params={"request_token": "abc123"})
    assert callback_response.status_code == 200
    assert callback_response.json()["message"] == "Login Successful"

    alias_response = client.get("/api/v1/zerodha/callback", params={"request_token": "abc123"})
    assert alias_response.status_code == 200

    start_response = client.post("/api/v1/scanner/start")
    assert start_response.status_code == 200

    stop_response = client.post("/api/v1/scanner/stop")
    assert stop_response.status_code == 200


def test_zerodha_auth_uses_session_access_token(monkeypatch):
    from archive.backend_legacy.broker.zerodha import auth as zerodha_auth

    class StubKiteClient:
        def __init__(self, api_key=None):
            self.api_key = api_key
            self.access_token = None

        def set_access_token(self, token):
            self.access_token = token

        def profile(self):
            return {"user_id": "user-1", "name": "Test User"}

    monkeypatch.setattr(zerodha_auth, "KiteConnect", StubKiteClient)
    monkeypatch.setattr(zerodha_auth.SessionManager, "load_session", lambda: {"access_token": "abc123"})
    monkeypatch.setattr(zerodha_auth.settings, "KITE_API_KEY", "demo-key")

    auth = zerodha_auth.ZerodhaAuth()

    assert auth.kite.access_token == "abc123"
    assert auth.get_profile()["user_id"] == "user-1"


def test_execution_manager_exposes_broker_compat_methods(monkeypatch):
    class StubBrokerService:
        def get_orders(self):
            return [{"order_id": "1", "symbol": "NIFTY", "status": "OPEN"}]

        def get_margins(self):
            return {"equity": {"available": {"live_balance": 25000.0}}}

        def get_funds(self):
            return {"available_margin": 25000.0}

        def get_session(self):
            return {"access_token": "token", "user_id": "u1"}

        def get_profile(self):
            return {"user_id": "u1"}

    monkeypatch.setattr(deps, "get_broker_auth_service", lambda: StubBrokerService())

    manager = ExecutionManager()

    assert manager.get_orders()[0]["symbol"] == "NIFTY"
    assert manager.get_margins()["equity"]["available"]["live_balance"] == 25000.0
    assert manager.get_funds()["available_margin"] == 25000.0
    assert manager.get_session()["access_token"] == "token"
    assert manager.get_login_status()["logged_in"] is True
    assert manager.get_token_validity()["valid"] is True


def test_core_trading_endpoints_return_200():
    app = FastAPI()
    app.include_router(compat_router, prefix="/api/v1")
    app.include_router(broker_router, prefix="/api/v1")
    app.include_router(debug_router, prefix="/api/v1")
    app.include_router(shadow_dashboard_router, prefix="/api/v1")

    client = TestClient(app)

    for path in [
        "/api/v1/system/health",
        "/api/v1/broker/profile",
        "/api/v1/positions",
        "/api/v1/holdings",
        "/api/v1/zerodha/profile",
        "/api/v1/zerodha/margins",
        "/api/v1/zerodha/positions",
        "/api/v1/zerodha/holdings",
        "/api/v1/debug/stats",
        "/api/v1/debug/orders",
        "/api/v1/shadow/dashboard",
    ]:
        response = client.get(path)
        assert response.status_code == 200, path


def test_debug_orders_uses_execution_manager_orders(monkeypatch):
    class StubExecutionManager:
        def get_orders(self):
            return [{"order_id": "1", "symbol": "NIFTY", "status": "OPEN"}]

    from backend_v2.api import debug_router

    monkeypatch.setattr(debug_router.deps, "get_execution_manager", lambda: StubExecutionManager())

    app = FastAPI()
    app.include_router(debug_router.router)

    client = TestClient(app)
    response = client.get("/debug/orders")

    assert response.status_code == 200
    assert response.json()[0]["symbol"] == "NIFTY"
