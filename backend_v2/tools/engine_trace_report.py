"""Production observability report for Dashboard V2 and backend_v2.

This tool does not simulate market data, inject events, or call trading
engines. It probes a running backend_v2 instance and reports the live
observability evidence currently available.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend_v2.tools.live_engine_verification import DEFAULT_BASE_URL, UrlProbeClient

REPORT_DIR = Path(__file__).resolve().parents[1] / "debug_reports"
REPORT_TXT = REPORT_DIR / "production_observability_report.txt"
REPORT_JSON = REPORT_DIR / "production_observability_report.json"


class ProbeClient(Protocol):
    def get_json(self, path: str, timeout: float = 5.0) -> dict[str, Any]: ...

    def websocket_messages(self, path: str, timeout: float = 5.0, max_messages: int = 5) -> list[dict[str, Any]]: ...


@dataclass
class ReportSection:
    name: str
    status: str
    message: str
    evidence: dict[str, Any] = field(default_factory=dict)


@dataclass
class ProductionObservabilityReport:
    status: str
    base_url: str
    generated_at: float
    sections: list[ReportSection]

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "base_url": self.base_url,
            "generated_at": self.generated_at,
            "sections": [
                {
                    "name": section.name,
                    "status": section.status,
                    "message": section.message,
                    "evidence": section.evidence,
                }
                for section in self.sections
            ],
        }


class ProductionObservabilityReporter:
    def __init__(self, client: ProbeClient, base_url: str = DEFAULT_BASE_URL) -> None:
        self.client = client
        self.base_url = base_url
        self.runtime: dict[str, Any] = {}
        self.services: dict[str, Any] = {}
        self.eventbus: dict[str, Any] = {}
        self.trace: dict[str, Any] = {}
        self.header: dict[str, Any] = {}
        self.current_decision: dict[str, Any] = {}
        self.portfolio: dict[str, Any] = {}
        self.analytics: dict[str, Any] = {}
        self.bot_log_messages: list[dict[str, Any]] = []

    def run(self) -> ProductionObservabilityReport:
        self._collect()
        sections = [
            self._services_discovered(),
            self._missing_runtime_services(),
            self._registered_event_subscribers(),
            self._websocket_status(),
            self._eventbus_health(),
            self._dashboard_broadcast_health(),
            self._trace_pipeline_health(),
            self._current_decision_health(),
            self._portfolio_health(),
            self._winning_edge_health(),
            self._recent_executions_health(),
            self._bot_run_log_health(),
            self._latency_instrumentation_health(),
            self._missing_observability_gaps(),
        ]
        status = "PASS" if all(section.status == "PASS" for section in sections) else "WAITING_FOR_MARKET"
        if any(section.status == "PARTIAL" for section in sections):
            status = "PARTIAL"
        if any(section.status == "FAIL" for section in sections):
            status = "FAIL"
        return ProductionObservabilityReport(
            status=status,
            base_url=self.base_url,
            generated_at=time.time(),
            sections=sections,
        )

    def _collect(self) -> None:
        self.runtime = self._safe_get("/debug/runtime")
        self.services = self._safe_get("/api/v2/runtime/services")
        self.eventbus = self._safe_get("/api/v2/runtime/eventbus")
        self.trace = self._safe_get("/api/v2/runtime/engine-trace")
        self.header = self._safe_get("/api/v1/dashboard/header")
        self.current_decision = self._safe_get("/api/v1/scanner/current-decision")
        self.portfolio = self._safe_get("/api/v2/portfolio")
        self.analytics = self._safe_get("/api/v1/dashboard/analytics")
        try:
            self.bot_log_messages = self.client.websocket_messages("/api/v2/ws/bot-log", timeout=5.0, max_messages=3)
        except Exception as exc:
            self.bot_log_messages = [{"probe_error": str(exc)}]

    def _safe_get(self, path: str) -> dict[str, Any]:
        try:
            return self.client.get_json(path, timeout=5.0)
        except Exception as exc:
            return {"__probe_error__": str(exc)}

    def _services(self) -> dict[str, Any]:
        services = self.services.get("services")
        if isinstance(services, dict):
            return services
        return self.runtime.get("SECTION_13", {}).get("services", {})

    def _event_health(self) -> dict[str, Any]:
        if self.eventbus and not self.eventbus.get("__probe_error__"):
            return self.eventbus.get("health", self.eventbus)
        return self.runtime.get("SECTION_10", {}).get("health", {})

    def _services_discovered(self) -> ReportSection:
        services = self._services()
        discovered = {
            name: {"available": details.get("available"), "class": details.get("class")}
            for name, details in services.items()
        }
        if self.services.get("__probe_error__") and self.runtime.get("__probe_error__"):
            return ReportSection("Services discovered", "FAIL", self.services["__probe_error__"], {})
        return ReportSection(
            "Services discovered",
            "PASS" if discovered else "FAIL",
            "Runtime services are visible" if discovered else "No runtime service summary returned",
            {"services": discovered},
        )

    def _missing_runtime_services(self) -> ReportSection:
        required = [
            "market_feed",
            "scanner_manager",
            "probability_manager",
            "signal_manager",
            "risk_manager",
            "execution_manager",
        ]
        services = self._services()
        missing = [name for name in required if name not in services]
        return ReportSection(
            "Missing runtime services",
            "PASS" if not missing else "FAIL",
            "All required runtime services are registered" if not missing else "Required runtime services are unavailable",
            {"missing": missing},
        )

    def _registered_event_subscribers(self) -> ReportSection:
        health = self._event_health()
        event_types = health.get("event_types") or health.get("registered_events") or self.eventbus.get("registered_events") or []
        required = [
            "SCANNER_CANDIDATE_EVENT",
            "PROBABILITY_UPDATED_EVENT",
            "SIGNAL_GENERATED_EVENT",
            "RISK_APPROVED_EVENT",
            "RISK_BLOCKED_EVENT",
            "EXECUTION_CREATED_EVENT",
            "ORDER_EXECUTED_EVENT",
            "POSITION_CLOSED",
        ]
        missing = [event for event in required if event not in event_types]
        return ReportSection(
            "Registered event subscribers",
            "PASS" if not missing else "FAIL",
            "Core pipeline event subscribers are registered" if not missing else "Missing subscriber evidence for core events",
            {
                "subscriber_count": health.get("subscriber_count") or self.eventbus.get("subscriber_count"),
                "event_types": event_types,
                "missing": missing,
            },
        )

    def _websocket_status(self) -> ReportSection:
        errors = [message.get("probe_error") for message in self.bot_log_messages if isinstance(message, dict) and message.get("probe_error")]
        return ReportSection(
            "WebSocket status",
            "PASS" if not errors else "FAIL",
            "Bot Run Log websocket accepted a connection" if not errors else str(errors[0]),
            {"message_count": len(self.bot_log_messages), "sample": _summarize_websocket_messages(self.bot_log_messages)},
        )

    def _eventbus_health(self) -> ReportSection:
        health = self._event_health()
        status = health.get("status", "HEALTHY" if self.eventbus and not self.eventbus.get("__probe_error__") else None)
        subscriber_count = health.get("subscriber_count") or self.eventbus.get("subscriber_count") or 0
        return ReportSection(
            "EventBus health",
            "PASS" if status == "HEALTHY" and subscriber_count > 0 else "FAIL",
            f"EventBus status is {status}" if status else "EventBus health not reported",
            {**health, "subscriber_count": subscriber_count},
        )

    def _dashboard_broadcast_health(self) -> ReportSection:
        required_header = ["nifty", "bankNifty", "indiaVix", "brokerStatus", "aiVersion"]
        missing = [key for key in required_header if self.header.get(key) in (None, "", "Pending")]
        ws_ok = not any(isinstance(item, dict) and item.get("probe_error") for item in self.bot_log_messages)
        partial_reasons = []
        if "indiaVix" in missing:
            partial_reasons.append("India VIX awaiting first live tick")
        status = "PASS" if not missing and ws_ok else "PARTIAL" if ws_ok and partial_reasons else "WAITING_FOR_MARKET"
        return ReportSection(
            "Dashboard broadcast health",
            status,
            "Dashboard API and websocket surfaces are reachable" if status == "PASS" else "; ".join(partial_reasons) or "Dashboard waiting for live market data",
            {"header_missing": missing, "bot_log_websocket_ok": ws_ok, "market_feed": status},
        )

    def _trace_pipeline_health(self) -> ReportSection:
        if self.trace.get("__probe_error__"):
            return ReportSection("Trace pipeline health", "FAIL", self.trace["__probe_error__"], {})
        trace_count = 1 if self.trace.get("active_trace_id") else 0
        status = self.trace.get("status")
        if self.trace.get("engine_running") is not True:
            return ReportSection("Trace pipeline health", "FAIL", "Engine trace recorder is not running", self.trace)
        if status in {"WAITING_FOR_MARKET", "WAITING_FOR_CANDIDATE"}:
            return ReportSection(
                "Trace pipeline health",
                "WAITING_FOR_MARKET" if status == "WAITING_FOR_MARKET" else "PARTIAL",
                self.trace.get("reason") or "Waiting for live market activity",
                self.trace,
            )
        return ReportSection(
            "Trace pipeline health",
            "PASS" if trace_count else "WAITING_FOR_MARKET",
            "Live candidate traces are being recorded" if trace_count else "Recorder is running; no live candidate trace observed yet",
            {
                "trace_count": trace_count,
                "active_trace_id": self.trace.get("active_trace_id"),
                "current_stage": self.trace.get("current_stage"),
                "stage_status": self.trace.get("stage_status"),
            },
        )

    def _current_decision_health(self) -> ReportSection:
        keys = ["state", "action", "symbol", "probability", "confidence", "risk", "adaptive", "executionStatus"]
        missing = [key for key in keys if key not in self.current_decision]
        status = "PASS" if not missing and self.current_decision.get("state") != "WAITING_FOR_MARKET" else "WAITING_FOR_MARKET" if not missing else "FAIL"
        return ReportSection(
            "Current Decision health",
            status,
            self.current_decision.get("reason") or ("Current Decision endpoint contract is available" if not missing else "Current Decision endpoint is missing fields"),
            {**{key: self.current_decision.get(key) for key in keys}, "reason": self.current_decision.get("reason"), "nextScan": self.current_decision.get("nextScan")},
        )

    def _portfolio_health(self) -> ReportSection:
        summary = self.portfolio.get("summary") or {}
        keys = ["equity", "cash", "dailyPnl", "exposure", "openPositions"]
        missing = [key for key in keys if key not in summary]
        return ReportSection(
            "Portfolio health",
            "PASS" if not missing else "FAIL",
            "Portfolio endpoint reports completed-trade state" if not missing else "Portfolio endpoint is missing summary fields",
            {"summary": {key: summary.get(key) for key in keys}, "positions": len(self.portfolio.get("positions") or [])},
        )

    def _winning_edge_health(self) -> ReportSection:
        keys = ["netPnL", "winRate", "winningTrades", "avgWin", "avgLoss", "drawdown"]
        missing = [key for key in keys if key not in self.analytics]
        return ReportSection(
            "Winning Edge health",
            "PASS" if not missing else "FAIL",
            "Winning Edge analytics endpoint is reachable" if not missing else "Winning Edge analytics endpoint is missing fields",
            {key: self.analytics.get(key) for key in keys},
        )

    def _recent_executions_health(self) -> ReportSection:
        events = self.trace.get("recent_events") or []
        execution_events = [event for event in events if event.get("event_type") in {"ORDER_EXECUTED_EVENT", "EXECUTION_CREATED_EVENT"}]
        completed = self.trace.get("last_completed_trace") or {}
        completed_events = completed.get("events") if isinstance(completed, dict) else []
        if isinstance(completed_events, list):
            execution_events.extend(
                event for event in completed_events
                if isinstance(event, dict) and event.get("event_type") in {"ORDER_EXECUTED_EVENT", "EXECUTION_CREATED_EVENT"}
            )
        return ReportSection(
            "Recent Executions health",
            "PASS" if execution_events else "WAITING_FOR_MARKET",
            "Completed broker execution evidence observed" if execution_events else "WAITING_FOR_FIRST_EXECUTION",
            {"status": "PASS" if execution_events else "WAITING_FOR_FIRST_EXECUTION", "trades": len(execution_events), "last_execution": execution_events[-1] if execution_events else None},
        )

    def _bot_run_log_health(self) -> ReportSection:
        texts: list[str] = []
        raw_names: list[str] = []
        for message in self.bot_log_messages:
            events = message.get("events") if message.get("type") == "replay" else [message.get("data")]
            if not isinstance(events, list):
                continue
            for event in events:
                if not isinstance(event, dict):
                    continue
                text = str(event.get("message") or "")
                name = str(event.get("event") or "")
                if text:
                    texts.append(text)
                if name.endswith("_EVENT") and text == name:
                    raw_names.append(name)
        return ReportSection(
            "Bot Run Log health",
            "PASS" if texts and not raw_names else "PARTIAL" if texts else "WAITING_FOR_MARKET",
            "Bot Run Log is streaming human-readable events" if texts and not raw_names else "Bot Run Log contains raw event names; restart backend with presentation layer" if raw_names else "No live bot-log evidence observed",
            {"messages": texts[:10], "raw_event_name_leaks": raw_names[:10]},
        )

    def _latency_instrumentation_health(self) -> ReportSection:
        service_health = self.trace.get("latency") or self.trace.get("service_health") or {}
        latency = {
            stage: data.get("average_latency") if "average_latency" in data else data.get("average_latency_ms")
            for stage, data in service_health.items()
            if (data.get("average_latency") if "average_latency" in data else data.get("average_latency_ms")) is not None
        }
        # Build detailed latency evidence
        latency_detail = {}
        for stage, data in service_health.items():
            if data.get("execution_count", 0) > 0:
                latency_detail[stage] = {
                    "last_latency_ms": data.get("last_latency") if "last_latency" in data else data.get("last_latency_ms"),
                    "average_latency_ms": data.get("average_latency") if "average_latency" in data else data.get("average_latency_ms"),
                    "maximum_latency_ms": data.get("maximum_latency_ms"),
                    "minimum_latency_ms": data.get("minimum_latency_ms"),
                    "execution_count": data.get("execution_count"),
                    "last_execution_time": data.get("last_execution_time"),
                }
        return ReportSection(
            "Latency instrumentation health",
            "PASS" if latency else "WAITING_FOR_MARKET",
            "Stage latency values observed on live events" if latency else "No stage has executed yet; latency is waiting for live market activity",
            {"latency_ms_by_stage": latency, "latency_details": latency_detail, "service_health": service_health},
        )

    def _missing_observability_gaps(self) -> ReportSection:
        gaps = list(self.trace.get("missing_observability_gaps") or [])
        if not self.runtime or self.runtime.get("__probe_error__"):
            gaps.append("Runtime debug endpoint is unavailable.")
        if not self.trace or self.trace.get("__probe_error__"):
            gaps.append("Engine trace endpoint is unavailable.")
        if not gaps:
            message = "No observability gaps reported by the current trace snapshot"
            status = "PASS"
        else:
            message = "Observability gaps remain before live market verification"
            status = "WAITING_FOR_MARKET" if all("No live" in gap or "waiting" in gap.lower() for gap in gaps) else "PARTIAL"
        return ReportSection("Missing observability gaps", status, message, {"gaps": gaps})


def render_text_report(report: ProductionObservabilityReport) -> str:
    lines = [
        "PRODUCTION OBSERVABILITY REPORT",
        f"Status: {report.status}",
        f"Base URL: {report.base_url}",
        f"Generated At Epoch: {report.generated_at:.3f}",
        "",
        "This report is read-only. It does not simulate candidates, inject websocket events, or place orders.",
        "",
    ]
    for section in report.sections:
        lines.append(f"{section.name}: {section.status}")
        lines.append(f"  {section.message}")
        if section.evidence:
            lines.append(f"  Evidence: {json.dumps(section.evidence, default=str, ensure_ascii=False)}")
        lines.append("")
    return "\n".join(lines)


def write_report(report: ProductionObservabilityReport) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report.to_dict(), indent=2, default=str), encoding="utf-8")
    REPORT_TXT.write_text(render_text_report(report), encoding="utf-8")


def _summarize_websocket_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summary: list[dict[str, Any]] = []
    for message in messages[:2]:
        if not isinstance(message, dict):
            continue
        if message.get("type") == "replay":
            events = message.get("events") if isinstance(message.get("events"), list) else []
            summary.append(
                {
                    "type": "replay",
                    "event_count": len(events),
                    "events": [
                        {
                            "event": event.get("event"),
                            "message": event.get("message"),
                            "symbol": event.get("symbol"),
                        }
                        for event in events[:5]
                        if isinstance(event, dict)
                    ],
                }
            )
        elif isinstance(message.get("data"), dict):
            data = message["data"]
            summary.append(
                {
                    "type": message.get("type"),
                    "event": data.get("event"),
                    "message": data.get("message"),
                    "symbol": data.get("symbol"),
                }
            )
        else:
            summary.append(message)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a read-only production observability report.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--write-report", action="store_true")
    parser.add_argument("--strict", action="store_true", help="Return a non-zero exit code when the report status is not PASS.")
    args = parser.parse_args()

    reporter = ProductionObservabilityReporter(UrlProbeClient(args.base_url), base_url=args.base_url)
    report = reporter.run()
    if args.write_report:
        write_report(report)
    print(render_text_report(report))
    return 0 if report.status == "PASS" or not args.strict else 1


if __name__ == "__main__":
    raise SystemExit(main())
