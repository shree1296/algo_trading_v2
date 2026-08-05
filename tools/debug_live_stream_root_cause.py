from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import random
import socket
import ssl
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


@dataclass
class Check:
    name: str
    status: str
    detail: str
    evidence: Any = None


def _status(ok: bool, warn: bool = False) -> str:
    if ok:
        return "PASS"
    return "WARN" if warn else "FAIL"


def _print_check(check: Check) -> None:
    print(f"[{check.status}] {check.name}")
    if check.detail:
        print(f"  {check.detail}")
    if check.evidence is not None:
        text = json.dumps(check.evidence, indent=2, default=str)
        for line in text.splitlines():
            print(f"  {line}")
    print()


def http_json(base_url: str, path: str, timeout: float) -> tuple[int | None, Any, str | None, float]:
    url = urllib.parse.urljoin(base_url.rstrip("/") + "/", path.lstrip("/"))
    req = urllib.request.Request(url, headers={"User-Agent": "live-stream-root-cause-debugger"})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            elapsed_ms = (time.perf_counter() - start) * 1000
            try:
                return resp.status, json.loads(raw.decode("utf-8")), None, elapsed_ms
            except json.JSONDecodeError:
                return resp.status, raw.decode("utf-8", errors="replace")[:500], None, elapsed_ms
    except urllib.error.HTTPError as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000
        body = exc.read().decode("utf-8", errors="replace")[:500]
        return exc.code, None, body or str(exc), elapsed_ms
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000
        return None, None, str(exc), elapsed_ms


def _ws_frame(payload: bytes) -> bytes:
    mask = os.urandom(4)
    first = 0x81
    length = len(payload)
    if length < 126:
        header = bytes([first, 0x80 | length])
    elif length < 65536:
        header = bytes([first, 0x80 | 126]) + struct.pack("!H", length)
    else:
        header = bytes([first, 0x80 | 127]) + struct.pack("!Q", length)
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    return header + mask + masked


def _read_exact(sock: socket.socket, n: int) -> bytes:
    chunks = []
    remaining = n
    while remaining:
        chunk = sock.recv(remaining)
        if not chunk:
            raise ConnectionError("socket closed while reading websocket frame")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def ws_collect(ws_url: str, timeout: float, max_messages: int) -> tuple[list[Any], str | None]:
    parsed = urllib.parse.urlparse(ws_url)
    secure = parsed.scheme == "wss"
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if secure else 80)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query

    key = base64.b64encode(os.urandom(16)).decode("ascii")
    request = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {host}:{port}\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\n"
        "Sec-WebSocket-Version: 13\r\n"
        "User-Agent: live-stream-root-cause-debugger\r\n"
        "\r\n"
    ).encode("ascii")

    raw_sock = socket.create_connection((host, port), timeout=timeout)
    sock: socket.socket
    if secure:
        sock = ssl.create_default_context().wrap_socket(raw_sock, server_hostname=host)
    else:
        sock = raw_sock

    messages: list[Any] = []
    try:
        sock.settimeout(timeout)
        sock.sendall(request)
        response = b""
        while b"\r\n\r\n" not in response:
            response += sock.recv(4096)
            if len(response) > 65536:
                return messages, "websocket handshake response too large"
        header = response.decode("iso-8859-1", errors="replace")
        if " 101 " not in header.splitlines()[0]:
            return messages, f"websocket handshake failed: {header.splitlines()[0]}"

        expected = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if expected.lower() not in header.lower():
            return messages, "websocket handshake missing/invalid Sec-WebSocket-Accept"

        deadline = time.time() + timeout
        while time.time() < deadline and len(messages) < max_messages:
            sock.settimeout(max(0.1, deadline - time.time()))
            first_two = _read_exact(sock, 2)
            first, second = first_two
            opcode = first & 0x0F
            length = second & 0x7F
            if length == 126:
                length = struct.unpack("!H", _read_exact(sock, 2))[0]
            elif length == 127:
                length = struct.unpack("!Q", _read_exact(sock, 8))[0]
            masked = bool(second & 0x80)
            mask = _read_exact(sock, 4) if masked else b""
            payload = _read_exact(sock, length) if length else b""
            if masked:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))

            if opcode == 0x8:
                return messages, "websocket closed by server"
            if opcode == 0x9:
                sock.sendall(bytes([0x8A, 0x00]))
                continue
            if opcode != 0x1:
                continue
            try:
                messages.append(json.loads(payload.decode("utf-8")))
            except json.JSONDecodeError:
                messages.append(payload.decode("utf-8", errors="replace"))

        try:
            sock.sendall(_ws_frame(b""))
        except Exception:
            pass
        return messages, None
    except Exception as exc:
        return messages, str(exc)
    finally:
        try:
            sock.close()
        except Exception:
            pass


