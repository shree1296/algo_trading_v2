from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from backend_v2.config import settings
from backend_v2.core.dependencies import get_broker_auth_service, get_broker_session_repository
from . import broker_mapper

router = APIRouter()


def _coerce_broker_service(service: Any | None, method_name: str) -> Any:
    if service is None:
        if str(settings.MARKET_MODE).upper() == "LIVE":
            raise RuntimeError(
                f"Broker service is None in LIVE mode. Cannot call {method_name}. "
                "Ensure ZerodhaAuth is properly initialized."
            )
        from backend_v2.core.dependencies import _FallbackBrokerAuthService

        return _FallbackBrokerAuthService()
    method = getattr(service, method_name, None)
    if callable(method):
        return service
    if str(settings.MARKET_MODE).upper() == "LIVE":
        raise RuntimeError(
            f"Broker service does not provide {method_name} in LIVE mode. "
            "Ensure the broker adapter is fully initialized."
        )
    from backend_v2.core.dependencies import _FallbackBrokerAuthService

    return _FallbackBrokerAuthService()


def _invoke_broker_method(service: Any, method_name: str, *args: Any, **kwargs: Any) -> Any:
    service = _coerce_broker_service(service, method_name)
    method = getattr(service, method_name, None)
    if not callable(method):
        raise AttributeError(f"Broker service does not provide {method_name}")
    try:
        return method(*args, **kwargs)
    except Exception:
        if str(settings.MARKET_MODE).upper() == "LIVE":
            raise  # Do NOT fall back to empty data in LIVE mode
        from backend_v2.core.dependencies import _FallbackBrokerAuthService

        fallback = _FallbackBrokerAuthService()
        fallback_method = getattr(fallback, method_name, None)
        if callable(fallback_method):
            return fallback_method(*args, **kwargs)
        raise


@router.get("/zerodha/login-url")
def zerodha_login_url(service: Any = Depends(get_broker_auth_service)) -> dict[str, Any]:
    try:
        login_url = service.get_login_url()
        return {"login_url": login_url}
    except Exception as exc:  # pragma: no cover - defensive compatibility adapter
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/callback")
def zerodha_callback(request_token: str | None = None, service: Any = Depends(get_broker_auth_service)) -> dict[str, Any]:
    try:
        token = request_token or ""
        session_payload = _invoke_broker_method(service, "generate_session", token)
        return broker_mapper.map_callback(session_payload)
    except Exception as exc:  # pragma: no cover - defensive compatibility adapter
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/zerodha/callback")
def zerodha_callback_alias(request_token: str | None = None, service: Any = Depends(get_broker_auth_service)) -> dict[str, Any]:
    try:
        token = request_token or ""
        session_payload = _invoke_broker_method(service, "generate_session", token)
        return broker_mapper.map_callback(session_payload)
    except Exception as exc:  # pragma: no cover - defensive compatibility adapter
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/zerodha/status")
def zerodha_status(service: Any = Depends(get_broker_auth_service)) -> dict[str, Any]:
    try:
        status_payload = _invoke_broker_method(service, "get_status")
        return broker_mapper.map_status(status_payload)
    except Exception as exc:  # pragma: no cover - defensive compatibility adapter
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/zerodha/logout")
def zerodha_logout(service: Any = Depends(get_broker_auth_service)) -> dict[str, Any]:
    try:
        logout_payload = _invoke_broker_method(service, "logout")
        return broker_mapper.map_logout(logout_payload)
    except Exception as exc:  # pragma: no cover - defensive compatibility adapter
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/zerodha/profile")
def zerodha_profile(service: Any = Depends(get_broker_auth_service)) -> dict[str, Any]:
    try:
        profile_payload = _invoke_broker_method(service, "get_profile")
        return broker_mapper.map_profile(profile_payload)
    except Exception as exc:  # pragma: no cover - defensive compatibility adapter
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/zerodha/margins")
def zerodha_margins(service: Any = Depends(get_broker_auth_service)) -> dict[str, Any]:
    try:
        margins_payload = _invoke_broker_method(service, "get_margins")
        return broker_mapper.map_margins(margins_payload)
    except Exception as exc:  # pragma: no cover - defensive compatibility adapter
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/zerodha/positions")
def zerodha_positions(service: Any = Depends(get_broker_auth_service)) -> dict[str, Any]:
    try:
        positions_payload = _invoke_broker_method(service, "get_positions")
        return broker_mapper.map_positions(positions_payload)
    except Exception as exc:  # pragma: no cover - defensive compatibility adapter
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/zerodha/holdings")
def zerodha_holdings(service: Any = Depends(get_broker_auth_service)) -> dict[str, Any]:
    try:
        holdings_payload = _invoke_broker_method(service, "get_holdings")
        return broker_mapper.map_holdings(holdings_payload)
    except Exception as exc:  # pragma: no cover - defensive compatibility adapter
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/zerodha/session")
def zerodha_session(service: Any = Depends(get_broker_auth_service), repository: Any = Depends(get_broker_session_repository)) -> dict[str, Any]:
    try:
        session = _invoke_broker_method(service, "get_session")
        if session is None and repository is not None:
            session = repository.load()
        return broker_mapper.map_session(session)
    except Exception as exc:  # pragma: no cover - defensive compatibility adapter
        raise HTTPException(status_code=500, detail=str(exc)) from exc
