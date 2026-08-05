from __future__ import annotations

from typing import Any


def map_health(payload: dict[str, Any] | None) -> dict[str, Any]:
    data = payload or {}
    return {"status": data.get("status", "ok"), "details": data}


def map_metrics(payload: dict[str, Any] | None) -> dict[str, Any]:
    data = payload or {}
    return {"metrics": data or {"total_samples": 0, "avg_mean": 0.0}}


def map_lifecycle(payload: dict[str, Any] | None) -> dict[str, Any]:
    data = payload or {}
    return {"state": data.get("state", "ready"), "details": data}


def map_dependencies(payload: list[str] | None) -> dict[str, Any]:
    deps = payload or []
    return {"dependencies": deps}


def map_status(payload: dict[str, Any] | None) -> dict[str, Any]:
    data = payload or {}
    return {"monitoring": data or {"total_samples": 0, "avg_mean": 0.0}}


def map_alerts(payload: list[dict[str, Any]] | None) -> dict[str, Any]:
    alerts = payload or []
    return {"alerts": alerts}


def map_drift(payload: dict[str, Any] | None) -> dict[str, Any]:
    data = payload or {}
    return {"drift": data or {"drift": False, "delta": 0.0}}


def map_runtime(payload: dict[str, Any] | None) -> dict[str, Any]:
    data = payload or {}
    return {"runtime": {"status": data.get("status", "ready"), "details": data}}


def map_threads(payload: list[dict[str, Any]] | None) -> dict[str, Any]:
    return {"threads": payload or []}


def map_eventbus(payload: dict[str, Any] | None) -> dict[str, Any]:
    data = payload or {}
    return {"eventbus": data or {"service": "event_bus", "status": "HEALTHY"}}
