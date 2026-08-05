from __future__ import annotations

from typing import Any

from backend_v2.tools.engine_trace_report import ProductionObservabilityReporter, render_text_report


class FakeProbeClient:
    def __init__(self, payloads: dict[str, dict[str, Any]], ws_messages: list[dict[str, Any]] | None = None) -> None:
        self.payloads = payloads
        self.ws_messages = ws_messages or []

    def get_json(self, path: str, timeout: float = 5.0) -> dict[str, Any]:
        if path not in self.payloads:
            raise AssertionError(f"unexpected path: {path}")
        return self.payloads[path]

    def websocket_messages(self, path: str, timeout: float = 5.0, max_messages: int = 5) -> list[dict[str, Any]]:
        assert path == "/api/v2/ws/bot-log"
        return self.ws_messages[:max_messages]


def _payloads(trace_count: int = 1) -> dict[str, dict[str, Any]]:
    return {
        "/debug/runtime": {
            "SECTION_10": {"health": {"status": "HEALTHY", "subscriber_count": 8}},
            "SECTION_13": {"services": {}},
        },
        "/api/v2/runtime/services": {
            "services": {
                "market_feed": {"service_name": "market_feed", "class": "MarketFeed", "healthy": "HEALTHY"},
                "scanner_manager": {"service_name": "scanner_manager", "class": "ScannerManager", "healthy": "HEALTHY"},
                "probability_manager": {"service_name": "probability_manager", "class": "ProbabilityManager", "healthy": "HEALTHY"},
                "signal_manager": {"service_name": "signal_manager", "class": "SignalManager", "healthy": "HEALTHY"},
                "risk_manager": {"service_name": "risk_manager", "class": "RiskManager", "healthy": "HEALTHY"},
                "execution_manager": {"service_name": "execution_manager", "class": "ExecutionManager", "healthy": "HEALTHY"},
            },
            "missing_core_services": [],
        },
        "/api/v2/runtime/eventbus": {
            "registered_events": [
                "SCANNER_CANDIDATE_EVENT",
                "PROBABILITY_UPDATED_EVENT",
                "SIGNAL_GENERATED_EVENT",
                "RISK_APPROVED_EVENT",
                "RISK_BLOCKED_EVENT",
                "EXECUTION_CREATED_EVENT",
                "ORDER_EXECUTED_EVENT",
                "POSITION_CLOSED",
            ],
            "subscriber_count": 8,
            "callback_count": 8,
            "queue_size": 0,
            "processed_events": trace_count,
            "dropped_events": 0,
            "last_published_event": "ORDER_EXECUTED_EVENT" if trace_count else None,
            "last_published_timestamp": 1.0 if trace_count else None,
            "health": {"status": "HEALTHY", "subscriber_count": 8},
        },
        "/api/v2/runtime/engine-trace": {
            "engine_running": True,
            "status": "PASS" if trace_count else "WAITING_FOR_MARKET",
            "reason": "Live candidate traces are being recorded" if trace_count else "Market Closed",
            "market_status": "OPEN" if trace_count else "CLOSED",
            "current_candidate": {"symbol": "NIFTY"} if trace_count else None,
            "current_stage": "Exchange Fill" if trace_count else None,
            "stage_status": "PASS" if trace_count else "WAITING_FOR_MARKET",
            "completed_stage_count": 3 if trace_count else 0,
            "active_trace_id": "TRACE-1" if trace_count else None,
            "last_completed_trace": {
                "events": [{"event_type": "ORDER_EXECUTED_EVENT", "trace_id": "TRACE-1"}]
            }
            if trace_count
            else None,
            "last_failure_reason": None,
            "latency": {
                "Scanner": {"average_latency": 5 if trace_count else None, "execution_count": trace_count},
                "Probability Engine": {"average_latency": 7 if trace_count else None, "execution_count": trace_count},
            },
            "timestamp": "2026-07-21T10:00:00.000Z",
        },
        "/api/v1/dashboard/header": {
            "nifty": 24500,
            "bankNifty": 55000,
            "indiaVix": 12,
            "brokerStatus": "CONNECTED",
            "aiVersion": "v2",
        },
        "/api/v1/scanner/current-decision": {
            "state": "SIGNAL_READY",
            "action": "BUY_CALL",
            "symbol": "NIFTY",
            "probability": 70,
            "confidence": 80,
            "risk": "PASS",
            "adaptive": "PASS",
            "executionStatus": "--",
        },
        "/api/v2/portfolio": {
            "summary": {
                "equity": 100000,
                "cash": 90000,
                "dailyPnl": 0,
                "exposure": 10000,
                "openPositions": 1,
            },
            "positions": [{"symbol": "NIFTY"}],
        },
        "/api/v1/dashboard/analytics": {
            "netPnL": 0,
            "winRate": 0,
            "winningTrades": 0,
            "avgWin": 0,
            "avgLoss": 0,
            "drawdown": 0,
        },
    }


def test_production_observability_report_passes_when_live_evidence_exists() -> None:
    client = FakeProbeClient(
        _payloads(),
        ws_messages=[{"type": "replay", "events": [{"event": "ORDER_EXECUTED_EVENT", "message": "Broker execution received for NIFTY"}]}],
    )

    report = ProductionObservabilityReporter(client).run()

    assert report.status == "PASS"
    assert "PRODUCTION OBSERVABILITY REPORT" in render_text_report(report)


def test_production_observability_report_blocks_without_live_traces() -> None:
    client = FakeProbeClient(
        _payloads(trace_count=0),
        ws_messages=[{"type": "replay", "events": [{"event": "SYSTEM_HEARTBEAT", "message": "Heartbeat backend alive"}]}],
    )

    report = ProductionObservabilityReporter(client).run()

    trace_section = next(section for section in report.sections if section.name == "Trace pipeline health")
    assert trace_section.status == "WAITING_FOR_MARKET"
    assert report.status == "WAITING_FOR_MARKET"
