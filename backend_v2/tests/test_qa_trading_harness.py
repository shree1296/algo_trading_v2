from __future__ import annotations

import pytest

from backend_v2.qa.trading_harness import QATradingHarness, scenario_library, summary_table


def test_qa_harness_refuses_to_run_outside_test_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("QA_MODE", raising=False)
    monkeypatch.delenv("TEST_TRADING", raising=False)

    with pytest.raises(RuntimeError, match="QA_MODE=True or TEST_TRADING=True"):
        QATradingHarness().run_all()


def test_qa_harness_runs_all_deterministic_scenarios(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TEST_TRADING", "True")

    results = QATradingHarness().run_all()
    scenarios = scenario_library()

    assert len(results) == len(scenarios)
    assert all(result.passed for result in results)

    by_name = {result.scenario: result for result in results}
    assert by_name["Perfect Buy Call"].actual == "FILLED"
    assert by_name["Perfect Buy Put"].actual == "FILLED"
    assert by_name["Liquidity Fail"].dashboard["scanner_cockpit"]["rejected"] == 1
    assert "Reason=Probability" in by_name["Probability Fail"].events[-1].message
    assert "Reason=Brain Score" in by_name["Brain Fail"].events[-1].message
    assert "Reason=Risk" in by_name["Risk Fail"].events[-1].message
    assert "Reason=Adaptive" in by_name["Adaptive Fail"].events[-1].message
    assert by_name["Broker Reject"].actual == "BROKER_REJECT"
    assert by_name["Partial Fill"].actual == "PARTIAL_FILL"
    assert by_name["Successful Trade Lifecycle"].actual == "CLOSED"


def test_qa_harness_projects_dashboard_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QA_MODE", "True")

    result = QATradingHarness().run_scenario(scenario_library()[0])
    dashboard = result.dashboard

    assert dashboard["current_decision"]["signal"] == "BUY CE"
    assert dashboard["current_decision"]["probability"] == 92
    assert dashboard["current_decision"]["brain_score"] == 90
    assert dashboard["scanner_cockpit"]["eligible"] == 1
    assert any("Order Submitted" in line for line in dashboard["bot_run_log"])
    assert any("Exchange Filled" in line for line in dashboard["bot_run_log"])
    assert dashboard["recent_executions"][0]["status"] == "FILLED"
    assert dashboard["latency"]["violations"] == []


def test_qa_harness_summary_table(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TEST_TRADING", "1")

    table = summary_table(QATradingHarness().run_all())

    assert table[0] == {
        "Scenario": "Perfect Buy Call",
        "Expected": "FILLED",
        "Actual": "FILLED",
        "PASS": "PASS",
    }
    assert all(row["PASS"] == "PASS" for row in table)
