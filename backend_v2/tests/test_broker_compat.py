from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api import broker_router
from backend_v2.core import dependencies as deps
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry


class StubBrokerCompatService:
    def __init__(self) -> None:
        self.calls = []

    def get_login_url(self) -> str:
        self.calls.append("login_url")
        return "https://kite.trade/connect/login?api_key=stub"

    def generate_session(self, request_token: str) -> dict:
        self.calls.append(("callback", request_token))
        return {"user_id": "stub-user", "access_token": "stub-token"}

    def get_status(self) -> dict:
        self.calls.append("status")
        return {"logged_in": False, "status": "offline", "market_available": False, "mode": "offline"}

    def logout(self) -> dict:
        self.calls.append("logout")
        return {"message": "Logged out successfully"}

    def get_session(self) -> dict | None:
        self.calls.append("session")
        return {"access_token": "stub-token"}

    def get_profile(self) -> dict:
        self.calls.append("profile")
        return {"user_id": "stub-user", "name": "Stub User"}

    def get_margins(self) -> dict:
        self.calls.append("margins")
        return {"equity": {"net": 1000.0, "available": 500.0}}

    def get_positions(self) -> list[dict]:
        self.calls.append("positions")
        return [{"symbol": "NIFTY", "quantity": 1}]

    def get_holdings(self) -> list[dict]:
        self.calls.append("holdings")
        return [{"symbol": "NIFTY", "quantity": 2}]


class StubSessionRepository:
    def __init__(self) -> None:
        self.session = None

    def load(self) -> dict | None:
        return self.session

    def save(self, data: dict) -> None:
        self.session = data

    def clear(self) -> None:
        self.session = None


def build_app():
    app = FastAPI()
    app.include_router(broker_router.router, prefix="/api/v1")
    app.dependency_overrides[deps.get_broker_auth_service] = lambda: StubBrokerCompatService()
    app.dependency_overrides[deps.get_broker_session_repository] = lambda: StubSessionRepository()
    return app


def test_login_url_without_registered_service_returns_fallback():
    app = FastAPI()
    app.include_router(broker_router.router, prefix="/api/v1")
    client = TestClient(app)

    response = client.get("/api/v1/zerodha/login-url")
    assert response.status_code == 200
    assert "login_url" in response.json()
    assert isinstance(response.json()["login_url"], str)
    assert response.json()["login_url"].startswith("https://kite.zerodha.com/connect/login")
    assert "api_key=" in response.json()["login_url"]


def test_broker_compat_endpoints():
    app = build_app()
    client = TestClient(app)

    login_url = client.get("/api/v1/zerodha/login-url")
    assert login_url.status_code == 200
    assert login_url.json()["login_url"].startswith("https://")

    profile = client.get("/api/v1/zerodha/profile")
    assert profile.status_code == 200
    assert profile.json()["profile"]["user_id"] == "stub-user"

    margins = client.get("/api/v1/zerodha/margins")
    assert margins.status_code == 200
    assert margins.json()["margins"]["equity"]["net"] == 1000.0

    positions = client.get("/api/v1/zerodha/positions")
    assert positions.status_code == 200
    assert positions.json()["positions"][0]["symbol"] == "NIFTY"

    holdings = client.get("/api/v1/zerodha/holdings")
    assert holdings.status_code == 200
    assert holdings.json()["holdings"][0]["symbol"] == "NIFTY"

    status = client.get("/api/v1/zerodha/status")
    assert status.status_code == 200
    assert status.json()["logged_in"] is False

    logout = client.post("/api/v1/zerodha/logout")
    assert logout.status_code == 200
    assert logout.json()["message"] == "Logged out successfully"

    session = client.get("/api/v1/zerodha/session")
    assert session.status_code == 200
    assert session.json()["logged_in"] is False

    callback = client.get("/api/v1/callback", params={"request_token": "abc123"})
    assert callback.status_code == 200
    assert callback.json()["message"] == "Login Successful"

    zerodha_callback = client.get("/api/v1/zerodha/callback", params={"request_token": "abc123"})
    assert zerodha_callback.status_code == 200
    assert zerodha_callback.json()["message"] == "Login Successful"


def test_broker_lifecycle_integration():
    lifecycle = LifecycleManager(
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    lifecycle._initialize_layer9_execution()
    assert lifecycle.service_registry.has("execution_manager")
    assert lifecycle.dependency_container.resolve("execution_manager") is not None
