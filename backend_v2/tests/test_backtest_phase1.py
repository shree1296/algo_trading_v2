import asyncio

from backend_v2.api.backtest_router import BacktestRunRequest, get_backtest_configuration, get_backtest_status, run_backtest
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.dependencies import set_dependency_container
from backend_v2.services.backtest_repository import BacktestRepository
from backend_v2.services.backtest_projection_service import BacktestProjectionService
from backend_v2.services.backtest_orchestrator import BacktestOrchestrator


def test_backtest_runtime_registers_in_lifecycle_and_container():
    lifecycle = LifecycleManager(service_registry=ServiceRegistry(), dependency_container=DependencyContainer())

    orchestrator = lifecycle.initialize_backtest_runtime()

    assert orchestrator is not None
    assert lifecycle.service_registry.get("backtest_repository") is not None
    assert lifecycle.service_registry.get("backtest_projection_service") is not None
    assert lifecycle.service_registry.get("backtest_orchestrator") is not None
    assert lifecycle.dependency_container.resolve("backtest_orchestrator") is orchestrator
    assert lifecycle.dependency_container.resolve("backtest_repository") is not None


def test_backtest_router_preserves_contract_and_uses_runtime_services():
    repository = BacktestRepository()
    projection = BacktestProjectionService(repository=repository)
    orchestrator = BacktestOrchestrator(repository=repository, projection_service=projection)
    container = DependencyContainer()
    container.register("backtest_repository", repository)
    container.register("backtest_projection_service", projection)
    container.register("backtest_orchestrator", orchestrator)
    set_dependency_container(container)

    request = BacktestRunRequest(
        strategyId="momentum_breakout",
        instrument="BANKNIFTY",
        dateFrom="2024-06-01",
        dateTo="2024-06-30",
        timeframe="5min",
        initialCapital=1000000.0,
        positionSize=1.0,
        commission=0.0003,
        slippage=0.001,
        riskPercent=1.0,
        maxPositions=5,
    )

    response = asyncio.run(run_backtest(request))
    run_id = response["runId"]

    assert response["status"] == "Queued"
    assert run_id.startswith("bt_")
    assert repository.get_run(run_id) is not None

    status = asyncio.run(get_backtest_status(run_id))
    assert status["runId"] == run_id
    assert status["status"] in {"Queued", "Running", "Completed"}

    config = asyncio.run(get_backtest_configuration())
    assert config["defaultCapital"] == 1000000.0
    assert "NIFTY" in config["instruments"]


def test_backtest_projection_service_shapes_runtime_payloads():
    repository = BacktestRepository()
    projection = BacktestProjectionService(repository=repository)
    orchestrator = BacktestOrchestrator(repository=repository, projection_service=projection)

    run_id = orchestrator.submit_run(
        {
            "strategyId": "momentum_breakout",
            "instrument": "NIFTY",
            "dateFrom": "2024-06-01",
            "dateTo": "2024-06-30",
            "timeframe": "5min",
            "initialCapital": 1000000.0,
            "positionSize": 1.0,
            "commission": 0.0003,
            "slippage": 0.001,
            "riskPercent": 1.0,
            "maxPositions": 5,
        }
    )["runId"]

    summary = orchestrator.get_summary(run_id)
    trades = orchestrator.get_trades(run_id)
    equity = orchestrator.get_equity(run_id)
    metrics = orchestrator.get_metrics(run_id)
    risk = orchestrator.get_risk(run_id)
    insights = orchestrator.get_insights(run_id)

    assert summary["totalTrades"] >= 0
    assert trades["total"] >= 0
    assert equity["points"]
    assert metrics["netProfit"] >= 0
    assert risk["maxDrawdown"] >= 0
    assert insights["strategy"] == "momentum_breakout"
