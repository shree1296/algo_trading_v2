from __future__ import annotations

from typing import Any


def map_scanner_status(payload: dict[str, Any] | bool | None) -> dict[str, Any]:
    if isinstance(payload, dict):
        data = payload
    else:
        data = {}
        if isinstance(payload, bool):
            data = {"running": payload, "status": "RUNNING" if payload else "STOPPED"}
    return {
        "scanner_manager_id": data.get("scanner_manager_id"),
        "running": bool(data.get("running", True)),
        "status": data.get("status", "RUNNING"),
        "candidates": data.get("candidates", []),
        "history": data.get("history", []),
        "signals": data.get("signals", []),
        "market_status": data.get("market_status", "OPEN"),
        "scanned_count": data.get("scanned_count", 0),
        "prediction_count": data.get("prediction_count", 0),
        "decision_funnel": data.get("decision_funnel") or {},
    }


def map_scanner_history(history: list[dict[str, Any]] | None) -> dict[str, Any]:
    return {"history": history or []}


def map_scanner_results(results: list[dict[str, Any]] | None) -> dict[str, Any]:
    return {"results": results or []}


def map_scanner_candidates(candidates: list[dict[str, Any]] | None) -> dict[str, Any]:
    return {"candidates": candidates or []}


def map_scanner_config(config: dict[str, Any] | None) -> dict[str, Any]:
    return {"config": config or {}}


def map_scanner_runtime(runtime: dict[str, Any] | None) -> dict[str, Any]:
    return {"runtime": runtime or {}}
