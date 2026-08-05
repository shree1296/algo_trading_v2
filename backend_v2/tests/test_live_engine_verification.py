from __future__ import annotations

from typing import Any

from backend_v2.tools.live_engine_verification import LiveEngineVerifier, render_text_report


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


def _passing_payloads() -> dict[str, dict[str, Any]]:
    runtime = {
        "SECTION_10": {
            "health": {
                "subscriber_count": 7,
                "event_types": [
                    "FEATURE_VECTOR_UPDATED_EVENT",
                    "SCANNER_CANDIDATE_EVENT",
                    "PROBABILITY_UPDATED_EVENT",
                    "SIGNAL_GENERATED_EVENT",
                    "RISK_APPROVED_EVENT",
                    "EXECUTION_CREATED_EVENT",
                    "ORDER_EXECUTED_EVENT",
                ],
            }
        },
        "SECTION_13": {
            "services": {
                "market_feed": {"available": True},
                "scanner_manager": {"available": True},
                "probability_manager": {"available": True},
                "signal_manager": {"available": True},
                "risk_manager": {"available": True},
                "execution_manager": {"available": True},
            }
        },
        "SECTION_14": {"scanner_candidates": [{"symbol": "BANKNIFTY", "strike": "57900"}]},
    }
    return {
        "/api/v1/dashboard/header": {
            "nifty": 24500.0,
            "bankNifty": 57900.0,
            "indiaVix": 12.4,
            "brokerStatus": "CONNECTED",
            "aiVersion": "v2.4.1",
            "latencyMs": 3,
            "currentTime": "13:11:03",
        },
        "/debug/runtime": runtime,
        "/api/v1/scanner/current-decision": {
            "state": "SIGNAL_READY",
            "action": "BUY_CALL",
            "symbol": "BANKNIFTY",
            "probability": 92,
            "confidence": 95,
            "risk": "PASS",
            "adaptive": "PASS",
            "institutionalReasons": [],
        },
        "/api/v2/portfolio": {
            "summary": {
                "equity": 100000,
                "cash": 90000,
                "dailyPnl": 420,
                "exposure": 10000,
                "openPositions": 1,
            },
            "positions": [{"symbol": "BANKNIFTY"}],
        },
        "/api/v1/dashboard/analytics": {
            "netPnL": 420,
            "winRate": 100,
            "winningTrades": 1,
            "avgWin": 420,
            "avgLoss": 0,
            "drawdown": 0,
        },
    }


def test_live_engine_verifier_passes_when_real_surfaces_have_evidence() -> None:
    client = FakeProbeClient(
        _passing_payloads(),
        ws_messages=[
            {
                "type": "replay",
                "events": [
                    {
                        "event": "ORDER_EXECUTED_EVENT",
                        "message": "Order Submitted",
                    }
                ],
            }
        ],
    )

    report = LiveEngineVerifier(client).run()

    assert report.status == "PASS"
    assert all(check.status == "PASS" for check in report.checks)
    assert "LIVE ENGINE VERIFICATION REPORT" in render_text_report(report)


def test_live_engine_verifier_blocks_when_scanner_has_no_real_candidates() -> None:
    payloads = _passing_payloads()
    payloads["/debug/runtime"]["SECTION_14"]["scanner_candidates"] = []
    client = FakeProbeClient(
        payloads,
        ws_messages=[{"type": "replay", "events": [{"event": "SYSTEM_HEARTBEAT", "message": "Heartbeat backend alive"}]}],
    )

    report = LiveEngineVerifier(client).run()

    scanner_check = next(check for check in report.checks if check.name == "Real scanner candidate evidence")
    assert scanner_check.status == "BLOCKED"
    assert report.status == "DEGRADED"


def test_live_engine_verifier_fails_missing_pipeline_wiring() -> None:
    payloads = _passing_payloads()
    payloads["/debug/runtime"]["SECTION_13"]["services"]["risk_manager"]["available"] = False
    client = FakeProbeClient(
        payloads,
        ws_messages=[{"type": "replay", "events": [{"event": "ORDER_EXECUTED_EVENT", "message": "Order Submitted"}]}],
    )

    report = LiveEngineVerifier(client).run()

    wiring_check = next(check for check in report.checks if check.name == "Production pipeline service/event wiring")
    assert wiring_check.status == "FAIL"
    assert "risk_manager" in wiring_check.evidence["unavailable_services"]
    assert report.status == "FAIL"
