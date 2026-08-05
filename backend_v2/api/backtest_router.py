"""Backtesting API — thin adapter over the authoritative backtest runtime."""

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.services.backtest_orchestrator import BacktestOrchestrator
from backend_v2.services.backtest_projection_service import BacktestProjectionService
from backend_v2.services.backtest_repository import BacktestRepository

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v2/backtest", tags=["backtest"])


class BacktestRunRequest(BaseModel):
    strategy_id: str | None = None
    strategyId: str | None = None
    instrument: str
    date_from: str | None = None
    dateFrom: str | None = None
    date_to: str | None = None
    dateTo: str | None = None
    timeframe: str = "5min"
    initial_capital: float | None = None
    initialCapital: float | None = None
    position_size: float | None = None
    positionSize: float | None = None
    commission: float | None = None
    slippage: float | None = None
    risk_percent: float | None = None
    riskPercent: float | None = None
    max_positions: int | None = None
    maxPositions: int | None = None


class BacktestRunRequestV2(BaseModel):
    strategyId: str | None = None
    instrument: str
    dateFrom: str | None = None
    dateTo: str | None = None
    timeframe: str = "5min"
    initialCapital: float | None = None
    positionSize: float | None = None
    commission: float | None = None
    slippage: float | None = None
    riskPercent: float | None = None
    maxPositions: int | None = None


def _get_or_create_runtime_services() -> tuple[BacktestRepository, BacktestProjectionService, BacktestOrchestrator]:
    container = DependencyContainer()
    repository = container.resolve("backtest_repository")
    projection = container.resolve("backtest_projection_service")
    orchestrator = container.resolve("backtest_orchestrator")
    if repository is None or projection is None or orchestrator is None:
        repository = BacktestRepository()
        projection = BacktestProjectionService(repository=repository)
        orchestrator = BacktestOrchestrator(repository=repository, projection_service=projection)
        container.register("backtest_repository", repository)
        container.register("backtest_projection_service", projection)
        container.register("backtest_orchestrator", orchestrator)
    return repository, projection, orchestrator


@router.get("/strategies")
async def get_strategies():
    _, projection, _ = _get_or_create_runtime_services()
    return projection.get_strategies()


@router.get("/configuration")
async def get_backtest_configuration():
    _, projection, _ = _get_or_create_runtime_services()
    return projection.get_configuration()


@router.post("/run")
async def run_backtest(req: BacktestRunRequest | BacktestRunRequestV2):
    request_payload = _normalize_request(req)
    _, _, orchestrator = _get_or_create_runtime_services()
    return orchestrator.submit_run(request_payload)


@router.get("/{run_id}/status")
async def get_backtest_status(run_id: str):
    _, projection, _ = _get_or_create_runtime_services()
    try:
        return projection.get_status(run_id)
    except KeyError as exc:
        raise HTTPException(404, f"Backtest run {run_id} not found") from exc


@router.get("/{run_id}/summary")
async def get_backtest_summary(run_id: str):
    _, projection, _ = _get_or_create_runtime_services()
    try:
        return projection.get_summary(run_id)
    except KeyError as exc:
        raise HTTPException(404, f"Backtest run {run_id} not found") from exc


@router.get("/{run_id}/trades")
async def get_backtest_trades(run_id: str):
    _, projection, _ = _get_or_create_runtime_services()
    try:
        return projection.get_trades(run_id)
    except KeyError as exc:
        raise HTTPException(404, f"Backtest run {run_id} not found") from exc


@router.get("/{run_id}/equity")
async def get_equity_curve(run_id: str):
    _, projection, _ = _get_or_create_runtime_services()
    try:
        return projection.get_equity(run_id)
    except KeyError as exc:
        raise HTTPException(404, f"Backtest run {run_id} not found") from exc


@router.get("/{run_id}/metrics")
async def get_backtest_metrics(run_id: str):
    _, projection, _ = _get_or_create_runtime_services()
    try:
        return projection.get_metrics(run_id)
    except KeyError as exc:
        raise HTTPException(404, f"Backtest run {run_id} not found") from exc


@router.get("/{run_id}/risk")
async def get_backtest_risk(run_id: str):
    _, projection, _ = _get_or_create_runtime_services()
    try:
        return projection.get_risk(run_id)
    except KeyError as exc:
        raise HTTPException(404, f"Backtest run {run_id} not found") from exc


@router.get("/{run_id}/insights")
async def get_backtest_insights(run_id: str):
    _, projection, _ = _get_or_create_runtime_services()
    try:
        return projection.get_insights(run_id)
    except KeyError as exc:
        raise HTTPException(404, f"Backtest run {run_id} not found") from exc


@router.get("/history")
async def get_backtest_history():
    _, projection, _ = _get_or_create_runtime_services()
    return projection.get_history()


@router.get("/{run_id}")
async def get_backtest_run(run_id: str):
    _, projection, _ = _get_or_create_runtime_services()
    try:
        return projection.get_run_details(run_id)
    except KeyError as exc:
        raise HTTPException(404, f"Backtest run {run_id} not found") from exc


def _normalize_request(req: Any) -> dict[str, Any]:
    if isinstance(req, dict):
        return req
    data = req.model_dump()
    return {
        "strategyId": data.get("strategyId") or data.get("strategy_id"),
        "instrument": data.get("instrument"),
        "dateFrom": data.get("dateFrom") or data.get("date_from"),
        "dateTo": data.get("dateTo") or data.get("date_to"),
        "timeframe": data.get("timeframe", "5min"),
        "initialCapital": data.get("initialCapital") if data.get("initialCapital") is not None else data.get("initial_capital", 1000000.0),
        "positionSize": data.get("positionSize") if data.get("positionSize") is not None else data.get("position_size", 1.0),
        "commission": data.get("commission", 0.0003),
        "slippage": data.get("slippage", 0.001),
        "riskPercent": data.get("riskPercent") if data.get("riskPercent") is not None else data.get("risk_percent", 1.0),
        "maxPositions": data.get("maxPositions") if data.get("maxPositions") is not None else data.get("max_positions", 5),
    }

