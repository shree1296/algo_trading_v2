from __future__ import annotations

from typing import Any


def map_login_url(login_url: str | None) -> dict[str, Any]:
    return {"login_url": login_url or ""}


def map_callback(payload: dict[str, Any] | None) -> dict[str, Any]:
    data = payload or {}
    return {"message": "Login Successful", "user_id": data.get("user_id")}


def map_status(payload: dict[str, Any] | None) -> dict[str, Any]:
    data = payload or {}
    result = {
        "logged_in": bool(data.get("logged_in", False)),
        "status": data.get("status", "offline"),
        "market_available": bool(data.get("market_available", False)),
        "mode": data.get("mode", "offline"),
    }
    # Pass through DI diagnostic fields when present
    if "service_type" in data:
        result["service_type"] = data["service_type"]
    if "di_status" in data:
        result["di_status"] = data["di_status"]
    if "di_error_info" in data:
        result["di_error_info"] = data["di_error_info"]
    return result


def map_profile(payload: dict[str, Any] | None) -> dict[str, Any]:
    return {"profile": payload or {}}


def map_margins(payload: dict[str, Any] | None) -> dict[str, Any]:
    return {"margins": payload or {}}


def map_positions(payload: list[dict[str, Any]] | None) -> dict[str, Any]:
    return {"positions": payload or []}


def map_holdings(payload: list[dict[str, Any]] | None) -> dict[str, Any]:
    return {"holdings": payload or []}


def map_session(payload: dict[str, Any] | None) -> dict[str, Any]:
    data = payload or {}
    logged_in = bool(data.get("access_token")) and bool(data.get("user_id"))
    return {
        "logged_in": logged_in,
        "session": data,
    }


def map_logout(payload: dict[str, Any] | None) -> dict[str, Any]:
    return payload or {"message": "Logged out successfully"}