def get_path(data: Any, path: str) -> Any:
    cur = data
    for part in path.split("."):
        if isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return None
    return cur


def numeric(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def check_http(base_url: str, timeout: float) -> list[Check]:
    checks: list[Check] = []
    endpoints = {
        "dashboard_header": "/api/v1/dashboard/header",
        "zerodha_margins": "/api/v1/zerodha/margins",
        "zerodha_status": "/api/v1/zerodha/status",
        "index_cards": "/api/v1/market/index-cards",
        "debug_scanner": "/debug/scanner",
    }
    responses: dict[str, Any] = {}

    for name, path in endpoints.items():
        status, data, error, elapsed_ms = http_json(base_url, path, timeout)
        responses[name] = data
        checks.append(
            Check(
                f"HTTP {path}",
                _status(status == 200),
                f"status={status} latency={elapsed_ms:.1f}ms" if status else f"request failed: {error}",
                {"error": error} if error and status != 200 else None,
            )
        )

    header = responses.get("dashboard_header") or {}
    checks.append(
        Check(
            "Dashboard header live fields",
            _status(bool(header.get("marketStatus") == "LIVE" and numeric(header.get("nifty")))),
            "Expected marketStatus=LIVE and a non-zero NIFTY value.",
            {
                "marketStatus": header.get("marketStatus"),
                "feed_status": header.get("feed_status"),
                "data_source": header.get("data_source"),
                "nifty": header.get("nifty"),
                "bankNifty": header.get("bankNifty"),
                "quote_timestamp": header.get("quote_timestamp"),
                "capital": header.get("capital"),
                "availableMargin": header.get("availableMargin"),
            },
        )
    )

    margins = get_path(responses.get("zerodha_margins"), "margins.equity.available") or {}
    checks.append(
        Check(
            "Zerodha margins usable for header",
            _status(numeric(margins.get("cash")) is not None or numeric(margins.get("live_balance")) is not None),
            "Expected margins.equity.available.cash or live_balance from /api/v1/zerodha/margins.",
            {"equity.available": margins},
        )
    )

    cards = responses.get("index_cards") or {}
    checks.append(
        Check(
            "Index cards provide live prices",
            _status(bool(numeric(get_path(cards, "NIFTY.ltp")) or numeric(get_path(cards, "BANKNIFTY.ltp")))),
            "Expected /api/v1/market/index-cards to contain NIFTY/BANKNIFTY ltp.",
            {
                "NIFTY": cards.get("NIFTY"),
                "BANKNIFTY": cards.get("BANKNIFTY"),
                "SENSEX": cards.get("SENSEX"),
                "FINNIFTY": cards.get("FINNIFTY"),
            },
        )
    )
    return checks


def check_websocket(ws_url: str, timeout: float, max_messages: int) -> list[Check]:
    messages, error = ws_collect(ws_url, timeout, max_messages)
    checks = [
        Check(
            f"WebSocket {ws_url}",
            _status(error is None and bool(messages)),
            f"received {len(messages)} messages" if messages else f"no messages; error={error}",
            {"error": error, "sample": messages[:3]},
        )
    ]

    symbols: set[str] = set()
    message_types: dict[str, int] = {}
    tick_count = 0
    first_tick_at: float | None = None
    last_tick_at: float | None = None

    for msg in messages:
        if not isinstance(msg, dict):
            continue
        typ = str(msg.get("type"))
        message_types[typ] = message_types.get(typ, 0) + 1
        if typ == "snapshot":
            indices = msg.get("indices") or {}
            if isinstance(indices, dict):
                for symbol, payload in indices.items():
                    if payload:
                        symbols.add(str(symbol))
        if typ == "tick":
            symbol = str(msg.get("symbol") or "")
            if symbol:
                symbols.add(symbol)
            tick_count += 1
            now = time.time()
            if first_tick_at is None:
                first_tick_at = now
            last_tick_at = now

    tick_cadence = None
    if first_tick_at is not None and last_tick_at is not None and tick_count > 1:
        tick_cadence = (last_tick_at - first_tick_at) / max(1, tick_count - 1)

    checks.append(
        Check(
            "WebSocket stream payload",
            _status("snapshot" in message_types or tick_count > 0, warn=True),
            "Expected snapshot immediately and tick messages while live feed is active.",
            {
                "message_types": message_types,
                "symbols": sorted(symbols),
                "tick_count": tick_count,
                "avg_tick_gap_seconds": tick_cadence,
            },
        )
    )
    checks.append(
        Check(
            "Header symbol coverage",
            _status({"NIFTY", "BANKNIFTY"}.issubset(symbols), warn=True),
            "The current frontend header requests NIFTY, BANKNIFTY, SENSEX and FINNIFTY. This check verifies the stream covers at least the core live symbols.",
            {
                "stream_symbols": sorted(symbols),
                "header_symbols": ["NIFTY", "BANKNIFTY", "SENSEX", "FINNIFTY"],
                "missing_from_stream": sorted(set(["NIFTY", "BANKNIFTY", "SENSEX", "FINNIFTY"]) - symbols),
            },
        )
    )
    return checks


def contains(path: str, text: str) -> bool:
    p = ROOT / path
    if not p.exists():
        return False
    return text in p.read_text(encoding="utf-8", errors="replace")


def check_static_wiring() -> list[Check]:
    checks: list[Check] = []

    provider = ROOT / "frontend/src/shared/providers/MarketStreamProvider.tsx"
    provider_text = provider.read_text(encoding="utf-8", errors="replace") if provider.exists() else ""
    websocket_compat = ROOT / "backend_v2/api/websocket_compat.py"
    websocket_text = websocket_compat.read_text(encoding="utf-8", errors="replace") if websocket_compat.exists() else ""
    state = ROOT / "backend_v2/layer1_market/market_state.py"
    state_text = state.read_text(encoding="utf-8", errors="replace") if state.exists() else ""

    checks.append(
        Check(
            "Frontend WebSocket endpoint",
            _status("/api/v1/ws/index-stream" in provider_text),
            "MarketStreamProvider should connect to the dedicated index stream.",
            {"file": str(provider), "found_index_stream": "/api/v1/ws/index-stream" in provider_text},
        )
    )

    checks.append(
        Check(
            "Frontend snapshot hydrates all header symbols",
            _status("msg.indices?.SENSEX" in provider_text and "msg.indices?.FINNIFTY" in provider_text, warn=True),
            "If this warns, snapshot hydration only loads NIFTY/BANKNIFTY, so SENSEX/FINNIFTY will stay '--' unless tick events arrive for them.",
            {
                "hydrates_NIFTY": "msg.indices?.NIFTY" in provider_text,
                "hydrates_BANKNIFTY": "msg.indices?.BANKNIFTY" in provider_text,
                "hydrates_SENSEX": "msg.indices?.SENSEX" in provider_text,
                "hydrates_FINNIFTY": "msg.indices?.FINNIFTY" in provider_text,
            },
        )
    )

    checks.append(
        Check(
            "Backend WebSocket symbol filter",
            _status("SENSEX" in websocket_text and "FINNIFTY" in websocket_text, warn=True),
            "If this warns, backend index WebSocket filters out SENSEX/FINNIFTY and cannot stream them to the header.",
            {
                "INDEX_SYMBOLS_line_contains_SENSEX": "SENSEX" in websocket_text,
                "INDEX_SYMBOLS_line_contains_FINNIFTY": "FINNIFTY" in websocket_text,
            },
        )
    )

    checks.append(
        Check(
            "Canonical index token coverage",
            _status("SENSEX" in state_text and "FINNIFTY" in state_text, warn=True),
            "If this warns, Layer 1 canonical index tokens only cover NIFTY/BANKNIFTY/VIX. Header symbols outside that set need token support before they can be truly live.",
            {
                "has_NIFTY": '"NIFTY"' in state_text,
                "has_BANKNIFTY": '"BANKNIFTY"' in state_text,
                "has_SENSEX": '"SENSEX"' in state_text,
                "has_FINNIFTY": '"FINNIFTY"' in state_text,
            },
        )
    )

    checks.append(
        Check(
            "Centralized refresh manager mounted globally",
            _status(contains("frontend/src/shared/providers/DashboardProvider.tsx", "useDashboardRefreshManager();")),
            "Dashboard hooks should receive refresh events regardless of the current route.",
            {"file": "frontend/src/shared/providers/DashboardProvider.tsx"},
        )
    )
    return checks


def summarize(checks: list[Check]) -> int:
    failures = [c for c in checks if c.status == "FAIL"]
    warnings = [c for c in checks if c.status == "WARN"]

    print("=" * 78)
    print("ROOT CAUSE SUMMARY")
    print("=" * 78)
    if failures:
        print("Hard failures:")
        for c in failures:
            print(f"- {c.name}: {c.detail}")
    else:
        print("No hard transport/API failures detected.")

    if warnings:
        print("\nLikely causes / wiring gaps:")
        for c in warnings:
            print(f"- {c.name}: {c.detail}")
    else:
        print("\nNo static wiring warnings detected.")

    print("\nDecision guide:")
    print("- If HTTP fails: backend route/auth/session is the first root cause.")
    print("- If WebSocket connects but sends only heartbeat/snapshot: tick event publishing or subscriptions are the root cause.")
    print("- If WebSocket streams NIFTY/BANKNIFTY but UI SENSEX/FINNIFTY are '--': backend token/filter coverage is the root cause.")
    print("- If backend values exist but UI is blank: inspect MarketStreamProvider normalization and header metric mapping.")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Diagnose frontend live-stream root causes.")
    parser.add_argument("--api-base", default="http://127.0.0.1:8000", help="Backend API base URL.")
    parser.add_argument("--ws-url", default="ws://127.0.0.1:8000/api/v1/ws/index-stream", help="Index WebSocket URL.")
    parser.add_argument("--timeout", type=float, default=8.0, help="Timeout per network check in seconds.")
    parser.add_argument("--messages", type=int, default=12, help="Maximum WebSocket messages to collect.")
    args = parser.parse_args()

    print("=" * 78)
    print("LIVE STREAM ROOT CAUSE DEBUGGER")
    print("=" * 78)
    print(f"workspace : {ROOT}")
    print(f"api_base  : {args.api_base}")
    print(f"ws_url    : {args.ws_url}")
    print()

    checks: list[Check] = []
    for group_name, group in (
        ("STATIC WIRING", check_static_wiring()),
        ("HTTP API", check_http(args.api_base, args.timeout)),
        ("WEBSOCKET", check_websocket(args.ws_url, args.timeout, args.messages)),
    ):
        print("=" * 78)
        print(group_name)
        print("=" * 78)
        for check in group:
            _print_check(check)
        checks.extend(group)

    return summarize(checks)


if __name__ == "__main__":
    raise SystemExit(main())
