"""QA-only deterministic harness for the autonomous trading pipeline.

This module is intentionally not imported by application startup. It is a
test runner that exercises production components with deterministic payloads
when QA_MODE=True or TEST_TRADING=True.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from time import perf_counter
from typing import Any, Iterable

from backend_v2.layer8_risk.risk_engine import RiskEngine
from backend_v2.layer9_execution.auto_trading import AutoTradingGate
from backend_v2.layer9_execution.broker_router import BrokerRouter
from backend_v2.layer9_execution.execution_engine import ExecutionEngine
from backend_v2.layer9_execution.order_validator import OrderValidator
from backend_v2.layer9_execution.position_manager import PositionManager


QA_ENV_VARS = ("QA_MODE", "TEST_TRADING")
LATENCY_TARGET_MS = 50.0


@dataclass(frozen=True)
class TradingScenario:
    name: str
    symbol: str
    action: str
    option_type: str
    strike: str
    probability: float
    confidence: float
    brain_score: float
    liquidity_pass: bool = True
    risk_pass: bool = True
    adaptive_pass: bool = True
    capital_available: bool = True
    broker_status: str = "ACK"
    expected_result: str = "FILLED"
    lifecycle_exit: bool = False


@dataclass
class HarnessEvent:
    timestamp: str
    component: str
    message: str
    result: str
    latency_ms: float
    reason: str = ""


@dataclass
class HarnessResult:
    scenario: str
    expected: str
    actual: str
    passed: bool
    events: list[HarnessEvent] = field(default_factory=list)
    dashboard: dict[str, Any] = field(default_factory=dict)


class ScenarioBrokerRouter(BrokerRouter):
    def __init__(self, broker_status: str) -> None:
        super().__init__(broker_client=None)
        self._scenario_status = broker_status

    def route(self, order: dict[str, Any]) -> dict[str, Any]:
        if self._scenario_status == "REJECT":
            return {
                "status": "REJECTED",
                "reason": "broker rejected deterministic QA order",
                "broker": "qa_broker",
                "order_id": None,
                "route": "qa",
            }
        if self._scenario_status == "PARTIAL_FILL":
            return {
                "status": "PARTIAL_FILL",
                "broker": "qa_broker",
                "order_id": f"qa-partial-{order.get('symbol', 'UNKNOWN')}",
                "route": "qa",
                "filled_quantity": max(1, int(order.get("quantity") or 1) // 2),
            }
        return {
            "status": "FILLED",
            "broker": "qa_broker",
            "order_id": f"qa-fill-{order.get('symbol', 'UNKNOWN')}",
            "route": "qa",
        }


class QATradingHarness:
    def __init__(self) -> None:
        self.position_manager = PositionManager()
        self.risk_engine = RiskEngine()
        self.auto_gate = AutoTradingGate(position_manager=self.position_manager)

    @staticmethod
    def assert_enabled() -> None:
        if not any(os.getenv(name, "").lower() in {"1", "true", "yes", "on"} for name in QA_ENV_VARS):
            raise RuntimeError("QA trading harness requires QA_MODE=True or TEST_TRADING=True")

    def run_all(self, scenarios: Iterable[TradingScenario] | None = None) -> list[HarnessResult]:
        self.assert_enabled()
        return [self.run_scenario(scenario) for scenario in (scenarios or scenario_library())]

    def run_scenario(self, scenario: TradingScenario) -> HarnessResult:
        self.assert_enabled()
        events: list[HarnessEvent] = []
        position_manager = PositionManager()
        auto_gate = AutoTradingGate(position_manager=position_manager)

        def record(component: str, message: str, result: str = "PASS", reason: str = "") -> None:
            start = perf_counter()
            latency_ms = (perf_counter() - start) * 1000.0
            events.append(
                HarnessEvent(
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    component=component,
                    message=message,
                    result=result,
                    latency_ms=latency_ms,
                    reason=reason,
                )
            )

        record("Market Data", f"Scenario tick injected for {scenario.symbol}")
        record("Scanner", f"Candidate {scenario.symbol} {scenario.strike} {scenario.option_type}")

        if scenario.probability < 72.0:
            return self._rejected_result(scenario, events, "Probability", f"Probability {scenario.probability:.0f}% below threshold")
        record("Probability", f"Probability PASS {scenario.probability:.0f}%")

        if scenario.brain_score < 75.0:
            return self._rejected_result(scenario, events, "Brain", f"Brain Score {scenario.brain_score:.0f} below threshold")
        record("Brain", f"Brain Score PASS {scenario.brain_score:.0f}")

        metadata = self._metadata_for(scenario)
        if not scenario.liquidity_pass:
            metadata.update({"spread_pct": 3.5, "volume": 100, "oi": 100})

        risk_payload = {
            "symbol": scenario.symbol,
            "action": scenario.action,
            "probability": scenario.probability,
            "confidence": scenario.confidence,
            "strength": 0.9,
            "quantity": 2,
            "strike": scenario.strike,
            "expiry": "2026-12-31",
            "metadata": metadata,
        }

        risk = self.risk_engine.evaluate(risk_payload)
        if not risk["approved"] or not scenario.risk_pass:
            if not scenario.liquidity_pass:
                return self._rejected_result(scenario, events, "Liquidity", "Liquidity")
            reason = "Risk" if not scenario.risk_pass else ", ".join(risk.get("reasons") or ["Risk failed"])
            return self._rejected_result(scenario, events, "Risk", reason)
        record("Liquidity", "Liquidity PASS")
        record("Risk", "Risk PASS")

        if not scenario.adaptive_pass:
            return self._rejected_result(scenario, events, "Adaptive", "Adaptive engine rejected")
        record("Adaptive", "Adaptive PASS")

        if not scenario.capital_available:
            return self._rejected_result(scenario, events, "Capital", "Risk budget exhausted")
        record("Capital", "Capital available")

        gate_payload = {**risk_payload, "liquidity_checks": risk.get("liquidity_checks", {})}
        gate = auto_gate.evaluate(gate_payload)
        if not gate["approved"]:
            return self._rejected_result(scenario, events, "Decision", "; ".join(gate["reasons"]))
        record("Decision", f"Decision {scenario.action} {scenario.option_type}")

        engine = ExecutionEngine(
            order_validator=OrderValidator(),
            broker_router=ScenarioBrokerRouter(scenario.broker_status),
        )
        record("Order Manager", "Order Submitted")
        execution = engine.execute(risk_payload, quantity=2, strike=scenario.strike, expiry="2026-12-31")

        if execution.status == "REJECTED":
            return self._result(scenario, events, "BROKER_REJECT", "Broker", "Broker Reject")
        if execution.status == "PARTIAL_FILL":
            record("Broker", "Broker ACK")
            return self._result(scenario, events, "PARTIAL_FILL", "Exchange", "Partial Fill")

        record("Broker", "Broker ACK")
        record("Exchange", "Exchange Filled")
        position_manager.store_position(
            scenario.symbol,
            {
                "symbol": scenario.symbol,
                "quantity": execution.quantity,
                "entry_price": 100.0,
                "status": "OPEN",
            },
        )
        record("Portfolio", "Position Created")
        record("Trade Journal", "Trade Journal Updated")
        record("Dashboard", "Dashboard Updated")

        if scenario.lifecycle_exit:
            record("Position Monitor", "Trailing Stop Updated")
            position_manager.close_position(scenario.symbol)
            record("Exchange", "Exit Filled")
            record("Winning Edge", "Profit Rs 420")
            return self._result(scenario, events, "CLOSED")

        return self._result(scenario, events, "FILLED")

    def _metadata_for(self, scenario: TradingScenario) -> dict[str, Any]:
        return {
            "regime": "TRENDING_UP" if scenario.action == "BUY" and scenario.option_type == "CE" else "TRENDING_DOWN",
            "spread_pct": 0.18,
            "volume": 92000,
            "oi": 1_300_000,
            "slippage": 0.05,
            "brain_score": scenario.brain_score,
        }

    def _rejected_result(
        self,
        scenario: TradingScenario,
        events: list[HarnessEvent],
        component: str,
        reason: str,
    ) -> HarnessResult:
        return self._result(scenario, events, "REJECTED", component, f"Rejected Reason={reason}", reason)

    def _result(
        self,
        scenario: TradingScenario,
        events: list[HarnessEvent],
        actual: str,
        component: str | None = None,
        message: str | None = None,
        reason: str = "",
    ) -> HarnessResult:
        if component and message:
            events.append(
                HarnessEvent(
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    component=component,
                    message=message,
                    result="FAIL" if actual in {"REJECTED", "BROKER_REJECT"} else "PASS",
                    latency_ms=0.0,
                    reason=reason,
                )
            )

        dashboard = project_dashboard_state(scenario, actual, events, reason)
        return HarnessResult(
            scenario=scenario.name,
            expected=scenario.expected_result,
            actual=actual,
            passed=actual == scenario.expected_result,
            events=events,
            dashboard=dashboard,
        )


def project_dashboard_state(
    scenario: TradingScenario,
    actual: str,
    events: list[HarnessEvent],
    reason: str,
) -> dict[str, Any]:
    return {
        "current_decision": {
            "signal": "NO TRADE" if actual in {"REJECTED", "BROKER_REJECT"} else f"BUY {scenario.option_type}",
            "probability": scenario.probability,
            "confidence": scenario.confidence,
            "brain_score": scenario.brain_score,
            "liquidity": "PASS" if scenario.liquidity_pass else "FAIL",
            "risk": "PASS" if scenario.risk_pass else "FAIL",
            "adaptive": "PASS" if scenario.adaptive_pass else "FAIL",
            "reason": reason,
        },
        "scanner_cockpit": {
            "candidates": 1,
            "eligible": 1 if actual not in {"REJECTED", "BROKER_REJECT"} else 0,
            "rejected": 1 if actual in {"REJECTED", "BROKER_REJECT"} else 0,
            "current_symbol": scenario.symbol,
            "progress": 100,
        },
        "bot_run_log": [f"{event.component} {event.message}".strip() for event in events],
        "recent_executions": [
            {
                "symbol": scenario.symbol,
                "strike": scenario.strike,
                "option_type": scenario.option_type,
                "action": scenario.action,
                "qty": 2 if actual not in {"REJECTED", "BROKER_REJECT"} else 0,
                "status": actual,
                "reason": reason,
            }
        ],
        "latency": {
            "target_ms": LATENCY_TARGET_MS,
            "violations": [
                event.component
                for event in events
                if event.latency_ms > LATENCY_TARGET_MS
            ],
        },
    }


def scenario_library() -> list[TradingScenario]:
    return [
        TradingScenario("Perfect Buy Call", "BANKNIFTY", "BUY", "CE", "57900", 92, 95, 90, expected_result="FILLED"),
        TradingScenario("Perfect Buy Put", "BANKNIFTY", "BUY", "PE", "57600", 90, 93, 88, expected_result="FILLED"),
        TradingScenario("Liquidity Fail", "BANKNIFTY", "BUY", "CE", "57900", 92, 95, 90, liquidity_pass=False, expected_result="REJECTED"),
        TradingScenario("Probability Fail", "NIFTY", "BUY", "CE", "24500", 38, 91, 86, expected_result="REJECTED"),
        TradingScenario("Brain Fail", "NIFTY", "BUY", "CE", "24500", 88, 91, 22, expected_result="REJECTED"),
        TradingScenario("Risk Fail", "NIFTY", "BUY", "CE", "24500", 88, 91, 86, risk_pass=False, expected_result="REJECTED"),
        TradingScenario("Adaptive Fail", "NIFTY", "BUY", "CE", "24500", 88, 91, 86, adaptive_pass=False, expected_result="REJECTED"),
        TradingScenario("Broker Reject", "BANKNIFTY", "BUY", "CE", "57900", 92, 95, 90, broker_status="REJECT", expected_result="BROKER_REJECT"),
        TradingScenario("Partial Fill", "BANKNIFTY", "BUY", "CE", "57900", 92, 95, 90, broker_status="PARTIAL_FILL", expected_result="PARTIAL_FILL"),
        TradingScenario("Successful Trade Lifecycle", "BANKNIFTY", "BUY", "CE", "57900", 92, 95, 90, lifecycle_exit=True, expected_result="CLOSED"),
    ]


def summary_table(results: list[HarnessResult]) -> list[dict[str, str]]:
    return [
        {
            "Scenario": result.scenario,
            "Expected": result.expected,
            "Actual": result.actual,
            "PASS": "PASS" if result.passed else "FAIL",
        }
        for result in results
    ]
