import logging
logger = logging.getLogger(__name__)
"""Live production-pipeline verifier for backend_v2.

This is not a simulator and does not inject market data or events. It observes a
running backend_v2 instance through the same runtime/debug/API/websocket surfaces
used by Dashboard V2 and reports what is actually wired and live.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import socket
import struct
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


DEFAULT_BASE_URL = "http://127.0.0.1:8000"
REPORT_DIR = Path(__file__).resolve().parents[1] / "debug_reports"
REPORT_JSON = REPORT_DIR / "live_engine_verification.json"
REPORT_TXT = REPORT_DIR / "live_engine_verification.txt"


class ProbeClient(Protocol):
    def get_json(self, path: str, timeout: float = 5.0) -> dict[str, Any]: ...

    def websocket_messages(self, path: str, timeout: float = 5.0, max_messages: int = 5) -> list[dict[str, Any]]: ...


@dataclass
class VerificationCheck:
    name: str
    status: str
    evidence: dict[str, Any] = field(default_factory=dict)
    message: str = ""


@dataclass
class VerificationReport:
    status: str
    base_url: str
    generated_at: float
    checks: list[VerificationCheck]

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "base_url": self.base_url,
            "generated_at": self.generated_at,
            "checks": [
                {
                    "name": check.name,
                    "status": check.status,
                    "message": check.message,
                    "evidence": check.evidence,
                }
                for check in self.checks
            ],
        }


class UrlProbeClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def get_json(self, path: str, timeout: float = 5.0) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        request = urllib.request.Request(url, headers={"User-Agent": "backend-v2-live-verifier"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read()
        payload = json.loads(data.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError(f"{path} did not return a JSON object")
        return payload

    def websocket_messages(self, path: str, timeout: float = 5.0, max_messages: int = 5) -> list[dict[str, Any]]:
        return read_websocket_json_messages(self.base_url, path, timeout=timeout, max_messages=max_messages)


def read_websocket_json_messages(base_url: str, path: str, timeout: float = 5.0, max_messages: int = 5) -> list[dict[str, Any]]:
    parsed = urllib.parse.urlparse(base_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if parsed.scheme == "https":
        raise RuntimeError("wss verification is not supported by the stdlib verifier")

    key = base64.b64encode(os.urandom(16)).decode("ascii")
    request_path = path if path.startswith("/") else f"/{path}"
    sock = socket.create_connection((host, port), timeout=timeout)
    sock.settimeout(timeout)
    try:
        handshake = (
            f"GET {request_path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            "User-Agent: backend-v2-live-verifier\r\n"
            "\r\n"
        )
        sock.sendall(handshake.encode("ascii"))
        response = b""
        while b"\r\n\r\n" not in response:
            chunk = sock.recv(4096)
            if not chunk:
                break
            response += chunk
        if b" 101 " not in response.split(b"\r\n", 1)[0]:
            raise RuntimeError(f"websocket handshake failed: {response[:120]!r}")

        messages: list[dict[str, Any]] = []
        deadline = time.monotonic() + timeout
        while len(messages) < max_messages and time.monotonic() < deadline:
            frame = _read_ws_frame(sock)
            if frame is None:
                break
            opcode, payload = frame
            if opcode == 8:
                break
            if opcode != 1:
                continue
            try:
                decoded = json.loads(payload.decode("utf-8"))
            except Exception:
                continue
            if isinstance(decoded, dict):
                messages.append(decoded)
        return messages
    finally:
        try:
            sock.close()
        except Exception:
            logger.exception("P3-1: suppressed exception in live_engine_verification.py:141 function=<module>")


def _read_ws_frame(sock: socket.socket) -> tuple[int, bytes] | None:
    header = sock.recv(2)
    if len(header) < 2:
        return None
    first, second = header
    opcode = first & 0x0F
    masked = bool(second & 0x80)
    length = second & 0x7F
    if length == 126:
        length = struct.unpack("!H", _recv_exact(sock, 2))[0]
    elif length == 127:
        length = struct.unpack("!Q", _recv_exact(sock, 8))[0]
    mask = _recv_exact(sock, 4) if masked else b""
    payload = _recv_exact(sock, length)
    if masked:
        payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    return opcode, payload


def _recv_exact(sock: socket.socket, length: int) -> bytes:
    chunks: list[bytes] = []
    remaining = length
    while remaining > 0:
        chunk = sock.recv(remaining)
        if not chunk:
            raise RuntimeError("websocket closed while reading frame")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


class LiveEngineVerifier:
    def __init__(self, client: ProbeClient, base_url: str = DEFAULT_BASE_URL) -> None:
        self.client = client
        self.base_url = base_url

    def run(self) -> VerificationReport:
        checks = [
            self._check_header(),
            self._check_runtime_wiring(),
            self._check_scanner_candidates(),
            self._check_current_decision(),
            self._check_portfolio(),
            self._check_winning_edge(),
            self._check_bot_log_websocket(),
        ]
        status = "PASS" if all(c.status == "PASS" for c in checks) else "DEGRADED"
        if any(c.status == "FAIL" for c in checks):
            status = "FAIL"
        return VerificationReport(status=status, base_url=self.base_url, generated_at=time.time(), checks=checks)

    def _safe_check(self, name: str, func) -> VerificationCheck:
        try:
            return func()
        except Exception as exc:
            return VerificationCheck(name=name, status="FAIL", message=str(exc))

    def _check_header(self) -> VerificationCheck:
        def run() -> VerificationCheck:
            payload = self.client.get_json("/api/v1/dashboard/header")
            required = ["nifty", "bankNifty", "indiaVix", "brokerStatus", "aiVersion", "latencyMs", "currentTime"]
            missing = [key for key in required if payload.get(key) in {None, "", "Pending"}]
            return VerificationCheck(
                name="Header live market/broker metrics",
                status="PASS" if not missing else "BLOCKED",
                message="Header has live values" if not missing else f"Missing or pending: {', '.join(missing)}",
                evidence={key: payload.get(key) for key in required},
            )
        return self._safe_check("Header live market/broker metrics", run)

    def _check_runtime_wiring(self) -> VerificationCheck:
        def run() -> VerificationCheck:
            payload = self.client.get_json("/debug/runtime")
            services = payload.get("SECTION_13", {}).get("services", {})
            expected_services = [
                "market_feed",
                "scanner_manager",
                "probability_manager",
                "signal_manager",
                "risk_manager",
                "execution_manager",
            ]
            unavailable = [name for name in expected_services if not services.get(name, {}).get("available")]
            event_health = payload.get("SECTION_10", {}).get("health", {})
            event_types = event_health.get("event_types") or []
            expected_events = [
                "FEATURE_VECTOR_UPDATED_EVENT",
                "SCANNER_CANDIDATE_EVENT",
                "PROBABILITY_UPDATED_EVENT",
                "SIGNAL_GENERATED_EVENT",
                "RISK_APPROVED_EVENT",
                "EXECUTION_CREATED_EVENT",
                "ORDER_EXECUTED_EVENT",
            ]
            missing_events = [name for name in expected_events if name not in event_types]
            status = "PASS" if not unavailable and not missing_events else "FAIL"
            return VerificationCheck(
                name="Production pipeline service/event wiring",
                status=status,
                message="All core services and event subscriptions are visible" if status == "PASS" else "Missing live wiring evidence",
                evidence={
                    "unavailable_services": unavailable,
                    "missing_event_types": missing_events,
                    "subscriber_count": event_health.get("subscriber_count"),
                },
            )
        return self._safe_check("Production pipeline service/event wiring", run)

    def _check_scanner_candidates(self) -> VerificationCheck:
        def run() -> VerificationCheck:
            payload = self.client.get_json("/debug/runtime")
            candidates = payload.get("SECTION_14", {}).get("scanner_candidates") or []
            return VerificationCheck(
                name="Real scanner candidate evidence",
                status="PASS" if candidates else "BLOCKED",
                message="Live scanner has candidates" if candidates else "No live scanner candidates observed",
                evidence={"candidate_count": len(candidates), "sample": candidates[:3]},
            )
        return self._safe_check("Real scanner candidate evidence", run)

    def _check_current_decision(self) -> VerificationCheck:
        def run() -> VerificationCheck:
            payload = self.client.get_json("/api/v1/scanner/current-decision")
            keys = ["state", "action", "symbol", "probability", "confidence", "risk", "adaptive", "institutionalReasons"]
            missing = [key for key in keys if key not in payload]
            return VerificationCheck(
                name="Current Decision endpoint",
                status="PASS" if not missing else "FAIL",
                message="Current Decision contract is available" if not missing else f"Missing keys: {', '.join(missing)}",
                evidence={key: payload.get(key) for key in keys},
            )
        return self._safe_check("Current Decision endpoint", run)

    def _check_portfolio(self) -> VerificationCheck:
        def run() -> VerificationCheck:
            payload = self.client.get_json("/api/v2/portfolio")
            summary = payload.get("summary") or {}
            positions = payload.get("positions") or []
            required = ["equity", "cash", "dailyPnl", "exposure", "openPositions"]
            missing = [key for key in required if key not in summary]
            return VerificationCheck(
                name="Portfolio live endpoint",
                status="PASS" if not missing else "FAIL",
                message="Portfolio contract is available" if not missing else f"Missing summary keys: {', '.join(missing)}",
                evidence={"summary": {key: summary.get(key) for key in required}, "position_count": len(positions)},
            )
        return self._safe_check("Portfolio live endpoint", run)

    def _check_winning_edge(self) -> VerificationCheck:
        def run() -> VerificationCheck:
            payload = self.client.get_json("/api/v1/dashboard/analytics")
            keys = ["netPnL", "winRate", "winningTrades", "avgWin", "avgLoss", "drawdown"]
            missing = [key for key in keys if key not in payload]
            return VerificationCheck(
                name="Winning Edge analytics endpoint",
                status="PASS" if not missing else "FAIL",
                message="Winning Edge analytics contract is available" if not missing else f"Missing keys: {', '.join(missing)}",
                evidence={key: payload.get(key) for key in keys},
            )
        return self._safe_check("Winning Edge analytics endpoint", run)

    def _check_bot_log_websocket(self) -> VerificationCheck:
        def run() -> VerificationCheck:
            messages = self.client.websocket_messages("/api/v2/ws/bot-log", timeout=5.0, max_messages=3)
            human_messages = []
            raw_event_names = []
            for message in messages:
                events = message.get("events") if message.get("type") == "replay" else [message.get("data")]
                if not isinstance(events, list):
                    continue
                for event in events:
                    if not isinstance(event, dict):
                        continue
                    text = str(event.get("message") or "")
                    event_name = str(event.get("event") or "")
                    if text:
                        human_messages.append(text)
                    if event_name.endswith("_EVENT") and text == event_name:
                        raw_event_names.append(event_name)
            status = "PASS" if human_messages and not raw_event_names else "BLOCKED"
            return VerificationCheck(
                name="Bot Run Log websocket human-readable stream",
                status=status,
                message="Bot log websocket is streaming human-readable messages" if status == "PASS" else "No human-readable bot-log websocket evidence observed",
                evidence={"message_count": len(messages), "human_messages": human_messages[:5], "raw_event_names": raw_event_names[:5]},
            )
        return self._safe_check("Bot Run Log websocket human-readable stream", run)


def render_text_report(report: VerificationReport) -> str:
    lines = [
        "LIVE ENGINE VERIFICATION REPORT",
        f"Status: {report.status}",
        f"Base URL: {report.base_url}",
        "",
        "Checks:",
    ]
    for check in report.checks:
        lines.append(f"- {check.status}: {check.name}")
        if check.message:
            lines.append(f"  {check.message}")
    return "\n".join(lines) + "\n"


def write_report(report: VerificationReport) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
    REPORT_TXT.write_text(render_text_report(report), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify live backend_v2 production pipeline wiring and Dashboard V2 surfaces.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--write-report", action="store_true")
    args = parser.parse_args()

    verifier = LiveEngineVerifier(UrlProbeClient(args.base_url), base_url=args.base_url)
    report = verifier.run()
    if args.write_report:
        write_report(report)
    print(render_text_report(report))
    return 0 if report.status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
